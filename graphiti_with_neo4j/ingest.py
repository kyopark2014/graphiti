#!/usr/bin/env python3
"""
Load turns from tasks.db and ingest them into Graphiti (Neo4j) as episodes.

Requires:
  - docker compose up -d  (Neo4j)
  - LiteLLM gateway in agentic-work/application/config.json
    (llm_gateway_url / llm_gateway_key)
  - models: gpt-5.5 (LLM), titan-embed-v2 (embeddings)
  - tasks.db at ../data/tasks.db (or TASKS_DB_PATH / --db)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.config import tasks_db_path
from lib.episodes import (
    episode_name,
    sanitize_group_id,
    turn_reference_time,
    turn_to_episode_body,
)
from lib.tasks_db import build_turns


async def run(args: argparse.Namespace) -> None:
    db = args.db or tasks_db_path()
    turns = build_turns(
        db,
        user_id=args.user,
        task_limit=args.task_limit,
        turn_limit=args.limit,
    )
    print(f"Loaded {len(turns)} turn(s) from {db}")

    if args.dry_run:
        for i, turn in enumerate(turns, 1):
            body = turn_to_episode_body(turn)
            group_id = _resolve_group_id(args, turn.task.user_id)
            print(f"\n[dry-run] {episode_name(turn, i)} group_id={group_id}")
            print(json.dumps(body, ensure_ascii=False, indent=2)[:1500])
        return

    if not turns:
        print("Nothing to ingest.")
        return

    from graphiti_core.nodes import EpisodeType

    from lib.client import create_graphiti

    graphiti = await create_graphiti()
    try:
        ok = 0
        for i, turn in enumerate(turns, 1):
            body = turn_to_episode_body(turn)
            name = episode_name(turn, i)
            # Default: omit group_id (Neo4j Community single DB "neo4j").
            # user_id is kept inside episode JSON for filtering/search.
            group_id = _resolve_group_id(args, turn.task.user_id)
            print(f"[{i}/{len(turns)}] add_episode {name} (group={group_id or '(default)'})")
            try:
                kwargs = dict(
                    name=name,
                    episode_body=json.dumps(body, ensure_ascii=False),
                    source=EpisodeType.json,
                    source_description="agent-skills tasks.db turn",
                    reference_time=turn_reference_time(turn),
                )
                if group_id is not None:
                    kwargs["group_id"] = group_id
                await graphiti.add_episode(**kwargs)
                ok += 1
            except Exception as exc:  # noqa: BLE001 — keep ingesting remaining turns
                print(f"  ERROR: {exc}")
        print(f"\nDone. ingested={ok}/{len(turns)}")
        print("Open Neo4j Browser: http://localhost:7474")
        print("See ../README.md for Cypher queries to visualize the graph.")
    finally:
        await graphiti.close()


def _resolve_group_id(args: argparse.Namespace, user_id: str) -> str | None:
    """Return group_id or None to use Graphiti/Neo4j default partition."""
    if args.group_id:
        return sanitize_group_id(args.group_id)
    if args.group_by_user:
        # Recent Graphiti may map group_id → Neo4j database name.
        # Prefer --group-id neo4j on Community Edition unless DBs are pre-created.
        return sanitize_group_id(user_id)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=None, help="Path to tasks.db")
    parser.add_argument("--user", default=None, help="Only ingest this user_id")
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Max turns to ingest (default: 20). Use 0 for all.",
    )
    parser.add_argument(
        "--task-limit",
        type=int,
        default=None,
        help="Max tasks to scan before building turns",
    )
    parser.add_argument(
        "--group-id",
        default=None,
        help="Graphiti group_id (default: omit). Use 'neo4j' on Community Edition.",
    )
    parser.add_argument(
        "--group-by-user",
        action="store_true",
        help="Use sanitized user_id as group_id (may require Neo4j multi-DB)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print episode JSON without writing to Neo4j",
    )
    args = parser.parse_args()
    if args.limit == 0:
        args.limit = None
    asyncio.run(run(args))


if __name__ == "__main__":
    main()

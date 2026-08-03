#!/usr/bin/env python3
"""Print summary of tasks.db (tasks / messages / users / sample turns)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.config import tasks_db_path
from lib.episodes import turn_to_episode_body
from lib.tasks_db import build_turns, db_stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=None, help="Path to tasks.db")
    parser.add_argument("--user", default=None, help="Filter by user_id")
    parser.add_argument("--sample", type=int, default=3, help="Sample turns to print")
    args = parser.parse_args()

    db = args.db or tasks_db_path()
    stats = db_stats(db)
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    turns = build_turns(db, user_id=args.user, turn_limit=args.sample)
    print(f"\n# sample turns ({len(turns)})")
    for i, turn in enumerate(turns, 1):
        body = turn_to_episode_body(turn)
        print(f"\n--- turn {i} ---")
        print(json.dumps(body, ensure_ascii=False, indent=2)[:2000])


if __name__ == "__main__":
    main()

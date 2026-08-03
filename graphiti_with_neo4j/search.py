#!/usr/bin/env python3
"""Hybrid search against the Graphiti knowledge graph in Neo4j."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.client import create_graphiti


async def run(query: str, *, limit: int) -> None:
    graphiti = await create_graphiti()
    try:
        results = await graphiti.search(query)
        print(f"Query: {query!r}")
        print(f"Hits: {min(len(results), limit)} (showing up to {limit})\n")
        for i, edge in enumerate(results[:limit], 1):
            print(f"{i}. {edge.fact}")
            if getattr(edge, "valid_at", None):
                print(f"   valid_at: {edge.valid_at}")
            if getattr(edge, "invalid_at", None):
                print(f"   invalid_at: {edge.invalid_at}")
            print(f"   uuid: {edge.uuid}")
            print("---")
    finally:
        await graphiti.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Natural language search query")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    asyncio.run(run(args.query, limit=args.limit))


if __name__ == "__main__":
    main()

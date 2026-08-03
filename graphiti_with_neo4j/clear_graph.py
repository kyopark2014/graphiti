#!/usr/bin/env python3
"""Delete all nodes/relationships in the Neo4j database (dev reset)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from neo4j import AsyncGraphDatabase

from lib.config import neo4j_settings


async def main() -> None:
    confirm = input("Delete ALL nodes/relationships in Neo4j? [y/N] ").strip().lower()
    if confirm not in {"y", "yes"}:
        print("Aborted.")
        return

    cfg = neo4j_settings()
    driver = AsyncGraphDatabase.driver(cfg["uri"], auth=(cfg["user"], cfg["password"]))
    try:
        async with driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")
        print("Graph cleared.")
    finally:
        await driver.close()


if __name__ == "__main__":
    asyncio.run(main())

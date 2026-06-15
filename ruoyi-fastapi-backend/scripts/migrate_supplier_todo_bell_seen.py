"""一次性迁移：entrust_supplier_todos.bell_seen"""
from __future__ import annotations

import asyncio
import sys

if __name__ == '__main__':
    sys.argv = [sys.argv[0], '--env=dev']

from sqlalchemy import text

from config.database import async_engine


async def main() -> None:
    sql = (
        "ALTER TABLE entrust_supplier_todos "
        "ADD COLUMN IF NOT EXISTS bell_seen BOOLEAN NOT NULL DEFAULT FALSE"
    )
    async with async_engine.begin() as conn:
        await conn.execute(text(sql))
    print('OK: entrust_supplier_todos.bell_seen ensured')


if __name__ == '__main__':
    asyncio.run(main())

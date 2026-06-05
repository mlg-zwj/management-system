import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

from config.database import async_engine


def _split_sql(raw: str) -> list[str]:
    statements = []
    for chunk in raw.split(';'):
        lines = [ln for ln in chunk.splitlines() if ln.strip() and not ln.strip().startswith('--')]
        stmt = '\n'.join(lines).strip()
        if stmt:
            statements.append(stmt)
    return statements


async def main():
    sql_dir = Path(__file__).resolve().parent.parent / 'sql'
    sql_paths = [
        sql_dir / '2026-06-03_entrust_product_arrival_confirm.sql',
        sql_dir / '2026-06-05_fix_entrust_arrival_confirm_permissions.sql',
    ]
    statements = []
    for sql_path in sql_paths:
        raw = sql_path.read_text(encoding='utf-8')
        statements.extend(_split_sql(raw))
    async with async_engine.begin() as conn:
        for stmt in statements:
            await conn.execute(text(stmt))
    print('migration ok', len(statements), 'statements')


if __name__ == '__main__':
    asyncio.run(main())

"""认证数据库 schema 初始化工具。"""

from __future__ import annotations

import asyncio

from sqlalchemy import text

from backend.app.auth_db.models import AuthBase
from backend.app.auth_db.session import auth_engine


async def init_auth_database() -> None:
    """Create the isolated auth schema in the dedicated auth database."""

    last_error: Exception | None = None
    for attempt in range(1, 6):
        try:
            async with auth_engine.begin() as connection:
                await connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
                await connection.run_sync(AuthBase.metadata.create_all)
            return
        except Exception as exc:
            last_error = exc
            if attempt == 5:
                break
            await asyncio.sleep(min(attempt, 3))

    if last_error is not None:
        raise last_error

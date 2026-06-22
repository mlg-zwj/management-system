"""认证数据库 schema 初始化工具。"""

from __future__ import annotations

import asyncio

from sqlalchemy import text

from backend.app.auth_db.models import AuthBase
from backend.app.auth_db.session import auth_engine

_AUTH_DATABASE_INIT_ATTEMPTS = 8
_AUTH_DATABASE_INIT_RETRY_DELAY_SECONDS = 3.0


async def init_auth_database() -> None:
    """Create the isolated auth schema in the dedicated auth database."""

    for attempt in range(1, _AUTH_DATABASE_INIT_ATTEMPTS + 1):
        try:
            await _init_auth_database_once()
            return
        except Exception:
            if attempt >= _AUTH_DATABASE_INIT_ATTEMPTS:
                raise
            await auth_engine.dispose()
            await asyncio.sleep(_AUTH_DATABASE_INIT_RETRY_DELAY_SECONDS * attempt)


async def _init_auth_database_once() -> None:
    async with auth_engine.begin() as connection:
        await connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
        await connection.run_sync(AuthBase.metadata.create_all)

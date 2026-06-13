"""认证数据库 schema 初始化工具。"""

from __future__ import annotations

from sqlalchemy import text

from backend.app.auth_db.models import AuthBase
from backend.app.auth_db.session import auth_engine


async def init_auth_database() -> None:
    """Create the isolated auth schema in the dedicated auth database."""

    async with auth_engine.begin() as connection:
        await connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
        await connection.run_sync(AuthBase.metadata.create_all)

"""认证数据库使用的异步 SQLAlchemy session 工厂。"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.config.settings import get_settings

settings = get_settings()

auth_engine = create_async_engine(
    settings.auth_database_url,
    pool_pre_ping=True,
)
auth_session_factory = async_sessionmaker(
    bind=auth_engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


async def get_auth_session() -> AsyncIterator[AsyncSession]:
    async with auth_session_factory() as session:
        yield session

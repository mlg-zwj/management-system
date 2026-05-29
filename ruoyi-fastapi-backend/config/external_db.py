"""外部只读 PostgreSQL 连接池（成本库 / 委外清单库）"""
from functools import lru_cache
from urllib.parse import quote_plus

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from config.env import CostDbConfig, OutsourceDbConfig


def _build_pg_url(host: str, port: int, user: str, password: str, database: str) -> str:
    return (
        f'postgresql+asyncpg://{user}:{quote_plus(password)}@'
        f'{host}:{port}/{database}'
    )


@lru_cache
def get_cost_db_engine() -> AsyncEngine | None:
    if not CostDbConfig.cost_db_enabled or not CostDbConfig.cost_db_password:
        return None
    return create_async_engine(
        _build_pg_url(
            CostDbConfig.cost_db_host,
            CostDbConfig.cost_db_port,
            CostDbConfig.cost_db_username,
            CostDbConfig.cost_db_password,
            CostDbConfig.cost_db_database,
        ),
        echo=False,
        pool_size=10,
        max_overflow=10,
        pool_recycle=3600,
        connect_args={'timeout': 8, 'command_timeout': 20},
    )


@lru_cache
def get_outsource_db_engine() -> AsyncEngine | None:
    if not OutsourceDbConfig.outsource_db_enabled or not OutsourceDbConfig.outsource_db_password:
        return None
    return create_async_engine(
        _build_pg_url(
            OutsourceDbConfig.outsource_db_host,
            OutsourceDbConfig.outsource_db_port,
            OutsourceDbConfig.outsource_db_username,
            OutsourceDbConfig.outsource_db_password,
            OutsourceDbConfig.outsource_db_database,
        ),
        echo=False,
        pool_size=5,
        max_overflow=5,
        pool_recycle=3600,
    )


def get_cost_db_session_factory() -> async_sessionmaker[AsyncSession] | None:
    engine = get_cost_db_engine()
    if not engine:
        return None
    return async_sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_outsource_db_session_factory() -> async_sessionmaker[AsyncSession] | None:
    engine = get_outsource_db_engine()
    if not engine:
        return None
    return async_sessionmaker(autocommit=False, autoflush=False, bind=engine)

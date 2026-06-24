from collections.abc import AsyncGenerator
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import AsyncSessionLocal, Base, async_engine
from utils.log_util import logger


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    每一个请求处理完毕后会关闭当前连接，不同的请求使用不同的连接

    :return:
    """
    last_error: Exception | None = None
    for attempt in range(1, 4):
        async with AsyncSessionLocal() as current_db:
            try:
                await current_db.execute(text('select 1'))
            except Exception as exc:
                last_error = exc
                await current_db.rollback()
                if attempt >= 3:
                    break
                logger.warning(f'database session warmup failed, retrying {attempt}/3: {exc}')
                await asyncio.sleep(min(attempt, 2))
                continue

            try:
                yield current_db
            except Exception:
                await current_db.rollback()
                raise
            return
    if last_error is not None:
        raise last_error


async def init_create_table() -> None:
    """
    应用启动时初始化数据库连接

    :return:
    """
    logger.info('初始化数据库连接...')
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info('数据库连接成功')


async def close_async_engine() -> None:
    """
    应用关闭时释放数据库连接池

    :return:
    """
    await async_engine.dispose()

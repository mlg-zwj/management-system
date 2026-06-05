"""
后台 daemon 线程中运行 asyncio 协程的辅助工具。

Windows 上子线程默认 ProactorEventLoop + asyncpg 远程连接偶发 WinError 64，
改用 SelectorEventLoop 并配合 DB 重试 / psycopg2 兜底更新状态。
"""
from __future__ import annotations

import asyncio
import logging
import sys
import threading
from typing import Awaitable, Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar('T')

_TRANSIENT_DB_ERRORS: tuple[type[BaseException], ...] = (
    ConnectionResetError,
    ConnectionError,
    OSError,
    TimeoutError,
)


def is_transient_db_error(exc: BaseException) -> bool:
    if isinstance(exc, _TRANSIENT_DB_ERRORS):
        return True
    name = type(exc).__name__
    if name in ('ConnectionDoesNotExistError', 'InterfaceError', 'OperationalError'):
        return True
    msg = str(exc).lower()
    return 'connection was closed' in msg or 'network name' in msg


def setup_background_event_loop_policy() -> None:
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def run_async_in_daemon_thread(
    coro_fn: Callable[..., Awaitable[T]],
    *args,
    thread_name: str = 'bg-async',
    **kwargs,
) -> threading.Thread:
    """在独立 daemon 线程中运行协程（Windows 使用 SelectorEventLoop）。"""

    def worker() -> None:
        setup_background_event_loop_policy()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(coro_fn(*args, **kwargs))
        except Exception as exc:
            logger.error('[%s] 线程异常: %s', thread_name, exc, exc_info=True)
        finally:
            loop.close()

    thread = threading.Thread(target=worker, name=thread_name, daemon=True)
    thread.start()
    return thread


def sync_update_project_drawing_status(
    project_id: int,
    status: str,
    message: str | None = None,
) -> bool:
    """asyncpg 不可用时，用 psycopg2 同步更新项目图纸状态。"""
    try:
        import psycopg2
        from config.env import DataBaseConfig

        conn = psycopg2.connect(
            host=DataBaseConfig.db_host,
            port=DataBaseConfig.db_port,
            user=DataBaseConfig.db_username,
            password=DataBaseConfig.db_password,
            dbname=DataBaseConfig.db_database,
            connect_timeout=10,
        )
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE entrust_projects
                    SET drawing_status = %s, drawing_message = %s
                    WHERE id = %s
                    """,
                    (status, message, project_id),
                )
            conn.commit()
            return True
        finally:
            conn.close()
    except Exception as exc:
        logger.error(
            '[后台拆图] psycopg2 更新 drawing_status 失败 project=%s: %s',
            project_id,
            exc,
        )
        return False

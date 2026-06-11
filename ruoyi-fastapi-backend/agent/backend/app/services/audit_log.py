"""记录用户和会话敏感操作的审计日志写入器。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AuditLog


class AuditLogWriter:
    """追加审计记录，并对路由隐藏数据库细节。"""

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def write(
        self,
        *,
        action: str,
        resource_type: str,
        actor_user_id: UUID | None = None,
        actor_ip: str | None = None,
        resource_id: str | None = None,
        changes: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        row = AuditLog(
            actor_user_id=actor_user_id,
            actor_ip=actor_ip,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            changes=changes,
            log_metadata=metadata or {},
        )
        async with self._session_factory() as session:
            session.add(row)
            await session.commit()
            await session.refresh(row)
        return row

"""
AI 对话通知 Service — 加工商操作结果同步给采购人员
"""
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import EntrustAgentNotification


class AgentNotificationService:
    """AI 对话通知服务（供 Agent 前端轮询）"""

    @staticmethod
    async def create_notification(
        db: AsyncSession,
        *,
        target_user_id: int,
        supplier_id: Optional[int] = None,
        supplier_name: Optional[str] = None,
        notification_type: str,
        title: str,
        message: Optional[str] = None,
        payload: Optional[dict[str, Any]] = None,
        session_id: Optional[str] = None,
    ) -> EntrustAgentNotification:
        """创建通知"""
        notification = EntrustAgentNotification(
            target_user_id=target_user_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            notification_type=notification_type,
            title=title,
            message=message,
            payload=payload,
            status='unread',
            session_id=session_id,
        )
        db.add(notification)
        await db.flush()
        return notification

    @staticmethod
    async def list_unread(
        db: AsyncSession,
        user_id: int,
        *,
        since_id: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """查询未读通知（轮询接口）"""
        stmt = (
            select(EntrustAgentNotification)
            .where(
                EntrustAgentNotification.target_user_id == user_id,
                EntrustAgentNotification.status == 'unread',
                EntrustAgentNotification.id > since_id,
            )
            .order_by(EntrustAgentNotification.id.asc())
            .limit(limit)
        )
        rows = (await db.execute(stmt)).scalars().all()
        return [_notification_to_dict(r) for r in rows]

    @staticmethod
    async def list_recent(
        db: AsyncSession,
        user_id: int,
        *,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """查询最近通知（不限已读/未读）"""
        stmt = (
            select(EntrustAgentNotification)
            .where(EntrustAgentNotification.target_user_id == user_id)
            .order_by(EntrustAgentNotification.id.desc())
            .limit(limit)
        )
        rows = (await db.execute(stmt)).scalars().all()
        return [_notification_to_dict(r) for r in rows]

    @staticmethod
    async def mark_read(db: AsyncSession, notification_id: int, user_id: int) -> bool:
        """标记已读"""
        stmt = (
            update(EntrustAgentNotification)
            .where(
                EntrustAgentNotification.id == notification_id,
                EntrustAgentNotification.target_user_id == user_id,
            )
            .values(status='read', read_at=datetime.now())
        )
        result = await db.execute(stmt)
        return result.rowcount > 0

    @staticmethod
    async def mark_all_read(db: AsyncSession, user_id: int) -> int:
        """全部标记已读"""
        stmt = (
            update(EntrustAgentNotification)
            .where(
                EntrustAgentNotification.target_user_id == user_id,
                EntrustAgentNotification.status == 'unread',
            )
            .values(status='read', read_at=datetime.now())
        )
        result = await db.execute(stmt)
        return result.rowcount


def _notification_to_dict(n: EntrustAgentNotification) -> dict[str, Any]:
    return {
        'id': n.id,
        'targetUserId': n.target_user_id,
        'supplierId': n.supplier_id,
        'supplierName': n.supplier_name,
        'notificationType': n.notification_type,
        'title': n.title,
        'message': n.message,
        'payload': n.payload,
        'status': n.status,
        'sessionId': n.session_id,
        'createdAt': n.created_at.isoformat() if n.created_at else None,
        'readAt': n.read_at.isoformat() if n.read_at else None,
    }

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.message_read_do import SysMessageRead


class MessageReadDao:
    """
    业务消息已读记录数据库操作层
    """

    @classmethod
    async def get_message_read_map(
        cls, db: AsyncSession, user_id: int, message_source: str, message_ids: list[int]
    ) -> dict[int, SysMessageRead]:
        if not message_ids:
            return {}
        rows = (
            await db.execute(
                select(SysMessageRead).where(
                    SysMessageRead.user_id == user_id,
                    SysMessageRead.message_source == message_source,
                    SysMessageRead.message_id.in_(message_ids),
                )
            )
        ).scalars().all()
        return {int(row.message_id): row for row in rows}

    @classmethod
    async def get_message_read_detail(
        cls, db: AsyncSession, user_id: int, message_source: str, message_id: int
    ) -> SysMessageRead | None:
        return (
            await db.execute(
                select(SysMessageRead).where(
                    SysMessageRead.user_id == user_id,
                    SysMessageRead.message_source == message_source,
                    SysMessageRead.message_id == message_id,
                )
            )
        ).scalars().first()

    @classmethod
    async def mark_message_read(
        cls, db: AsyncSession, user_id: int, message_source: str, message_id: int
    ) -> SysMessageRead:
        existed = await cls.get_message_read_detail(db, user_id, message_source, message_id)
        if existed:
            existed.read_time = datetime.now()
            return existed
        record = SysMessageRead(
            message_source=message_source,
            message_id=message_id,
            user_id=user_id,
            read_time=datetime.now(),
        )
        db.add(record)
        await db.flush()
        return record

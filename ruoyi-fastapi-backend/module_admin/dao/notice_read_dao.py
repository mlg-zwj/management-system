from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.notice_read_do import SysNoticeRead


class NoticeReadDao:
    """
    用户消息已读记录数据库操作层
    """

    @classmethod
    async def get_notice_read_map(cls, db: AsyncSession, user_id: int, notice_ids: list[int]) -> dict[int, SysNoticeRead]:
        if not notice_ids:
            return {}
        rows = (
            await db.execute(
                select(SysNoticeRead).where(
                    SysNoticeRead.user_id == user_id,
                    SysNoticeRead.notice_id.in_(notice_ids),
                )
            )
        ).scalars().all()
        return {int(row.notice_id): row for row in rows}

    @classmethod
    async def get_notice_read_detail(cls, db: AsyncSession, user_id: int, notice_id: int) -> SysNoticeRead | None:
        return (
            await db.execute(
                select(SysNoticeRead).where(
                    SysNoticeRead.user_id == user_id,
                    SysNoticeRead.notice_id == notice_id,
                )
            )
        ).scalars().first()

    @classmethod
    async def mark_notice_read(cls, db: AsyncSession, user_id: int, notice_id: int) -> SysNoticeRead:
        existed = await cls.get_notice_read_detail(db, user_id, notice_id)
        if existed:
            existed.read_time = datetime.now()
            return existed
        record = SysNoticeRead(notice_id=notice_id, user_id=user_id, read_time=datetime.now())
        db.add(record)
        await db.flush()
        return record

    @classmethod
    async def delete_notice_read_by_notice_ids(cls, db: AsyncSession, notice_ids: list[int]) -> None:
        if not notice_ids:
            return
        await db.execute(delete(SysNoticeRead).where(SysNoticeRead.notice_id.in_(notice_ids)))

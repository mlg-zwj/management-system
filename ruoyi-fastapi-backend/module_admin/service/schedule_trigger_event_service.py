from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.schedule_trigger_event_dao import ScheduleTriggerEventDao
from module_admin.entity.do.schedule_trigger_event_do import ScheduleTriggerEvent
from module_admin.entity.vo.schedule_trigger_event_vo import (
    ScheduleTriggerEventModel,
    ScheduleTriggerEventPageQueryModel,
)


class ScheduleTriggerEventService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: ScheduleTriggerEventPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        return await ScheduleTriggerEventDao.get_list(db, query_object, is_page)

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, event_id: int) -> ScheduleTriggerEvent | None:
        return await ScheduleTriggerEventDao.get_by_id(db, event_id)

    @classmethod
    async def create_event_services(
        cls,
        db: AsyncSession,
        event_type: str,
        mold_id: int | None = None,
        mold_no: str | None = None,
        mold_name: str | None = None,
        source_type: str | None = None,
        source_id: int | None = None,
        source_no: str | None = None,
        remark: str | None = None,
        created_by: int | None = None,
        dedupe: bool = True,
    ) -> ScheduleTriggerEvent | None:
        if not event_type:
            raise ServiceException(message='事件类型不能为空')

        if dedupe:
            existed = await ScheduleTriggerEventDao.get_exists(
                db,
                event_type=event_type,
                mold_id=mold_id,
                source_type=source_type,
                source_id=source_id,
            )
            if existed:
                return existed

        model = ScheduleTriggerEventModel(
            event_type=event_type,
            mold_id=mold_id,
            mold_no=mold_no,
            mold_name=mold_name,
            source_type=source_type,
            source_id=source_id,
            source_no=source_no,
            status='pending',
            remark=remark,
            created_by=created_by,
        )
        return await ScheduleTriggerEventDao.add(db, model)

    @classmethod
    async def handle_event_services(
        cls,
        db: AsyncSession,
        event_id: int,
        status: str,
        handled_by: int | None = None,
        handled_remark: str | None = None,
        auto_commit: bool = True,
    ) -> None:
        normalized_status = (status or '').strip()
        if normalized_status not in ('handled', 'ignored'):
            raise ServiceException(message='事件处理状态不正确')
        event = await ScheduleTriggerEventDao.get_by_id(db, event_id)
        if not event:
            raise ServiceException(message='排产触发事件不存在')
        if event.status != 'pending':
            raise ServiceException(message='只有待处理事件才能处理')

        await ScheduleTriggerEventDao.edit(
            db,
            {
                'id': event_id,
                'status': normalized_status,
                'handled_by': handled_by,
                'handled_at': datetime.now(),
                'handled_remark': handled_remark,
                'updated_by': handled_by,
                'updated_at': datetime.now(),
            },
        )
        if auto_commit:
            await db.commit()

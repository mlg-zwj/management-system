from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.schedule_trigger_event_do import ScheduleTriggerEvent
from module_admin.entity.vo.schedule_trigger_event_vo import (
    ScheduleTriggerEventModel,
    ScheduleTriggerEventPageQueryModel,
)
from utils.page_util import PageUtil


class ScheduleTriggerEventDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, event_id: int) -> ScheduleTriggerEvent | None:
        return (
            await db.execute(
                select(ScheduleTriggerEvent).where(
                    ScheduleTriggerEvent.id == event_id,
                    ScheduleTriggerEvent.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_exists(
        cls,
        db: AsyncSession,
        event_type: str,
        mold_id: int | None = None,
        source_type: str | None = None,
        source_id: int | None = None,
    ) -> ScheduleTriggerEvent | None:
        return (
            await db.execute(
                select(ScheduleTriggerEvent).where(
                    ScheduleTriggerEvent.event_type == event_type,
                    ScheduleTriggerEvent.mold_id == mold_id if mold_id is not None else True,
                    ScheduleTriggerEvent.source_type == source_type if source_type else True,
                    ScheduleTriggerEvent.source_id == source_id if source_id is not None else True,
                    ScheduleTriggerEvent.is_deleted == 0,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: ScheduleTriggerEventPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(ScheduleTriggerEvent)
            .where(
                ScheduleTriggerEvent.event_type == query_object.event_type if query_object.event_type else True,
                ScheduleTriggerEvent.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                ScheduleTriggerEvent.source_type == query_object.source_type if query_object.source_type else True,
                ScheduleTriggerEvent.status == query_object.status if query_object.status else True,
                ScheduleTriggerEvent.is_deleted == 0,
            )
            .order_by(ScheduleTriggerEvent.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, model: ScheduleTriggerEventModel) -> ScheduleTriggerEvent:
        db_obj = ScheduleTriggerEvent(
            **model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(ScheduleTriggerEvent).where(ScheduleTriggerEvent.id == data.get('id')).values(**data))

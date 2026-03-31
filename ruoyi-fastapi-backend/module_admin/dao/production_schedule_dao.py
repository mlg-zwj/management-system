from typing import Any
from datetime import datetime

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.production_schedule_do import ProductionSchedule, ProductionScheduleDetail
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.vo.production_schedule_vo import (
    ProductionScheduleModel,
    ProductionSchedulePageQueryModel,
    ProductionScheduleDetailModel,
    ProductionScheduleDetailPageQueryModel,
    MoldForScheduleModel,
)
from utils.page_util import PageUtil


class ProductionScheduleDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, schedule_id: int) -> ProductionSchedule | None:
        result = (await db.execute(select(ProductionSchedule).where(ProductionSchedule.id == schedule_id))).scalars().first()
        return result

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: ProductionSchedulePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(ProductionSchedule)
            .where(
                ProductionSchedule.schedule_no.like(f'%{query_object.schedule_no}%') if query_object.schedule_no else True,
                ProductionSchedule.status == query_object.status if query_object.status else True,
                ProductionSchedule.is_deleted == 0,
            )
            .order_by(ProductionSchedule.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: ProductionScheduleModel) -> ProductionSchedule:
        db_obj = ProductionSchedule(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(ProductionSchedule).where(ProductionSchedule.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProductionSchedule).where(ProductionSchedule.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def get_max_schedule_no(cls, db: AsyncSession, date_str: str) -> int:
        result = await db.execute(
            select(func.count('*')).where(ProductionSchedule.schedule_no.like(f'SC{date_str}%'))
        )
        return result.scalar() or 0


class ProductionScheduleDetailDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, detail_id: int) -> ProductionScheduleDetail | None:
        result = (await db.execute(select(ProductionScheduleDetail).where(ProductionScheduleDetail.id == detail_id))).scalars().first()
        return result

    @classmethod
    async def get_list_by_schedule_id(cls, db: AsyncSession, schedule_id: int) -> list[ProductionScheduleDetail]:
        result = await db.execute(
            select(ProductionScheduleDetail)
            .where(ProductionScheduleDetail.schedule_id == schedule_id, ProductionScheduleDetail.is_deleted == 0)
            .order_by(ProductionScheduleDetail.priority.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: ProductionScheduleDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(ProductionScheduleDetail)
            .where(
                ProductionScheduleDetail.schedule_id == query_object.schedule_id if query_object.schedule_id else True,
                ProductionScheduleDetail.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                ProductionScheduleDetail.status == query_object.status if query_object.status else True,
                ProductionScheduleDetail.is_deleted == 0,
            )
            .order_by(ProductionScheduleDetail.priority.asc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: ProductionScheduleDetailModel) -> ProductionScheduleDetail:
        db_obj = ProductionScheduleDetail(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def batch_add(cls, db: AsyncSession, models: list[ProductionScheduleDetailModel]) -> None:
        for model in models:
            db_obj = ProductionScheduleDetail(**model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
            db.add(db_obj)
        await db.flush()

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(ProductionScheduleDetail).where(ProductionScheduleDetail.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(ProductionScheduleDetail).where(ProductionScheduleDetail.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def delete_by_schedule_id(cls, db: AsyncSession, schedule_id: int) -> None:
        await db.execute(
            update(ProductionScheduleDetail)
            .where(ProductionScheduleDetail.schedule_id == schedule_id)
            .values(is_deleted=1)
        )


class MoldForScheduleDao:
    @classmethod
    async def get_material_complete_molds(cls, db: AsyncSession) -> list[Mold]:
        result = await db.execute(
            select(Mold)
            .where(
                Mold.material_complete == 1,
                Mold.is_deleted == 0,
                Mold.status.in_(['machining', 'designing']),
            )
            .order_by(Mold.priority.asc(), Mold.material_complete_date.asc())
        )
        return list(result.scalars().all())

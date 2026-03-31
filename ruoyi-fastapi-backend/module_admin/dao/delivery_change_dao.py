from typing import Any
from datetime import datetime

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.delivery_change_do import DeliveryChange
from module_admin.entity.vo.delivery_change_vo import (
    DeliveryChangeModel,
    DeliveryChangePageQueryModel,
)
from utils.page_util import PageUtil


class DeliveryChangeDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, change_id: int) -> DeliveryChange | None:
        result = (await db.execute(select(DeliveryChange).where(DeliveryChange.id == change_id))).scalars().first()
        return result

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: DeliveryChangePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(DeliveryChange)
            .where(
                DeliveryChange.change_no.like(f'%{query_object.change_no}%') if query_object.change_no else True,
                DeliveryChange.contract_id == query_object.contract_id if query_object.contract_id else True,
                DeliveryChange.project_id == query_object.project_id if query_object.project_id else True,
                DeliveryChange.package_id == query_object.package_id if query_object.package_id else True,
                DeliveryChange.mold_id == query_object.mold_id if query_object.mold_id else True,
                DeliveryChange.status == query_object.status if query_object.status else True,
                DeliveryChange.is_deleted == 0,
            )
            .order_by(DeliveryChange.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: DeliveryChangeModel) -> DeliveryChange:
        db_obj = DeliveryChange(
            change_no=model.change_no,
            contract_id=model.contract_id,
            contract_no=model.contract_no,
            project_id=model.project_id,
            project_no=model.project_no,
            project_name=model.project_name,
            package_id=model.package_id,
            package_no=model.package_no,
            mold_id=model.mold_id,
            mold_no=model.mold_no,
            mold_name=model.mold_name,
            change_type=model.change_type,
            original_date=model.original_date,
            new_date=model.new_date,
            change_days=model.change_days,
            reason=model.reason,
            impact_assessment=model.impact_assessment,
            status='pending',
            created_by=model.created_by,
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await db.execute(update(DeliveryChange).where(DeliveryChange.id == data.get('id')).values(**data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await db.execute(update(DeliveryChange).where(DeliveryChange.id.in_(ids)).values(is_deleted=1))

    @classmethod
    async def get_max_change_no(cls, db: AsyncSession, date_str: str) -> int:
        result = await db.execute(
            select(func.count('*')).where(DeliveryChange.change_no.like(f'DC{date_str}%'))
        )
        return result.scalar() or 0

    @classmethod
    async def approve(cls, db: AsyncSession, change_id: int, status: str, approved_by: int, approval_remark: str | None) -> None:
        await db.execute(
            update(DeliveryChange)
            .where(DeliveryChange.id == change_id)
            .values(
                status=status,
                approved_by=approved_by,
                approved_at=datetime.now(),
                approval_remark=approval_remark
            )
        )

from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.outsource_order_vo import (
    OutsourceOrderModel,
    OutsourceOrderPageQueryModel,
    OutsourceTrackingModel,
)
from utils.page_util import PageUtil


class OutsourceOrderDao:
    @classmethod
    async def get_outsource_order_by_id(cls, db: AsyncSession, outsource_order_id: int) -> OutsourceOrder | None:
        result = await db.execute(
            select(OutsourceOrder).where(OutsourceOrder.id == outsource_order_id, OutsourceOrder.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_outsource_order_by_no(cls, db: AsyncSession, order_no: str) -> OutsourceOrder | None:
        result = await db.execute(
            select(OutsourceOrder).where(OutsourceOrder.order_no == order_no, OutsourceOrder.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_outsource_order_list(
        cls, db: AsyncSession, query_object: OutsourceOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        conditions = [OutsourceOrder.is_deleted == 0]
        if query_object.order_no:
            conditions.append(OutsourceOrder.order_no.like(f'%{query_object.order_no}%'))
        if query_object.source_no:
            conditions.append(OutsourceOrder.source_no.like(f'%{query_object.source_no}%'))
        if query_object.project_id is not None:
            conditions.append(OutsourceOrder.project_id == query_object.project_id)
        if query_object.mold_id is not None:
            conditions.append(OutsourceOrder.mold_id == query_object.mold_id)
        if query_object.mold_no:
            conditions.append(OutsourceOrder.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.part_no:
            conditions.append(OutsourceOrder.part_no.like(f'%{query_object.part_no}%'))
        if query_object.supplier_id is not None:
            conditions.append(OutsourceOrder.supplier_id == query_object.supplier_id)
        if query_object.status is not None:
            conditions.append(OutsourceOrder.status == query_object.status)
        if query_object.priority is not None:
            conditions.append(OutsourceOrder.priority == query_object.priority)
        if query_object.quality_status is not None:
            conditions.append(OutsourceOrder.quality_status == query_object.quality_status)
        query = (
            select(OutsourceOrder)
            .where(*conditions)
            .order_by(OutsourceOrder.created_at.asc())
        )
        if is_page:
            count_query = select(func.count()).select_from(OutsourceOrder).where(*conditions)
            total = (await db.execute(count_query)).scalar()
            page_result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size)
            has_next = (total + query_object.page_size - 1) // query_object.page_size > query_object.page_num
            return PageModel(
                rows=page_result,
                total=total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=has_next
            )
        else:
            result = await db.execute(query)
            return [row.__dict__ for row in result.scalars().all()]

    @classmethod
    async def add_outsource_order_dao(cls, db: AsyncSession, outsource_order: OutsourceOrderModel) -> OutsourceOrder:
        db_outsource_order = OutsourceOrder(**outsource_order.model_dump(exclude={'id', 'created_at', 'updated_at'}))
        db.add(db_outsource_order)
        await db.flush()
        return db_outsource_order

    @classmethod
    async def edit_outsource_order_dao(cls, db: AsyncSession, outsource_order: dict) -> None:
        await db.execute(
            update(OutsourceOrder).where(OutsourceOrder.id == outsource_order.get('id')).values(**outsource_order)
        )

    @classmethod
    async def delete_outsource_order_dao(cls, db: AsyncSession, outsource_order_ids: list[int]) -> None:
        await db.execute(
            update(OutsourceOrder).where(OutsourceOrder.id.in_(outsource_order_ids)).values(is_deleted=1)
        )

    @classmethod
    async def update_status_dao(cls, db: AsyncSession, outsource_order_id: int, status: int, updated_by: int) -> None:
        update_time = datetime.now()
        update_values = {'status': status, 'updated_by': updated_by, 'updated_at': update_time}
        if int(status) == 3:
            update_values['outsource_end_time'] = update_time
        await db.execute(
            update(OutsourceOrder)
            .where(OutsourceOrder.id == outsource_order_id)
            .values(**update_values)
        )


class OutsourceTrackingDao:
    @classmethod
    async def get_tracking_by_order_id(cls, db: AsyncSession, outsource_order_id: int) -> list[OutsourceTracking]:
        result = await db.execute(
            select(OutsourceTracking)
            .where(OutsourceTracking.outsource_order_id == outsource_order_id)
            .order_by(OutsourceTracking.tracking_time.desc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_tracking_dao(cls, db: AsyncSession, tracking: OutsourceTrackingModel) -> OutsourceTracking:
        db_tracking = OutsourceTracking(**tracking.model_dump(exclude={'id', 'created_at'}))
        db.add(db_tracking)
        await db.flush()
        return db_tracking

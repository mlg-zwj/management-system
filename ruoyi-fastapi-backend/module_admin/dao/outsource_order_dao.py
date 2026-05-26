from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.outsource_batch_do import OutsourceBatchItem
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.outsource_order_vo import (
    OutsourceOrderExportModel,
    OutsourceOrderMoldPageQueryModel,
    OutsourceOrderModel,
    OutsourceOrderPageQueryModel,
    OutsourceTrackingModel,
)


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
        export_by_exact_mold_no = (
            isinstance(query_object, OutsourceOrderExportModel)
            and query_object.exact_mold_no
            and query_object.mold_no
        )
        if query_object.mold_id is not None and not export_by_exact_mold_no:
            conditions.append(OutsourceOrder.mold_id == query_object.mold_id)
        if query_object.mold_no:
            if export_by_exact_mold_no:
                conditions.append(OutsourceOrder.mold_no == query_object.mold_no)
            else:
                conditions.append(OutsourceOrder.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.part_no:
            conditions.append(OutsourceOrder.part_no.like(f'%{query_object.part_no}%'))
        outsource_scope = str(query_object.outsource_scope or '').strip().lower()
        scope_is_empty = or_(
            OutsourceOrder.outsource_scope.is_(None),
            func.trim(OutsourceOrder.outsource_scope) == '',
        )
        has_operation = or_(
            OutsourceOrder.operation_id.is_not(None),
            and_(OutsourceOrder.operation_name.is_not(None), func.trim(OutsourceOrder.operation_name) != ''),
        )
        if outsource_scope == 'operation':
            conditions.append(
                or_(
                    OutsourceOrder.outsource_scope == outsource_scope,
                    and_(scope_is_empty, has_operation),
                )
            )
        elif outsource_scope == 'part':
            conditions.append(
                or_(
                    OutsourceOrder.outsource_scope == outsource_scope,
                    and_(scope_is_empty, ~has_operation),
                )
            )
        if query_object.supplier_id is not None:
            conditions.append(OutsourceOrder.supplier_id == query_object.supplier_id)
        if query_object.status is not None:
            conditions.append(OutsourceOrder.status == query_object.status)
        if query_object.priority is not None:
            conditions.append(OutsourceOrder.priority == query_object.priority)
        if query_object.quality_status is not None:
            conditions.append(OutsourceOrder.quality_status == query_object.quality_status)
        selected_ids = []
        if isinstance(query_object, OutsourceOrderExportModel) and query_object.ids:
            selected_ids = [
                int(item)
                for item in query_object.ids.split(',')
                if str(item).strip().isdigit()
            ]
            if selected_ids:
                conditions.append(OutsourceOrder.id.in_(selected_ids))
        order_by = (
            (OutsourceOrder.mold_no.asc().nullslast(), OutsourceOrder.created_at.asc(), OutsourceOrder.id.asc())
            if isinstance(query_object, OutsourceOrderExportModel)
            else (OutsourceOrder.created_at.asc(), OutsourceOrder.id.asc())
        )
        query = (
            select(OutsourceOrder)
            .where(*conditions)
            .order_by(*order_by)
        )
        if is_page:
            count_query = select(func.count()).select_from(OutsourceOrder).where(*conditions)
            total = (await db.execute(count_query)).scalar()
            page_result = await db.execute(
                query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            )
            has_next = (total + query_object.page_size - 1) // query_object.page_size > query_object.page_num
            return PageModel(
                rows=list(page_result.scalars().all()),
                total=total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=has_next
            )
        else:
            result = await db.execute(query)
            return [
                {key: value for key, value in row.__dict__.items() if key != '_sa_instance_state'}
                for row in result.scalars().all()
            ]

    @classmethod
    async def get_outsource_order_mold_list(
        cls, db: AsyncSession, query_object: OutsourceOrderMoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        conditions = [
            OutsourceOrder.is_deleted == 0,
            or_(OutsourceOrder.mold_id.is_not(None), OutsourceOrder.mold_no.is_not(None)),
        ]
        if query_object.project_no:
            conditions.append(
                or_(
                    OutsourceOrder.project_no.like(f'%{query_object.project_no}%'),
                    Mold.project_no.like(f'%{query_object.project_no}%'),
                )
            )
        if query_object.mold_no:
            conditions.append(OutsourceOrder.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            conditions.append(Mold.mold_name.like(f'%{query_object.mold_name}%'))

        mold_id_expr = func.coalesce(OutsourceOrder.mold_id, Mold.id)
        project_id_expr = func.coalesce(OutsourceOrder.project_id, Mold.project_id)
        project_no_expr = func.coalesce(OutsourceOrder.project_no, Mold.project_no)
        scope_is_empty = or_(
            OutsourceOrder.outsource_scope.is_(None),
            func.trim(OutsourceOrder.outsource_scope) == '',
        )
        has_operation = or_(
            OutsourceOrder.operation_id.is_not(None),
            and_(OutsourceOrder.operation_name.is_not(None), func.trim(OutsourceOrder.operation_name) != ''),
        )
        operation_scope_condition = or_(
            OutsourceOrder.outsource_scope == 'operation',
            and_(scope_is_empty, has_operation),
        )
        part_scope_condition = or_(
            OutsourceOrder.outsource_scope == 'part',
            and_(scope_is_empty, ~has_operation),
        )
        query = (
            select(
                mold_id_expr.label('id'),
                project_id_expr.label('project_id'),
                project_no_expr.label('project_no'),
                OutsourceOrder.mold_no,
                Mold.mold_name,
                Mold.mold_type,
                Mold.status,
                Mold.planned_end_time,
                func.count(OutsourceOrder.id).label('order_count'),
                func.sum(case((part_scope_condition, 1), else_=0)).label('part_count'),
                func.sum(case((operation_scope_condition, 1), else_=0)).label('operation_count'),
            )
            .select_from(OutsourceOrder)
            .outerjoin(
                Mold,
                or_(
                    and_(OutsourceOrder.mold_id.is_not(None), OutsourceOrder.mold_id == Mold.id),
                    and_(OutsourceOrder.mold_id.is_(None), OutsourceOrder.mold_no == Mold.mold_no),
                ),
            )
            .where(*conditions)
            .group_by(
                mold_id_expr,
                project_id_expr,
                project_no_expr,
                OutsourceOrder.mold_no,
                Mold.mold_name,
                Mold.mold_type,
                Mold.status,
                Mold.planned_end_time,
            )
            .order_by(OutsourceOrder.mold_no.asc().nullslast())
        )

        if is_page:
            count_query = select(func.count()).select_from(query.subquery())
            total = (await db.execute(count_query)).scalar() or 0
            page_result = await db.execute(
                query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            )
            has_next = (total + query_object.page_size - 1) // query_object.page_size > query_object.page_num
            return PageModel(
                rows=[dict(row._mapping) for row in page_result.all()],
                total=total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=has_next,
            )

        result = await db.execute(query)
        return [dict(row._mapping) for row in result.all()]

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
    async def delete_outsource_order_dao(cls, db: AsyncSession, outsource_order_ids: list[int]) -> list[int]:
        result = await db.execute(
            select(OutsourceBatchItem.batch_id).where(
                OutsourceBatchItem.outsource_order_id.in_(outsource_order_ids)
            )
        )
        affected_batch_ids = sorted({int(item) for item in result.scalars().all()})
        await db.execute(
            delete(OutsourceBatchItem).where(OutsourceBatchItem.outsource_order_id.in_(outsource_order_ids))
        )
        await db.execute(
            delete(OutsourceTracking).where(OutsourceTracking.outsource_order_id.in_(outsource_order_ids))
        )
        await db.execute(
            delete(OutsourceOrder).where(OutsourceOrder.id.in_(outsource_order_ids))
        )
        return affected_batch_ids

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

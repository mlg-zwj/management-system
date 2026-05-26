from typing import Any

from sqlalchemy import BigInteger, case, cast, delete, func, literal, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.work_order_vo import (
    WorkOrderCandidateQueryModel,
    ScheduleFailureItemModel,
    ScheduleWritebackItemModel,
    WorkOrderModel,
    WorkOrderPageQueryModel,
)
from utils.page_util import PageUtil


class WorkOrderDao:
    """
    工单管理数据库操作层
    """

    @staticmethod
    def _stock_quantity_expr():
        return func.coalesce(Material.stock_quantity, Bom.stock_quantity, 0)

    @staticmethod
    def _filter_work_order_columns(data: dict, *, exclude: set[str] | None = None) -> dict:
        work_order_columns = set(WorkOrder.__table__.columns.keys())
        excluded_columns = exclude or set()
        return {
            key: value
            for key, value in data.items()
            if key in work_order_columns and key not in excluded_columns
        }

    @staticmethod
    def _base_shortage_quantity_expr(quantity_expr, stock_quantity_expr):
        return func.greatest(0, func.coalesce(quantity_expr, 0) - func.coalesce(stock_quantity_expr, 0))

    @classmethod
    def _bom_shortage_quantity_expr(cls):
        return func.coalesce(Bom.shortage_quantity, 0)

    @classmethod
    def _build_bom_shortage_rows_subquery(cls):
        shortage_quantity_expr = cls._bom_shortage_quantity_expr()
        return (
            select(
                Bom.id.label('bom_id'),
                Bom.part_id.label('part_id'),
                Bom.mold_id.label('mold_id'),
                Bom.bom_no.label('bom_no'),
                shortage_quantity_expr.label('shortage_quantity'),
            )
            .select_from(Bom)
            .outerjoin(Material, Bom.material_id == Material.id)
            .where(Bom.is_deleted == 0)
            .subquery()
        )

    @classmethod
    def _build_part_bom_summary_query(cls, part_ids: list[int] | None = None):
        shortage_rows_subquery = cls._build_bom_shortage_rows_subquery()
        part_id_column = shortage_rows_subquery.c.part_id
        shortage_item_count_expr = func.sum(
            case((func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0) > 0, 1), else_=0)
        )
        query = (
            select(
                part_id_column.label('part_id'),
                func.count(shortage_rows_subquery.c.bom_id).label('bom_count'),
                shortage_item_count_expr.label('shortage_item_count'),
                func.coalesce(
                    func.sum(func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0)),
                    0,
                ).label('total_shortage_quantity'),
                func.string_agg(func.distinct(shortage_rows_subquery.c.bom_no), ', ').label('bom_version'),
            )
            .where(part_id_column.is_not(None))
            .group_by(part_id_column)
        )
        if part_ids is not None:
            query = query.where(part_id_column.in_(part_ids))
        return query

    @classmethod
    def _build_mold_bom_summary_query(cls, mold_ids: list[int] | None = None):
        shortage_rows_subquery = cls._build_bom_shortage_rows_subquery()
        mold_id_column = shortage_rows_subquery.c.mold_id
        shortage_item_count_expr = func.sum(
            case((func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0) > 0, 1), else_=0)
        )
        query = (
            select(
                mold_id_column.label('mold_id'),
                func.count(shortage_rows_subquery.c.bom_id).label('bom_count'),
                shortage_item_count_expr.label('shortage_item_count'),
                func.coalesce(
                    func.sum(func.coalesce(shortage_rows_subquery.c.shortage_quantity, 0)),
                    0,
                ).label('total_shortage_quantity'),
                func.string_agg(func.distinct(shortage_rows_subquery.c.bom_no), ', ').label('bom_version'),
            )
            .where(mold_id_column.is_not(None), shortage_rows_subquery.c.part_id.is_(None))
            .group_by(mold_id_column)
        )
        if mold_ids is not None:
            query = query.where(mold_id_column.in_(mold_ids))
        return query

    @classmethod
    def _purchase_order_latest_expected_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.max(PurchaseOrderDetail.latest_expected_date).label('latest_expected_date'),
            )
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _supplier_delivery_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.delivery_qty, 0)), 0).label(
                    'supplier_delivery_quantity'
                ),
                func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.received_qty, 0)), 0).label(
                    'supplier_received_quantity'
                ),
                func.max(PurchaseSupplierDelivery.expected_arrival_time).label('supplier_latest_expected_date'),
            )
            .join(
                PurchaseSupplierDeliveryDetail,
                PurchaseSupplierDeliveryDetail.purchase_order_detail_id == PurchaseOrderDetail.id,
            )
            .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .where(func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1)
            .where(func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled')
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _direct_delivery_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(func.coalesce(PurchaseDirectDelivery.delivery_qty, 0)), 0).label(
                    'direct_delivery_quantity'
                ),
                func.coalesce(func.sum(func.coalesce(PurchaseDirectDelivery.company_confirmed_qty, 0)), 0).label(
                    'direct_confirmed_quantity'
                ),
                func.max(PurchaseDirectDelivery.supplier_delivery_time).label('direct_latest_expected_date'),
            )
            .join(PurchaseDirectDelivery, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .where(func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1)
            .where(func.coalesce(PurchaseDirectDelivery.status, '') != 'cancelled')
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _build_bom_transit_rows_subquery(cls):
        order_subquery = cls._purchase_order_latest_expected_subquery()
        supplier_delivery_subquery = cls._supplier_delivery_subquery()
        direct_delivery_subquery = cls._direct_delivery_subquery()

        supplier_in_transit_expr = func.greatest(
            0,
            func.coalesce(supplier_delivery_subquery.c.supplier_delivery_quantity, 0)
            - func.coalesce(supplier_delivery_subquery.c.supplier_received_quantity, 0),
        )
        direct_in_transit_expr = func.greatest(
            0,
            func.coalesce(direct_delivery_subquery.c.direct_delivery_quantity, 0)
            - func.coalesce(direct_delivery_subquery.c.direct_confirmed_quantity, 0),
        )
        supplier_expected_expr = case(
            (
                supplier_in_transit_expr > 0,
                supplier_delivery_subquery.c.supplier_latest_expected_date,
            ),
            else_=None,
        )
        direct_expected_expr = case(
            (
                direct_in_transit_expr > 0,
                direct_delivery_subquery.c.direct_latest_expected_date,
            ),
            else_=None,
        )
        latest_expected_expr = func.coalesce(
            func.greatest(supplier_expected_expr, direct_expected_expr),
            supplier_expected_expr,
            direct_expected_expr,
            order_subquery.c.latest_expected_date,
            Bom.expected_date,
        )
        return (
            select(
                Bom.id.label('bom_id'),
                Bom.part_id.label('part_id'),
                Bom.mold_id.label('mold_id'),
                latest_expected_expr.label('latest_expected_date'),
                (supplier_in_transit_expr + direct_in_transit_expr).label('in_transit_quantity'),
            )
            .select_from(Bom)
            .outerjoin(order_subquery, order_subquery.c.bom_id == Bom.id)
            .outerjoin(supplier_delivery_subquery, supplier_delivery_subquery.c.bom_id == Bom.id)
            .outerjoin(direct_delivery_subquery, direct_delivery_subquery.c.bom_id == Bom.id)
            .where(Bom.is_deleted == 0)
            .subquery()
        )

    @classmethod
    def _build_part_transit_summary_query(cls, part_ids: list[int] | None = None):
        transit_rows_subquery = cls._build_bom_transit_rows_subquery()
        query = (
            select(
                transit_rows_subquery.c.part_id.label('part_id'),
                func.coalesce(func.sum(func.coalesce(transit_rows_subquery.c.in_transit_quantity, 0)), 0).label(
                    'in_transit_quantity'
                ),
                func.max(
                    case(
                        (func.coalesce(transit_rows_subquery.c.in_transit_quantity, 0) > 0, transit_rows_subquery.c.latest_expected_date),
                        else_=None,
                    )
                ).label('latest_expected_date'),
            )
            .where(transit_rows_subquery.c.part_id.is_not(None))
            .group_by(transit_rows_subquery.c.part_id)
        )
        if part_ids is not None:
            query = query.where(transit_rows_subquery.c.part_id.in_(part_ids))
        return query

    @classmethod
    def _build_mold_common_transit_summary_query(cls, mold_ids: list[int] | None = None):
        transit_rows_subquery = cls._build_bom_transit_rows_subquery()
        query = (
            select(
                transit_rows_subquery.c.mold_id.label('mold_id'),
                func.coalesce(func.sum(func.coalesce(transit_rows_subquery.c.in_transit_quantity, 0)), 0).label(
                    'in_transit_quantity'
                ),
                func.max(
                    case(
                        (func.coalesce(transit_rows_subquery.c.in_transit_quantity, 0) > 0, transit_rows_subquery.c.latest_expected_date),
                        else_=None,
                    )
                ).label('latest_expected_date'),
            )
            .where(transit_rows_subquery.c.mold_id.is_not(None), transit_rows_subquery.c.part_id.is_(None))
            .group_by(transit_rows_subquery.c.mold_id)
        )
        if mold_ids is not None:
            query = query.where(transit_rows_subquery.c.mold_id.in_(mold_ids))
        return query

    @classmethod
    async def get_work_order_by_id(cls, db: AsyncSession, work_order_id: int) -> WorkOrder | None:
        work_order_info = (
            await db.execute(select(WorkOrder).where(WorkOrder.id == work_order_id))
        ).scalars().first()
        return work_order_info

    @classmethod
    async def get_work_order_by_order_no(cls, db: AsyncSession, order_no: str) -> WorkOrder | None:
        if not order_no:
            return None
        work_order_info = (
            await db.execute(
                select(WorkOrder)
                .where(WorkOrder.order_no == order_no, WorkOrder.is_deleted == 0)
                .order_by(WorkOrder.id.desc())
            )
        ).scalars().first()
        return work_order_info

    @classmethod
    async def get_work_order_list_by_order_no(cls, db: AsyncSession, order_no: str) -> list[WorkOrder]:
        if not order_no:
            return []
        result = await db.execute(
            select(WorkOrder)
            .where(WorkOrder.order_no == order_no, WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list_by_ids(cls, db: AsyncSession, work_order_ids: list[int]) -> list[WorkOrder]:
        if not work_order_ids:
            return []
        result = await db.execute(
            select(WorkOrder).where(WorkOrder.id.in_(work_order_ids), WorkOrder.is_deleted == 0)
        )
        return list(result.scalars().all())

    @classmethod
    async def exists_other_active_for_bridge_item(
        cls,
        db: AsyncSession,
        *,
        exclude_ids: list[int] | None = None,
        mold_no: str | None = None,
        part_no: str | None = None,
        part_id: int | None = None,
    ) -> bool:
        conditions = [WorkOrder.is_deleted == 0]
        normalized_exclude_ids = [int(item) for item in (exclude_ids or []) if item is not None]
        if normalized_exclude_ids:
            conditions.append(WorkOrder.id.not_in(normalized_exclude_ids))

        normalized_mold_no = str(mold_no or '').strip()
        normalized_part_no = str(part_no or '').strip()
        if normalized_mold_no and normalized_part_no:
            conditions.extend([WorkOrder.mold_no == normalized_mold_no, WorkOrder.part_no == normalized_part_no])
        elif normalized_part_no:
            conditions.append(WorkOrder.part_no == normalized_part_no)
        elif part_id is not None:
            conditions.append(WorkOrder.part_id == int(part_id))
        else:
            return False

        result = await db.execute(select(WorkOrder.id).where(*conditions).limit(1))
        return result.scalar_one_or_none() is not None

    @classmethod
    async def get_work_order_list(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        work_order_columns = [getattr(WorkOrder, column.name) for column in WorkOrder.__table__.columns]
        part_transit_subquery = cls._build_part_transit_summary_query().subquery()
        query = (
            select(
                *work_order_columns,
                Mold.mold_type.label('mold_type'),
                Part.quantity.label('part_quantity'),
                func.coalesce(part_transit_subquery.c.in_transit_quantity, 0).label('in_transit_quantity'),
                part_transit_subquery.c.latest_expected_date.label('latest_expected_date'),
            )
            .outerjoin(Mold, Mold.id == WorkOrder.mold_id)
            .outerjoin(Part, Part.id == WorkOrder.part_id)
            .outerjoin(part_transit_subquery, part_transit_subquery.c.part_id == WorkOrder.part_id)
            .where(
                WorkOrder.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                WorkOrder.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                WorkOrder.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                WorkOrder.part_id == query_object.part_id if query_object.part_id is not None else True,
                WorkOrder.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                WorkOrder.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                WorkOrder.process_id == query_object.process_id if query_object.process_id is not None else True,
                WorkOrder.operation_id == query_object.operation_id if query_object.operation_id is not None else True,
                WorkOrder.status == query_object.status if query_object.status is not None else True,
                WorkOrder.schedule_status == query_object.schedule_status
                if query_object.schedule_status is not None
                else True,
                WorkOrder.is_deleted == 0,
            )
            .order_by(WorkOrder.order_no.desc(), WorkOrder.id.desc())
            .distinct()
        )
        work_order_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return work_order_list

    @classmethod
    async def add_work_order_dao(cls, db: AsyncSession, work_order: WorkOrderModel) -> WorkOrder:
        work_order_values = cls._filter_work_order_columns(
            work_order.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db_work_order = WorkOrder(
            **work_order_values
        )
        db.add(db_work_order)
        await db.flush()
        return db_work_order

    @classmethod
    async def batch_add_work_order_dao(cls, db: AsyncSession, work_orders: list[WorkOrderModel]) -> list[WorkOrder]:
        db_work_orders: list[WorkOrder] = []
        for work_order in work_orders:
            work_order_values = cls._filter_work_order_columns(
                work_order.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
            )
            db_work_order = WorkOrder(
                **work_order_values
            )
            db.add(db_work_order)
            db_work_orders.append(db_work_order)
        await db.flush()
        return db_work_orders

    @classmethod
    async def edit_work_order_dao(cls, db: AsyncSession, work_order: dict) -> None:
        update_values = cls._filter_work_order_columns(work_order, exclude={'id'})
        if not update_values:
            return
        await db.execute(
            update(WorkOrder).where(WorkOrder.id == work_order.get('id')).values(**update_values)
        )

    @classmethod
    async def delete_work_order_dao(cls, db: AsyncSession, work_order_ids: list[int]) -> None:
        await db.execute(delete(WorkOrder).where(WorkOrder.id.in_(work_order_ids)))

    @classmethod
    async def count_today_work_orders(cls, db: AsyncSession, date_prefix: str) -> int:
        prefix = f'WO{date_prefix}'
        result = await db.execute(select(func.max(WorkOrder.order_no)).where(WorkOrder.order_no.like(f'{prefix}%')))
        max_order_no = result.scalar()
        if not max_order_no:
            return 0
        suffix = str(max_order_no)[len(prefix):]
        try:
            return int(suffix or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    async def count_order_by_prefix(cls, db: AsyncSession, prefix: str) -> int:
        result = await db.execute(select(func.max(WorkOrder.order_no)).where(WorkOrder.order_no.like(f'{prefix}%')))
        max_order_no = result.scalar()
        if not max_order_no:
            return 0
        suffix = str(max_order_no)[len(prefix):]
        try:
            return int(suffix or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    async def get_open_work_orders_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[WorkOrder]:
        if not part_ids:
            return []
        query = select(WorkOrder).where(
            WorkOrder.part_id.in_(part_ids),
            WorkOrder.is_deleted == 0,
            WorkOrder.status.not_in([3, 4]),
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list_by_part_id(cls, db: AsyncSession, part_id: int) -> list[WorkOrder]:
        result = await db.execute(
            select(WorkOrder)
            .where(WorkOrder.part_id == part_id, WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.operation_sequence.asc().nullslast(), WorkOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_list_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[WorkOrder]:
        result = await db.execute(
            select(WorkOrder)
            .where(WorkOrder.mold_id == mold_id, WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.part_id.asc().nullslast(), WorkOrder.operation_sequence.asc().nullslast(), WorkOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_work_order_candidates(
        cls, db: AsyncSession, query_object: WorkOrderCandidateQueryModel
    ) -> list[dict[str, Any]]:
        process_id_expr = case(
            (or_(Part.process_id.is_(None), Part.process_id == ''), None),
            else_=cast(Part.process_id, BigInteger),
        )
        part_bom_summary_subquery = cls._build_part_bom_summary_query().subquery()
        mold_bom_summary_subquery = cls._build_mold_bom_summary_query().subquery()
        part_transit_subquery = cls._build_part_transit_summary_query().subquery()
        mold_common_transit_subquery = cls._build_mold_common_transit_summary_query().subquery()
        operation_count_subquery = (
            select(
                Part.id.label('part_id'),
                func.count('*').label('operation_count'),
            )
            .select_from(Part)
            .join(ProcessOperation, ProcessOperation.process_id == process_id_expr)
            .where(Part.is_deleted == 0, Part.process_id.is_not(None), Part.process_id != '')
            .group_by(Part.id)
            .subquery()
        )
        work_order_count_subquery = (
            select(
                WorkOrder.part_id.label('part_id'),
                func.count(WorkOrder.id).label('work_order_count'),
                func.coalesce(func.sum(func.coalesce(WorkOrder.qualified_quantity, 0)), 0).label(
                    'completed_quantity'
                ),
            )
            .where(WorkOrder.is_deleted == 0, WorkOrder.part_id.is_not(None))
            .group_by(WorkOrder.part_id)
            .subquery()
        )
        completed_quantity_expr = case(
            (
                func.coalesce(work_order_count_subquery.c.work_order_count, 0) > 0,
                func.coalesce(work_order_count_subquery.c.completed_quantity, 0),
            ),
            else_=0,
        )
        remaining_quantity_expr = case(
            (func.coalesce(Part.quantity, 0) - completed_quantity_expr > 0,
             func.coalesce(Part.quantity, 0) - completed_quantity_expr),
            else_=0,
        )
        effective_remaining_quantity_expr = case(
            (func.coalesce(work_order_count_subquery.c.work_order_count, 0) <= 0, func.coalesce(Part.quantity, 0)),
            (remaining_quantity_expr > 0, remaining_quantity_expr),
            else_=0,
        )

        query = (
            select(
                Mold.project_no.label('project_no'),
                Part.id.label('part_id'),
                Part.part_no,
                Part.part_name,
                func.coalesce(Part.quantity, 0).label('part_quantity'),
                completed_quantity_expr.label('completed_quantity'),
                effective_remaining_quantity_expr.label('remaining_quantity'),
                func.coalesce(work_order_count_subquery.c.work_order_count, 0).label('work_order_count'),
                process_id_expr.label('process_id'),
                Part.process_name,
                Mold.id.label('mold_id'),
                Mold.mold_no,
                Mold.mold_name,
                Mold.priority.label('mold_priority'),
                Mold.material_complete,
                Mold.material_complete_date,
                Mold.planned_end_time,
                func.coalesce(operation_count_subquery.c.operation_count, 0).label('operation_count'),
                func.coalesce(part_bom_summary_subquery.c.bom_version, mold_bom_summary_subquery.c.bom_version).label(
                    'bom_version'
                ),
                func.coalesce(part_bom_summary_subquery.c.bom_count, mold_bom_summary_subquery.c.bom_count, 0).label(
                    'bom_count'
                ),
                func.coalesce(
                    part_bom_summary_subquery.c.shortage_item_count,
                    mold_bom_summary_subquery.c.shortage_item_count,
                    0,
                ).label('shortage_item_count'),
                func.coalesce(
                    part_bom_summary_subquery.c.total_shortage_quantity,
                    mold_bom_summary_subquery.c.total_shortage_quantity,
                    0,
                ).label('total_shortage_quantity'),
                case(
                    (part_bom_summary_subquery.c.part_id.is_not(None), literal('part')),
                    (mold_bom_summary_subquery.c.mold_id.is_not(None), literal('mold')),
                    else_=None,
                ).label('bom_scope'),
                case(
                    (part_bom_summary_subquery.c.part_id.is_not(None), literal('零件BOM')),
                    (mold_bom_summary_subquery.c.mold_id.is_not(None), literal('模具公共BOM')),
                    else_=literal('未配置BOM'),
                ).label('bom_scope_label'),
                case(
                    (part_transit_subquery.c.part_id.is_not(None), func.coalesce(part_transit_subquery.c.in_transit_quantity, 0)),
                    else_=func.coalesce(mold_common_transit_subquery.c.in_transit_quantity, 0),
                ).label('in_transit_quantity'),
                case(
                    (part_transit_subquery.c.part_id.is_not(None), part_transit_subquery.c.latest_expected_date),
                    (mold_common_transit_subquery.c.mold_id.is_not(None), mold_common_transit_subquery.c.latest_expected_date),
                    else_=None,
                ).label('latest_expected_date'),
                Part.nc_program_status,
                Part.nc_program_status_label,
                Part.nc_program_verified_at,
                Part.nc_program_check_message,
            )
            .join(Mold, Mold.id == Part.mold_id)
            .outerjoin(operation_count_subquery, operation_count_subquery.c.part_id == Part.id)
            .outerjoin(part_bom_summary_subquery, part_bom_summary_subquery.c.part_id == Part.id)
            .outerjoin(mold_bom_summary_subquery, mold_bom_summary_subquery.c.mold_id == Part.mold_id)
            .outerjoin(part_transit_subquery, part_transit_subquery.c.part_id == Part.id)
            .outerjoin(mold_common_transit_subquery, mold_common_transit_subquery.c.mold_id == Part.mold_id)
            .outerjoin(work_order_count_subquery, work_order_count_subquery.c.part_id == Part.id)
            .where(
                Part.is_deleted == 0,
                Mold.is_deleted == 0,
                Part.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                Part.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                Mold.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
            )
            .order_by(Mold.priority.desc().nullslast(), Mold.id.desc(), Part.id.desc())
        )
        return await PageUtil.paginate(db, query, 1, 1000, False)

    @classmethod
    async def get_part_bom_summary_by_part_ids(
        cls, db: AsyncSession, part_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not part_ids:
            return {}

        query = cls._build_part_bom_summary_query(part_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['part_id']): row for row in rows if row.get('part_id') is not None}

    @classmethod
    async def get_mold_bom_summary_by_mold_ids(
        cls, db: AsyncSession, mold_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not mold_ids:
            return {}

        query = cls._build_mold_bom_summary_query(mold_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['mold_id']): row for row in rows if row.get('mold_id') is not None}

    @classmethod
    async def get_part_transit_summary_by_part_ids(
        cls, db: AsyncSession, part_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not part_ids:
            return {}

        query = cls._build_part_transit_summary_query(part_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['part_id']): row for row in rows if row.get('part_id') is not None}

    @classmethod
    async def get_mold_common_transit_summary_by_mold_ids(
        cls, db: AsyncSession, mold_ids: list[int]
    ) -> dict[int, dict[str, Any]]:
        if not mold_ids:
            return {}

        query = cls._build_mold_common_transit_summary_query(mold_ids)
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return {int(row['mold_id']): row for row in rows if row.get('mold_id') is not None}

    @classmethod
    async def get_pending_schedule_work_orders(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query_object.schedule_status = 0
        return await cls.get_work_order_list(db, query_object, is_page)

    @classmethod
    async def batch_writeback_schedule_dao(
        cls, db: AsyncSession, items: list[ScheduleWritebackItemModel], operator_id: int | None = None
    ) -> None:
        for item in items:
            update_data = {
                'id': item.order_id,
                'schedule_id': item.schedule_id,
                'schedule_no': item.schedule_no,
                'plan_start_time': item.plan_start_time,
                'plan_end_time': item.plan_end_time,
                'priority': item.priority,
                'remark': item.remark,
                'schedule_status': 1,
                'conflict_flag': 0,
                'conflict_reason': None,
                'schedule_feedback_time': func.now(),
                'updated_by': operator_id,
            }
            await cls.edit_work_order_dao(db, update_data)

    @classmethod
    async def batch_writeback_schedule_failure_dao(
        cls, db: AsyncSession, items: list[ScheduleFailureItemModel], operator_id: int | None = None
    ) -> None:
        for item in items:
            update_data = {
                'id': item.order_id,
                'remark': item.remark,
                'status': 2,
                'schedule_status': 2,
                'conflict_flag': 1,
                'conflict_reason': item.conflict_reason,
                'schedule_feedback_time': func.now(),
                'updated_by': operator_id,
            }
            await cls.edit_work_order_dao(db, update_data)

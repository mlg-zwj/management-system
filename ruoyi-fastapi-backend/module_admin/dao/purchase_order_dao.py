from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel, PurchaseOrderPageQueryModel
from utils.page_util import PageUtil


class PurchaseOrderDao:
    NON_PERSISTENT_FIELDS = {
        'part_no',
        'buyer_phone',
        'exclude_order_ids',
        'detail_list',
        'latest_expected_date',
        'delay_flag',
        'current_stage_code',
        'current_stage_label',
        'ordered_quantity',
        'delivery_quantity',
        'arrival_confirmed_quantity',
        'inbound_quantity',
        'supplier_return_quantity',
        'factory_delivery_quantity',
        'factory_arrival_quantity',
        'factory_inbound_quantity',
        'outsource_delivery_quantity',
        'outsource_processor_quantity',
        'outsource_company_quantity',
        'pending_delivery_quantity',
        'pending_arrival_quantity',
        'pending_inbound_quantity',
        'execution_progress_percent',
        'remaining_days',
        'delivery_risk_status',
        'delivery_risk_label',
        'reject_transfer_task_id',
        'reject_transfer_status',
        'reject_transfer_target_order_id',
        'reject_transfer_target_order_no',
        'has_open_reject_transfer_task',
        'cancel_confirm_id',
        'cancel_confirm_no',
        'cancel_confirm_status',
        'cancel_confirm_status_label',
        'cancel_processed_result',
        'cancel_processed_result_label',
        'cancel_request_reason',
        'cancel_supplier_remark',
        'cancel_confirm_time',
        'has_cancel_confirm',
        'has_pending_cancel_confirm',
        'is_cancel_rejected_by_supplier',
        'is_cancel_allowed_by_supplier',
    }
    """
    采购订单数据库操作层
    """

    @classmethod
    async def get_purchase_order_by_id(cls, db: AsyncSession, purchase_order_id: int) -> dict[str, Any] | None:
        delay_summary = (
            select(
                PurchaseOrderDetail.order_id.label('order_id'),
                func.max(PurchaseOrderDetail.latest_expected_date).label('latest_expected_date'),
                func.max(PurchaseOrderDetail.delay_flag).label('delay_flag'),
            )
            .where(PurchaseOrderDetail.order_id == purchase_order_id)
            .group_by(PurchaseOrderDetail.order_id)
            .subquery()
        )
        result = await db.execute(
            select(
                PurchaseOrder.id,
                PurchaseOrder.order_no,
                PurchaseOrder.request_id,
                PurchaseOrder.request_no,
                PurchaseOrder.contract_id,
                PurchaseOrder.contract_no,
                PurchaseOrder.project_id,
                PurchaseOrder.project_no,
                PurchaseOrder.mold_id,
                PurchaseOrder.mold_no,
                PurchaseOrder.partner_id,
                PurchaseOrder.partner_name,
                PurchaseOrder.receive_mode,
                PurchaseOrder.receive_party_type,
                PurchaseOrder.receive_party_id,
                PurchaseOrder.receive_party_name,
                PurchaseOrder.contact_person,
                PurchaseOrder.contact_phone,
                PurchaseOrder.total_amount,
                PurchaseOrder.status,
                PurchaseOrder.supplier_confirm_status,
                PurchaseOrder.supplier_confirm_time,
                PurchaseOrder.supplier_promised_delivery_date,
                PurchaseOrder.supplier_confirm_user_id,
                PurchaseOrder.supplier_confirm_user_name,
                PurchaseOrder.supplier_confirm_remark,
                PurchaseOrder.order_date,
                PurchaseOrder.expected_date,
                PurchaseOrder.payment_status,
                PurchaseOrder.payment_amount,
                PurchaseOrder.buyer_id,
                PurchaseOrder.buyer_name,
                SysUser.phonenumber.label('buyer_phone'),
                delay_summary.c.latest_expected_date,
                delay_summary.c.delay_flag,
                PurchaseOrder.remark,
                PurchaseOrder.created_at,
                PurchaseOrder.updated_at,
                PurchaseOrder.is_deleted,
                PurchaseOrder.created_by,
                PurchaseOrder.updated_by,
            )
            .outerjoin(SysUser, PurchaseOrder.buyer_id == SysUser.user_id)
            .outerjoin(delay_summary, delay_summary.c.order_id == PurchaseOrder.id)
            .where(PurchaseOrder.id == purchase_order_id)
        )
        row = result.first()
        return dict(row._mapping) if row else None

    @classmethod
    async def get_purchase_order_list(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        delay_summary = (
            select(
                PurchaseOrderDetail.order_id.label('order_id'),
                func.max(PurchaseOrderDetail.latest_expected_date).label('latest_expected_date'),
                func.max(PurchaseOrderDetail.delay_flag).label('delay_flag'),
            )
            .group_by(PurchaseOrderDetail.order_id)
            .subquery()
        )
        delivery_due_expr = func.coalesce(delay_summary.c.latest_expected_date, PurchaseOrder.expected_date)
        query = (
            select(
                PurchaseOrder.id,
                PurchaseOrder.order_no,
                PurchaseOrder.request_id,
                PurchaseOrder.request_no,
                PurchaseOrder.contract_id,
                PurchaseOrder.contract_no,
                PurchaseOrder.project_id,
                PurchaseOrder.project_no,
                PurchaseOrder.mold_id,
                PurchaseOrder.mold_no,
                PurchaseOrder.partner_id,
                PurchaseOrder.partner_name,
                PurchaseOrder.receive_mode,
                PurchaseOrder.receive_party_type,
                PurchaseOrder.receive_party_id,
                PurchaseOrder.receive_party_name,
                PurchaseOrder.contact_person,
                PurchaseOrder.contact_phone,
                PurchaseOrder.total_amount,
                PurchaseOrder.status,
                PurchaseOrder.supplier_confirm_status,
                PurchaseOrder.supplier_confirm_time,
                PurchaseOrder.supplier_promised_delivery_date,
                PurchaseOrder.supplier_confirm_user_id,
                PurchaseOrder.supplier_confirm_user_name,
                PurchaseOrder.supplier_confirm_remark,
                PurchaseOrder.order_date,
                PurchaseOrder.expected_date,
                PurchaseOrder.payment_status,
                PurchaseOrder.payment_amount,
                PurchaseOrder.buyer_id,
                PurchaseOrder.buyer_name,
                SysUser.phonenumber.label('buyer_phone'),
                delay_summary.c.latest_expected_date,
                delay_summary.c.delay_flag,
                PurchaseOrder.remark,
                PurchaseOrder.created_at,
                PurchaseOrder.updated_at,
                PurchaseOrder.is_deleted,
                PurchaseOrder.created_by,
                PurchaseOrder.updated_by,
            )
            .outerjoin(SysUser, PurchaseOrder.buyer_id == SysUser.user_id)
            .outerjoin(delay_summary, delay_summary.c.order_id == PurchaseOrder.id)
            .where(
                PurchaseOrder.order_no.like(f'%{query_object.order_no}%') if query_object.order_no else True,
                PurchaseOrder.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                PurchaseOrder.partner_id == query_object.partner_id if query_object.partner_id is not None else True,
                PurchaseOrder.receive_mode == query_object.receive_mode if query_object.receive_mode else True,
                PurchaseOrder.receive_party_id == query_object.receive_party_id
                if query_object.receive_party_id is not None
                else True,
                PurchaseOrder.supplier_confirm_status == query_object.supplier_confirm_status
                if query_object.supplier_confirm_status is not None
                else True,
                PurchaseOrder.request_id == query_object.request_id if query_object.request_id is not None else True,
                PurchaseOrder.status == query_object.status if query_object.status is not None else True,
                PurchaseOrder.buyer_id == query_object.buyer_id if query_object.buyer_id is not None else True,
                delivery_due_expr >= query_object.begin_time if query_object.begin_time else True,
                delivery_due_expr <= query_object.end_time if query_object.end_time else True,
                PurchaseOrder.is_deleted == 0,
            )
            .order_by(PurchaseOrder.id.desc())
            .distinct()
        )
        purchase_order_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_order_list

    @classmethod
    async def add_purchase_order_dao(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        db_purchase_order = PurchaseOrder(
            **purchase_order.model_dump(
                exclude={'id', 'created_at', 'updated_at', *cls.NON_PERSISTENT_FIELDS},
                exclude_none=True,
            )
        )
        db.add(db_purchase_order)
        await db.flush()
        return db_purchase_order

    @classmethod
    async def get_purchase_order_entity_by_order_no(cls, db: AsyncSession, order_no: str) -> PurchaseOrder | None:
        result = await db.execute(
            select(PurchaseOrder).where(
                PurchaseOrder.order_no == str(order_no),
                PurchaseOrder.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def edit_purchase_order_dao(cls, db: AsyncSession, purchase_order: dict) -> None:
        for field_name in cls.NON_PERSISTENT_FIELDS:
            purchase_order.pop(field_name, None)
        await db.execute(
            update(PurchaseOrder).where(PurchaseOrder.id == purchase_order.get('id')).values(**purchase_order)
        )

    @classmethod
    async def delete_purchase_order_dao(cls, db: AsyncSession, purchase_order_ids: list[int]) -> None:
        await db.execute(delete(PurchaseOrder).where(PurchaseOrder.id.in_(purchase_order_ids)))

from datetime import datetime
from typing import Any

from sqlalchemy import and_, case, delete, exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_reject_transfer_do import PurchaseRejectTransferTask
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import (
    DeletePurchaseOrderModel,
    PurchaseOrderBatchCreateItemModel,
    PurchaseOrderBatchCreateResultModel,
    PurchaseOrderModel,
    PurchaseOrderPageQueryModel,
    PurchaseOrderSplitDetailPreviewModel,
    PurchaseOrderSplitGroupPreviewModel,
    PurchaseOrderSplitPreviewResultModel,
    PurchaseOrderSplitRequestModel,
)
from module_admin.service.purchase_order_execution_snapshot_service import PurchaseOrderExecutionSnapshotService
from module_admin.service.purchase_order_number_service import PurchaseOrderNumberService
from module_admin.service.purchase_order_prepare_service import PurchaseOrderPrepareService
from module_admin.service.purchase_order_split_preview_service import PurchaseOrderSplitPreviewService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseOrderService:
    """Purchase order service."""

    OPEN_REJECT_TRANSFER_STATUSES = {'pending_transfer', 'manual_required'}
    ORDER_NO_RETRY_ATTEMPTS = 8

    @staticmethod
    def _row_value(row: dict, *keys: str, default=None):
        return PurchaseOrderExecutionSnapshotService._row_value(row, *keys, default=default)

    @staticmethod
    def _to_float(value) -> float:
        return PurchaseOrderExecutionSnapshotService._to_float(value)

    @classmethod
    def _build_order_execution_fields(cls, row: dict, metrics: dict) -> dict:
        return PurchaseOrderExecutionSnapshotService._build_order_execution_fields(row, metrics)

    @classmethod
    def _build_reject_transfer_fields(cls, row: dict, task: dict | None) -> dict:
        return PurchaseOrderExecutionSnapshotService._build_reject_transfer_fields(row, task)

    @classmethod
    def _build_cancel_confirm_fields(cls, confirm) -> dict:
        return PurchaseOrderExecutionSnapshotService._build_cancel_confirm_fields(confirm)

    @staticmethod
    async def _get_request_detail_board_part_code_map(
        db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        return await PurchaseOrderExecutionSnapshotService._get_request_detail_board_part_code_map(db, request_detail_ids)

    @staticmethod
    async def _get_request_detail_material_mark_map(
        db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        return await PurchaseOrderExecutionSnapshotService._get_request_detail_material_mark_map(db, request_detail_ids)

    @staticmethod
    def _normalize_split_receive_mode(receive_mode: str | None) -> str:
        return PurchaseOrderSplitPreviewService._normalize_split_receive_mode(receive_mode)

    @classmethod
    async def _validate_detail_rebuild_allowed(cls, db: AsyncSession, detail_list: list[PurchaseOrderDetail]) -> None:
        if not detail_list:
            return

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        if any(float(detail.inbound_quantity or 0) > 0 for detail in detail_list):
            raise ValueError('当前采购订单已发生入库，暂不支持直接修改明细')

        pending_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if pending_inbound_count > 0:
            raise ValueError('当前采购订单已被入库单引用，不能重建明细')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled',
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('当前采购订单已被供应商发货单引用，不能重建明细')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('当前采购订单已被直送发货记录引用，不能重建明细')

    @classmethod
    async def _validate_order_delete_allowed(
        cls,
        db: AsyncSession,
        purchase_order: dict[str, Any] | None,
        detail_list: list[PurchaseOrderDetail],
    ) -> None:
        if not purchase_order:
            raise ValueError('采购订单不存在')

        order_status = int(purchase_order.get('status') or 0)
        supplier_confirm_status = int(purchase_order.get('supplier_confirm_status') or 0)

        if order_status in (2, 3):
            raise ValueError('已进入到货/入库执行阶段的采购订单不能删除')
        if supplier_confirm_status == 1:
            raise ValueError('供应商已接单的采购订单不能删除')

        detail_ids = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        if not detail_ids:
            return

        non_cancelled_inbound_count = int(
            await db.scalar(
                select(func.count())
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id.in_(detail_ids),
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                )
            )
            or 0
        )
        if non_cancelled_inbound_count > 0:
            raise ValueError('采购订单已被入库单引用，不能删除')

        supplier_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if supplier_delivery_count > 0:
            raise ValueError('采购订单已生成供应商发货记录，不能删除')

        direct_delivery_count = int(
            await db.scalar(
                select(func.count())
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(detail_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        if direct_delivery_count > 0:
            raise ValueError('采购订单已生成直送委外记录，不能删除')

    @classmethod
    async def _fill_detail_inbound_metrics(
        cls, db: AsyncSession, detail_list: list[PurchaseOrderDetail]
    ) -> list[PurchaseOrderDetailModel]:
        return await PurchaseOrderExecutionSnapshotService._fill_detail_inbound_metrics(
            db,
            detail_list,
            order_service=cls,
        )
    @classmethod
    async def _load_order_execution_snapshot_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, float]]:
        return await PurchaseOrderExecutionSnapshotService._load_order_execution_snapshot_map(db, order_ids)
    @classmethod
    async def sync_order_execution_snapshot_services(
        cls, db: AsyncSession, order_ids: set[int] | list[int] | tuple[int, ...]
    ) -> dict[int, dict[str, float]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}

        snapshot_map = await cls._load_order_execution_snapshot_map(db, normalized_order_ids)
        for order_id in normalized_order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if not purchase_order or int(purchase_order.get('status') or 0) == 4:
                continue

            execution_fields = cls._build_order_execution_fields(
                purchase_order,
                snapshot_map.get(order_id, {}),
            )
            ordered_quantity = cls._to_float(execution_fields.get('orderedQuantity'))
            inbound_quantity = cls._to_float(execution_fields.get('inboundQuantity'))
            current_status = int(purchase_order.get('status') or 0)
            supplier_confirm_status = int(purchase_order.get('supplier_confirm_status') or 0)

            if ordered_quantity > 0 and inbound_quantity >= ordered_quantity:
                order_status = 3
            elif inbound_quantity > 0:
                order_status = 2
            elif supplier_confirm_status == 1:
                order_status = 1
            else:
                order_status = current_status

            if order_status != current_status:
                await PurchaseOrderDao.edit_purchase_order_dao(db, {'id': order_id, 'status': order_status})

        return snapshot_map

    @classmethod
    async def _enrich_order_execution_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseOrderExecutionSnapshotService._enrich_order_execution_rows(
            db,
            rows,
            order_service=cls,
        )
    @classmethod
    async def _load_latest_cancel_confirm_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, object]:
        return await PurchaseOrderExecutionSnapshotService._load_latest_cancel_confirm_map(db, order_ids)
    @classmethod
    async def _load_reject_transfer_task_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict]:
        return await PurchaseOrderExecutionSnapshotService._load_reject_transfer_task_map(db, order_ids)
    @staticmethod
    def _apply_material_snapshot(detail, material) -> None:
        PurchaseOrderPrepareService.apply_material_snapshot(detail, material)

    @staticmethod
    async def _fill_partner_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await PurchaseOrderPrepareService.fill_partner_snapshot(db, purchase_order, order_service=PurchaseOrderService)

    @staticmethod
    async def _fill_receive_party_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await PurchaseOrderPrepareService.fill_receive_party_snapshot(db, purchase_order, order_service=PurchaseOrderService)

    @staticmethod
    async def _fill_request_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await PurchaseOrderPrepareService.fill_request_snapshot(db, purchase_order, order_service=PurchaseOrderService)

    @staticmethod
    def _has_request_detail_binding(purchase_order: PurchaseOrderModel) -> bool:
        return PurchaseOrderPrepareService.has_request_detail_binding(purchase_order)

    @staticmethod
    def _project_matches_contract(project, contract) -> bool:
        return PurchaseOrderPrepareService.project_matches_contract(project, contract)

    @classmethod
    async def _validate_direct_order_relation(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
        await PurchaseOrderPrepareService.validate_direct_order_relation(db, purchase_order, order_service=cls)

    @staticmethod
    def _apply_direct_order_detail_context(purchase_order: PurchaseOrderModel) -> None:
        PurchaseOrderPrepareService.apply_direct_order_detail_context(purchase_order)

    @staticmethod
    def _normalize_mold_no_snapshot(value) -> str | None:
        return PurchaseOrderPrepareService.normalize_mold_no_snapshot(value)

    @classmethod
    def _resolve_unique_text_mold_no_snapshot(cls, purchase_order: PurchaseOrderModel) -> str | None:
        return PurchaseOrderPrepareService.resolve_unique_text_mold_no_snapshot(purchase_order, order_service=cls)

    @classmethod
    async def _sync_request_order_relation_snapshot(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
        await PurchaseOrderPrepareService.sync_request_order_relation_snapshot(db, purchase_order, order_service=cls)

    @classmethod
    async def _prepare_order_details(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> tuple[set[int], set[int]]:
        return await PurchaseOrderPrepareService.prepare_order_details(db, purchase_order, order_service=cls)

    @classmethod
    async def _sync_bom_purchase_state(cls, db: AsyncSession, bom_ids: set[int]) -> None:
        for bom_id in bom_ids:
            bom = await BomDao.get_bom_by_id(db, bom_id)
            if not bom:
                continue

            requested_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )
                or 0
            )
            ordered_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(PurchaseOrderDetail.bom_id == bom_id)
                )
                or 0
            )
            warehouse_inbound_quantity = float(
                await db.scalar(
                    select(
                        func.coalesce(
                            func.sum(func.coalesce(MaterialInboundDetail.qualified_quantity, MaterialInboundDetail.inbound_quantity, 0)),
                            0,
                        )
                    ).where(MaterialInboundDetail.bom_id == bom_id)
                )
                or 0
            )
            direct_inbound_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .join(PurchaseOrderDetail, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
                    .where(
                        PurchaseOrderDetail.bom_id == bom_id,
                        PurchaseDirectDelivery.status == 'company_confirmed',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            inbound_quantity = round(warehouse_inbound_quantity + direct_inbound_quantity, 3)
            latest_purchase_id = await db.scalar(
                select(func.max(PurchaseOrderDetail.order_id)).where(PurchaseOrderDetail.bom_id == bom_id)
            )
            if latest_purchase_id is None:
                latest_purchase_id = await db.scalar(
                    select(func.max(PurchaseRequestDetail.request_id))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )

            bom.is_purchased = 1 if requested_quantity > 0 or ordered_quantity > 0 or inbound_quantity > 0 else 0
            bom.purchase_id = int(latest_purchase_id) if latest_purchase_id is not None else None

    @staticmethod
    def _normalize_positive_ids(values: list[int] | None) -> list[int]:
        return PurchaseOrderSplitPreviewService._normalize_positive_ids(values)

    @classmethod
    async def _collect_split_candidates(
        cls, db: AsyncSession, split_request: PurchaseOrderSplitRequestModel
    ) -> list[dict[str, Any]]:
        return await PurchaseOrderSplitPreviewService._collect_split_candidates(
            db,
            split_request,
            order_service=cls,
        )

    @staticmethod
    def _build_split_groups(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return PurchaseOrderSplitPreviewService._build_split_groups(candidates)

    @staticmethod
    def _normalize_split_mode(split_mode: str | None) -> str:
        return PurchaseOrderSplitPreviewService._normalize_split_mode(split_mode)

    @classmethod
    def _build_no_split_group(cls, candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return PurchaseOrderSplitPreviewService._build_no_split_group(
            candidates,
            order_service=cls,
        )

    @classmethod
    def _build_purchase_order_groups(
        cls, candidates: list[dict[str, Any]], split_request: PurchaseOrderSplitRequestModel
    ) -> list[dict[str, Any]]:
        return PurchaseOrderSplitPreviewService._build_purchase_order_groups(
            candidates,
            split_request,
            order_service=cls,
        )

    @classmethod
    async def preview_split_purchase_orders_services(
        cls, db: AsyncSession, split_request: PurchaseOrderSplitRequestModel
    ) -> PurchaseOrderSplitPreviewResultModel:
        return await PurchaseOrderSplitPreviewService.preview_split_purchase_orders_services(
            db,
            split_request,
            order_service=cls,
        )

    @classmethod
    async def _create_purchase_order_core(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        generated_order_no = not purchase_order.order_no
        if not purchase_order.order_no:
            purchase_order.order_no = await cls.generate_order_no(db)

        await cls._fill_partner_snapshot(db, purchase_order)
        await cls._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        purchase_order.status = 0
        db_purchase_order = await cls._add_purchase_order_with_order_no_retry(
            db,
            purchase_order,
            allow_order_no_retry=generated_order_no,
        )

        for detail in purchase_order.detail_list or []:
            detail.order_id = db_purchase_order.id
            detail.order_no = db_purchase_order.order_no
            await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, request_detail_ids)
        await cls._sync_bom_purchase_state(db, bom_ids)
        return db_purchase_order

    @classmethod
    async def _add_purchase_order_with_order_no_retry(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        allow_order_no_retry: bool,
    ) -> PurchaseOrder:
        return await PurchaseOrderNumberService.add_purchase_order_with_order_no_retry(
            db,
            purchase_order,
            allow_order_no_retry=allow_order_no_retry,
            order_service=cls,
        )

    @classmethod
    def _is_order_no_unique_violation(cls, exc: IntegrityError) -> bool:
        return PurchaseOrderNumberService.is_order_no_unique_violation(exc)

    @classmethod
    def _order_no_lte(cls, left: str | None, right: str | None) -> bool:
        return PurchaseOrderNumberService.order_no_lte(left, right)

    @staticmethod
    def _parse_order_no_sequence(order_no: str | None) -> tuple[str, int, int] | None:
        return PurchaseOrderNumberService.parse_order_no_sequence(order_no)

    @classmethod
    def _increment_order_no(cls, order_no: str) -> str:
        return PurchaseOrderNumberService.increment_order_no(order_no)

    @classmethod
    async def create_purchase_orders_from_workbench_groups_services(
        cls,
        db: AsyncSession,
        groups: list[dict[str, Any]],
        *,
        expected_date=None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        remark: str | None = None,
        exclude_order_ids: list[int] | None = None,
        commit: bool = True,
    ) -> PurchaseOrderBatchCreateResultModel:
        created_orders: list[PurchaseOrderBatchCreateItemModel] = []
        affected_request_ids: set[int] = set()
        now = datetime.now()
        try:
            for group in groups:
                affected_request_ids.update(int(item) for item in group.get('request_ids') or [] if item is not None)
                resolved_expected_date = expected_date
                if resolved_expected_date is None and len(group.get('request_expected_dates') or []) == 1:
                    resolved_expected_date = group['request_expected_dates'][0]

                detail_list = [
                    PurchaseOrderDetailModel(
                        request_detail_id=int(item['request_detail_id']),
                        mold_id=item.get('mold_id'),
                        mold_no=item.get('mold_no'),
                        quantity=float(item['remaining_quantity'] or 0),
                        unit_price=item.get('unit_price'),
                        total_price=float(item.get('total_price') or 0),
                    )
                    for item in group.get('details', [])
                ]

                purchase_order = PurchaseOrderModel(
                    order_no=group.get('order_no'),
                    request_id=group['request_ids'][0] if len(group.get('request_ids') or []) == 1 else None,
                    partner_id=group['supplier_id'],
                    partner_name=group.get('supplier_name'),
                    mold_id=group['mold_id'],
                    mold_no=group.get('mold_no'),
                    receive_mode=group.get('receive_mode') or 'company_warehouse',
                    receive_party_type=group.get('receive_party_type'),
                    receive_party_id=group.get('receive_party_id'),
                    receive_party_name=group.get('receive_party_name'),
                    expected_date=resolved_expected_date,
                    buyer_id=operator_id,
                    buyer_name=operator_name,
                    remark=remark,
                    created_by=operator_id,
                    created_at=now,
                    exclude_order_ids=list(exclude_order_ids or []),
                    detail_list=detail_list,
                )
                db_purchase_order = await cls._create_purchase_order_core(db, purchase_order)
                created_orders.append(
                    PurchaseOrderBatchCreateItemModel(
                        order_id=int(db_purchase_order.id),
                        order_no=str(db_purchase_order.order_no),
                        supplier_id=group['supplier_id'],
                        supplier_name=group.get('supplier_name'),
                        mold_id=group['mold_id'],
                        mold_no=group.get('mold_no'),
                        receive_mode=group.get('receive_mode'),
                        receive_party_type=group.get('receive_party_type'),
                        receive_party_id=group.get('receive_party_id'),
                        receive_party_name=group.get('receive_party_name'),
                        request_ids=group.get('request_ids') or [],
                        request_nos=group.get('request_nos') or [],
                        detail_count=int(group.get('detail_count') or 0),
                        total_quantity=float(group.get('total_quantity') or 0),
                        total_amount=float(group.get('total_amount') or 0),
                    )
                )
            for request_id in affected_request_ids:
                await PurchaseRequestService.sync_status_by_detail_services(db, {request_id})
                await PurchaseRequestService.refresh_purchase_request_flow_fields(db, request_id)
            if commit:
                await db.commit()
        except Exception:
            if commit:
                await db.rollback()
            raise

        return PurchaseOrderBatchCreateResultModel(
            order_count=len(created_orders),
            total_detail_count=sum(order.detail_count for order in created_orders),
            total_quantity=round(sum(float(order.total_quantity or 0) for order in created_orders), 3),
            total_amount=round(sum(float(order.total_amount or 0) for order in created_orders), 2),
            orders=created_orders,
        )

    @classmethod
    async def create_purchase_orders_from_split_services(
        cls,
        db: AsyncSession,
        split_request: PurchaseOrderSplitRequestModel,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> PurchaseOrderBatchCreateResultModel:
        candidates = await cls._collect_split_candidates(db, split_request)
        groups = cls._build_purchase_order_groups(candidates, split_request)
        return await cls.create_purchase_orders_from_workbench_groups_services(
            db,
            groups,
            expected_date=split_request.expected_date,
            operator_id=split_request.buyer_id or operator_id,
            operator_name=split_request.buyer_name or operator_name,
            remark=split_request.remark,
        )

    @classmethod
    async def get_purchase_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseOrderModel]:
        purchase_order_list_result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        if isinstance(purchase_order_list_result, PageModel):
            purchase_order_list_result.rows = await cls._enrich_order_execution_rows(
                db, list(purchase_order_list_result.rows or [])
            )
        elif isinstance(purchase_order_list_result, list):
            purchase_order_list_result = await cls._enrich_order_execution_rows(db, purchase_order_list_result)
        return purchase_order_list_result

    @classmethod
    async def add_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        db_purchase_order = await cls._create_purchase_order_core(db, purchase_order)
        await db.commit()
        if purchase_order.request_id:
            await PurchaseRequestService.mark_as_ordered_services(db, purchase_order.request_id)
        return db_purchase_order

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        return await PurchaseOrderNumberService.generate_order_no(db, order_service=cls)

    @classmethod
    async def _lock_order_no_generation(cls, db: AsyncSession, prefix: str) -> None:
        await PurchaseOrderNumberService.lock_order_no_generation(db, prefix, order_service=cls)

    @staticmethod
    def _db_dialect_name(db: AsyncSession) -> str | None:
        return PurchaseOrderNumberService.db_dialect_name(db)

    @classmethod
    async def edit_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await cls._fill_partner_snapshot(db, purchase_order)
        await cls._fill_receive_party_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        original_detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order.id)
        await cls._validate_detail_rebuild_allowed(db, original_detail_list)

        purchase_order_dict = purchase_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'detail_list'})
        await PurchaseOrderDao.edit_purchase_order_dao(db, purchase_order_dict)

        synced_request_detail_ids = set(request_detail_ids)
        synced_bom_ids = set(bom_ids)
        if purchase_order.detail_list is not None:
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == purchase_order.id))
            for detail in original_detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            for detail in purchase_order.detail_list:
                detail.order_id = purchase_order.id
                detail.order_no = purchase_order.order_no
                detail.id = None
                await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def delete_purchase_order_services(cls, db: AsyncSession, delete_purchase_order: DeletePurchaseOrderModel) -> None:
        purchase_order_id_list = delete_purchase_order.ids.split(',') if delete_purchase_order.ids else []
        if not purchase_order_id_list:
            return

        order_ids = [int(purchase_order_id) for purchase_order_id in purchase_order_id_list]
        synced_request_detail_ids: set[int] = set()
        synced_bom_ids: set[int] = set()
        for order_id in order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            await cls._validate_order_delete_allowed(db, purchase_order, detail_list)
            for detail in detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == order_id))

        await PurchaseOrderDao.delete_purchase_order_dao(db, order_ids)
        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def get_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_id: int) -> dict | None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        if purchase_order:
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order_id)
            purchase_order['detail_list'] = await cls._fill_detail_inbound_metrics(db, detail_list)
        return purchase_order

    @classmethod
    async def get_purchase_order_detail_list_services(
        cls, db: AsyncSession, order_id: int
    ) -> list[PurchaseOrderDetailModel]:
        detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
        return await cls._fill_detail_inbound_metrics(db, detail_list)

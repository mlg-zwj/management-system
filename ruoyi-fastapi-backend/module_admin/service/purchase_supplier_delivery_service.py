from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService
from module_admin.dao.purchase_supplier_arrival_confirm_dao import PurchaseSupplierArrivalConfirmDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
    PurchaseSupplierDeliveryModifyRequestDao,
)
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryException,
)
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel, MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    DeletePurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryExceptionActionModel,
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryExceptionPageQueryModel,
    PurchaseSupplierDeliveryModifyActionModel,
    PurchaseSupplierDeliveryModifyRequestModel,
    PurchaseSupplierDeliveryModifySubmitModel,
    PurchaseSupplierDeliveryPageQueryModel,
    PurchaseSupplierDeliveryProcessModel,
    PurchaseSupplierDeliveryUpdateModel,
    SupplierDeliveryAvailableDetailQueryModel,
    SupplierOrderConfirmModel,
    SupplierOrderProgressModel,
)
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.notification_recipient_service import NotificationRecipientService
from module_admin.service.purchase_supplier_delivery_availability_service import PurchaseSupplierDeliveryAvailabilityService
from module_admin.service.purchase_supplier_delivery_create_service import PurchaseSupplierDeliveryCreateService
from module_admin.service.purchase_supplier_delivery_display_service import PurchaseSupplierDeliveryDisplayService
from module_admin.service.purchase_supplier_delivery_exception_service import PurchaseSupplierDeliveryExceptionService
from module_admin.service.purchase_supplier_delivery_modify_service import PurchaseSupplierDeliveryModifyService
from module_admin.service.purchase_supplier_delivery_notice_service import PurchaseSupplierDeliveryNoticeService
from module_admin.service.purchase_supplier_delivery_order_service import PurchaseSupplierDeliveryOrderService
from module_admin.service.purchase_supplier_delivery_quantity_service import PurchaseSupplierDeliveryQuantityService
from module_admin.service.purchase_supplier_delivery_tracking_service import PurchaseSupplierDeliveryTrackingService


class PurchaseSupplierDeliveryService:
    """Supplier-side order acceptance, progress, shipment, and inbound visibility."""

    SHIPPING = 'shipping'
    PARTIAL_RECEIVED = 'partial_received'
    RECEIVED = 'received'
    CANCELLED = 'cancelled'
    ARRIVAL_PENDING = 'pending_arrival_confirm'
    ARRIVAL_PARTIAL = 'partial_arrival_confirmed'
    ARRIVAL_CONFIRMED = 'arrival_confirmed'
    ARRIVAL_CANCELLED = 'cancelled'
    COMPANY_WAREHOUSE = 'company_warehouse'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
    MODIFY_NONE = 'none'
    MODIFY_PENDING = 'pending'
    MODIFY_CONFIRMED = 'confirmed'
    MODIFY_REJECTED = 'rejected'
    EXCEPTION_DELIVERY_MODIFY = 'delivery_modify'

    @staticmethod
    def require_supplier_partner_id(partner_id: int | None) -> int:
        if partner_id is None:
            raise ValueError('当前账号未绑定物料供应商，不能使用供应商端功能')
        return int(partner_id)

    @classmethod
    async def get_supplier_available_delivery_plan_services(cls, db, partner_id: int, query):
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_plan_services(
            db,
            partner_id,
            query,
        )

    @classmethod
    async def generate_delivery_no(cls, db: AsyncSession) -> str:
        return await PurchaseSupplierDeliveryCreateService.generate_delivery_no(
            db,
            delivery_service=cls,
        )

    @classmethod
    async def generate_modify_request_no(cls, db: AsyncSession) -> str:
        return await PurchaseSupplierDeliveryModifyService.generate_modify_request_no(db)

    @staticmethod
    def _normalize_limit(limit: int | None, default: int = 500, maximum: int = 2000) -> int:
        return PurchaseSupplierDeliveryAvailabilityService._normalize_limit(limit, default, maximum)

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _normalize_receive_mode(cls, value: str | None) -> str:
        return PurchaseSupplierDeliveryAvailabilityService._normalize_receive_mode(value)

    @classmethod
    def _destination_key(
        cls,
        receive_mode: str | None,
        receive_site_id: int | None,
        receiver_partner_id: int | None = None,
        receiver_partner_name: str | None = None,
        receiver_address: str | None = None,
    ) -> str:
        return PurchaseSupplierDeliveryAvailabilityService._destination_key(
            receive_mode,
            receive_site_id,
            receiver_partner_id,
            receiver_partner_name,
            receiver_address,
        )

    @classmethod
    def _parse_destination_filter(cls, query: SupplierDeliveryAvailableDetailQueryModel) -> tuple[str | None, int | None]:
        return PurchaseSupplierDeliveryAvailabilityService._parse_destination_filter(query)

    @staticmethod
    def _camel_name(value: str) -> str:
        parts = value.split('_')
        return parts[0] + ''.join(part[:1].upper() + part[1:] for part in parts[1:])

    @classmethod
    def _read_value(cls, source, field_name: str):
        camel_name = cls._camel_name(field_name)
        if isinstance(source, dict):
            return source.get(field_name, source.get(camel_name))
        if hasattr(source, field_name):
            return getattr(source, field_name)
        if hasattr(source, camel_name):
            return getattr(source, camel_name)
        return None

    @staticmethod
    def _to_float(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _resolve_arrival_confirmed_qty(
        cls,
        *,
        delivery_qty: float,
        arrival_confirmed_qty: float,
        arrival_exception_qty: float,
        received_qty: float,
    ) -> float:
        inferred_confirmed_qty = max(arrival_confirmed_qty, received_qty)
        if delivery_qty <= 0:
            return round(inferred_confirmed_qty, 3)
        confirmable_qty = max(delivery_qty - arrival_exception_qty, 0)
        return round(min(inferred_confirmed_qty, confirmable_qty), 3)

    @classmethod
    def _build_arrival_status_from_quantities(
        cls,
        delivery_qty: float,
        arrival_confirmed_qty: float,
        arrival_exception_qty: float,
        delivery_status: str | None,
    ) -> str:
        if cls._clean_text(delivery_status) == cls.CANCELLED:
            return cls.ARRIVAL_CANCELLED
        processed_qty = round(arrival_confirmed_qty + arrival_exception_qty, 3)
        if processed_qty <= 0:
            return cls.ARRIVAL_PENDING
        if processed_qty < round(delivery_qty, 3):
            return cls.ARRIVAL_PARTIAL
        return cls.ARRIVAL_CONFIRMED

    @classmethod
    def _build_delivery_order_summary(cls, order_nos: list[str | None]) -> str | None:
        return PurchaseSupplierDeliveryDisplayService.build_delivery_order_summary(order_nos)

    @classmethod
    async def _get_delivery_tracking_map(
        cls, db: AsyncSession, delivery_ids: list[int]
    ) -> dict[int, dict[str, float | str | None]]:
        return await PurchaseSupplierDeliveryDisplayService.get_delivery_tracking_map(db, delivery_ids)

    @staticmethod
    async def _get_order_for_partner(db: AsyncSession, order_id: int, partner_id: int) -> dict:
        return await PurchaseSupplierDeliveryOrderService._get_order_for_partner(db, order_id, partner_id)

    @staticmethod
    def _merge_display_values(values: list[str | None]) -> str | None:
        return PurchaseSupplierDeliveryDisplayService.merge_display_values(values)

    @classmethod
    async def _get_part_no_map(cls, db: AsyncSession, part_ids: set[int]) -> dict[int, str | None]:
        return await PurchaseSupplierDeliveryDisplayService.get_part_no_map(db, part_ids)

    @classmethod
    async def _get_request_detail_board_part_code_map(
        cls, db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        return await PurchaseSupplierDeliveryDisplayService.get_request_detail_board_part_code_map(db, request_detail_ids)

    @classmethod
    async def _get_order_display_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, str | None]]:
        return await PurchaseSupplierDeliveryDisplayService.get_order_display_map(db, order_ids)

    @classmethod
    async def _get_delivery_display_map(cls, db: AsyncSession, delivery_ids: list[int]) -> dict[int, dict[str, str | None]]:
        return await PurchaseSupplierDeliveryDisplayService.get_delivery_display_map(db, delivery_ids)

    @classmethod
    async def _get_inbound_display_map(cls, db: AsyncSession, inbound_ids: list[int]) -> dict[int, dict[str, str | None]]:
        return await PurchaseSupplierDeliveryDisplayService.get_inbound_display_map(db, inbound_ids)

    @classmethod
    async def _enrich_delivery_detail_list(
        cls, db: AsyncSession, detail_list: list[PurchaseSupplierDeliveryDetail]
    ) -> list[PurchaseSupplierDeliveryDetailModel]:
        return await PurchaseSupplierDeliveryDisplayService.enrich_delivery_detail_list(db, detail_list)

    @classmethod
    async def get_supplier_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, partner_id: int, is_page: bool = False
    ) -> PageModel:
        return await PurchaseSupplierDeliveryOrderService.get_supplier_order_list_services(
            db,
            query_object,
            partner_id,
            is_page,
            delivery_service=cls,
        )

    @classmethod
    async def get_supplier_order_detail_services(cls, db: AsyncSession, order_id: int, partner_id: int) -> dict:
        return await PurchaseSupplierDeliveryOrderService.get_supplier_order_detail_services(
            db,
            order_id,
            partner_id,
            delivery_service=cls,
        )

    @classmethod
    async def _get_supply_metric_map_by_order_detail_ids(
        cls,
        db: AsyncSession,
        order_detail_ids: set[int] | list[int],
    ) -> dict[int, dict[str, float]]:
        return await PurchaseSupplierDeliveryQuantityService.get_supply_metric_map_by_order_detail_ids(
            db,
            order_detail_ids,
        )

    @classmethod
    async def _get_default_factory_destination(cls, db: AsyncSession) -> dict[str, str | int | None]:
        return await PurchaseSupplierDeliveryAvailabilityService._get_default_factory_destination(db)

    @classmethod
    async def _get_direct_supplier_delivery_qty_map(cls, db: AsyncSession, direct_delivery_ids: list[int]) -> dict[int, float]:
        return await PurchaseSupplierDeliveryQuantityService.get_direct_supplier_delivery_qty_map(
            db,
            direct_delivery_ids,
        )

    @classmethod
    async def _get_available_direct_delivery_rows(
        cls,
        db: AsyncSession,
        partner_id: int,
        *,
        receive_site_id: int | None = None,
    ) -> list[PurchaseDirectDelivery]:
        return await PurchaseSupplierDeliveryAvailabilityService._get_available_direct_delivery_rows(
            db,
            partner_id,
            receive_site_id=receive_site_id,
            delivery_service=cls,
        )

    @classmethod
    async def get_supplier_available_delivery_destination_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
    ) -> list[dict]:
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_destination_services(
            db,
            partner_id,
            query,
            delivery_service=cls,
        )

    @classmethod
    async def get_supplier_available_delivery_detail_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
    ) -> list[dict]:
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_detail_services(
            db,
            partner_id,
            query,
            delivery_service=cls,
        )

    @classmethod
    async def accept_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryOrderService.accept_supplier_order_services(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=cls,
        )

    @classmethod
    async def _accept_supplier_order_no_commit(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryOrderService._accept_supplier_order_no_commit(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=cls,
        )

    @classmethod
    async def reject_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryOrderService.reject_supplier_order_services(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=cls,
        )

    @classmethod
    async def _reject_supplier_order_no_commit(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryOrderService._reject_supplier_order_no_commit(
            db,
            order_id,
            partner_id,
            confirm_info,
            user_id,
            user_name,
            delivery_service=cls,
        )

    @classmethod
    async def update_supplier_progress_services(
        cls,
        db: AsyncSession,
        order_detail_id: int,
        partner_id: int,
        progress_info: SupplierOrderProgressModel,
        user_id: int | None,
    ) -> None:
        await PurchaseSupplierDeliveryOrderService.update_supplier_progress_services(
            db,
            order_detail_id,
            partner_id,
            progress_info,
            user_id,
            delivery_service=cls,
        )

    @classmethod
    async def _get_delivered_quantity(cls, db: AsyncSession, order_detail_id: int, exclude_delivery_id: int | None = None) -> float:
        return await PurchaseSupplierDeliveryQuantityService.get_delivered_quantity(
            db,
            order_detail_id,
            exclude_delivery_id,
        )

    @classmethod
    async def _get_direct_delivery_by_id(cls, db: AsyncSession, direct_delivery_id: int) -> PurchaseDirectDelivery | None:
        return await PurchaseSupplierDeliveryCreateService.get_direct_delivery_by_id(
            db,
            direct_delivery_id,
            delivery_service=cls,
        )

    @classmethod
    async def _validate_direct_delivery_detail(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        partner_id: int,
        direct_delivery_cache: dict[int, PurchaseDirectDelivery],
    ) -> PurchaseDirectDelivery:
        return await PurchaseSupplierDeliveryCreateService.validate_direct_delivery_detail(
            db,
            delivery,
            detail,
            partner_id,
            direct_delivery_cache,
            delivery_service=cls,
        )

    @classmethod
    async def _fill_delivery_detail_snapshot(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        purchase_order: dict,
    ) -> PurchaseOrderDetail:
        return await PurchaseSupplierDeliveryCreateService.fill_delivery_detail_snapshot(
            db,
            delivery,
            detail,
            purchase_order,
            delivery_service=cls,
        )

    @classmethod
    async def add_delivery_services(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        partner_id: int,
        user_id: int | None,
    ) -> PurchaseSupplierDelivery:
        return await PurchaseSupplierDeliveryCreateService.add_delivery_services(
            db,
            delivery,
            partner_id,
            user_id,
            delivery_service=cls,
        )

    @classmethod
    async def _create_warehouse_delivery_notice(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
    ) -> None:
        await PurchaseSupplierDeliveryNoticeService.create_warehouse_delivery_notice(
            db,
            delivery,
            delivery_service=cls,
        )

    @classmethod
    async def _resolve_delivery_notice_recipient_ids(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
    ) -> list[int]:
        return await PurchaseSupplierDeliveryNoticeService.resolve_delivery_notice_recipient_ids(
            db,
            delivery,
            delivery_service=cls,
        )

    @classmethod
    async def get_delivery_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[PurchaseSupplierDeliveryModel]:
        result = await PurchaseSupplierDeliveryDao.get_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        delivery_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        if delivery_ids:
            await cls.sync_delivery_tracking(db, set(delivery_ids))
            tracking_map = await cls._get_delivery_tracking_map(db, delivery_ids)
            for row in rows:
                delivery_id = row.get('id')
                if delivery_id is None:
                    continue
                tracking = tracking_map.get(int(delivery_id))
                if not tracking:
                    continue
                row['receivedQty'] = tracking.get('received_qty')
                row['returnQty'] = tracking.get('return_qty')
                row['status'] = tracking.get('status')
                row['arrivalStatus'] = tracking.get('arrival_status')
                row['pendingInboundQty'] = cls._build_delivery_pending_snapshot(row).get('pending_inbound_qty')
        delivery_display_map = await cls._get_delivery_display_map(db, delivery_ids)
        modify_request_map = {}
        if delivery_ids and hasattr(db, 'execute'):
            modify_request_map = await PurchaseSupplierDeliveryModifyRequestDao.get_latest_by_delivery_ids(db, delivery_ids)
        for row in rows:
            delivery_id = row.get('id')
            if delivery_id is None:
                continue
            display = delivery_display_map.get(int(delivery_id), {})
            if display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('material_no'):
                row['materialNo'] = display.get('material_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
            modify_request = modify_request_map.get(int(delivery_id))
            if modify_request and getattr(modify_request, 'status', None) == cls.MODIFY_PENDING:
                row['pendingModifyRequestId'] = int(modify_request.id)
                row['modifyConfirmStatus'] = cls.MODIFY_PENDING
                row['pendingModifySummary'] = cls._clean_text(getattr(modify_request, 'change_reason', None)) or '发货单修改待确认'
        return result

    @classmethod
    async def get_delivery_detail_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
    ) -> PurchaseSupplierDelivery | None:
        await cls.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if delivery:
            if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
                return None
            detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
            delivery.detail_list = await cls._enrich_delivery_detail_list(db, detail_list)
            exception_list = await PurchaseSupplierDeliveryExceptionDao.get_list_by_delivery_id(db, delivery_id)
            delivery.exception_list = [
                PurchaseSupplierDeliveryExceptionModel.model_validate(item, from_attributes=True)
                for item in exception_list
            ]
            modify_request_rows = await PurchaseSupplierDeliveryModifyRequestDao.get_list_by_delivery_id(db, delivery_id)
            modify_request_list = [
                PurchaseSupplierDeliveryModifyService.model_from_modify_request(item).model_dump(by_alias=True)
                for item in modify_request_rows
            ]
            delivery.modify_request_list = modify_request_list
            delivery.latest_modify_request = modify_request_list[0] if modify_request_list else None
            delivery_display_map = await cls._get_delivery_display_map(db, [delivery_id])
            display = delivery_display_map.get(int(delivery_id), {})
            delivery.mold_no = display.get('mold_no')
            delivery.material_no = display.get('material_no')
            delivery.part_no = display.get('part_no')
        return delivery

    @classmethod
    async def get_delivery_exception_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryExceptionPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[dict]:
        return await PurchaseSupplierDeliveryExceptionService.get_delivery_exception_list_services(
            db,
            query_object,
            is_page,
            delivery_service=cls,
        )

    @classmethod
    async def action_delivery_exception_services(
        cls,
        db: AsyncSession,
        exception_id: int,
        payload: PurchaseSupplierDeliveryExceptionActionModel,
        user_id: int | None,
    ) -> None:
        await PurchaseSupplierDeliveryExceptionService.action_delivery_exception_services(
            db,
            exception_id,
            payload,
            user_id,
            delivery_service=cls,
        )

    @classmethod
    async def get_supplier_delivery_detail_services(
        cls, db: AsyncSession, delivery_id: int, partner_id: int
    ) -> PurchaseSupplierDelivery | None:
        delivery = await cls.get_delivery_detail_services(db, delivery_id)
        if delivery and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权访问该发货单')
        return delivery

    @classmethod
    async def cancel_delivery_services(cls, db: AsyncSession, delivery_id: int, partner_id: int | None, user_id: int | None) -> None:
        await cls.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权取消该发货单')
        if cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能取消')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('已有入库数量的发货单不能取消')
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'status': cls.CANCELLED,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()

    @classmethod
    async def delete_delivery_services(cls, db: AsyncSession, delete_delivery: DeletePurchaseSupplierDeliveryModel) -> None:
        delivery_ids = [int(item) for item in delete_delivery.ids.split(',') if item]
        if delivery_ids:
            await cls.sync_delivery_tracking(db, set(delivery_ids))
        for delivery_id in delivery_ids:
            delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
            if delivery and cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
                raise ValueError('发货单存在待供应商确认的修改申请，不能删除')
            if delivery and (float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0):
                raise ValueError('已有入库数量的发货单不能删除')
        for delivery_id in delivery_ids:
            await PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)
            await PurchaseSupplierDeliveryExceptionDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryDao.delete(db, delivery_ids)
        await db.commit()

    @classmethod
    async def delete_supplier_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int,
    ) -> None:
        await cls.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权删除该供应商发货单')
        if cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能删除')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('已入库或已退回的供应商发货单不能删除')

        await PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryExceptionDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryDao.delete(db, [delivery_id])
        await db.commit()

    @classmethod
    async def assert_delivery_editable(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
        allow_pending_modify: bool = False,
    ) -> PurchaseSupplierDelivery:
        return await PurchaseSupplierDeliveryModifyService.assert_delivery_editable(
            db,
            delivery_id,
            partner_id,
            allow_pending_modify,
        )

    @classmethod
    async def assert_delivery_modifiable(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
    ) -> PurchaseSupplierDelivery:
        return await PurchaseSupplierDeliveryModifyService.assert_delivery_modifiable(db, delivery_id, partner_id)

    @classmethod
    async def get_delivery_modify_preview_services(
        cls, db: AsyncSession, delivery_id: int
    ) -> PurchaseSupplierDeliveryModel | None:
        return await PurchaseSupplierDeliveryModifyService.get_delivery_modify_preview_services(
            db,
            delivery_id,
            delivery_service=cls,
        )

    @classmethod
    async def create_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryModifySubmitModel,
        user_id: int | None,
        user_name: str | None,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        return await PurchaseSupplierDeliveryModifyService.create_delivery_modify_request_services(
            db,
            delivery_id,
            payload,
            user_id,
            user_name,
        )

    @classmethod
    async def get_supplier_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        return await PurchaseSupplierDeliveryModifyService.get_supplier_delivery_modify_request_services(
            db,
            request_id,
            partner_id,
        )

    @classmethod
    async def confirm_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
        payload: PurchaseSupplierDeliveryModifyActionModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryModifyService.confirm_delivery_modify_request_services(
            db,
            request_id,
            partner_id,
            payload,
            user_id,
            user_name,
        )

    @classmethod
    async def reject_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
        payload: PurchaseSupplierDeliveryModifyActionModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await PurchaseSupplierDeliveryModifyService.reject_delivery_modify_request_services(
            db,
            request_id,
            partner_id,
            payload,
            user_id,
            user_name,
        )

    @classmethod
    async def update_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryUpdateModel,
        partner_id: int | None,
        user_id: int | None,
        user_name: str | None,
    ) -> PurchaseSupplierDelivery:
        return await PurchaseSupplierDeliveryModifyService.update_delivery_services(
            db,
            delivery_id,
            payload,
            partner_id,
            user_id,
            user_name,
        )

    @classmethod
    async def process_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryProcessModel,
        user_id: int | None,
        user_name: str | None,
    ) -> dict[str, str | int | None]:
        raise ValueError('发货处理入口已停用，请前往到货确认页面处理到货与异常。')

    @classmethod
    async def create_inbound_from_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        raise ValueError('发货单不能直接生成入库单，请先完成到货确认后再进入入库页面。')

    @classmethod
    async def sync_delivery_tracking(cls, db: AsyncSession, delivery_ids: set[int]) -> None:
        await PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking(db, delivery_ids)

    @classmethod
    def _build_delivery_pending_snapshot(cls, delivery) -> dict[str, float]:
        return PurchaseSupplierDeliveryTrackingService.build_delivery_pending_snapshot(delivery)

    @classmethod
    async def get_supplier_inbound_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, partner_id: int, is_page: bool = False
    ) -> PageModel:
        query_object.partner_id = partner_id
        result = await MaterialInboundDao.get_material_inbound_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        inbound_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        inbound_display_map = await cls._get_inbound_display_map(db, inbound_ids)
        for row in rows:
            inbound_id = row.get('id')
            if inbound_id is None:
                continue
            display = inbound_display_map.get(int(inbound_id), {})
            if display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
        return result

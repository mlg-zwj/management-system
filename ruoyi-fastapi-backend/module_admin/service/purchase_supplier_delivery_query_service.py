from __future__ import annotations

import sys

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
    PurchaseSupplierDeliveryModifyRequestDao,
)
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.vo.material_inbound_vo import MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryPageQueryModel,
)
from module_admin.service.purchase_supplier_delivery_modify_service import PurchaseSupplierDeliveryModifyService


class PurchaseSupplierDeliveryQueryService:
    """供应商发货单列表、详情和入库可见性查询。"""

    @staticmethod
    def _delivery_service(delivery_service=None):
        if delivery_service is not None:
            return delivery_service
        from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

        return PurchaseSupplierDeliveryService

    @staticmethod
    def _facade_module_attr(delivery_service, name: str, fallback):
        if delivery_service is None:
            return fallback
        module_name = getattr(delivery_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def get_delivery_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryPageQueryModel,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel | list[PurchaseSupplierDeliveryModel]:
        service = cls._delivery_service(delivery_service)
        delivery_dao = cls._facade_module_attr(service, 'PurchaseSupplierDeliveryDao', PurchaseSupplierDeliveryDao)
        modify_request_dao = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryModifyRequestDao',
            PurchaseSupplierDeliveryModifyRequestDao,
        )

        result = await delivery_dao.get_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        delivery_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        if delivery_ids:
            await service.sync_delivery_tracking(db, set(delivery_ids))
            tracking_map = await service._get_delivery_tracking_map(db, delivery_ids)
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
                row['pendingInboundQty'] = service._build_delivery_pending_snapshot(row).get('pending_inbound_qty')
        delivery_display_map = await service._get_delivery_display_map(db, delivery_ids)
        modify_request_map = {}
        if delivery_ids and hasattr(db, 'execute'):
            modify_request_map = await modify_request_dao.get_latest_by_delivery_ids(db, delivery_ids)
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
            if modify_request and getattr(modify_request, 'status', None) == service.MODIFY_PENDING:
                row['pendingModifyRequestId'] = int(modify_request.id)
                row['modifyConfirmStatus'] = service.MODIFY_PENDING
                row['pendingModifySummary'] = service._clean_text(getattr(modify_request, 'change_reason', None)) or '发货单修改待确认'
        return result

    @classmethod
    async def get_delivery_detail_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
        *,
        delivery_service=None,
    ) -> PurchaseSupplierDelivery | None:
        service = cls._delivery_service(delivery_service)
        delivery_dao = cls._facade_module_attr(service, 'PurchaseSupplierDeliveryDao', PurchaseSupplierDeliveryDao)
        detail_dao = cls._facade_module_attr(service, 'PurchaseSupplierDeliveryDetailDao', PurchaseSupplierDeliveryDetailDao)
        exception_dao = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryExceptionDao',
            PurchaseSupplierDeliveryExceptionDao,
        )
        modify_request_dao = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryModifyRequestDao',
            PurchaseSupplierDeliveryModifyRequestDao,
        )
        exception_model = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryExceptionModel',
            PurchaseSupplierDeliveryExceptionModel,
        )
        modify_service = cls._facade_module_attr(
            service,
            'PurchaseSupplierDeliveryModifyService',
            PurchaseSupplierDeliveryModifyService,
        )

        await service.sync_delivery_tracking(db, {delivery_id})
        delivery = await delivery_dao.get_by_id(db, delivery_id)
        if delivery:
            if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
                return None
            await service.ensure_delivery_qr_code(db, delivery, commit=True)
            detail_list = await detail_dao.get_list_by_delivery_id(db, delivery_id)
            delivery.detail_list = await service._enrich_delivery_detail_list(db, detail_list)
            exception_list = await exception_dao.get_list_by_delivery_id(db, delivery_id)
            delivery.exception_list = [
                exception_model.model_validate(item, from_attributes=True)
                for item in exception_list
            ]
            modify_request_rows = await modify_request_dao.get_list_by_delivery_id(db, delivery_id)
            modify_request_list = [
                modify_service.model_from_modify_request(item).model_dump(by_alias=True)
                for item in modify_request_rows
            ]
            delivery.modify_request_list = modify_request_list
            delivery.latest_modify_request = modify_request_list[0] if modify_request_list else None
            delivery_display_map = await service._get_delivery_display_map(db, [delivery_id])
            display = delivery_display_map.get(int(delivery_id), {})
            delivery.mold_no = display.get('mold_no')
            delivery.material_no = display.get('material_no')
            delivery.part_no = display.get('part_no')
        return delivery

    @classmethod
    async def get_supplier_delivery_detail_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int,
        *,
        delivery_service=None,
    ) -> PurchaseSupplierDelivery | None:
        service = cls._delivery_service(delivery_service)
        delivery = await cls.get_delivery_detail_services(
            db,
            delivery_id,
            delivery_service=service,
        )
        if delivery and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权访问该发货单')
        return delivery

    @classmethod
    async def get_supplier_inbound_list_services(
        cls,
        db: AsyncSession,
        query_object: MaterialInboundPageQueryModel,
        partner_id: int,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel:
        service = cls._delivery_service(delivery_service)
        inbound_dao = cls._facade_module_attr(service, 'MaterialInboundDao', MaterialInboundDao)

        query_object.partner_id = partner_id
        result = await inbound_dao.get_material_inbound_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        inbound_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        inbound_display_map = await service._get_inbound_display_map(db, inbound_ids)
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

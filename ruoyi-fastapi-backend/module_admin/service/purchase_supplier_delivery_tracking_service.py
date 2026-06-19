from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
)
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDeliveryException
from module_admin.service.purchase_request_service import PurchaseRequestService


class PurchaseSupplierDeliveryTrackingService:
    """供应商发货后的到货、入库、异常退回状态同步口径。"""

    SHIPPING = 'shipping'
    PARTIAL_RECEIVED = 'partial_received'
    RECEIVED = 'received'
    CANCELLED = 'cancelled'
    ARRIVAL_PENDING = 'pending_arrival_confirm'
    ARRIVAL_PARTIAL = 'partial_arrival_confirmed'
    ARRIVAL_CONFIRMED = 'arrival_confirmed'
    ARRIVAL_CANCELLED = 'cancelled'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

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
    async def sync_delivery_tracking(cls, db: AsyncSession, delivery_ids: set[int]) -> None:
        affected_order_ids: set[int] = set()
        for delivery_id in {int(item) for item in delivery_ids if item is not None}:
            delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
            if not delivery:
                continue
            if getattr(delivery, 'purchase_order_id', None) is not None:
                affected_order_ids.add(int(delivery.purchase_order_id))
            detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
            if not detail_list:
                continue
            for detail in detail_list:
                if getattr(detail, 'purchase_order_id', None) is not None:
                    affected_order_ids.add(int(detail.purchase_order_id))

            detail_ids = [int(item.id) for item in detail_list if item.id is not None]

            linked_received_map: dict[int, float] = {}
            if detail_ids:
                linked_rows = (
                    await db.execute(
                        select(
                            MaterialInboundDetail.supplier_delivery_detail_id.label('detail_id'),
                            func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0).label('received_qty'),
                        )
                        .select_from(MaterialInboundDetail)
                        .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                        .where(
                            MaterialInboundDetail.supplier_delivery_detail_id.in_(detail_ids),
                            func.coalesce(MaterialInbound.status, 0) == 1,
                            func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                        )
                        .group_by(MaterialInboundDetail.supplier_delivery_detail_id)
                    )
                ).mappings().all()
                linked_received_map = {
                    int(item.get('detail_id')): float(item.get('received_qty') or 0)
                    for item in linked_rows
                    if item.get('detail_id') is not None
                }

            exception_qty_map: dict[int, float] = {}
            if detail_ids:
                exception_rows = (
                    await db.execute(
                        select(
                            PurchaseSupplierDeliveryException.delivery_detail_id.label('detail_id'),
                            func.coalesce(func.sum(PurchaseSupplierDeliveryException.exception_qty), 0).label('return_qty'),
                        )
                        .select_from(PurchaseSupplierDeliveryException)
                        .where(PurchaseSupplierDeliveryException.delivery_detail_id.in_(detail_ids))
                        .group_by(PurchaseSupplierDeliveryException.delivery_detail_id)
                    )
                ).mappings().all()
                exception_qty_map = {
                    int(item.get('detail_id')): float(item.get('return_qty') or 0)
                    for item in exception_rows
                    if item.get('detail_id') is not None
                }

            total_received_qty = 0.0
            total_return_qty = 0.0
            total_arrival_confirmed_qty = 0.0
            total_arrival_exception_qty = 0.0
            for detail in detail_list:
                detail_id = int(detail.id) if detail.id is not None else None
                received_qty = linked_received_map.get(detail_id, 0.0) if detail_id is not None else 0.0
                return_qty = exception_qty_map.get(detail_id, 0.0) if detail_id is not None else 0.0

                detail_delivery_qty = cls._to_float(getattr(detail, 'delivery_qty', 0))
                detail_arrival_exception_qty = cls._to_float(getattr(detail, 'arrival_exception_qty', 0))
                detail_arrival_confirmed_qty = cls._resolve_arrival_confirmed_qty(
                    delivery_qty=detail_delivery_qty,
                    arrival_confirmed_qty=cls._to_float(getattr(detail, 'arrival_confirmed_qty', 0)),
                    arrival_exception_qty=detail_arrival_exception_qty,
                    received_qty=received_qty,
                )
                total_received_qty += received_qty
                total_return_qty += return_qty
                total_arrival_confirmed_qty += detail_arrival_confirmed_qty
                total_arrival_exception_qty += detail_arrival_exception_qty
                await PurchaseSupplierDeliveryDetailDao.edit(
                    db,
                    {
                        'id': int(detail.id),
                        'received_qty': round(received_qty, 3),
                        'return_qty': round(return_qty, 3),
                        'arrival_confirmed_qty': round(detail_arrival_confirmed_qty, 3),
                        'arrival_exception_qty': round(detail_arrival_exception_qty, 3),
                        'updated_at': datetime.now(),
                    },
                )

            delivery_qty = float(delivery.delivery_qty or 0)
            total_received_qty = round(total_received_qty, 3)
            total_return_qty = round(total_return_qty, 3)
            total_arrival_confirmed_qty = round(total_arrival_confirmed_qty, 3)
            total_arrival_exception_qty = round(total_arrival_exception_qty, 3)
            total_processed_qty = round(total_received_qty + total_return_qty, 3)
            if total_processed_qty <= 0:
                status = cls.SHIPPING
            elif total_processed_qty < delivery_qty:
                status = cls.PARTIAL_RECEIVED
            else:
                status = cls.RECEIVED
            if delivery.status == cls.CANCELLED:
                status = cls.CANCELLED
            await PurchaseSupplierDeliveryDao.edit(
                db,
                {
                    'id': delivery_id,
                    'received_qty': total_received_qty,
                    'return_qty': total_return_qty,
                    'status': status,
                    'arrival_confirmed_qty': total_arrival_confirmed_qty,
                    'arrival_exception_qty': total_arrival_exception_qty,
                    'arrival_status': cls._build_arrival_status_from_quantities(
                        delivery_qty,
                        total_arrival_confirmed_qty,
                        total_arrival_exception_qty,
                        status,
                    ),
                    'updated_at': datetime.now(),
                },
            )
        if affected_order_ids:
            from module_admin.service.purchase_order_service import PurchaseOrderService

            await PurchaseOrderService.sync_order_execution_snapshot_services(db, affected_order_ids)
            request_rows = (
                await db.execute(
                    select(PurchaseOrder.request_id.label('request_id')).where(PurchaseOrder.id.in_(affected_order_ids))
                )
            ).mappings().all()
            for row in request_rows:
                request_id = row.get('request_id')
                if request_id is not None:
                    await PurchaseRequestService.sync_status_by_detail_services(db, {int(request_id)})
                    await PurchaseRequestService.refresh_purchase_request_flow_fields(db, int(request_id))

    @classmethod
    def build_delivery_pending_snapshot(cls, delivery) -> dict[str, float]:
        delivery_qty = cls._to_float(cls._read_value(delivery, 'delivery_qty'))
        arrival_confirmed_qty = cls._to_float(cls._read_value(delivery, 'arrival_confirmed_qty'))
        arrival_exception_qty = cls._to_float(cls._read_value(delivery, 'arrival_exception_qty'))
        received_qty = cls._to_float(cls._read_value(delivery, 'received_qty'))
        return_qty = cls._to_float(cls._read_value(delivery, 'return_qty'))
        arrival_confirmed_qty = cls._resolve_arrival_confirmed_qty(
            delivery_qty=delivery_qty,
            arrival_confirmed_qty=arrival_confirmed_qty,
            arrival_exception_qty=arrival_exception_qty,
            received_qty=received_qty,
        )
        return {
            'arrival_confirmed_qty': arrival_confirmed_qty,
            'arrival_exception_qty': arrival_exception_qty,
            'pending_arrival_qty': round(max(delivery_qty - arrival_confirmed_qty - arrival_exception_qty, 0), 3),
            'pending_inbound_qty': round(max(delivery_qty - received_qty - return_qty - arrival_exception_qty, 0), 3),
        }

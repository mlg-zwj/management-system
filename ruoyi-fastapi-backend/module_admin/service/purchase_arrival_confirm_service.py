from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_supplier_arrival_confirm_dao import PurchaseSupplierArrivalConfirmDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
)
from module_admin.entity.vo.purchase_arrival_confirm_vo import (
    PurchaseArrivalConfirmDetailItemModel,
    PurchaseArrivalConfirmDetailModel,
    PurchaseArrivalConfirmPageQueryModel,
    PurchaseArrivalConfirmRowModel,
    PurchaseArrivalConfirmSubmitModel,
    PurchaseArrivalConfirmSubmitResultModel,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryExceptionModel
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from utils.page_util import PageUtil
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDeliveryDetail


class PurchaseArrivalConfirmService:
    ARRIVAL_PENDING = 'pending_arrival_confirm'
    ARRIVAL_PARTIAL = 'partial_arrival_confirmed'
    ARRIVAL_CONFIRMED = 'arrival_confirmed'
    ARRIVAL_CANCELLED = 'cancelled'

    @staticmethod
    def _clean_text(value) -> str:
        return str(value or '').strip()

    @staticmethod
    def _to_number(value, digits: int = 3) -> float:
        try:
            return round(float(value or 0), digits)
        except (TypeError, ValueError):
            return 0.0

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
    def _build_arrival_status(cls, delivery_qty: float, arrival_confirmed_qty: float, arrival_exception_qty: float, delivery_status: str | None) -> str:
        if cls._clean_text(delivery_status) == PurchaseSupplierDeliveryService.CANCELLED:
            return cls.ARRIVAL_CANCELLED
        processed_qty = round(arrival_confirmed_qty + arrival_exception_qty, 3)
        if processed_qty <= 0:
            return cls.ARRIVAL_PENDING
        if processed_qty < round(delivery_qty, 3):
            return cls.ARRIVAL_PARTIAL
        return cls.ARRIVAL_CONFIRMED

    @classmethod
    def _build_arrival_status_label(cls, arrival_status: str | None) -> str:
        normalized = cls._clean_text(arrival_status)
        labels = {
            cls.ARRIVAL_PENDING: '\u5f85\u4ed3\u5e93\u6536\u8d27',
            cls.ARRIVAL_PARTIAL: '\u90e8\u5206\u6536\u8d27',
            cls.ARRIVAL_CONFIRMED: '\u5df2\u6536\u8d27',
            cls.ARRIVAL_CANCELLED: '\u5df2\u53d6\u6d88',
        }
        return labels.get(normalized, '\u5f85\u4ed3\u5e93\u6536\u8d27')

    @classmethod
    def _build_delivery_snapshot(cls, delivery) -> dict[str, float | str]:
        delivery_qty = cls._to_number(cls._read_value(delivery, 'delivery_qty'))
        arrival_confirmed_qty = cls._to_number(cls._read_value(delivery, 'arrival_confirmed_qty'))
        arrival_exception_qty = cls._to_number(cls._read_value(delivery, 'arrival_exception_qty'))
        received_qty = cls._to_number(cls._read_value(delivery, 'received_qty'))
        return_qty = cls._to_number(cls._read_value(delivery, 'return_qty'))
        arrival_confirmed_qty = cls._resolve_arrival_confirmed_qty(
            delivery_qty=delivery_qty,
            arrival_confirmed_qty=arrival_confirmed_qty,
            arrival_exception_qty=arrival_exception_qty,
            received_qty=received_qty,
        )
        arrival_status = cls._build_arrival_status(
            delivery_qty,
            arrival_confirmed_qty,
            arrival_exception_qty,
            cls._read_value(delivery, 'status'),
        )
        return {
            'delivery_qty': delivery_qty,
            'arrival_confirmed_qty': arrival_confirmed_qty,
            'arrival_exception_qty': arrival_exception_qty,
            'pending_arrival_qty': round(max(delivery_qty - arrival_confirmed_qty - arrival_exception_qty, 0), 3),
            'received_qty': received_qty,
            'return_qty': return_qty,
            'pending_inbound_qty': round(max(delivery_qty - received_qty - return_qty - arrival_exception_qty, 0), 3),
            'arrival_status': arrival_status,
            'arrival_status_label': cls._build_arrival_status_label(arrival_status),
        }

    @classmethod
    async def list_arrival_delivery_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseArrivalConfirmPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[PurchaseArrivalConfirmRowModel]:
        query = (
            select(PurchaseSupplierDelivery)
            .outerjoin(PurchaseSupplierDeliveryDetail, PurchaseSupplierDeliveryDetail.delivery_id == PurchaseSupplierDelivery.id)
            .where(
                PurchaseSupplierDelivery.delivery_no.like(f'%{query_object.delivery_no}%') if query_object.delivery_no else True,
                PurchaseSupplierDeliveryDetail.purchase_order_id == query_object.purchase_order_id
                if query_object.purchase_order_id is not None
                else True,
                PurchaseSupplierDeliveryDetail.purchase_order_no.like(f'%{query_object.purchase_order_no}%')
                if query_object.purchase_order_no
                else True,
                PurchaseSupplierDelivery.partner_id == query_object.partner_id if query_object.partner_id is not None else True,
                PurchaseSupplierDelivery.arrival_status == query_object.arrival_status if query_object.arrival_status else True,
                PurchaseSupplierDelivery.is_deleted == 0,
                PurchaseSupplierDelivery.status != PurchaseSupplierDeliveryService.CANCELLED,
            )
            .order_by(PurchaseSupplierDelivery.expected_arrival_time.asc().nullslast(), PurchaseSupplierDelivery.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        rows = result.rows if is_page else result
        delivery_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        if delivery_ids:
            await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, set(delivery_ids))
            tracking_map = await PurchaseSupplierDeliveryService._get_delivery_tracking_map(db, delivery_ids)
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
        delivery_display_map = await PurchaseSupplierDeliveryService._get_delivery_display_map(db, delivery_ids)
        for row in rows:
            snapshot = cls._build_delivery_snapshot(type('DeliveryRow', (), row)())
            row.update(
                {
                    'arrivalConfirmedQty': snapshot['arrival_confirmed_qty'],
                    'arrivalExceptionQty': snapshot['arrival_exception_qty'],
                    'pendingArrivalQty': snapshot['pending_arrival_qty'],
                    'pendingInboundQty': snapshot['pending_inbound_qty'],
                    'arrivalStatus': snapshot['arrival_status'],
                    'arrivalStatusLabel': snapshot['arrival_status_label'],
                }
            )
            display = delivery_display_map.get(int(row.get('id')), {})
            if display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
        return result

    @classmethod
    async def get_arrival_delivery_detail_services(cls, db: AsyncSession, delivery_id: int) -> PurchaseArrivalConfirmDetailModel:
        delivery = await PurchaseSupplierDeliveryService.get_delivery_detail_services(db, delivery_id)
        if not delivery:
            raise ValueError('\u4f9b\u5e94\u5546\u53d1\u8d27\u5355\u4e0d\u5b58\u5728')
        snapshot = cls._build_delivery_snapshot(delivery)
        return PurchaseArrivalConfirmDetailModel(
            id=int(delivery.id),
            delivery_no=getattr(delivery, 'delivery_no', None),
            purchase_order_no=getattr(delivery, 'purchase_order_no', None),
            partner_name=getattr(delivery, 'partner_name', None),
            logistics_no=getattr(delivery, 'logistics_no', None),
            delivery_time=getattr(delivery, 'delivery_time', None),
            expected_arrival_time=getattr(delivery, 'expected_arrival_time', None),
            delivery_qty=snapshot['delivery_qty'],
            arrival_confirmed_qty=snapshot['arrival_confirmed_qty'],
            arrival_exception_qty=snapshot['arrival_exception_qty'],
            pending_arrival_qty=snapshot['pending_arrival_qty'],
            pending_inbound_qty=snapshot['pending_inbound_qty'],
            received_qty=snapshot['received_qty'],
            return_qty=snapshot['return_qty'],
            arrival_status=snapshot['arrival_status'],
            arrival_status_label=snapshot['arrival_status_label'],
            exception_count=len(getattr(delivery, 'exception_list', []) or []),
            details=[
                PurchaseArrivalConfirmDetailItemModel(
                    id=int(item.id),
                    purchase_order_no=getattr(item, 'purchase_order_no', None),
                    mold_no=getattr(item, 'mold_no', None),
                    part_no=getattr(item, 'part_no', None),
                    material_name=getattr(item, 'material_name', None),
                    material_no=getattr(item, 'material_no', None),
                    specification=getattr(item, 'specification', None),
                    delivery_qty=cls._to_number(getattr(item, 'delivery_qty', 0)),
                    arrival_confirmed_qty=cls._to_number(getattr(item, 'arrival_confirmed_qty', 0)),
                    arrival_exception_qty=cls._to_number(getattr(item, 'arrival_exception_qty', 0)),
                    pending_arrival_qty=cls._to_number(getattr(item, 'pending_arrival_qty', 0)),
                    received_qty=cls._to_number(getattr(item, 'received_qty', 0)),
                    return_qty=cls._to_number(getattr(item, 'return_qty', 0)),
                    pending_inbound_qty=cls._to_number(getattr(item, 'pending_inbound_qty', 0)),
                )
                for item in getattr(delivery, 'detail_list', []) or []
            ],
        )

    @classmethod
    async def confirm_arrival_services(
        cls,
        db: AsyncSession,
        *,
        delivery_id: int,
        payload: PurchaseArrivalConfirmSubmitModel,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseArrivalConfirmSubmitResultModel:
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('\u4f9b\u5e94\u5546\u53d1\u8d27\u5355\u4e0d\u5b58\u5728')
        if cls._clean_text(getattr(delivery, 'status', None)) == PurchaseSupplierDeliveryService.CANCELLED:
            raise ValueError('\u5df2\u53d6\u6d88\u53d1\u8d27\u5355\u4e0d\u80fd\u5230\u8d27\u786e\u8ba4')
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        detail_map = {int(item.id): item for item in detail_list if getattr(item, 'id', None) is not None}
        if not payload.confirm_details:
            raise ValueError('\u8bf7\u81f3\u5c11\u586b\u5199\u4e00\u6761\u5230\u8d27\u786e\u8ba4\u660e\u7ec6')

        confirm_no = await PurchaseSupplierArrivalConfirmDao.generate_arrival_confirm_no(db)
        now = datetime.now()
        confirm_header = await PurchaseSupplierArrivalConfirmDao.add_confirm(
            db,
            {
                'arrival_confirm_no': confirm_no,
                'delivery_id': int(delivery_id),
                'delivery_no': getattr(delivery, 'delivery_no', None),
                'arrival_status': cls.ARRIVAL_PENDING,
                'confirmed_by': operator_id,
                'confirmed_at': now,
                'remark': cls._clean_text(payload.remark) or None,
                'created_at': now,
                'updated_at': now,
                'is_deleted': 0,
            },
        )

        detail_totals = {
            int(item.id): {
                'arrival_confirmed_qty': cls._to_number(getattr(item, 'arrival_confirmed_qty', 0)),
                'arrival_exception_qty': cls._to_number(getattr(item, 'arrival_exception_qty', 0)),
            }
            for item in detail_list
            if getattr(item, 'id', None) is not None
        }
        for submit_item in payload.confirm_details:
            delivery_detail = detail_map.get(int(submit_item.delivery_detail_id))
            if delivery_detail is None:
                raise ValueError(f'鍙戣揣鏄庣粏涓嶅瓨鍦? {submit_item.delivery_detail_id}')
            delivery_qty = cls._to_number(getattr(delivery_detail, 'delivery_qty', 0))
            existing_arrival_confirmed_qty = cls._to_number(getattr(delivery_detail, 'arrival_confirmed_qty', 0))
            existing_arrival_exception_qty = cls._to_number(getattr(delivery_detail, 'arrival_exception_qty', 0))
            confirmed_arrival_qty = cls._to_number(submit_item.confirmed_arrival_qty)
            missing_qty = cls._to_number(submit_item.missing_qty)
            damaged_qty = cls._to_number(submit_item.damaged_qty)
            submit_processed_qty = round(confirmed_arrival_qty + missing_qty + damaged_qty, 3)
            pending_arrival_qty = round(max(delivery_qty - existing_arrival_confirmed_qty - existing_arrival_exception_qty, 0), 3)
            if submit_processed_qty <= 0:
                raise ValueError('\u8bf7\u81f3\u5c11\u586b\u5199\u4e00\u6761\u5927\u4e8e0\u7684\u5230\u8d27\u786e\u8ba4\u6570\u91cf')
            if submit_processed_qty > pending_arrival_qty + 1e-6:
                raise ValueError(f'鍙戣揣鏄庣粏 {submit_item.delivery_detail_id} 鏈鍒拌揣纭鏁伴噺涓嶈兘瓒呰繃寰呯‘璁ゆ暟閲?{pending_arrival_qty:g}')

            await PurchaseSupplierArrivalConfirmDao.add_confirm_detail(
                db,
                {
                    'arrival_confirm_id': int(confirm_header.id),
                    'delivery_detail_id': int(delivery_detail.id),
                    'shipped_qty': delivery_qty,
                    'confirmed_arrival_qty': confirmed_arrival_qty,
                    'missing_qty': missing_qty,
                    'damaged_qty': damaged_qty,
                    'exception_flag': 1 if missing_qty > 0 or damaged_qty > 0 else 0,
                    'remark': cls._clean_text(submit_item.remark) or None,
                    'created_at': now,
                },
            )

            next_arrival_confirmed_qty = round(existing_arrival_confirmed_qty + confirmed_arrival_qty, 3)
            next_arrival_exception_qty = round(existing_arrival_exception_qty + missing_qty + damaged_qty, 3)
            await PurchaseSupplierDeliveryDetailDao.edit(
                db,
                {
                    'id': int(delivery_detail.id),
                    'arrival_confirmed_qty': next_arrival_confirmed_qty,
                    'arrival_exception_qty': next_arrival_exception_qty,
                    'updated_at': now,
                },
            )
            detail_totals[int(delivery_detail.id)] = {
                'arrival_confirmed_qty': next_arrival_confirmed_qty,
                'arrival_exception_qty': next_arrival_exception_qty,
            }

            if missing_qty > 0:
                await PurchaseSupplierDeliveryExceptionDao.add(
                    db,
                    PurchaseSupplierDeliveryExceptionModel(
                        delivery_id=int(delivery_id),
                        delivery_detail_id=int(delivery_detail.id),
                        purchase_order_id=getattr(delivery_detail, 'purchase_order_id', None),
                        purchase_order_no=getattr(delivery_detail, 'purchase_order_no', None),
                        purchase_order_detail_id=getattr(delivery_detail, 'purchase_order_detail_id', None),
                        partner_id=getattr(delivery, 'partner_id', None),
                        partner_name=getattr(delivery, 'partner_name', None),
                        material_id=getattr(delivery_detail, 'material_id', None),
                        material_no=getattr(delivery_detail, 'material_no', None),
                        material_name=getattr(delivery_detail, 'material_name', None),
                        exception_qty=missing_qty,
                        exception_type='arrival_missing',
                        remark=cls._clean_text(submit_item.remark) or '鍒拌揣缂哄け',
                        process_status='created',
                        created_by=operator_id,
                        created_at=now,
                    ),
                )
            if damaged_qty > 0:
                await PurchaseSupplierDeliveryExceptionDao.add(
                    db,
                    PurchaseSupplierDeliveryExceptionModel(
                        delivery_id=int(delivery_id),
                        delivery_detail_id=int(delivery_detail.id),
                        purchase_order_id=getattr(delivery_detail, 'purchase_order_id', None),
                        purchase_order_no=getattr(delivery_detail, 'purchase_order_no', None),
                        purchase_order_detail_id=getattr(delivery_detail, 'purchase_order_detail_id', None),
                        partner_id=getattr(delivery, 'partner_id', None),
                        partner_name=getattr(delivery, 'partner_name', None),
                        material_id=getattr(delivery_detail, 'material_id', None),
                        material_no=getattr(delivery_detail, 'material_no', None),
                        material_name=getattr(delivery_detail, 'material_name', None),
                        exception_qty=damaged_qty,
                        exception_type='arrival_damaged',
                        remark=cls._clean_text(submit_item.remark) or '鍒拌揣鐮存崯',
                        process_status='created',
                        created_by=operator_id,
                        created_at=now,
                    ),
                )

        total_arrival_confirmed_qty = round(
            sum(item.get('arrival_confirmed_qty', 0) for item in detail_totals.values()),
            3,
        )
        total_arrival_exception_qty = round(
            sum(item.get('arrival_exception_qty', 0) for item in detail_totals.values()),
            3,
        )
        delivery_arrival_status = cls._build_arrival_status(
            cls._to_number(getattr(delivery, 'delivery_qty', 0)),
            total_arrival_confirmed_qty,
            total_arrival_exception_qty,
            getattr(delivery, 'status', None),
        )
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': int(delivery_id),
                'arrival_confirmed_qty': round(total_arrival_confirmed_qty, 3),
                'arrival_exception_qty': round(total_arrival_exception_qty, 3),
                'arrival_status': delivery_arrival_status,
                'updated_at': now,
            },
        )
        if getattr(delivery, 'purchase_order_id', None) is not None:
            from module_admin.entity.do.purchase_order_do import PurchaseOrder

            order_row = (
                await db.execute(
                    select(PurchaseOrder.request_id.label('request_id')).where(
                        PurchaseOrder.id == int(delivery.purchase_order_id)
                    )
                )
            ).mappings().first()
            request_id = order_row.get('request_id') if order_row else None
            if request_id is not None:
                await PurchaseRequestService.sync_status_by_detail_services(db, {int(request_id)})
                await PurchaseRequestService.refresh_purchase_request_flow_fields(db, int(request_id))
        await db.commit()
        return PurchaseArrivalConfirmSubmitResultModel(
            delivery_id=int(delivery_id),
            arrival_confirm_no=confirm_no,
            arrival_status=delivery_arrival_status,
            confirmed_at=now,
        )

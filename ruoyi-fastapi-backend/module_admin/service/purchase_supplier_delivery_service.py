import json
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.service.purchase_reject_transfer_service import PurchaseRejectTransferService
from module_admin.dao.purchase_supplier_arrival_confirm_dao import PurchaseSupplierArrivalConfirmDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryChangeLogDao,
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
    PurchaseSupplierDeliveryModifyRequestDao,
)
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryException,
    PurchaseSupplierDeliveryModifyRequest,
)
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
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
    SupplierDeliveryAvailableDestinationModel,
    SupplierDeliveryAvailableDetailModel,
    SupplierDeliveryAvailableDetailQueryModel,
    SupplierOrderConfirmModel,
    SupplierOrderProgressModel,
)
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.notification_recipient_service import NotificationRecipientService
from module_admin.service.purchase_request_service import PurchaseRequestService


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
        return await PurchaseDeliveryPlanService.get_supplier_available_plan_list_services(db, partner_id, query)

    @classmethod
    async def generate_delivery_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PSD{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseSupplierDelivery.delivery_no)).where(PurchaseSupplierDelivery.delivery_no.like(f'{prefix}%'))
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def generate_modify_request_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'DMR{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseSupplierDeliveryModifyRequest.request_no)).where(
                PurchaseSupplierDeliveryModifyRequest.request_no.like(f'{prefix}%')
            )
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @staticmethod
    def _normalize_limit(limit: int | None, default: int = 500, maximum: int = 2000) -> int:
        return max(1, min(int(limit or default), maximum))

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _normalize_receive_mode(cls, value: str | None) -> str:
        normalized = cls._clean_text(value)
        return normalized or cls.COMPANY_WAREHOUSE

    @classmethod
    def _destination_key(
        cls,
        receive_mode: str | None,
        receive_site_id: int | None,
        receiver_partner_id: int | None = None,
        receiver_partner_name: str | None = None,
        receiver_address: str | None = None,
    ) -> str:
        normalized_mode = cls._normalize_receive_mode(receive_mode)
        if receive_site_id:
            return f'{normalized_mode}:{int(receive_site_id)}'
        if normalized_mode == cls.DIRECT_TO_OUTSOURCE:
            receiver_key = (
                f'partner:{int(receiver_partner_id)}'
                if receiver_partner_id
                else cls._clean_text(receiver_partner_name) or cls._clean_text(receiver_address)
            )
            if receiver_key:
                return f'{normalized_mode}:external:{receiver_key}'
        return f'{normalized_mode}:0'

    @classmethod
    def _parse_destination_filter(cls, query: SupplierDeliveryAvailableDetailQueryModel) -> tuple[str | None, int | None]:
        receive_mode = cls._clean_text(query.receive_mode) or None
        receive_site_id = int(query.receive_site_id) if query.receive_site_id not in (None, '') else None
        destination_key = cls._clean_text(query.destination_key)
        if destination_key:
            parts = destination_key.split(':', 1)
            if parts[0]:
                receive_mode = parts[0]
            if len(parts) > 1 and parts[1]:
                try:
                    receive_site_id = int(parts[1])
                except ValueError:
                    receive_site_id = None
        if receive_site_id == 0:
            receive_site_id = None
        return receive_mode, receive_site_id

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
        normalized_order_nos: list[str] = []
        seen_order_nos: set[str] = set()
        for order_no in order_nos:
            normalized_order_no = cls._clean_text(order_no)
            if not normalized_order_no or normalized_order_no in seen_order_nos:
                continue
            seen_order_nos.add(normalized_order_no)
            normalized_order_nos.append(normalized_order_no)
        if not normalized_order_nos:
            return None
        if len(normalized_order_nos) == 1:
            return normalized_order_nos[0]
        return f'{normalized_order_nos[0]} 等{len(normalized_order_nos)}单'

    @classmethod
    async def _get_delivery_tracking_map(
        cls, db: AsyncSession, delivery_ids: list[int]
    ) -> dict[int, dict[str, float | str | None]]:
        normalized_delivery_ids = sorted({int(delivery_id) for delivery_id in delivery_ids if delivery_id is not None})
        if not normalized_delivery_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('id'),
                    PurchaseSupplierDelivery.received_qty.label('received_qty'),
                    PurchaseSupplierDelivery.return_qty.label('return_qty'),
                    PurchaseSupplierDelivery.status.label('status'),
                    PurchaseSupplierDelivery.arrival_status.label('arrival_status'),
                ).where(
                    PurchaseSupplierDelivery.id.in_(normalized_delivery_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
        ).mappings().all()
        return {
            int(row.get('id')): {
                'received_qty': float(row.get('received_qty') or 0),
                'return_qty': float(row.get('return_qty') or 0),
                'status': row.get('status'),
                'arrival_status': row.get('arrival_status'),
            }
            for row in rows
            if row.get('id') is not None
        }

    @staticmethod
    async def _get_order_for_partner(db: AsyncSession, order_id: int, partner_id: int) -> dict:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not purchase_order:
            raise ValueError('采购订单不存在')
        if int(purchase_order.get('partner_id') or 0) != int(partner_id):
            raise ValueError('无权访问该采购订单')
        return purchase_order

    @staticmethod
    def _merge_display_values(values: list[str | None]) -> str | None:
        merged_values: list[str] = []
        seen_values: set[str] = set()
        for value in values:
            normalized_value = str(value or '').strip()
            if not normalized_value or normalized_value in seen_values:
                continue
            seen_values.add(normalized_value)
            merged_values.append(normalized_value)
        return ', '.join(merged_values) if merged_values else None

    @classmethod
    async def _get_part_no_map(cls, db: AsyncSession, part_ids: set[int]) -> dict[int, str | None]:
        normalized_part_ids = sorted({int(part_id) for part_id in part_ids if part_id is not None})
        if not normalized_part_ids:
            return {}
        part_list = await PartDao.get_part_list_by_ids(db, normalized_part_ids)
        return {
            int(part.id): part.part_no
            for part in part_list
            if getattr(part, 'id', None) is not None
        }

    @classmethod
    async def _get_request_detail_board_part_code_map(
        cls, db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        normalized_request_detail_ids = sorted({int(item) for item in request_detail_ids if item is not None})
        if not normalized_request_detail_ids:
            return {}
        request_detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, normalized_request_detail_ids)
        return {
            int(detail.id): str(getattr(detail, 'board_part_code', None) or '').strip() or None
            for detail in request_detail_list
            if getattr(detail, 'id', None) is not None
        }

    @classmethod
    async def _get_order_display_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}
        order_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.order_id.label('owner_id'),
                    PurchaseOrderDetail.mold_no.label('mold_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                )
                .where(PurchaseOrderDetail.order_id.in_(normalized_order_ids))
                .order_by(PurchaseOrderDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in order_rows
                if row.get('part_id') is not None
            },
        )
        board_part_code_by_request_detail_id = await cls._get_request_detail_board_part_code_map(
            db,
            {
                int(row.get('request_detail_id'))
                for row in order_rows
                if row.get('request_detail_id') is not None
            },
        )
        display_by_order_id: dict[int, dict[str, list[str | None]]] = {}
        for row in order_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            order_display = display_by_order_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            order_display['mold_values'].append(row.get('mold_no'))
            part_no = part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None
            if not part_no and row.get('request_detail_id') is not None:
                part_no = board_part_code_by_request_detail_id.get(int(row.get('request_detail_id')))
            order_display['part_values'].append(part_no)
        return {
            order_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for order_id, display in display_by_order_id.items()
        }

    @classmethod
    async def _get_delivery_display_map(cls, db: AsyncSession, delivery_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_delivery_ids = sorted({int(delivery_id) for delivery_id in delivery_ids if delivery_id is not None})
        if not normalized_delivery_ids:
            return {}
        delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.delivery_id.label('owner_id'),
                    PurchaseSupplierDeliveryDetail.mold_no.label('detail_mold_no'),
                    PurchaseSupplierDeliveryDetail.material_no.label('detail_material_no'),
                    PurchaseSupplierDeliveryDetail.part_no.label('detail_part_no'),
                    PurchaseOrderDetail.mold_no.label('order_mold_no'),
                    PurchaseOrderDetail.material_no.label('order_material_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .outerjoin(
                    PurchaseOrderDetail,
                    PurchaseOrderDetail.id == PurchaseSupplierDeliveryDetail.purchase_order_detail_id,
                )
                .where(PurchaseSupplierDeliveryDetail.delivery_id.in_(normalized_delivery_ids))
                .order_by(PurchaseSupplierDeliveryDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in delivery_rows
                if row.get('part_id') is not None
            },
        )
        display_by_delivery_id: dict[int, dict[str, list[str | None]]] = {}
        for row in delivery_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            delivery_display = display_by_delivery_id.setdefault(
                int(owner_id),
                {'mold_values': [], 'material_values': [], 'part_values': []},
            )
            delivery_display['mold_values'].append(row.get('detail_mold_no') or row.get('order_mold_no'))
            delivery_display['material_values'].append(row.get('detail_material_no') or row.get('order_material_no'))
            delivery_display['part_values'].append(
                row.get('detail_part_no')
                or (part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None)
            )
        return {
            delivery_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'material_no': cls._merge_display_values(display.get('material_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for delivery_id, display in display_by_delivery_id.items()
        }

    @classmethod
    async def _get_inbound_display_map(cls, db: AsyncSession, inbound_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_inbound_ids = sorted({int(inbound_id) for inbound_id in inbound_ids if inbound_id is not None})
        if not normalized_inbound_ids:
            return {}
        inbound_rows = (
            await db.execute(
                select(
                    MaterialInboundDetail.inbound_id.label('owner_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                    MaterialInboundDetail.part_id.label('part_id'),
                    MaterialInboundDetail.supplier_delivery_detail_id.label('supplier_delivery_detail_id'),
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                    PurchaseSupplierDeliveryDetail.part_no.label('delivery_part_no'),
                )
                .select_from(MaterialInboundDetail)
                .outerjoin(PurchaseOrderDetail, PurchaseOrderDetail.id == MaterialInboundDetail.order_detail_id)
                .outerjoin(
                    PurchaseSupplierDeliveryDetail,
                    PurchaseSupplierDeliveryDetail.id == MaterialInboundDetail.supplier_delivery_detail_id,
                )
                .where(MaterialInboundDetail.inbound_id.in_(normalized_inbound_ids))
                .order_by(MaterialInboundDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in inbound_rows
                if row.get('part_id') is not None
            },
        )
        board_part_code_by_request_detail_id = await cls._get_request_detail_board_part_code_map(
            db,
            {
                int(row.get('request_detail_id'))
                for row in inbound_rows
                if row.get('request_detail_id') is not None
            },
        )
        display_by_inbound_id: dict[int, dict[str, list[str | None]]] = {}
        for row in inbound_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            inbound_display = display_by_inbound_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            inbound_display['mold_values'].append(row.get('mold_no'))
            part_no = part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None
            if not part_no:
                part_no = row.get('delivery_part_no')
            if not part_no and row.get('request_detail_id') is not None:
                part_no = board_part_code_by_request_detail_id.get(int(row.get('request_detail_id')))
            inbound_display['part_values'].append(part_no)
        return {
            inbound_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for inbound_id, display in display_by_inbound_id.items()
        }

    @classmethod
    async def _enrich_delivery_detail_list(
        cls, db: AsyncSession, detail_list: list[PurchaseSupplierDeliveryDetail]
    ) -> list[PurchaseSupplierDeliveryDetailModel]:
        if not detail_list:
            return []
        order_detail_ids = sorted(
            {
                int(detail.purchase_order_detail_id)
                for detail in detail_list
                if detail.purchase_order_detail_id is not None
            }
        )
        order_detail_map: dict[int, PurchaseOrderDetail] = {}
        part_ids: set[int] = set()
        if order_detail_ids:
            order_detail_rows = (
                await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.id.in_(order_detail_ids)))
            ).scalars().all()
            order_detail_map = {
                int(order_detail.id): order_detail
                for order_detail in order_detail_rows
                if getattr(order_detail, 'id', None) is not None
            }
            part_ids = {
                int(order_detail.part_id)
                for order_detail in order_detail_rows
                if getattr(order_detail, 'part_id', None) is not None
            }
        occupied_quantity_by_order_detail_id: dict[int, float] = {}
        if order_detail_ids:
            return_summary_subquery = (
                select(
                    PurchaseSupplierReturnDetail.inbound_detail_id.label('inbound_detail_id'),
                    func.coalesce(func.sum(PurchaseSupplierReturnDetail.return_qty), 0).label('return_qty'),
                )
                .select_from(PurchaseSupplierReturnDetail)
                .join(PurchaseSupplierReturn, PurchaseSupplierReturn.id == PurchaseSupplierReturnDetail.return_id)
                .where(
                    PurchaseSupplierReturn.is_deleted == 0,
                    PurchaseSupplierReturn.status != 'cancelled',
                )
                .group_by(PurchaseSupplierReturnDetail.inbound_detail_id)
                .subquery()
            )
            occupied_rows = (
                await db.execute(
                    select(
                        MaterialInboundDetail.order_detail_id.label('order_detail_id'),
                        (
                            func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                            - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                        ).label('occupied_quantity'),
                    )
                    .select_from(MaterialInboundDetail)
                    .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                    .outerjoin(
                        return_summary_subquery,
                        return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                    )
                    .where(
                        MaterialInboundDetail.order_detail_id.in_(order_detail_ids),
                        func.coalesce(MaterialInbound.status, 0) == 1,
                        func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    )
                    .group_by(MaterialInboundDetail.order_detail_id)
                )
            ).mappings().all()
            occupied_quantity_by_order_detail_id = {
                int(row.get('order_detail_id')): float(row.get('occupied_quantity') or 0)
                for row in occupied_rows
                if row.get('order_detail_id') is not None
            }
        part_no_map = await cls._get_part_no_map(db, part_ids)
        enriched_detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
        for detail in detail_list:
            detail_model = PurchaseSupplierDeliveryDetailModel.model_validate(detail, from_attributes=True)
            order_detail = (
                order_detail_map.get(int(detail.purchase_order_detail_id))
                if detail.purchase_order_detail_id is not None
                else None
            )
            if not detail_model.mold_no and order_detail is not None:
                detail_model.mold_no = order_detail.mold_no
            if not detail_model.material_mark and order_detail is not None:
                detail_model.material_mark = getattr(order_detail, 'material_mark', None)
            if not detail_model.part_no and order_detail is not None and order_detail.part_id is not None:
                detail_model.part_no = part_no_map.get(int(order_detail.part_id))
            pending_snapshot = cls._build_delivery_pending_snapshot(detail_model)
            detail_model.arrival_confirmed_qty = pending_snapshot.get('arrival_confirmed_qty')
            detail_model.arrival_exception_qty = pending_snapshot.get('arrival_exception_qty')
            detail_model.pending_arrival_qty = pending_snapshot.get('pending_arrival_qty')
            detail_pending_inbound_qty = float(pending_snapshot.get('pending_inbound_qty') or 0)
            if order_detail is not None:
                order_detail_id = int(order_detail.id)
                order_quantity = float(getattr(order_detail, 'quantity', 0) or 0)
                occupied_quantity = occupied_quantity_by_order_detail_id.get(order_detail_id, 0)
                order_remaining_quantity = max(order_quantity - occupied_quantity, 0)
                detail_pending_inbound_qty = min(detail_pending_inbound_qty, order_remaining_quantity)
            detail_model.pending_inbound_qty = round(detail_pending_inbound_qty, 3)
            enriched_detail_list.append(detail_model)
        return enriched_detail_list

    @classmethod
    async def get_supplier_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, partner_id: int, is_page: bool = False
    ) -> PageModel:
        query_object.partner_id = partner_id
        result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        order_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        order_display_map = await cls._get_order_display_map(db, order_ids)
        pending_cancel_confirms = await SupplierProcessConfirmDao.get_pending_by_sources(
            db,
            'purchase_order',
            order_ids,
            'cancel',
        )
        pending_cancel_map = {
            int(confirm.source_id): confirm
            for confirm in pending_cancel_confirms
            if getattr(confirm, 'source_id', None) is not None
        }
        for row in rows:
            order_id = row.get('id')
            if order_id is None:
                continue
            display = order_display_map.get(int(order_id), {})
            if not row.get('moldNo') and display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
            pending_confirm = pending_cancel_map.get(int(order_id))
            if pending_confirm:
                row['pendingProcessConfirmId'] = int(pending_confirm.id)
                row['pendingProcessConfirmNo'] = pending_confirm.confirm_no
                row['pendingProcessOperationType'] = pending_confirm.operation_type
                row['pendingProcessRequestReason'] = pending_confirm.request_reason
                row['hasPendingCancelConfirm'] = True
            else:
                row['hasPendingCancelConfirm'] = False
        return result

    @classmethod
    async def get_supplier_order_detail_services(cls, db: AsyncSession, order_id: int, partner_id: int) -> dict:
        purchase_order = await cls._get_order_for_partner(db, order_id, partner_id)
        from module_admin.service.purchase_order_service import PurchaseOrderService

        purchase_order['detail_list'] = await PurchaseOrderService.get_purchase_order_detail_list_services(db, order_id)
        detail_list = purchase_order.get('detail_list') or []
        supply_metric_map = await cls._get_supply_metric_map_by_order_detail_ids(
            db,
            {
                int(detail.id)
                for detail in detail_list
                if getattr(detail, 'id', None) is not None
            },
        )
        for detail in detail_list:
            detail_id = int(detail.id) if getattr(detail, 'id', None) is not None else None
            metrics = supply_metric_map.get(detail_id or 0, {})
            supplier_delivery_quantity = round(float(metrics.get('delivery_quantity') or 0), 3)
            supplier_return_quantity = round(float(metrics.get('return_quantity') or 0), 3)
            supply_remaining_quantity = round(float(metrics.get('remaining_quantity') or 0), 3)
            detail.supplier_delivery_quantity = supplier_delivery_quantity
            detail.supplier_return_quantity = supplier_return_quantity
            detail.supply_remaining_quantity = supply_remaining_quantity
        order_display_map = await cls._get_order_display_map(db, [order_id])
        display = order_display_map.get(int(order_id), {})
        if display.get('part_no'):
            purchase_order['part_no'] = display.get('part_no')
        return purchase_order

    @classmethod
    async def _get_supply_metric_map_by_order_detail_ids(
        cls,
        db: AsyncSession,
        order_detail_ids: set[int] | list[int],
    ) -> dict[int, dict[str, float]]:
        normalized_order_detail_ids = sorted({int(item) for item in order_detail_ids if item is not None})
        if not normalized_order_detail_ids:
            return {}
        detail_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.id.label('order_detail_id'),
                    PurchaseOrderDetail.quantity.label('order_quantity'),
                ).where(PurchaseOrderDetail.id.in_(normalized_order_detail_ids))
            )
        ).mappings().all()
        metric_map: dict[int, dict[str, float]] = {
            int(row.get('order_detail_id')): {
                'order_quantity': round(float(row.get('order_quantity') or 0), 3),
                'delivery_quantity': 0.0,
                'return_quantity': 0.0,
                'direct_occupied_quantity': 0.0,
                'occupied_quantity': 0.0,
                'remaining_quantity': round(float(row.get('order_quantity') or 0), 3),
            }
            for row in detail_rows
            if row.get('order_detail_id') is not None
        }
        delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(func.sum(PurchaseSupplierDeliveryDetail.delivery_qty), 0).label('delivery_quantity'),
                    func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)), 0).label('return_quantity'),
                    func.coalesce(
                        func.sum(
                            PurchaseSupplierDeliveryDetail.delivery_qty - func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)
                        ),
                        0,
                    ).label('occupied_quantity'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id.in_(normalized_order_detail_ids),
                    PurchaseSupplierDelivery.status != cls.CANCELLED,
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
                .group_by(PurchaseSupplierDeliveryDetail.purchase_order_detail_id)
            )
        ).mappings().all()
        for row in delivery_rows:
            order_detail_id = row.get('order_detail_id')
            if order_detail_id is None:
                continue
            metrics = metric_map.setdefault(
                int(order_detail_id),
                {
                    'order_quantity': 0.0,
                    'delivery_quantity': 0.0,
                    'return_quantity': 0.0,
                    'direct_occupied_quantity': 0.0,
                    'occupied_quantity': 0.0,
                    'remaining_quantity': 0.0,
                },
            )
            metrics['delivery_quantity'] = round(float(row.get('delivery_quantity') or 0), 3)
            metrics['return_quantity'] = round(float(row.get('return_quantity') or 0), 3)
            metrics['occupied_quantity'] = round(
                float(row.get('occupied_quantity') or 0) + float(metrics.get('direct_occupied_quantity') or 0),
                3,
            )
            metrics['remaining_quantity'] = round(
                max(float(metrics.get('order_quantity') or 0) - float(metrics.get('occupied_quantity') or 0), 0),
                3,
            )
        direct_rows = (
            await db.execute(
                select(
                    PurchaseDirectDelivery.purchase_order_detail_id.label('order_detail_id'),
                    func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0).label('direct_occupied_quantity'),
                )
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id.in_(normalized_order_detail_ids),
                    PurchaseDirectDelivery.status != cls.CANCELLED,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
                .group_by(PurchaseDirectDelivery.purchase_order_detail_id)
            )
        ).mappings().all()
        for row in direct_rows:
            order_detail_id = row.get('order_detail_id')
            if order_detail_id is None:
                continue
            metrics = metric_map.setdefault(
                int(order_detail_id),
                {
                    'order_quantity': 0.0,
                    'delivery_quantity': 0.0,
                    'return_quantity': 0.0,
                    'direct_occupied_quantity': 0.0,
                    'occupied_quantity': 0.0,
                    'remaining_quantity': 0.0,
                },
            )
            direct_occupied_quantity = round(float(row.get('direct_occupied_quantity') or 0), 3)
            metrics['direct_occupied_quantity'] = direct_occupied_quantity
            supplier_occupied_quantity = round(
                float(metrics.get('delivery_quantity') or 0) - float(metrics.get('return_quantity') or 0),
                3,
            )
            metrics['occupied_quantity'] = round(supplier_occupied_quantity + direct_occupied_quantity, 3)
            metrics['remaining_quantity'] = round(
                max(float(metrics.get('order_quantity') or 0) - float(metrics.get('occupied_quantity') or 0), 0),
                3,
            )
        return metric_map

    @classmethod
    async def _get_default_factory_destination(cls, db: AsyncSession) -> dict[str, str | int | None]:
        site = await ReceiveSiteDao.get_by_site_code(db, 'FACTORY-DEFAULT')
        if not site:
            site_list = await ReceiveSiteDao.list_by_type_status(db, site_type='factory', status='active')
            site = site_list[0] if site_list else None
        site_id = int(site.id) if site and getattr(site, 'id', None) is not None else None
        return {
            'receive_mode': cls.COMPANY_WAREHOUSE,
            'receive_site_id': site_id,
            'receive_site_name': getattr(site, 'site_name', None) if site else '本厂收货',
            'receive_site_type': getattr(site, 'site_type', None) if site else 'factory',
            'receiver_partner_id': None,
            'receiver_partner_name': getattr(site, 'site_name', None) if site else '本公司',
            'receiver_address': getattr(site, 'address', None) if site else None,
        }

    @classmethod
    async def _get_direct_supplier_delivery_qty_map(cls, db: AsyncSession, direct_delivery_ids: list[int]) -> dict[int, float]:
        normalized_ids = sorted({int(item) for item in direct_delivery_ids if item is not None})
        if not normalized_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.source_direct_delivery_id.label('direct_delivery_id'),
                    func.coalesce(
                        func.sum(
                            PurchaseSupplierDeliveryDetail.delivery_qty
                            - func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)
                        ),
                        0,
                    ).label('supplier_delivery_qty'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.source_direct_delivery_id.in_(normalized_ids),
                    PurchaseSupplierDelivery.status != cls.CANCELLED,
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
                .group_by(PurchaseSupplierDeliveryDetail.source_direct_delivery_id)
            )
        ).mappings().all()
        return {
            int(row.get('direct_delivery_id')): round(float(row.get('supplier_delivery_qty') or 0), 3)
            for row in rows
            if row.get('direct_delivery_id') is not None
        }

    @classmethod
    async def _get_available_direct_delivery_rows(
        cls,
        db: AsyncSession,
        partner_id: int,
        *,
        receive_site_id: int | None = None,
    ) -> list[PurchaseDirectDelivery]:
        rows = (
            await db.execute(
                select(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.material_supplier_id == partner_id,
                    PurchaseDirectDelivery.status != cls.CANCELLED,
                    PurchaseDirectDelivery.supplier_delivery_time.is_(None),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.receive_site_id == receive_site_id if receive_site_id is not None else True,
                )
                .order_by(PurchaseDirectDelivery.id.desc())
            )
        ).scalars().all()
        if not rows:
            return []
        shipped_qty_map = await cls._get_direct_supplier_delivery_qty_map(db, [int(row.id) for row in rows])
        # 计算每个采购明细的整体剩余（防止撤单改发本厂后重复发货）
        order_detail_ids = list({int(row.purchase_order_detail_id) for row in rows if row.purchase_order_detail_id is not None})
        supply_metric_map = await cls._get_supply_metric_map_by_order_detail_ids(db, order_detail_ids) if order_detail_ids else {}
        result = []
        for row in rows:
            direct_remaining = round(float(row.delivery_qty or 0) - shipped_qty_map.get(int(row.id), 0.0), 3)
            if direct_remaining <= 0:
                continue
            od_id = int(row.purchase_order_detail_id) if row.purchase_order_detail_id else None
            if od_id is not None:
                metrics = supply_metric_map.get(od_id, {})
                # supplier_net = 供应商发货净占用（不含直送单占用）
                supplier_net = round(
                    float(metrics.get('delivery_quantity') or 0) - float(metrics.get('return_quantity') or 0),
                    3,
                )
                od_qty = float(metrics.get('order_quantity') or 0)
                overall_pool = max(od_qty - supplier_net, 0)
                effective_remaining = min(direct_remaining, overall_pool)
                if effective_remaining <= 0:
                    continue
            result.append(row)
        return result

    @classmethod
    async def get_supplier_available_delivery_destination_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
    ) -> list[dict]:
        detail_rows = await cls.get_supplier_available_delivery_detail_services(db, partner_id, query)
        grouped: dict[str, dict] = {}
        for detail in detail_rows:
            destination_key = cls._destination_key(
                detail.get('receiveMode'),
                detail.get('receiveSiteId'),
                detail.get('receiverPartnerId'),
                detail.get('receiverPartnerName'),
                detail.get('receiverAddress'),
            )
            destination = grouped.setdefault(
                destination_key,
                SupplierDeliveryAvailableDestinationModel(
                    destination_key=destination_key,
                    receive_mode=detail.get('receiveMode'),
                    receive_site_id=detail.get('receiveSiteId'),
                    receive_site_name=detail.get('receiveSiteName'),
                    receive_site_type=detail.get('receiveSiteType'),
                    receiver_partner_id=detail.get('receiverPartnerId'),
                    receiver_partner_name=detail.get('receiverPartnerName'),
                    receiver_address=detail.get('receiverAddress'),
                    available_detail_count=0,
                    available_quantity=0,
                ).model_dump(by_alias=True),
            )
            destination['availableDetailCount'] += 1
            destination['availableQuantity'] = round(
                float(destination.get('availableQuantity') or 0) + float(detail.get('remainingQuantity') or 0),
                3,
            )
        return list(grouped.values())

    @classmethod
    async def get_supplier_available_delivery_detail_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
    ) -> list[dict]:
        from module_admin.service.purchase_order_service import PurchaseOrderService

        limit = cls._normalize_limit(query.limit, 500, 2000)
        keyword = cls._clean_text(query.q).lower()
        order_id_filter = int(query.order_id) if query.order_id is not None else None
        requested_destination_key = cls._clean_text(query.destination_key)
        receive_mode, receive_site_id = cls._parse_destination_filter(query)
        include_factory = receive_mode in (None, cls.COMPANY_WAREHOUSE)
        include_direct = receive_mode in (None, cls.DIRECT_TO_OUTSOURCE)
        factory_destination = await cls._get_default_factory_destination(db)
        order_query = PurchaseOrderPageQueryModel(
            page_num=1,
            page_size=limit,
            partner_id=partner_id,
            supplier_confirm_status=1,
        )
        order_rows = await PurchaseOrderDao.get_purchase_order_list(db, order_query, is_page=False)
        available_detail_list: list[dict] = []
        if include_factory and (receive_site_id is None or receive_site_id == factory_destination.get('receive_site_id')):
            for order in order_rows:
                order_id = order.get('id')
                if order_id is None or int(order.get('status') or 0) not in (1, 2, 3):
                    continue
                if order_id_filter is not None and int(order_id) != order_id_filter:
                    continue
                order_receive_mode = order.get('receive_mode', order.get('receiveMode'))
                if cls._normalize_receive_mode(order_receive_mode) == cls.DIRECT_TO_OUTSOURCE:
                    continue
                detail_list = await PurchaseOrderService.get_purchase_order_detail_list_services(db, int(order_id))
                supply_metric_map = await cls._get_supply_metric_map_by_order_detail_ids(
                    db,
                    {
                        int(detail.id)
                        for detail in detail_list
                        if getattr(detail, 'id', None) is not None
                    },
                )
                for detail in detail_list:
                    detail_id = int(detail.id) if getattr(detail, 'id', None) is not None else 0
                    supply_metrics = supply_metric_map.get(detail_id, {})
                    remaining_quantity = round(float(supply_metrics.get('remaining_quantity') or 0), 3)
                    if remaining_quantity <= 0:
                        continue
                    delivered_quantity = round(float(supply_metrics.get('delivery_quantity') or 0), 3)
                    returned_quantity = round(float(supply_metrics.get('return_quantity') or 0), 3)
                    searchable_values = (
                        order.get('order_no'),
                        detail.material_no,
                        detail.material_name,
                        detail.specification,
                        detail.mold_no,
                        detail.part_no,
                    )
                    if keyword and not any(keyword in str(value or '').lower() for value in searchable_values):
                        continue
                    candidate_destination_key = cls._destination_key(
                        cls.COMPANY_WAREHOUSE,
                        factory_destination.get('receive_site_id'),
                        factory_destination.get('receiver_partner_id'),
                        factory_destination.get('receiver_partner_name'),
                        factory_destination.get('receiver_address'),
                    )
                    if requested_destination_key and candidate_destination_key != requested_destination_key:
                        continue
                    available_detail_list.append(
                        SupplierDeliveryAvailableDetailModel(
                            order_id=int(order_id),
                            order_no=order.get('order_no'),
                            order_detail_id=int(detail.id),
                            source_direct_delivery_id=None,
                            receive_mode=cls.COMPANY_WAREHOUSE,
                            receive_site_id=factory_destination.get('receive_site_id'),
                            receive_site_name=factory_destination.get('receive_site_name'),
                            receive_site_type=factory_destination.get('receive_site_type'),
                            receiver_partner_id=factory_destination.get('receiver_partner_id'),
                            receiver_partner_name=factory_destination.get('receiver_partner_name'),
                            receiver_address=factory_destination.get('receiver_address'),
                            material_id=detail.material_id,
                            material_no=detail.material_no,
                            material_name=detail.material_name,
                            specification=detail.specification,
                            unit=detail.unit,
                            mold_id=detail.mold_id,
                            mold_no=detail.mold_no,
                            part_id=detail.part_id,
                            part_no=detail.part_no,
                            part_name=detail.part_name,
                            quantity=round(float(detail.quantity or 0), 3),
                            delivered_quantity=delivered_quantity,
                            returned_quantity=returned_quantity,
                            remaining_quantity=remaining_quantity,
                            latest_expected_date=detail.latest_expected_date,
                            expected_date=order.get('expected_date'),
                        ).model_dump(by_alias=True)
                    )
                    if len(available_detail_list) >= limit:
                        return available_detail_list

        if include_direct and len(available_detail_list) < limit:
            direct_rows = await cls._get_available_direct_delivery_rows(db, partner_id, receive_site_id=receive_site_id)
            shipped_qty_map = await cls._get_direct_supplier_delivery_qty_map(db, [int(row.id) for row in direct_rows])
            for row in direct_rows:
                if order_id_filter is not None and int(row.purchase_order_id or 0) != order_id_filter:
                    continue
                remaining_quantity = round(float(row.delivery_qty or 0) - shipped_qty_map.get(int(row.id), 0.0), 3)
                if remaining_quantity <= 0:
                    continue
                searchable_values = (
                    row.delivery_no,
                    row.purchase_order_no,
                    row.material_no,
                    row.material_name,
                    row.specification,
                    row.mold_no,
                    row.part_name,
                    row.outsource_processor_name,
                    row.external_receiver_name,
                    row.external_receiver_address,
                )
                if keyword and not any(keyword in str(value or '').lower() for value in searchable_values):
                    continue
                candidate_destination_key = cls._destination_key(
                    cls.DIRECT_TO_OUTSOURCE,
                    row.receive_site_id,
                    row.outsource_processor_id,
                    row.external_receiver_name or row.outsource_processor_name,
                    row.external_receiver_address,
                )
                if requested_destination_key and candidate_destination_key != requested_destination_key:
                    continue
                available_detail_list.append(
                    SupplierDeliveryAvailableDetailModel(
                        order_id=int(row.purchase_order_id),
                        order_no=row.purchase_order_no,
                        order_detail_id=int(row.purchase_order_detail_id),
                        source_direct_delivery_id=int(row.id),
                        receive_mode=cls.DIRECT_TO_OUTSOURCE,
                        receive_site_id=row.receive_site_id,
                        receive_site_name=row.receive_site_name,
                        receive_site_type=row.receive_site_type or 'outsource',
                        receiver_partner_id=row.outsource_processor_id,
                        receiver_partner_name=row.external_receiver_name or row.outsource_processor_name,
                        receiver_address=row.external_receiver_address,
                        material_id=row.material_id,
                        material_no=row.material_no,
                        material_name=row.material_name,
                        specification=row.specification,
                        unit=row.unit,
                        mold_id=row.mold_id,
                        mold_no=row.mold_no,
                        part_id=row.part_id,
                        part_no=None,
                        part_name=row.part_name,
                        quantity=round(float(row.delivery_qty or 0), 3),
                        delivered_quantity=shipped_qty_map.get(int(row.id), 0.0),
                        returned_quantity=0,
                        remaining_quantity=remaining_quantity,
                        latest_expected_date=None,
                        expected_date=None,
                    ).model_dump(by_alias=True)
                )
                if len(available_detail_list) >= limit:
                    return available_detail_list
        return available_detail_list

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
        await cls._accept_supplier_order_no_commit(db, order_id, partner_id, confirm_info, user_id, user_name)
        await db.commit()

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
        purchase_order = await cls._get_order_for_partner(db, order_id, partner_id)
        if int(purchase_order.get('status') or 0) == 4:
            raise ValueError('采购订单已取消，供应商不能接单')
        update_dict = {
            'id': order_id,
            'supplier_confirm_status': 1,
            'supplier_confirm_time': datetime.now(),
            'supplier_confirm_user_id': user_id,
            'supplier_confirm_user_name': user_name,
            'supplier_confirm_remark': confirm_info.remark,
            'updated_at': datetime.now(),
            'updated_by': user_id,
        }
        if int(purchase_order.get('status') or 0) == 0:
            update_dict['status'] = 1
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            update_dict,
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
        await cls._reject_supplier_order_no_commit(db, order_id, partner_id, confirm_info, user_id, user_name)
        await db.commit()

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
        await cls._get_order_for_partner(db, order_id, partner_id)
        reject_reason = cls._clean_text(confirm_info.remark)
        if not reject_reason:
            raise ValueError('拒单必须填写原因')
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            {
                'id': order_id,
                'supplier_confirm_status': 2,
                'supplier_confirm_time': datetime.now(),
                'supplier_confirm_user_id': user_id,
                'supplier_confirm_user_name': user_name,
                'supplier_confirm_remark': reject_reason,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await PurchaseRejectTransferService.create_task_from_rejected_order(
            db,
            order_id=order_id,
            reject_reason=reject_reason,
            operator_id=user_id,
            operator_name=user_name,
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
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
        if not order_detail or order_detail.order_id is None:
            raise ValueError('采购订单明细不存在')
        purchase_order = await cls._get_order_for_partner(db, int(order_detail.order_id), partner_id)

        latest_expected_date = progress_info.latest_expected_date
        order_expected_date = purchase_order.get('expected_date')
        delay_flag = 0
        if latest_expected_date and order_expected_date and latest_expected_date > order_expected_date:
            delay_flag = 1

        update_dict = {
            'id': order_detail_id,
            'updated_at': datetime.now(),
            'supplier_progress_percent': progress_info.supplier_progress_percent,
            'supplier_est_finish_time': progress_info.supplier_est_finish_time,
            'latest_expected_date': latest_expected_date,
            'delay_flag': delay_flag,
            'delay_reason': progress_info.delay_reason if delay_flag else None,
            'remark': progress_info.remark if progress_info.remark is not None else order_detail.remark,
        }
        await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
            db,
            {key: value for key, value in update_dict.items() if value is not None},
        )
        await db.commit()

    @classmethod
    async def _get_delivered_quantity(cls, db: AsyncSession, order_detail_id: int, exclude_delivery_id: int | None = None) -> float:
        return float(
            await db.scalar(
                select(
                    func.coalesce(
                        func.sum(
                            PurchaseSupplierDeliveryDetail.delivery_qty
                            - func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)
                        ),
                        0,
                    )
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id == order_detail_id,
                    PurchaseSupplierDelivery.status != cls.CANCELLED,
                    PurchaseSupplierDelivery.id != exclude_delivery_id if exclude_delivery_id is not None else True,
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @classmethod
    async def _get_direct_delivery_by_id(cls, db: AsyncSession, direct_delivery_id: int) -> PurchaseDirectDelivery | None:
        return (
            await db.execute(
                select(PurchaseDirectDelivery).where(
                    PurchaseDirectDelivery.id == direct_delivery_id,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != cls.CANCELLED,
                )
            )
        ).scalars().first()

    @classmethod
    async def _validate_direct_delivery_detail(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        partner_id: int,
        direct_delivery_cache: dict[int, PurchaseDirectDelivery],
    ) -> PurchaseDirectDelivery:
        source_direct_delivery_id = int(detail.source_direct_delivery_id or 0)
        if source_direct_delivery_id <= 0:
            raise ValueError('委外直发明细必须绑定来源直送单')
        direct_delivery = direct_delivery_cache.get(source_direct_delivery_id)
        if direct_delivery is None:
            direct_delivery = await cls._get_direct_delivery_by_id(db, source_direct_delivery_id)
            if direct_delivery is None:
                raise ValueError('来源委外直送单不存在、已删除或已取消')
            direct_delivery_cache[source_direct_delivery_id] = direct_delivery
        if int(direct_delivery.material_supplier_id or 0) != int(partner_id):
            raise ValueError('来源委外直送单供应商与当前账号不一致')
        if int(direct_delivery.purchase_order_detail_id or 0) != int(detail.purchase_order_detail_id or 0):
            raise ValueError('发货明细与来源委外直送单的采购明细不一致')
        if delivery.receive_site_id is not None and direct_delivery.receive_site_id is not None:
            if int(delivery.receive_site_id) != int(direct_delivery.receive_site_id):
                raise ValueError('委外直发明细收货点与发货单收货点不一致')

        shipped_qty_map = await cls._get_direct_supplier_delivery_qty_map(db, [source_direct_delivery_id])
        available_qty = round(float(direct_delivery.delivery_qty or 0) - shipped_qty_map.get(source_direct_delivery_id, 0.0), 3)
        delivery_qty = round(float(detail.delivery_qty or 0), 3)
        if delivery_qty <= 0:
            raise ValueError('发货数量必须大于0')

        # 额外校验：采购明细整体剩余（防止撤单改发本厂后重新下单导致重复发货）
        purchase_order_detail_id = int(direct_delivery.purchase_order_detail_id or 0)
        if purchase_order_detail_id > 0:
            supplier_delivered_qty = await cls._get_delivered_quantity(db, purchase_order_detail_id)
            other_direct_occupied_qty = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .where(
                        PurchaseDirectDelivery.purchase_order_detail_id == purchase_order_detail_id,
                        PurchaseDirectDelivery.status != cls.CANCELLED,
                        PurchaseDirectDelivery.id != source_direct_delivery_id,
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                ) or 0
            )
            order_detail_obj = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, purchase_order_detail_id)
            order_detail_qty = float(getattr(order_detail_obj, 'quantity', 0) or 0) if order_detail_obj else 0
            overall_remaining = max(order_detail_qty - supplier_delivered_qty - other_direct_occupied_qty, 0)
            effective_available = min(available_qty, overall_remaining)
        else:
            effective_available = available_qty

        if delivery_qty > effective_available:
            material_name = direct_delivery.material_name or direct_delivery.material_no or source_direct_delivery_id
            raise ValueError(f'物料[{material_name}]本次委外发货数量不能超过剩余可发数量 {effective_available:g}')

        if delivery.receive_site_id is None and direct_delivery.receive_site_id is not None:
            delivery.receive_site_id = int(direct_delivery.receive_site_id)
        delivery.receive_site_name = delivery.receive_site_name or direct_delivery.receive_site_name
        delivery.receive_site_type = delivery.receive_site_type or direct_delivery.receive_site_type or 'outsource'
        delivery.receiver_partner_id = delivery.receiver_partner_id or direct_delivery.outsource_processor_id
        delivery.receiver_partner_name = (
            delivery.receiver_partner_name
            or direct_delivery.external_receiver_name
            or direct_delivery.outsource_processor_name
        )
        delivery.receiver_address = delivery.receiver_address or direct_delivery.external_receiver_address

        detail.receive_mode = cls.DIRECT_TO_OUTSOURCE
        detail.receive_site_id = delivery.receive_site_id
        detail.purchase_order_id = int(direct_delivery.purchase_order_id)
        detail.purchase_order_no = direct_delivery.purchase_order_no
        detail.material_id = direct_delivery.material_id
        detail.material_no = direct_delivery.material_no
        detail.material_name = direct_delivery.material_name
        detail.specification = direct_delivery.specification
        detail.unit = direct_delivery.unit
        detail.mold_no = direct_delivery.mold_no
        detail.part_no = None
        detail.received_qty = 0
        return direct_delivery

    @classmethod
    async def _fill_delivery_detail_snapshot(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        purchase_order: dict,
    ) -> PurchaseOrderDetail:
        if detail.purchase_order_detail_id is None:
            raise ValueError('发货明细必须选择采购订单明细')
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, int(detail.purchase_order_detail_id))
        if not order_detail:
            raise ValueError('采购订单明细不存在')
        if int(order_detail.order_id or 0) != int(purchase_order.get('id') or 0):
            raise ValueError('发货明细不属于当前采购订单')

        delivery_qty = float(detail.delivery_qty or 0)
        if delivery_qty <= 0:
            raise ValueError('发货数量必须大于0')
        delivered_qty = await cls._get_delivered_quantity(db, int(order_detail.id))
        direct_occupied_qty = float(
            await db.scalar(
                select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id == int(order_detail.id),
                    PurchaseDirectDelivery.status != cls.CANCELLED,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )
        order_qty = float(order_detail.quantity or 0)
        available_qty = max(order_qty - delivered_qty - direct_occupied_qty, 0)
        if delivery_qty > available_qty:
            material_name = order_detail.material_name or order_detail.material_no or order_detail.id
            raise ValueError(f'物料[{material_name}]本次发货数量不能超过剩余可发数量 {available_qty:g}')

        if detail.source_direct_delivery_id is not None:
            raise ValueError('本厂收货明细不能绑定委外直送来源')
        detail.receive_mode = cls.COMPANY_WAREHOUSE
        detail.receive_site_id = delivery.receive_site_id
        detail.purchase_order_id = int(order_detail.order_id)
        detail.purchase_order_no = purchase_order.get('order_no') or order_detail.order_no
        detail.material_id = order_detail.material_id
        detail.material_no = order_detail.material_no
        detail.material_name = order_detail.material_name
        detail.specification = order_detail.specification
        detail.unit = order_detail.unit
        detail.mold_no = order_detail.mold_no
        if order_detail.part_id is not None:
            part_no_map = await cls._get_part_no_map(db, {int(order_detail.part_id)})
            detail.part_no = part_no_map.get(int(order_detail.part_id))
        detail.received_qty = 0
        return order_detail

    @classmethod
    async def add_delivery_services(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        partner_id: int,
        user_id: int | None,
    ) -> PurchaseSupplierDelivery:
        detail_list = delivery.detail_list or []
        if not detail_list:
            raise ValueError('发货单至少需要一条明细')

        if not cls._clean_text(delivery.receive_mode):
            raise ValueError('新增发货单必须选择收货方式和送货去向')
        delivery.receive_mode = cls._normalize_receive_mode(delivery.receive_mode)
        if delivery.receive_mode not in {cls.COMPANY_WAREHOUSE, cls.DIRECT_TO_OUTSOURCE}:
            raise ValueError('收货方式仅支持本厂收货或委外直发')
        if delivery.receive_mode == cls.COMPANY_WAREHOUSE:
            factory_destination = await cls._get_default_factory_destination(db)
            delivery.receive_site_id = delivery.receive_site_id or factory_destination.get('receive_site_id')
            delivery.receive_site_name = delivery.receive_site_name or factory_destination.get('receive_site_name')
            delivery.receive_site_type = delivery.receive_site_type or factory_destination.get('receive_site_type')
            delivery.receiver_partner_id = delivery.receiver_partner_id or factory_destination.get('receiver_partner_id')
            delivery.receiver_partner_name = delivery.receiver_partner_name or factory_destination.get('receiver_partner_name')
            delivery.receiver_address = delivery.receiver_address or factory_destination.get('receiver_address')

        seen_detail_keys: set[tuple[int, int | None]] = set()
        destination_keys: set[str] = set()
        source_direct_delivery_ids: set[int] = set()
        direct_delivery_cache: dict[int, PurchaseDirectDelivery] = {}
        order_cache: dict[int, dict] = {}
        order_ids_in_delivery: list[int] = []
        order_nos_in_delivery: list[str | None] = []

        delivery.partner_id = partner_id
        delivery.delivery_no = delivery.delivery_no or await cls.generate_delivery_no(db)
        delivery.delivery_time = delivery.delivery_time or datetime.now()
        delivery.status = cls.SHIPPING
        delivery.received_qty = 0
        delivery.is_deleted = 0
        delivery.created_by = user_id

        total_qty = 0.0
        for detail in detail_list:
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            if order_detail_id <= 0:
                raise ValueError('发货明细必须选择采购订单明细')
            detail_receive_mode = cls._normalize_receive_mode(detail.receive_mode or delivery.receive_mode)
            if detail_receive_mode != delivery.receive_mode:
                raise ValueError('发货明细收货方式必须与发货单一致')
            source_direct_delivery_id = int(detail.source_direct_delivery_id or 0) or None
            if delivery.receive_mode == cls.COMPANY_WAREHOUSE and source_direct_delivery_id is not None:
                raise ValueError('本厂收货明细不能绑定委外直送来源')
            if delivery.receive_mode == cls.DIRECT_TO_OUTSOURCE and source_direct_delivery_id is None:
                raise ValueError('委外直发明细必须绑定来源直送单')
            detail_key = (order_detail_id, source_direct_delivery_id if delivery.receive_mode == cls.DIRECT_TO_OUTSOURCE else None)
            if detail_key in seen_detail_keys:
                raise ValueError('同一采购订单明细不能在同一张发货单内重复发货')
            seen_detail_keys.add(detail_key)

            order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
            if not order_detail or order_detail.order_id is None:
                raise ValueError('采购订单明细不存在')
            order_id = int(order_detail.order_id)
            purchase_order = order_cache.get(order_id)
            if purchase_order is None:
                purchase_order = await cls._get_order_for_partner(db, order_id, partner_id)
                if int(purchase_order.get('status') or 0) == 4:
                    raise ValueError('采购订单已取消，不能发货')
                if int(purchase_order.get('status') or 0) not in (1, 2, 3):
                    raise ValueError('只有待到货或部分到货的采购订单才能发货')
                if int(purchase_order.get('supplier_confirm_status') or 0) != 1:
                    raise ValueError('供应商未确认接单，不能发货')
                order_cache[order_id] = purchase_order
            if delivery.receive_mode == cls.DIRECT_TO_OUTSOURCE:
                direct_delivery = await cls._validate_direct_delivery_detail(
                    db,
                    delivery,
                    detail,
                    partner_id,
                    direct_delivery_cache,
                )
                destination_key = cls._destination_key(
                    cls.DIRECT_TO_OUTSOURCE,
                    direct_delivery.receive_site_id,
                    direct_delivery.outsource_processor_id,
                    direct_delivery.external_receiver_name or direct_delivery.outsource_processor_name,
                    direct_delivery.external_receiver_address,
                )
                source_direct_delivery_ids.add(int(direct_delivery.id))
            else:
                purchase_order_receive_mode = purchase_order.get('receive_mode', purchase_order.get('receiveMode'))
                if cls._normalize_receive_mode(purchase_order_receive_mode) == cls.DIRECT_TO_OUTSOURCE:
                    raise ValueError('采购订单为委外直送，不能按本厂收货发货')
                await cls._fill_delivery_detail_snapshot(db, delivery, detail, purchase_order)
                destination_key = cls._destination_key(
                    cls.COMPANY_WAREHOUSE,
                    delivery.receive_site_id,
                    delivery.receiver_partner_id,
                    delivery.receiver_partner_name,
                    delivery.receiver_address,
                )
            destination_keys.add(destination_key)
            if len(destination_keys) > 1:
                raise ValueError('同一张发货单只能包含同一个送货去向')
            total_qty += float(detail.delivery_qty or 0)
            order_ids_in_delivery.append(order_id)
            order_nos_in_delivery.append(purchase_order.get('order_no'))

        if delivery.receive_mode == cls.DIRECT_TO_OUTSOURCE:
            if not delivery.receive_site_name and not delivery.receiver_partner_name and not delivery.receiver_address:
                raise ValueError('委外直发必须有收货点或收货方快照')
            delivery.source_direct_delivery_id = next(iter(source_direct_delivery_ids)) if len(source_direct_delivery_ids) == 1 else None

        primary_order_id = order_ids_in_delivery[0] if order_ids_in_delivery else None
        primary_order = order_cache.get(primary_order_id) if primary_order_id is not None else None
        delivery.purchase_order_id = primary_order_id
        delivery.purchase_order_no = cls._build_delivery_order_summary(order_nos_in_delivery)
        delivery.partner_name = primary_order.get('partner_name') if primary_order else delivery.partner_name
        # 采购订单 expected_date 在业务上就是本次订单交期；供应商发货未填写预计到货时沿用交期。
        if delivery.expected_arrival_time is None and primary_order:
            delivery.expected_arrival_time = primary_order.get('expected_date') or primary_order.get('expectedDate')
        delivery.delivery_qty = round(total_qty, 3)

        db_delivery = await PurchaseSupplierDeliveryDao.add(db, delivery)
        delivery.id = int(db_delivery.id)
        for detail in detail_list:
            detail.delivery_id = int(db_delivery.id)
            detail.delivery_no = db_delivery.delivery_no
            await PurchaseSupplierDeliveryDetailDao.add(db, detail)
        if source_direct_delivery_ids:
            await db.execute(
                update(PurchaseDirectDelivery)
                .where(PurchaseDirectDelivery.id.in_(sorted(source_direct_delivery_ids)))
                .values(
                    supplier_delivery_time=delivery.delivery_time,
                    logistics_no=delivery.logistics_no,
                    updated_at=datetime.now(),
                    updated_by=user_id,
                )
            )
            # 同步 EntrustMaterialShipment 状态：pending → shipped
            external_order_nos = set()
            for dd in direct_delivery_cache.values():
                ext_no = getattr(dd, 'external_order_no', None)
                if ext_no:
                    external_order_nos.add(ext_no)
            if external_order_nos:
                from module_entrust.entity.do.entrust_do import EntrustOutsourceOrder, EntrustMaterialShipment
                order_ids_result = await db.execute(
                    select(EntrustOutsourceOrder.id).where(
                        EntrustOutsourceOrder.order_no.in_(external_order_nos)
                    )
                )
                entrust_order_ids = [row[0] for row in order_ids_result.all()]
                if entrust_order_ids:
                    await db.execute(
                        update(EntrustMaterialShipment)
                        .where(
                            EntrustMaterialShipment.order_id.in_(entrust_order_ids),
                            EntrustMaterialShipment.source_type == 'purchase_direct',
                            EntrustMaterialShipment.delivery_status == 'pending',
                        )
                        .values(delivery_status='shipped')
                    )
        setattr(db_delivery, 'detail_list', detail_list)
        await cls._create_warehouse_delivery_notice(db, db_delivery)
        await db.commit()
        return db_delivery

    @classmethod
    async def _create_warehouse_delivery_notice(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
    ) -> None:
        recipient_ids = await cls._resolve_delivery_notice_recipient_ids(db, delivery)
        if not recipient_ids:
            return
        delivery_qty = round(float(getattr(delivery, 'delivery_qty', 0) or 0), 3)
        order_no = getattr(delivery, 'purchase_order_no', None) or '-'
        delivery_no = getattr(delivery, 'delivery_no', None) or '-'
        partner_name = getattr(delivery, 'partner_name', None) or '供应商'
        expected_arrival_time = getattr(delivery, 'expected_arrival_time', None)
        expected_text = expected_arrival_time.strftime('%Y-%m-%d') if expected_arrival_time else '未填写'
        title = f'供应商发货-{delivery_no}'
        content = (
            f'{partner_name} 已提交采购订单 {order_no} 的发货单 {delivery_no}，'
            f'本次发货数量 {delivery_qty:g}，预计到货 {expected_text}。请仓库确认实际到货数量。'
        )
        await MessageCenterService.create_targeted_business_notice(
            db,
            title=title,
            content=content,
            module_name='供应商发货',
            business_type='purchase_supplier_delivery',
            business_id=int(delivery.id),
            business_no=delivery_no,
            operator_name=partner_name,
            operation_type='supplier_ship',
            operation_type_label='供应商发货',
            operation_status='shipping',
            operation_status_label='待到货确认',
            recipient_user_ids=recipient_ids,
            message_type='business',
            action_label='确认到货',
            route_path='/purchase/arrival-confirm/index',
            route_query={
                'deliveryId': str(getattr(delivery, 'id', '') or ''),
                'deliveryNo': delivery_no,
                'autoOpen': '1',
                'from': 'message',
            },
        )

    @classmethod
    async def _resolve_delivery_notice_recipient_ids(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
    ) -> list[int]:
        extra_user_ids: list[int] = []
        order_ids = {
            int(order_id)
            for order_id in [
                getattr(delivery, 'purchase_order_id', None),
                *[
                    getattr(item, 'purchase_order_id', None)
                    for item in getattr(delivery, 'detail_list', []) or []
                ],
            ]
            if order_id not in (None, '')
        }
        for order_id in sorted(order_ids):
            order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            buyer_id = order.get('buyer_id') if order else None
            if buyer_id not in (None, ''):
                extra_user_ids.append(int(buyer_id))

        recipient_ids = set(
            await NotificationRecipientService.resolve_warehouse_recipient_ids(
                db,
                extra_user_ids=extra_user_ids,
            )
        )
        if cls._clean_text(getattr(delivery, 'receive_mode', None)) == cls.DIRECT_TO_OUTSOURCE:
            processor_ids = await NotificationRecipientService.resolve_processor_partner_user_ids(
                db,
                getattr(delivery, 'receiver_partner_id', None),
            )
            recipient_ids.update(processor_ids)
        return sorted(recipient_ids)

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
                cls._model_from_modify_request(item).model_dump(by_alias=True)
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
        return await PurchaseSupplierDeliveryExceptionDao.get_list(db, query_object, is_page)

    @classmethod
    async def action_delivery_exception_services(
        cls,
        db: AsyncSession,
        exception_id: int,
        payload: PurchaseSupplierDeliveryExceptionActionModel,
        user_id: int | None,
    ) -> None:
        exception_row = await PurchaseSupplierDeliveryExceptionDao.get_by_id(db, exception_id)
        if not exception_row:
            raise ValueError('发货异常记录不存在')
        process_status = cls._clean_text(payload.process_status)
        if process_status not in {'processing', 'closed'}:
            raise ValueError('异常状态仅支持更新为 processing 或 closed')
        await PurchaseSupplierDeliveryExceptionDao.edit(
            db,
            {
                'id': exception_id,
                'process_status': process_status,
                'process_remark': cls._clean_text(payload.process_remark) or None,
                'updated_by': user_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()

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
        await cls.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('渚涘簲鍟嗗彂璐у崟涓嶅瓨鍦?')
        if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('鏃犳潈缂栬緫璇ュ彂璐у崟')
        if cls._clean_text(getattr(delivery, 'status', None)) == cls.CANCELLED:
            raise ValueError('宸插彇娑堢殑鍙戣揣鍗曚笉鑳界紪杈?')
        if not allow_pending_modify and cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能直接修改')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('鍙戣揣鍗曞凡鍏ュ簱锛屼笉鑳界紪杈?')
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if not detail_list:
            raise ValueError('鍙戣揣鍗曟槑缁嗕笉瀛樺湪')
        for detail in detail_list:
            if float(detail.received_qty or 0) > 0 or float(detail.return_qty or 0) > 0:
                raise ValueError('鍙戣揣鍗曟槑缁嗗凡鍏ュ簱锛屼笉鑳界紪杈?')
            if detail.purchase_order_detail_id is None:
                raise ValueError('鍙戣揣鏄庣粏缂哄皯閲囪喘璁㈠崟缁戝畾')
        return delivery

    @classmethod
    def _serialize_delivery_snapshot(cls, delivery: PurchaseSupplierDelivery, detail_list: list[PurchaseSupplierDeliveryDetail]) -> dict:
        return {
            'delivery': {
                'id': int(getattr(delivery, 'id', 0) or 0),
                'delivery_no': getattr(delivery, 'delivery_no', None),
                'logistics_no': getattr(delivery, 'logistics_no', None),
                'delivery_time': getattr(delivery, 'delivery_time', None).isoformat() if getattr(delivery, 'delivery_time', None) else None,
                'expected_arrival_time': getattr(delivery, 'expected_arrival_time', None).isoformat() if getattr(delivery, 'expected_arrival_time', None) else None,
                'receive_site_id': getattr(delivery, 'receive_site_id', None),
                'receive_site_name': getattr(delivery, 'receive_site_name', None),
                'receive_site_type': getattr(delivery, 'receive_site_type', None),
                'receiver_partner_id': getattr(delivery, 'receiver_partner_id', None),
                'receiver_partner_name': getattr(delivery, 'receiver_partner_name', None),
                'receiver_address': getattr(delivery, 'receiver_address', None),
                'remark': getattr(delivery, 'remark', None),
                'delivery_qty': float(delivery.delivery_qty or 0),
                'status': getattr(delivery, 'status', None),
                'arrival_status': getattr(delivery, 'arrival_status', None),
            },
            'details': [
                {
                    'id': int(detail.id or 0),
                    'delivery_qty': float(detail.delivery_qty or 0),
                    'remark': getattr(detail, 'remark', None),
                }
                for detail in detail_list
            ],
        }

    @classmethod
    def _resolve_delivery_change_type(cls, before_snapshot: dict, after_snapshot: dict) -> str:
        before_delivery = before_snapshot.get('delivery', {})
        after_delivery = after_snapshot.get('delivery', {})
        before_details = before_snapshot.get('details', [])
        after_details = after_snapshot.get('details', [])
        header_changed = any(before_delivery.get(key) != after_delivery.get(key) for key in (
            'logistics_no',
            'delivery_time',
            'expected_arrival_time',
            'receive_site_id',
            'receive_site_name',
            'receive_site_type',
            'receiver_partner_id',
            'receiver_partner_name',
            'receiver_address',
            'remark',
        ))
        detail_changed = any(
            before_item.get('delivery_qty') != after_item.get('delivery_qty') or before_item.get('remark') != after_item.get('remark')
            for before_item, after_item in zip(before_details, after_details)
        )
        if header_changed and detail_changed:
            return 'edit_full'
        if detail_changed:
            return 'edit_detail'
        return 'edit_header'

    @classmethod
    def _loads_modify_payload(cls, payload: str | None) -> dict:
        if not payload:
            return {}
        try:
            data = json.loads(payload)
        except (TypeError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @classmethod
    def _parse_snapshot_datetime(cls, value):
        if value is None or isinstance(value, datetime):
            return value
        text_value = cls._clean_text(value)
        if not text_value:
            return None
        try:
            return datetime.fromisoformat(text_value)
        except ValueError:
            return None

    @classmethod
    def _model_from_modify_request(cls, request_row: PurchaseSupplierDeliveryModifyRequest) -> PurchaseSupplierDeliveryModifyRequestModel:
        model = PurchaseSupplierDeliveryModifyRequestModel.model_validate(request_row, from_attributes=True)
        model.before_data = cls._loads_modify_payload(model.before_payload)
        model.after_data = cls._loads_modify_payload(model.after_payload)
        return model

    @classmethod
    async def assert_delivery_modifiable(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
    ) -> PurchaseSupplierDelivery:
        delivery = await cls.assert_delivery_editable(db, delivery_id, partner_id, allow_pending_modify=True)
        if cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能重复修改')
        pending = await PurchaseSupplierDeliveryModifyRequestDao.get_pending_by_delivery_id(db, delivery_id)
        if pending:
            raise ValueError('发货单存在待供应商确认的修改申请，不能重复修改')
        return delivery

    @classmethod
    async def get_delivery_modify_preview_services(
        cls, db: AsyncSession, delivery_id: int
    ) -> PurchaseSupplierDeliveryModel | None:
        delivery = await cls.get_delivery_detail_services(db, delivery_id)
        if not delivery:
            return None
        model = PurchaseSupplierDeliveryModel.model_validate(delivery, from_attributes=True)
        model.modify_confirm_status = getattr(delivery, 'modify_confirm_status', None) or cls.MODIFY_NONE
        model.pending_modify_request_id = getattr(delivery, 'pending_modify_request_id', None)
        return model

    @classmethod
    def _build_after_snapshot(
        cls,
        delivery: PurchaseSupplierDelivery,
        detail_list: list[PurchaseSupplierDeliveryDetail],
        payload: PurchaseSupplierDeliveryModifySubmitModel,
    ) -> dict:
        before_snapshot = cls._serialize_delivery_snapshot(delivery, detail_list)
        after_snapshot = json.loads(json.dumps(before_snapshot, ensure_ascii=False))
        after_delivery = after_snapshot.get('delivery', {})
        for field, attr in (
            ('logistics_no', 'logistics_no'),
            ('delivery_time', 'delivery_time'),
            ('expected_arrival_time', 'expected_arrival_time'),
            ('receive_site_id', 'receive_site_id'),
            ('receive_site_name', 'receive_site_name'),
            ('receive_site_type', 'receive_site_type'),
            ('receiver_partner_id', 'receiver_partner_id'),
            ('receiver_partner_name', 'receiver_partner_name'),
            ('receiver_address', 'receiver_address'),
            ('remark', 'remark'),
        ):
            value = getattr(payload, attr, None)
            if value is None:
                continue
            if isinstance(value, datetime):
                after_delivery[field] = value.isoformat()
            else:
                after_delivery[field] = value

        detail_payload_map = {int(item.id): item for item in payload.detail_list}
        for item in after_snapshot.get('details', []):
            detail_payload = detail_payload_map.get(int(item.get('id') or 0))
            if not detail_payload:
                continue
            item['delivery_qty'] = float(detail_payload.delivery_qty or 0)
            if detail_payload.remark is not None:
                item['remark'] = detail_payload.remark
        after_delivery['delivery_qty'] = round(
            sum(float(item.get('delivery_qty') or 0) for item in after_snapshot.get('details', [])),
            3,
        )
        return after_snapshot

    @classmethod
    async def _validate_delivery_modify_payload(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
        detail_list: list[PurchaseSupplierDeliveryDetail],
        payload: PurchaseSupplierDeliveryModifySubmitModel,
    ) -> tuple[dict, dict]:
        if len(payload.detail_list or []) != len(detail_list):
            raise ValueError('修改发货单必须提交完整明细')
        detail_map = {int(detail.id): detail for detail in detail_list if detail.id is not None}
        order_detail_ids = set()
        for item in payload.detail_list:
            detail = detail_map.get(int(item.id))
            if detail is None:
                raise ValueError('发货明细不属于当前发货单')
            if float(item.delivery_qty or 0) < 0:
                raise ValueError('修改后发货数量不能小于 0')
            if detail.purchase_order_detail_id is None:
                raise ValueError('发货明细缺少采购订单明细，不能修改')
            order_detail_ids.add(int(detail.purchase_order_detail_id))

        order_detail_map = {}
        if order_detail_ids:
            rows = (
                await db.execute(
                    select(PurchaseOrderDetail.id, PurchaseOrderDetail.quantity).where(
                        PurchaseOrderDetail.id.in_(sorted(order_detail_ids))
                    )
                )
            ).mappings().all()
            order_detail_map = {int(row.get('id')): float(row.get('quantity') or 0) for row in rows}

        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            order_quantity = float(order_detail_map.get(order_detail_id, 0))
            delivered_qty = await cls._get_delivered_quantity(db, order_detail_id, exclude_delivery_id=int(delivery.id))
            direct_occupied_qty = 0.0
            if cls._clean_text(getattr(delivery, 'receive_mode', None)) != cls.DIRECT_TO_OUTSOURCE:
                direct_occupied_qty = float(
                    await db.scalar(
                        select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                        .select_from(PurchaseDirectDelivery)
                        .where(
                            PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                            PurchaseDirectDelivery.status != cls.CANCELLED,
                            func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                        )
                    )
                    or 0
                )
            available_qty = max(order_quantity - delivered_qty - direct_occupied_qty, 0)
            if float(item.delivery_qty or 0) > available_qty:
                material_name = detail.material_name or detail.material_no or detail.id
                raise ValueError(f'物料[{material_name}]修改后发货数量不能超过剩余可发数量 {available_qty:g}')

        before_snapshot = cls._serialize_delivery_snapshot(delivery, detail_list)
        after_snapshot = cls._build_after_snapshot(delivery, detail_list, payload)
        if before_snapshot == after_snapshot:
            raise ValueError('未修改任何发货单内容')
        return before_snapshot, after_snapshot

    @classmethod
    def _build_modify_exception_remark(cls, delivery: PurchaseSupplierDelivery, before_snapshot: dict, after_snapshot: dict, reason: str) -> str:
        changed_lines = []
        before_map = {int(item.get('id') or 0): item for item in before_snapshot.get('details', [])}
        for item in after_snapshot.get('details', []):
            detail_id = int(item.get('id') or 0)
            before_item = before_map.get(detail_id, {})
            before_qty = float(before_item.get('delivery_qty') or 0)
            after_qty = float(item.get('delivery_qty') or 0)
            if before_qty != after_qty:
                changed_lines.append(f'明细{detail_id}: {before_qty:g}→{after_qty:g}')
        summary = '；'.join(changed_lines) if changed_lines else '主信息变更'
        return f'仓库发起发货单修改，原因：{reason}；变更：{summary}'

    @classmethod
    async def create_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryModifySubmitModel,
        user_id: int | None,
        user_name: str | None,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        delivery = await cls.assert_delivery_modifiable(db, delivery_id)
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if not detail_list:
            raise ValueError('发货单缺少明细，不能修改')
        reason = cls._clean_text(payload.change_reason)
        if not reason:
            raise ValueError('修改发货单必须填写修改原因')
        before_snapshot, after_snapshot = await cls._validate_delivery_modify_payload(db, delivery, detail_list, payload)
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.add(
            db,
            {
                'request_no': await cls.generate_modify_request_no(db),
                'delivery_id': delivery_id,
                'delivery_no': delivery.delivery_no,
                'partner_id': delivery.partner_id,
                'partner_name': delivery.partner_name,
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': reason,
                'status': cls.MODIFY_PENDING,
                'requested_by': user_id,
                'requested_by_name': user_name,
                'requested_at': datetime.now(),
                'created_at': datetime.now(),
                'is_deleted': 0,
            },
        )
        first_detail = detail_list[0]
        exception_row = await PurchaseSupplierDeliveryExceptionDao.add(
            db,
            PurchaseSupplierDeliveryExceptionModel(
                delivery_id=delivery_id,
                delivery_detail_id=int(first_detail.id),
                purchase_order_id=getattr(first_detail, 'purchase_order_id', None),
                purchase_order_no=getattr(first_detail, 'purchase_order_no', None),
                purchase_order_detail_id=getattr(first_detail, 'purchase_order_detail_id', None),
                partner_id=getattr(delivery, 'partner_id', None),
                partner_name=getattr(delivery, 'partner_name', None),
                material_id=getattr(first_detail, 'material_id', None),
                material_no=getattr(first_detail, 'material_no', None),
                material_name=getattr(first_detail, 'material_name', None) or '发货单修改',
                exception_qty=0,
                exception_type=cls.EXCEPTION_DELIVERY_MODIFY,
                remark=cls._build_modify_exception_remark(delivery, before_snapshot, after_snapshot, reason),
                process_status='created',
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': int(request_row.id),
                'exception_id': int(exception_row.id),
                'updated_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'modify_confirm_status': cls.MODIFY_PENDING,
                'pending_modify_request_id': int(request_row.id),
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()
        updated_request = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, int(request_row.id))
        return cls._model_from_modify_request(updated_request or request_row)

    @classmethod
    async def get_supplier_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权访问该发货单修改申请')
        return cls._model_from_modify_request(request_row)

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
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权确认该发货单修改申请')
        if getattr(request_row, 'status', None) != cls.MODIFY_PENDING:
            raise ValueError('该发货单修改申请已处理')
        delivery_id = int(request_row.delivery_id)
        delivery = await cls.assert_delivery_editable(db, delivery_id, partner_id, allow_pending_modify=True)
        after_snapshot = cls._loads_modify_payload(request_row.after_payload)
        before_snapshot = cls._loads_modify_payload(request_row.before_payload)
        after_delivery = after_snapshot.get('delivery', {})
        after_details = after_snapshot.get('details', [])
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'logistics_no': after_delivery.get('logistics_no'),
                'delivery_time': cls._parse_snapshot_datetime(after_delivery.get('delivery_time')),
                'expected_arrival_time': cls._parse_snapshot_datetime(after_delivery.get('expected_arrival_time')),
                'receive_site_id': after_delivery.get('receive_site_id'),
                'receive_site_name': after_delivery.get('receive_site_name'),
                'receive_site_type': after_delivery.get('receive_site_type'),
                'receiver_partner_id': after_delivery.get('receiver_partner_id'),
                'receiver_partner_name': after_delivery.get('receiver_partner_name'),
                'receiver_address': after_delivery.get('receiver_address'),
                'remark': after_delivery.get('remark'),
                'delivery_qty': float(after_delivery.get('delivery_qty') or 0),
                'modify_confirm_status': cls.MODIFY_NONE,
                'pending_modify_request_id': None,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        for item in after_details:
            await PurchaseSupplierDeliveryDetailDao.edit(
                db,
                {
                    'id': int(item.get('id')),
                    'delivery_qty': float(item.get('delivery_qty') or 0),
                    'remark': item.get('remark'),
                    'updated_at': datetime.now(),
                },
            )
        await cls.sync_delivery_tracking(db, {delivery_id})
        await PurchaseSupplierDeliveryChangeLogDao.add(
            db,
            {
                'delivery_id': delivery_id,
                'delivery_no': request_row.delivery_no,
                'change_type': cls._resolve_delivery_change_type(before_snapshot, after_snapshot),
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': request_row.change_reason,
                'changed_by': user_id,
                'changed_by_name': user_name,
                'changed_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': request_id,
                'status': cls.MODIFY_CONFIRMED,
                'supplier_remark': cls._clean_text(payload.supplier_remark) or None,
                'confirmed_by': user_id,
                'confirmed_by_name': user_name,
                'confirmed_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )
        if getattr(request_row, 'exception_id', None):
            await PurchaseSupplierDeliveryExceptionDao.edit(
                db,
                {
                    'id': int(request_row.exception_id),
                    'process_status': 'closed',
                    'process_remark': '供应商已确认发货单修改',
                    'updated_by': user_id,
                    'updated_at': datetime.now(),
                },
            )
        await db.commit()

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
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权驳回该发货单修改申请')
        if getattr(request_row, 'status', None) != cls.MODIFY_PENDING:
            raise ValueError('该发货单修改申请已处理')
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': request_id,
                'status': cls.MODIFY_REJECTED,
                'supplier_remark': cls._clean_text(payload.supplier_remark) or None,
                'confirmed_by': user_id,
                'confirmed_by_name': user_name,
                'confirmed_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': int(request_row.delivery_id),
                'modify_confirm_status': cls.MODIFY_NONE,
                'pending_modify_request_id': None,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        if getattr(request_row, 'exception_id', None):
            await PurchaseSupplierDeliveryExceptionDao.edit(
                db,
                {
                    'id': int(request_row.exception_id),
                    'process_status': 'closed',
                    'process_remark': '供应商已驳回发货单修改',
                    'updated_by': user_id,
                    'updated_at': datetime.now(),
                },
            )
        await db.commit()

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
        delivery = await cls.assert_delivery_editable(db, delivery_id, partner_id)
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if len(payload.detail_list or []) != len(detail_list):
            raise ValueError('鍙戣揣鍗曟槑缁嗕笉鍏佽鏂板鎴栧垹闄?')
        detail_map = {int(detail.id): detail for detail in detail_list if detail.id is not None}
        updated_details: list[PurchaseSupplierDeliveryDetail] = []
        order_detail_ids = set()
        for item in payload.detail_list:
            detail = detail_map.get(int(item.id))
            if detail is None:
                raise ValueError('鍙戣揣鍗曟槑缁嗕笉灞炰簬褰撳墠鍙戣揣鍗?')
            if float(item.delivery_qty or 0) <= 0:
                raise ValueError('鍙戣揣鏁伴噺蹇呴』澶т簬0')
            order_detail_ids.add(int(detail.purchase_order_detail_id or 0))
            updated_details.append(detail)

        if any(detail.purchase_order_detail_id is None for detail in updated_details):
            raise ValueError('鍙戣揣鏄庣粏缂哄皯閲囪喘璁㈠崟缁戝畾')

        order_detail_map = {}
        if order_detail_ids:
            order_detail_rows = (
                await db.execute(
                    select(
                        PurchaseOrderDetail.id,
                        PurchaseOrderDetail.quantity,
                    ).where(PurchaseOrderDetail.id.in_(sorted(order_detail_ids)))
                )
            ).mappings().all()
            order_detail_map = {
                int(row.get('id')): float(row.get('quantity') or 0)
                for row in order_detail_rows
                if row.get('id') is not None
            }

        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            order_quantity = float(order_detail_map.get(order_detail_id, 0))
            delivered_qty = await cls._get_delivered_quantity(db, order_detail_id, exclude_delivery_id=delivery_id)
            direct_occupied_qty = 0.0
            if cls._clean_text(getattr(delivery, 'receive_mode', None)) != cls.DIRECT_TO_OUTSOURCE:
                direct_occupied_qty = float(
                    await db.scalar(
                        select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                        .select_from(PurchaseDirectDelivery)
                        .where(
                            PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                            PurchaseDirectDelivery.status != cls.CANCELLED,
                            func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                        )
                    )
                    or 0
                )
            available_qty = max(order_quantity - delivered_qty - direct_occupied_qty, 0)
            if float(item.delivery_qty or 0) > available_qty:
                material_name = detail.material_name or detail.material_no or detail.id
                raise ValueError(f'鐗╂枡[{material_name}]淇敼鍚庣殑鍙戣揣鏁伴噺涓嶈兘瓒呰繃鍓╀綑鍙彂鏁伴噺 {available_qty:g}')

        before_snapshot = cls._serialize_delivery_snapshot(delivery, detail_list)
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'logistics_no': payload.logistics_no if payload.logistics_no is not None else delivery.logistics_no,
                'delivery_time': payload.delivery_time if payload.delivery_time is not None else delivery.delivery_time,
                'expected_arrival_time': (
                    payload.expected_arrival_time if payload.expected_arrival_time is not None else delivery.expected_arrival_time
                ),
                'receive_site_id': payload.receive_site_id if payload.receive_site_id is not None else delivery.receive_site_id,
                'receive_site_name': payload.receive_site_name if payload.receive_site_name is not None else delivery.receive_site_name,
                'receive_site_type': payload.receive_site_type if payload.receive_site_type is not None else delivery.receive_site_type,
                'receiver_partner_id': payload.receiver_partner_id if payload.receiver_partner_id is not None else delivery.receiver_partner_id,
                'receiver_partner_name': payload.receiver_partner_name if payload.receiver_partner_name is not None else delivery.receiver_partner_name,
                'receiver_address': payload.receiver_address if payload.receiver_address is not None else delivery.receiver_address,
                'remark': payload.remark if payload.remark is not None else delivery.remark,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            update_dict = {
                'id': int(detail.id),
                'delivery_qty': float(item.delivery_qty or 0),
                'remark': item.remark if item.remark is not None else detail.remark,
                'updated_at': datetime.now(),
            }
            await PurchaseSupplierDeliveryDetailDao.edit(db, update_dict)
        await cls.sync_delivery_tracking(db, {delivery_id})
        updated_delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        after_snapshot = cls._serialize_delivery_snapshot(updated_delivery or delivery, await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id))
        change_type = cls._resolve_delivery_change_type(before_snapshot, after_snapshot)
        await PurchaseSupplierDeliveryChangeLogDao.add(
            db,
            {
                'delivery_id': delivery_id,
                'delivery_no': delivery.delivery_no,
                'change_type': change_type,
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': cls._clean_text(payload.change_reason) or None,
                'changed_by': user_id,
                'changed_by_name': user_name,
                'changed_at': datetime.now(),
            },
        )
        await db.commit()
        return updated_delivery or delivery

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
    def _build_delivery_pending_snapshot(cls, delivery) -> dict[str, float]:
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

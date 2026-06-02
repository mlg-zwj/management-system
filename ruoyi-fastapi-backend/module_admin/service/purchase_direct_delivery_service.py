from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_delivery_plan_dao import PurchaseVirtualStockFlowDao
from module_admin.dao.purchase_direct_delivery_dao import (
    PurchaseDirectDeliveryConfirmDao,
    PurchaseDirectDeliveryDao,
)
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_delivery_plan_do import PurchaseVirtualStockFlow
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.purchase_direct_delivery_vo import (
    DeletePurchaseDirectDeliveryModel,
    PurchaseDirectDeliveryConfirmModel,
    PurchaseDirectDeliveryModel,
    PurchaseDirectDeliveryPageQueryModel,
    PurchaseDirectDeliveryShipModel,
    PurchaseDirectDeliveryVirtualOutboundModel,
)


class PurchaseDirectDeliveryService:
    """Direct material delivery from supplier to outsource processor."""

    SHIPPING = 'shipping'
    PROCESSOR_CONFIRMED = 'processor_confirmed'
    COMPANY_CONFIRMED = 'company_confirmed'
    CANCELLED = 'cancelled'
    SOURCE_PURCHASE_ORDER_DETAIL = 'purchase_order_detail'
    SOURCE_MATERIAL_STOCK = 'material_stock'
    VIRTUAL_PURCHASE_INBOUND = 'virtual_purchase_inbound'
    VIRTUAL_OUTSOURCE_OUTBOUND = 'virtual_outsource_outbound'
    _fallback_flow_sequences: dict[str, int] = {}

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _same_text(cls, left: str | None, right: str | None) -> bool:
        return cls._clean_text(left).upper() == cls._clean_text(right).upper()

    @staticmethod
    def _money(value) -> Decimal:
        return Decimal(str(value or 0)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    @staticmethod
    def _unit_price(value) -> Decimal:
        return Decimal(str(value or 0)).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)

    @classmethod
    async def _generate_flow_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'VSF{today}'
        max_no = None
        if hasattr(db, 'scalar'):
            max_no = await db.scalar(
                select(func.max(PurchaseVirtualStockFlow.flow_no)).where(PurchaseVirtualStockFlow.flow_no.like(f'{prefix}%'))
            )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        elif not max_no:
            cls._fallback_flow_sequences[prefix] = cls._fallback_flow_sequences.get(prefix, 0) + 1
            sequence = cls._fallback_flow_sequences[prefix]
        return f'{prefix}{sequence:04d}'

    @classmethod
    def _source_type(cls, direct_delivery) -> str:
        return cls._clean_text(getattr(direct_delivery, 'source_type', None)) or cls.SOURCE_PURCHASE_ORDER_DETAIL

    @classmethod
    async def _fill_receive_site_snapshot(
        cls,
        db: AsyncSession,
        direct_delivery: PurchaseDirectDeliveryModel,
    ) -> None:
        if direct_delivery.receive_site_id is not None and direct_delivery.receive_site_name:
            return
        receiver_name = direct_delivery.external_receiver_name or direct_delivery.outsource_processor_name
        receiver_address = direct_delivery.external_receiver_address
        if not receiver_name and not receiver_address:
            return

        receive_site_list = await ReceiveSiteDao.list_by_type_status(db, site_type='outsource', status='active')
        for site in receive_site_list:
            if cls._same_text(receiver_address, getattr(site, 'address', None)) or cls._same_text(
                receiver_name, getattr(site, 'site_name', None)
            ):
                direct_delivery.receive_site_id = int(site.id)
                direct_delivery.receive_site_name = site.site_name
                direct_delivery.receive_site_type = site.site_type
                direct_delivery.external_receiver_address = direct_delivery.external_receiver_address or site.address
                direct_delivery.external_receiver_name = direct_delivery.external_receiver_name or site.site_name
                return

    @classmethod
    async def _generate_delivery_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PDD{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseDirectDelivery.delivery_no)).where(PurchaseDirectDelivery.delivery_no.like(f'{prefix}%'))
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @staticmethod
    async def _get_warehouse_confirmed_qty(db: AsyncSession, order_detail_id: int) -> float:
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0))
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id == order_detail_id,
                    func.coalesce(MaterialInbound.status, 0) == 1,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @staticmethod
    async def _get_direct_confirmed_qty(
        db: AsyncSession, order_detail_id: int, exclude_delivery_id: int | None = None
    ) -> float:
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0)).where(
                    PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                    PurchaseDirectDelivery.status == PurchaseDirectDeliveryService.COMPANY_CONFIRMED,
                    PurchaseDirectDelivery.id != exclude_delivery_id if exclude_delivery_id is not None else True,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @staticmethod
    async def _get_direct_occupied_qty(
        db: AsyncSession, order_detail_id: int, exclude_delivery_id: int | None = None
    ) -> float:
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0)).where(
                    PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                    PurchaseDirectDelivery.status != PurchaseDirectDeliveryService.CANCELLED,
                    PurchaseDirectDelivery.id != exclude_delivery_id if exclude_delivery_id is not None else True,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @staticmethod
    async def _get_warehouse_occupied_qty(
        db: AsyncSession, order_detail_id: int, exclude_inbound_id: int | None = None
    ) -> float:
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0))
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(
                    MaterialInboundDetail.order_detail_id == order_detail_id,
                    MaterialInboundDetail.inbound_id != exclude_inbound_id if exclude_inbound_id is not None else True,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @classmethod
    async def _fill_order_snapshot(
        cls, db: AsyncSession, direct_delivery: PurchaseDirectDeliveryModel
    ) -> PurchaseOrderDetail:
        if direct_delivery.purchase_order_detail_id is None:
            raise ValueError('purchase_order_detail_id is required')
        direct_delivery.source_type = direct_delivery.source_type or cls.SOURCE_PURCHASE_ORDER_DETAIL
        if direct_delivery.source_type != cls.SOURCE_PURCHASE_ORDER_DETAIL:
            raise ValueError('Inventory source delivery is not supported by purchase order snapshot')
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db, int(direct_delivery.purchase_order_detail_id)
        )
        if not order_detail:
            raise ValueError('Purchase order detail does not exist')
        if order_detail.order_id is None:
            raise ValueError('Purchase order detail has no order header')

        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, int(order_detail.order_id))
        if not purchase_order:
            raise ValueError('Purchase order does not exist')
        if int(purchase_order.get('status') or 0) not in (1, 2, 3):
            raise ValueError('Only confirmed purchase orders can create direct delivery')
        direct_delivery.purchase_order_id = int(order_detail.order_id)
        direct_delivery.purchase_order_no = order_detail.order_no or purchase_order.get('order_no')
        direct_delivery.material_supplier_id = purchase_order.get('partner_id')
        direct_delivery.material_supplier_name = purchase_order.get('partner_name')
        direct_delivery.outsource_processor_id = direct_delivery.outsource_processor_id or purchase_order.get('receive_party_id')
        direct_delivery.outsource_processor_name = direct_delivery.outsource_processor_name or purchase_order.get(
            'receive_party_name'
        )

        if direct_delivery.outsource_processor_id is not None and not direct_delivery.outsource_processor_name:
            processor = await PartnerDao.get_partner_by_id(db, int(direct_delivery.outsource_processor_id))
            if processor:
                direct_delivery.outsource_processor_name = processor.partner_name

        direct_delivery.mold_id = order_detail.mold_id
        direct_delivery.mold_no = order_detail.mold_no
        direct_delivery.part_id = order_detail.part_id
        direct_delivery.part_name = order_detail.part_name
        direct_delivery.material_id = order_detail.material_id
        direct_delivery.material_no = order_detail.material_no
        direct_delivery.material_name = order_detail.material_name
        direct_delivery.specification = order_detail.specification
        direct_delivery.unit = order_detail.unit
        await cls._fill_receive_site_snapshot(db, direct_delivery)
        return order_detail

    @classmethod
    async def _validate_batch_delivery_qty(
        cls,
        db: AsyncSession,
        rows: list[PurchaseDirectDeliveryModel],
    ) -> None:
        aggregated_rows: dict[int, tuple[PurchaseOrderDetail, float]] = {}
        for row in rows:
            order_detail = await cls._fill_order_snapshot(db, row)
            order_detail_id = int(order_detail.id)
            delivery_qty = float(row.delivery_qty or 0)
            accumulated_qty = aggregated_rows.get(order_detail_id, (order_detail, 0.0))[1] + delivery_qty
            aggregated_rows[order_detail_id] = (order_detail, accumulated_qty)

        for order_detail, total_qty in aggregated_rows.values():
            await cls._validate_delivery_qty(db, order_detail, total_qty)

    @classmethod
    async def _validate_delivery_qty(
        cls,
        db: AsyncSession,
        order_detail: PurchaseOrderDetail,
        delivery_qty: float,
        exclude_delivery_id: int | None = None,
    ) -> None:
        if delivery_qty <= 0:
            raise ValueError('Delivery quantity must be greater than 0')
        order_detail_id = int(order_detail.id)
        order_quantity = float(order_detail.quantity or 0)
        warehouse_occupied = await cls._get_warehouse_occupied_qty(db, order_detail_id)
        direct_occupied = await cls._get_direct_occupied_qty(db, order_detail_id, exclude_delivery_id)
        available_qty = max(order_quantity - warehouse_occupied - direct_occupied, 0)
        if delivery_qty > available_qty:
            material_name = order_detail.material_name or order_detail.material_no or order_detail_id
            raise ValueError(f'Material [{material_name}] direct delivery quantity cannot exceed remaining {available_qty:g}')

    @classmethod
    async def _sync_purchase_order_tracking(cls, db: AsyncSession, order_detail_ids: set[int]) -> None:
        if not order_detail_ids:
            return

        order_ids: set[int] = set()
        request_detail_ids: set[int] = set()
        bom_ids: set[int] = set()
        for order_detail_id in order_detail_ids:
            order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
            if not order_detail:
                continue
            warehouse_confirmed = await cls._get_warehouse_confirmed_qty(db, order_detail_id)
            direct_confirmed = await cls._get_direct_confirmed_qty(db, order_detail_id)
            inbound_quantity = round(warehouse_confirmed + direct_confirmed, 3)
            ordered_quantity = float(order_detail.quantity or 0)
            if inbound_quantity <= 0:
                detail_status = 0
            elif inbound_quantity < ordered_quantity:
                detail_status = 1
            else:
                detail_status = 2

            await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
                db,
                {
                    'id': order_detail_id,
                    'inbound_quantity': inbound_quantity,
                    'status': detail_status,
                },
            )
            if order_detail.order_id is not None:
                order_ids.add(int(order_detail.order_id))
            if order_detail.request_detail_id is not None:
                request_detail_ids.add(int(order_detail.request_detail_id))
            if order_detail.bom_id is not None:
                bom_ids.add(int(order_detail.bom_id))

        for order_id in order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if not purchase_order or int(purchase_order.get('status') or 0) == 4:
                continue
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            detail_statuses = [int(detail.status or 0) for detail in detail_list]
            current_status = int(purchase_order.get('status') or 0)
            if all(status == 0 for status in detail_statuses):
                order_status = 1 if current_status in (1, 2, 3) else current_status
            elif all(status == 2 for status in detail_statuses):
                order_status = 3
            else:
                order_status = 2
            await PurchaseOrderDao.edit_purchase_order_dao(db, {'id': order_id, 'status': order_status})

        if request_detail_ids:
            from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService

            await PurchaseRequestDetailService.sync_tracking_for_request_details(db, request_detail_ids)
        if bom_ids:
            from module_admin.service.purchase_order_service import PurchaseOrderService

            await PurchaseOrderService._sync_bom_purchase_state(db, bom_ids)

    @classmethod
    async def get_purchase_direct_delivery_list_services(
        cls, db: AsyncSession, query_object: PurchaseDirectDeliveryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseDirectDeliveryModel]:
        return await PurchaseDirectDeliveryDao.get_list(db, query_object, is_page)

    @classmethod
    async def get_purchase_direct_delivery_detail_services(
        cls, db: AsyncSession, direct_delivery_id: int
    ) -> PurchaseDirectDelivery | None:
        return await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)

    @classmethod
    async def add_purchase_direct_delivery_services(
        cls, db: AsyncSession, direct_delivery: PurchaseDirectDeliveryModel
    ) -> None:
        order_detail = await cls._fill_order_snapshot(db, direct_delivery)
        delivery_qty = float(direct_delivery.delivery_qty or 0)
        await cls._validate_delivery_qty(db, order_detail, delivery_qty)
        direct_delivery.delivery_no = direct_delivery.delivery_no or await cls._generate_delivery_no(db)
        direct_delivery.delivery_qty = delivery_qty
        direct_delivery.processor_confirmed_qty = 0
        direct_delivery.company_confirmed_qty = 0
        direct_delivery.status = cls.SHIPPING
        direct_delivery.settlement_basis_flag = 0
        direct_delivery.exception_flag = direct_delivery.exception_flag or 0
        direct_delivery.is_deleted = 0
        direct_delivery.source_type = direct_delivery.source_type or cls.SOURCE_PURCHASE_ORDER_DETAIL
        await PurchaseDirectDeliveryDao.add(db, direct_delivery)
        await db.commit()

    @classmethod
    async def add_purchase_direct_delivery_batch_services(
        cls, db: AsyncSession, direct_deliveries: list[PurchaseDirectDeliveryModel]
    ) -> int:
        if not direct_deliveries:
            return 0

        await cls._validate_batch_delivery_qty(db, direct_deliveries)
        created_count = 0
        for direct_delivery in direct_deliveries:
            direct_delivery.delivery_no = direct_delivery.delivery_no or await cls._generate_delivery_no(db)
            direct_delivery.delivery_qty = float(direct_delivery.delivery_qty or 0)
            direct_delivery.processor_confirmed_qty = 0
            direct_delivery.company_confirmed_qty = 0
            direct_delivery.status = cls.SHIPPING
            direct_delivery.settlement_basis_flag = 0
            direct_delivery.exception_flag = direct_delivery.exception_flag or 0
            direct_delivery.is_deleted = 0
            direct_delivery.source_type = direct_delivery.source_type or cls.SOURCE_PURCHASE_ORDER_DETAIL
            await PurchaseDirectDeliveryDao.add(db, direct_delivery)
            created_count += 1

        await db.commit()
        return created_count

    @classmethod
    async def edit_purchase_direct_delivery_services(
        cls, db: AsyncSession, direct_delivery: PurchaseDirectDeliveryModel
    ) -> None:
        if direct_delivery.id is None:
            raise ValueError('id is required')
        original = await PurchaseDirectDeliveryDao.get_by_id(db, int(direct_delivery.id))
        if not original:
            raise ValueError('Direct delivery does not exist')
        if original.status != cls.SHIPPING:
            raise ValueError('Only shipping direct delivery can be edited')

        order_detail = await cls._fill_order_snapshot(db, direct_delivery)
        delivery_qty = float(direct_delivery.delivery_qty or original.delivery_qty or 0)
        await cls._validate_delivery_qty(db, order_detail, delivery_qty, int(original.id))
        direct_delivery_dict = direct_delivery.model_dump(exclude={'created_at', 'updated_at'}, exclude_none=True)
        direct_delivery_dict['delivery_qty'] = delivery_qty
        direct_delivery_dict['updated_at'] = datetime.now()
        await PurchaseDirectDeliveryDao.edit(db, direct_delivery_dict)
        await db.commit()

    @classmethod
    async def supplier_ship_services(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        ship_info: PurchaseDirectDeliveryShipModel,
        operator_id: int | None,
    ) -> None:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if direct_delivery.status not in (None, cls.SHIPPING):
            raise ValueError('Only shipping direct delivery can update supplier shipment')

        update_dict = {
            'id': direct_delivery_id,
            'logistics_no': ship_info.logistics_no,
            'remark': ship_info.remark,
            'supplier_delivery_time': datetime.now(),
            'updated_at': datetime.now(),
            'updated_by': operator_id,
            'status': cls.SHIPPING,
        }
        if ship_info.delivery_qty is not None:
            order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
                db, int(direct_delivery.purchase_order_detail_id)
            )
            if not order_detail:
                raise ValueError('Purchase order detail does not exist')
            delivery_qty = float(ship_info.delivery_qty or 0)
            await cls._validate_delivery_qty(db, order_detail, delivery_qty, direct_delivery_id)
            update_dict['delivery_qty'] = delivery_qty

        await PurchaseDirectDeliveryDao.edit(db, {key: value for key, value in update_dict.items() if value is not None})
        await db.commit()

    @classmethod
    async def processor_confirm_services(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        confirm_info: PurchaseDirectDeliveryConfirmModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if direct_delivery.status != cls.SHIPPING:
            raise ValueError('Only shipping direct delivery can be confirmed by processor')
        if direct_delivery.supplier_delivery_time is None:
            raise ValueError('Supplier shipment must be completed before processor confirmation')
        confirm_qty = float(confirm_info.confirm_qty or direct_delivery.delivery_qty or 0)
        if confirm_qty <= 0:
            raise ValueError('Confirm quantity must be greater than 0')
        delivery_qty = float(direct_delivery.delivery_qty or 0)
        if confirm_qty > delivery_qty:
            raise ValueError('Processor confirmed quantity cannot exceed delivery quantity')

        confirm_time = datetime.now()
        await PurchaseDirectDeliveryConfirmDao.add(
            db,
            {
                'direct_delivery_id': direct_delivery_id,
                'confirm_type': 'processor_receive',
                'confirm_qty': confirm_qty,
                'confirm_user_id': operator_id,
                'confirm_user': operator_name,
                'confirm_time': confirm_time,
                'exception_flag': confirm_info.exception_flag or 0,
                'exception_remark': confirm_info.exception_remark,
                'remark': confirm_info.remark,
                'created_at': confirm_time,
            },
        )
        await PurchaseDirectDeliveryDao.edit(
            db,
            {
                'id': direct_delivery_id,
                'processor_confirmed_qty': confirm_qty,
                'processor_confirm_time': confirm_time,
                'exception_flag': confirm_info.exception_flag or 0,
                'exception_remark': confirm_info.exception_remark,
                'remark': confirm_info.remark or direct_delivery.remark,
                'status': cls.PROCESSOR_CONFIRMED,
                'updated_at': confirm_time,
                'updated_by': operator_id,
            },
        )
        await db.commit()

    @classmethod
    async def company_confirm_services(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        confirm_info: PurchaseDirectDeliveryConfirmModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> None:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if direct_delivery.status != cls.PROCESSOR_CONFIRMED:
            raise ValueError('Only processor confirmed delivery can be confirmed by company')
        confirm_qty = float(confirm_info.confirm_qty or direct_delivery.processor_confirmed_qty or 0)
        if confirm_qty <= 0:
            raise ValueError('Confirm quantity must be greater than 0')
        processor_qty = float(direct_delivery.processor_confirmed_qty or 0)
        if confirm_qty > processor_qty:
            raise ValueError('Company confirmed quantity cannot exceed processor confirmed quantity')

        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db, int(direct_delivery.purchase_order_detail_id)
        )
        if not order_detail:
            raise ValueError('Purchase order detail does not exist')
        warehouse_confirmed = await cls._get_warehouse_confirmed_qty(db, int(order_detail.id))
        other_direct_confirmed = await cls._get_direct_confirmed_qty(db, int(order_detail.id), direct_delivery_id)
        order_qty = float(order_detail.quantity or 0)
        if warehouse_confirmed + other_direct_confirmed + confirm_qty > order_qty:
            available_qty = max(order_qty - warehouse_confirmed - other_direct_confirmed, 0)
            raise ValueError(f'Company confirmed quantity cannot exceed remaining {available_qty:g}')

        confirm_time = datetime.now()
        await PurchaseDirectDeliveryConfirmDao.add(
            db,
            {
                'direct_delivery_id': direct_delivery_id,
                'confirm_type': 'company_receive',
                'confirm_qty': confirm_qty,
                'confirm_user_id': operator_id,
                'confirm_user': operator_name,
                'confirm_time': confirm_time,
                'exception_flag': confirm_info.exception_flag or 0,
                'exception_remark': confirm_info.exception_remark,
                'remark': confirm_info.remark,
                'created_at': confirm_time,
            },
        )
        await PurchaseDirectDeliveryDao.edit(
            db,
            {
                'id': direct_delivery_id,
                'company_confirmed_qty': confirm_qty,
                'company_confirm_time': confirm_time,
                'settlement_basis_flag': 1,
                'exception_flag': confirm_info.exception_flag or 0,
                'exception_remark': confirm_info.exception_remark,
                'remark': confirm_info.remark or direct_delivery.remark,
                'status': cls.COMPANY_CONFIRMED,
                'updated_at': confirm_time,
                'updated_by': operator_id,
            },
        )
        await cls._sync_purchase_order_tracking(db, {int(order_detail.id)})
        await db.commit()

    @classmethod
    async def create_virtual_inbound_services(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        operator_id: int | None,
        operator_name: str | None,
    ) -> PurchaseVirtualStockFlow:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if cls._source_type(direct_delivery) == cls.SOURCE_MATERIAL_STOCK:
            raise ValueError('Inventory source delivery cannot create virtual inbound')
        if direct_delivery.status != cls.COMPANY_CONFIRMED:
            raise ValueError('Only company confirmed delivery can create virtual inbound')
        if float(direct_delivery.company_confirmed_qty or 0) <= 0:
            raise ValueError('Company confirmed quantity must be greater than 0')
        if direct_delivery.virtual_inbound_id is not None:
            raise ValueError('Virtual inbound has already been created')

        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(
            db, int(direct_delivery.purchase_order_detail_id)
        )
        if not order_detail:
            raise ValueError('Purchase order detail does not exist')
        quantity = Decimal(str(direct_delivery.company_confirmed_qty or 0)).quantize(Decimal('0.001'))
        unit_price = cls._unit_price(getattr(order_detail, 'unit_price', None))
        amount = cls._money(quantity * unit_price)
        flow = await PurchaseVirtualStockFlowDao.add(
            db,
            PurchaseVirtualStockFlow(
                flow_no=await cls._generate_flow_no(db),
                flow_type=cls.VIRTUAL_PURCHASE_INBOUND,
                delivery_plan_id=direct_delivery.id,
                purchase_order_id=direct_delivery.purchase_order_id,
                purchase_order_detail_id=direct_delivery.purchase_order_detail_id,
                supplier_id=direct_delivery.material_supplier_id,
                supplier_name=direct_delivery.material_supplier_name,
                processor_id=direct_delivery.outsource_processor_id,
                processor_name=direct_delivery.outsource_processor_name or direct_delivery.external_receiver_name,
                material_id=direct_delivery.material_id,
                material_no=direct_delivery.material_no,
                material_name=direct_delivery.material_name,
                specification=direct_delivery.specification,
                unit=direct_delivery.unit,
                quantity=quantity,
                unit_price=unit_price,
                amount=amount,
                source_flow_id=None,
                status='created',
                remark='purchase direct delivery virtual inbound',
                created_by=operator_id,
                created_by_name=operator_name,
                created_at=datetime.now(),
            ),
        )
        await PurchaseDirectDeliveryDao.edit(
            db,
            {
                'id': direct_delivery_id,
                'virtual_inbound_id': flow.id,
                'inbound_unit_price': unit_price,
                'inbound_amount': amount,
                'updated_at': datetime.now(),
                'updated_by': operator_id,
            },
        )
        await db.commit()
        return flow

    @classmethod
    async def create_virtual_outbound_services(
        cls,
        db: AsyncSession,
        direct_delivery_id: int,
        payload: PurchaseDirectDeliveryVirtualOutboundModel,
        operator_id: int | None,
        operator_name: str | None,
    ) -> PurchaseVirtualStockFlow:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if cls._source_type(direct_delivery) == cls.SOURCE_MATERIAL_STOCK:
            raise ValueError('Inventory source delivery cannot create virtual outbound')
        if direct_delivery.virtual_inbound_id is None:
            raise ValueError('Virtual inbound must be created before virtual outbound')
        if direct_delivery.virtual_outbound_id is not None:
            raise ValueError('Virtual outbound has already been created')

        quantity = Decimal(str(direct_delivery.company_confirmed_qty or 0)).quantize(Decimal('0.001'))
        unit_price = cls._unit_price(payload.outbound_unit_price if payload.outbound_unit_price is not None else direct_delivery.inbound_unit_price)
        amount = cls._money(quantity * unit_price)
        inbound_amount = cls._money(direct_delivery.inbound_amount)
        flow = await PurchaseVirtualStockFlowDao.add(
            db,
            PurchaseVirtualStockFlow(
                flow_no=await cls._generate_flow_no(db),
                flow_type=cls.VIRTUAL_OUTSOURCE_OUTBOUND,
                delivery_plan_id=direct_delivery.id,
                purchase_order_id=direct_delivery.purchase_order_id,
                purchase_order_detail_id=direct_delivery.purchase_order_detail_id,
                supplier_id=direct_delivery.material_supplier_id,
                supplier_name=direct_delivery.material_supplier_name,
                processor_id=direct_delivery.outsource_processor_id,
                processor_name=direct_delivery.outsource_processor_name or direct_delivery.external_receiver_name,
                material_id=direct_delivery.material_id,
                material_no=direct_delivery.material_no,
                material_name=direct_delivery.material_name,
                specification=direct_delivery.specification,
                unit=direct_delivery.unit,
                quantity=quantity,
                unit_price=unit_price,
                amount=amount,
                source_flow_id=direct_delivery.virtual_inbound_id,
                status='created',
                remark=payload.remark or 'purchase direct delivery virtual outbound',
                created_by=operator_id,
                created_by_name=operator_name,
                created_at=datetime.now(),
            ),
        )
        await PurchaseDirectDeliveryDao.edit(
            db,
            {
                'id': direct_delivery_id,
                'virtual_outbound_id': flow.id,
                'outbound_unit_price': unit_price,
                'outbound_amount': amount,
                'price_diff_amount': cls._money(amount - inbound_amount),
                'updated_at': datetime.now(),
                'updated_by': operator_id,
            },
        )
        await db.commit()
        return flow

    @classmethod
    async def cancel_purchase_direct_delivery_services(
        cls, db: AsyncSession, direct_delivery_id: int, operator_id: int | None
    ) -> None:
        direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
        if not direct_delivery:
            raise ValueError('Direct delivery does not exist')
        if direct_delivery.status == cls.COMPANY_CONFIRMED:
            raise ValueError('Company confirmed direct delivery cannot be cancelled')
        await PurchaseDirectDeliveryDao.edit(
            db,
            {
                'id': direct_delivery_id,
                'status': cls.CANCELLED,
                'updated_at': datetime.now(),
                'updated_by': operator_id,
            },
        )
        await cls._sync_purchase_order_tracking(db, {int(direct_delivery.purchase_order_detail_id)})
        await db.commit()

    @classmethod
    async def delete_purchase_direct_delivery_services(
        cls, db: AsyncSession, delete_direct_delivery: DeletePurchaseDirectDeliveryModel
    ) -> None:
        direct_delivery_ids = [int(item) for item in delete_direct_delivery.ids.split(',') if item]
        for direct_delivery_id in direct_delivery_ids:
            direct_delivery = await PurchaseDirectDeliveryDao.get_by_id(db, direct_delivery_id)
            if direct_delivery and direct_delivery.status == cls.COMPANY_CONFIRMED:
                raise ValueError('Company confirmed direct delivery cannot be deleted')
        await PurchaseDirectDeliveryDao.delete(db, direct_delivery_ids)
        await db.commit()

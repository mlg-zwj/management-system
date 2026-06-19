from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    SupplierDeliveryAvailableDestinationModel,
    SupplierDeliveryAvailableDetailModel,
    SupplierDeliveryAvailableDetailQueryModel,
)
from module_admin.service.purchase_delivery_plan_service import PurchaseDeliveryPlanService
from module_admin.service.purchase_order_service import PurchaseOrderService


class PurchaseSupplierDeliveryAvailabilityService:
    COMPANY_WAREHOUSE = 'company_warehouse'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
    CANCELLED = 'cancelled'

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
    def _delivery_service(delivery_service=None):
        if delivery_service is not None:
            return delivery_service
        from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

        return PurchaseSupplierDeliveryService

    @classmethod
    async def get_supplier_available_delivery_plan_services(cls, db, partner_id: int, query):
        return await PurchaseDeliveryPlanService.get_supplier_available_plan_list_services(db, partner_id, query)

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
        delivery_service=None,
    ) -> list[PurchaseDirectDelivery]:
        service = cls._delivery_service(delivery_service)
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
        shipped_qty_map = await service._get_direct_supplier_delivery_qty_map(db, [int(row.id) for row in rows])
        order_detail_ids = list({int(row.purchase_order_detail_id) for row in rows if row.purchase_order_detail_id is not None})
        supply_metric_map = await service._get_supply_metric_map_by_order_detail_ids(db, order_detail_ids) if order_detail_ids else {}
        result = []
        for row in rows:
            direct_remaining = round(float(row.delivery_qty or 0) - shipped_qty_map.get(int(row.id), 0.0), 3)
            if direct_remaining <= 0:
                continue
            od_id = int(row.purchase_order_detail_id) if row.purchase_order_detail_id else None
            if od_id is not None:
                metrics = supply_metric_map.get(od_id, {})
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
        *,
        delivery_service=None,
    ) -> list[dict]:
        detail_rows = await cls.get_supplier_available_delivery_detail_services(
            db,
            partner_id,
            query,
            delivery_service=delivery_service,
        )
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
        *,
        delivery_service=None,
    ) -> list[dict]:
        service = cls._delivery_service(delivery_service)
        limit = cls._normalize_limit(query.limit, 500, 2000)
        keyword = cls._clean_text(query.q).lower()
        order_id_filter = int(query.order_id) if query.order_id is not None else None
        requested_destination_key = cls._clean_text(query.destination_key)
        receive_mode, receive_site_id = cls._parse_destination_filter(query)
        include_factory = receive_mode in (None, cls.COMPANY_WAREHOUSE)
        include_direct = receive_mode in (None, cls.DIRECT_TO_OUTSOURCE)
        factory_destination = await service._get_default_factory_destination(db)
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
                supply_metric_map = await service._get_supply_metric_map_by_order_detail_ids(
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
            direct_rows = await service._get_available_direct_delivery_rows(db, partner_id, receive_site_id=receive_site_id)
            shipped_qty_map = await service._get_direct_supplier_delivery_qty_map(db, [int(row.id) for row in direct_rows])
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

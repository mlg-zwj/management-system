from sqlalchemy import and_, case, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail


class PurchaseOrderExecutionMetricsQueryService:
    """采购订单执行指标只读聚合查询。"""

    @staticmethod
    def _to_float(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    async def load_order_execution_snapshot_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, float]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}

        snapshot_map: dict[int, dict[str, float]] = {
            order_id: {
                'ordered_quantity': 0,
                'delivery_quantity': 0,
                'arrival_confirmed_quantity': 0,
                'inbound_quantity': 0,
                'factory_delivery_quantity': 0,
                'factory_arrival_quantity': 0,
                'factory_inbound_quantity': 0,
                'outsource_delivery_quantity': 0,
                'outsource_processor_quantity': 0,
                'outsource_company_quantity': 0,
                'return_quantity': 0,
            }
            for order_id in normalized_order_ids
        }

        order_detail_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.order_id.label('order_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                )
                .where(PurchaseOrderDetail.order_id.in_(normalized_order_ids))
                .group_by(PurchaseOrderDetail.order_id)
            )
        ).mappings().all()
        for row in order_detail_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['ordered_quantity'] = cls._to_float(row.get('ordered_quantity'))

        delivery_mode = func.coalesce(
            PurchaseSupplierDeliveryDetail.receive_mode,
            PurchaseSupplierDelivery.receive_mode,
            'company_warehouse',
        )
        supplier_delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.purchase_order_id.label('order_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'company_warehouse', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_delivery_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    delivery_mode == 'company_warehouse',
                                    PurchaseSupplierDeliveryDetail.arrival_confirmed_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('factory_arrival_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (delivery_mode == 'direct_to_outsource', PurchaseSupplierDeliveryDetail.delivery_qty),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('outsource_delivery_quantity'),
                    func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.return_qty, 0)), 0).label(
                        'return_quantity'
                    ),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_id.in_(normalized_order_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    PurchaseSupplierDelivery.status != 'cancelled',
                )
                .group_by(PurchaseSupplierDeliveryDetail.purchase_order_id)
            )
        ).mappings().all()
        for row in supplier_delivery_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                has_split_delivery = any(
                    row.get(key) is not None
                    for key in ('factory_delivery_quantity', 'factory_arrival_quantity', 'outsource_delivery_quantity')
                )
                snapshot_map[order_id]['factory_delivery_quantity'] += cls._to_float(
                    row.get('factory_delivery_quantity') if has_split_delivery else row.get('delivery_quantity')
                )
                snapshot_map[order_id]['return_quantity'] += cls._to_float(row.get('return_quantity'))
                snapshot_map[order_id]['factory_arrival_quantity'] += cls._to_float(
                    row.get('factory_arrival_quantity') if has_split_delivery else row.get('arrival_confirmed_quantity')
                )
                snapshot_map[order_id]['outsource_delivery_quantity'] += cls._to_float(
                    row.get('outsource_delivery_quantity')
                )

        direct_supplier_delivery_exists = exists().where(
            and_(
                PurchaseSupplierDeliveryDetail.source_direct_delivery_id == PurchaseDirectDelivery.id,
                PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id,
                func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                PurchaseSupplierDelivery.status != 'cancelled',
            )
        )
        direct_delivery_rows = (
            await db.execute(
                select(
                    PurchaseDirectDelivery.purchase_order_id.label('order_id'),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    and_(
                                        PurchaseDirectDelivery.supplier_delivery_time.isnot(None),
                                        ~direct_supplier_delivery_exists,
                                    ),
                                    PurchaseDirectDelivery.delivery_qty,
                                ),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('delivery_quantity'),
                    func.coalesce(func.sum(PurchaseDirectDelivery.processor_confirmed_qty), 0).label(
                        'arrival_confirmed_quantity'
                    ),
                    func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0).label(
                        'direct_inbound_quantity'
                    ),
                )
                .where(
                    PurchaseDirectDelivery.purchase_order_id.in_(normalized_order_ids),
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    PurchaseDirectDelivery.status != 'cancelled',
                )
                .group_by(PurchaseDirectDelivery.purchase_order_id)
            )
        ).mappings().all()
        for row in direct_delivery_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['outsource_delivery_quantity'] += cls._to_float(row.get('delivery_quantity'))
                snapshot_map[order_id]['outsource_processor_quantity'] += cls._to_float(
                    row.get('arrival_confirmed_quantity')
                )
                snapshot_map[order_id]['outsource_company_quantity'] += cls._to_float(row.get('direct_inbound_quantity'))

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
        inbound_rows = (
            await db.execute(
                select(
                    MaterialInboundDetail.order_id.label('order_id'),
                    (
                        func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                        - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                    ).label('inbound_quantity'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .outerjoin(
                    return_summary_subquery,
                    return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                )
                .where(
                    MaterialInboundDetail.order_id.in_(normalized_order_ids),
                    func.coalesce(MaterialInbound.status, 0) == 1,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
                .group_by(MaterialInboundDetail.order_id)
            )
        ).mappings().all()
        for row in inbound_rows:
            order_id = int(row.get('order_id') or 0)
            if order_id in snapshot_map:
                snapshot_map[order_id]['factory_inbound_quantity'] += cls._to_float(row.get('inbound_quantity'))

        for metrics in snapshot_map.values():
            return_quantity = cls._to_float(metrics.get('return_quantity'))
            metrics['factory_delivery_quantity'] = cls._to_float(metrics.get('factory_delivery_quantity'))
            metrics['factory_delivery_quantity'] = cls._to_float(max(metrics['factory_delivery_quantity'] - return_quantity, 0))
            metrics['factory_arrival_quantity'] = cls._to_float(metrics.get('factory_arrival_quantity'))
            metrics['factory_inbound_quantity'] = cls._to_float(metrics.get('factory_inbound_quantity'))
            metrics['outsource_delivery_quantity'] = cls._to_float(metrics.get('outsource_delivery_quantity'))
            metrics['outsource_processor_quantity'] = cls._to_float(metrics.get('outsource_processor_quantity'))
            metrics['outsource_company_quantity'] = cls._to_float(metrics.get('outsource_company_quantity'))
            metrics['delivery_quantity'] = cls._to_float(
                metrics['factory_delivery_quantity'] + metrics['outsource_delivery_quantity']
            )
            metrics['arrival_confirmed_quantity'] = cls._to_float(
                metrics['factory_arrival_quantity'] + metrics['outsource_processor_quantity']
            )
            metrics['inbound_quantity'] = cls._to_float(
                metrics['factory_inbound_quantity'] + metrics['outsource_company_quantity']
            )

        return snapshot_map

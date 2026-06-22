from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)


class PurchaseSupplierDeliveryQuantityService:
    """供应商发货数量、退回数量和占用数量口径。"""

    CANCELLED = 'cancelled'

    @classmethod
    async def get_supply_metric_map_by_order_detail_ids(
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
    async def get_direct_supplier_delivery_qty_map(cls, db: AsyncSession, direct_delivery_ids: list[int]) -> dict[int, float]:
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
    async def get_delivered_quantity(
        cls,
        db: AsyncSession,
        order_detail_id: int,
        exclude_delivery_id: int | None = None,
    ) -> float:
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

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery


class PurchaseRequestExecutionSnapshotService:
    """采购申请执行进度只读快照查询。"""

    DEFAULT_SNAPSHOT = {
        'split_group_count': 0,
        'purchase_order_count': 0,
        'accepted_order_count': 0,
        'delivery_count': 0,
        'arrival_count': 0,
        'inbound_count': 0,
        'ordered_quantity': 0,
        'inbound_quantity': 0,
    }

    @classmethod
    def empty_snapshot(cls) -> dict[str, int | float]:
        return dict(cls.DEFAULT_SNAPSHOT)

    @classmethod
    async def load_request_execution_snapshot_map(
        cls, db: AsyncSession, request_ids: list[int]
    ) -> dict[int, dict[str, int | float]]:
        normalized_ids = [int(item) for item in request_ids if item is not None]
        if not normalized_ids:
            return {}

        snapshot_map: dict[int, dict[str, int | float]] = {
            request_id: cls.empty_snapshot()
            for request_id in normalized_ids
        }

        split_rows = (
            await db.execute(
                select(
                    PurchaseRequestSplitGroup.request_id.label('request_id'),
                    func.count(PurchaseRequestSplitGroup.id).label('split_group_count'),
                )
                .where(
                    PurchaseRequestSplitGroup.request_id.in_(normalized_ids),
                    or_(PurchaseRequestSplitGroup.is_deleted.is_(None), PurchaseRequestSplitGroup.is_deleted == 0),
                )
                .group_by(PurchaseRequestSplitGroup.request_id)
            )
        ).mappings().all()
        for row in split_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['split_group_count'] = int(row.get('split_group_count') or 0)

        order_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(PurchaseOrder.id).label('purchase_order_count'),
                    func.sum(case((PurchaseOrder.supplier_confirm_status == 1, 1), else_=0)).label(
                        'accepted_order_count'
                    ),
                )
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in order_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['purchase_order_count'] = int(row.get('purchase_order_count') or 0)
            snapshot_map[int(request_id)]['accepted_order_count'] = int(row.get('accepted_order_count') or 0)

        delivery_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(PurchaseSupplierDelivery.id)).label('delivery_count'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in delivery_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['delivery_count'] = int(row.get('delivery_count') or 0)

        arrival_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(PurchaseSupplierDelivery.id)).label('arrival_count'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                    or_(
                        PurchaseSupplierDelivery.arrival_status.in_(
                            ['partial_arrival_confirmed', 'arrival_confirmed']
                        ),
                        PurchaseSupplierDelivery.status.in_(['partial_received', 'received']),
                    ),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in arrival_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['arrival_count'] = int(row.get('arrival_count') or 0)

        inbound_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.count(func.distinct(MaterialInbound.id)).label('inbound_count'),
                )
                .select_from(MaterialInbound)
                .join(PurchaseOrder, PurchaseOrder.id == MaterialInbound.order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    or_(MaterialInbound.is_deleted.is_(None), MaterialInbound.is_deleted == 0),
                    MaterialInbound.status == 1,
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in inbound_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['inbound_count'] = int(row.get('inbound_count') or 0)

        quantity_rows = (
            await db.execute(
                select(
                    PurchaseOrder.request_id.label('request_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                    func.coalesce(func.sum(PurchaseOrderDetail.inbound_quantity), 0).label('inbound_quantity'),
                )
                .select_from(PurchaseOrderDetail)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                .where(
                    PurchaseOrder.request_id.in_(normalized_ids),
                    or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                )
                .group_by(PurchaseOrder.request_id)
            )
        ).mappings().all()
        for row in quantity_rows:
            request_id = row.get('request_id')
            if request_id is None:
                continue
            snapshot_map[int(request_id)]['ordered_quantity'] = float(row.get('ordered_quantity') or 0)
            snapshot_map[int(request_id)]['inbound_quantity'] = float(row.get('inbound_quantity') or 0)

        return snapshot_map

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryException,
)


class PurchaseWorkbenchOverviewSnapshotService:
    """采购工作台概览只读快照查询。"""

    @classmethod
    async def _load_order_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseOrder.id.label('order_id'),
                    PurchaseOrder.order_no.label('order_no'),
                    PurchaseOrder.status.label('status'),
                    PurchaseOrder.supplier_confirm_status.label('supplier_confirm_status'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                    PurchaseOrder.project_no.label('project_no'),
                    PurchaseOrder.contract_no.label('contract_no'),
                    PurchaseOrder.created_at.label('created_at'),
                    PurchaseOrder.expected_date.label('expected_date'),
                )
                .where(
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_delivery_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.status.label('status'),
                    PurchaseSupplierDelivery.purchase_order_id.label('purchase_order_id'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.created_at.label('created_at'),
                    PurchaseSupplierDelivery.delivery_time.label('delivery_time'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_inbound_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    MaterialInbound.id.label('inbound_id'),
                    MaterialInbound.inbound_no.label('inbound_no'),
                    MaterialInbound.status.label('status'),
                    MaterialInbound.created_at.label('created_at'),
                    MaterialInbound.inbound_date.label('inbound_date'),
                    MaterialInbound.order_no.label('order_no'),
                    MaterialInboundDetail.mold_id.label('mold_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(MaterialInboundDetail.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_exception_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                    PurchaseSupplierDeliveryException.created_at.label('created_at'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDeliveryException)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDeliveryException.purchase_order_id)
                .where(PurchaseOrder.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_mold_overview_rows(cls, db: AsyncSession, mold_ids: list[int]) -> list[dict]:
        normalized_ids = [int(item) for item in mold_ids if item is not None]
        if not normalized_ids:
            return []
        rows = (
            await db.execute(
                select(
                    Mold.id.label('mold_id'),
                    Mold.mold_no.label('mold_no'),
                    Mold.project_no.label('project_no'),
                )
                .where(
                    Mold.is_deleted == 0,
                    Mold.id.in_(normalized_ids),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

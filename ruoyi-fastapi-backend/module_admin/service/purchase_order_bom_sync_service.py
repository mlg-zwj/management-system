from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.bom_dao import BomDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest


class PurchaseOrderBomSyncService:
    """采购订单关联 BOM 的采购状态同步。"""

    @classmethod
    async def sync_bom_purchase_state(cls, db: AsyncSession, bom_ids: set[int]) -> None:
        for bom_id in bom_ids:
            bom = await BomDao.get_bom_by_id(db, bom_id)
            if not bom:
                continue

            requested_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )
                or 0
            )
            ordered_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(
                        PurchaseOrderDetail.bom_id == bom_id
                    )
                )
                or 0
            )
            warehouse_inbound_quantity = float(
                await db.scalar(
                    select(
                        func.coalesce(
                            func.sum(
                                func.coalesce(
                                    MaterialInboundDetail.qualified_quantity,
                                    MaterialInboundDetail.inbound_quantity,
                                    0,
                                )
                            ),
                            0,
                        )
                    ).where(MaterialInboundDetail.bom_id == bom_id)
                )
                or 0
            )
            direct_inbound_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .join(PurchaseOrderDetail, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
                    .where(
                        PurchaseOrderDetail.bom_id == bom_id,
                        PurchaseDirectDelivery.status == 'company_confirmed',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            inbound_quantity = round(warehouse_inbound_quantity + direct_inbound_quantity, 3)
            latest_purchase_id = await db.scalar(
                select(func.max(PurchaseOrderDetail.order_id)).where(PurchaseOrderDetail.bom_id == bom_id)
            )
            if latest_purchase_id is None:
                latest_purchase_id = await db.scalar(
                    select(func.max(PurchaseRequestDetail.request_id))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )

            bom.is_purchased = 1 if requested_quantity > 0 or ordered_quantity > 0 or inbound_quantity > 0 else 0
            bom.purchase_id = int(latest_purchase_id) if latest_purchase_id is not None else None

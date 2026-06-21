from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.service.procurement_agent_callback_payload_service import ProcurementAgentCallbackPayloadService


class ProcurementAgentCallbackResolutionService:
    """Resolve ERP entities referenced by Agent procurement callback payloads."""

    @classmethod
    async def resolve_partner(cls, db: AsyncSession, payload: dict[str, Any]) -> Partner | None:
        partner_id = ProcurementAgentCallbackPayloadService.as_int(
            ProcurementAgentCallbackPayloadService.value(payload, 'partnerId', 'supplierId', 'externalSupplierId')
        )
        supplier_code = ProcurementAgentCallbackPayloadService.text(
            ProcurementAgentCallbackPayloadService.value(payload, 'supplierCode', 'supplier_code', 'partnerCode')
        )
        conditions = []
        if partner_id:
            conditions.append(Partner.id == partner_id)
        if supplier_code:
            conditions.append(Partner.partner_code == supplier_code)
        if not conditions:
            return None
        result = await db.execute(select(Partner).where(or_(*conditions), Partner.is_deleted == 0).limit(1))
        return result.scalars().first()

    @classmethod
    async def resolve_order(cls, db: AsyncSession, payload: dict[str, Any]) -> PurchaseOrder | None:
        order_id = ProcurementAgentCallbackPayloadService.as_int(
            ProcurementAgentCallbackPayloadService.value(payload, 'orderId', 'purchaseOrderId', 'sourceId')
        )
        if order_id:
            order = await cls.get_order_by_id(db, order_id)
            if order is not None:
                return order

        source_nos = ProcurementAgentCallbackPayloadService.source_no_candidates(payload)
        if not source_nos:
            return None
        result = await db.execute(
            select(PurchaseOrder)
            .where(PurchaseOrder.order_no.in_(source_nos), PurchaseOrder.is_deleted == 0)
            .order_by(PurchaseOrder.id.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def resolve_group(
        cls,
        db: AsyncSession,
        payload: dict[str, Any],
        *,
        order: PurchaseOrder | None,
    ) -> PurchaseRequestSplitGroup | None:
        group_id = ProcurementAgentCallbackPayloadService.as_int(
            ProcurementAgentCallbackPayloadService.value(payload, 'groupId', 'splitGroupId')
        )
        if group_id:
            group = await cls.get_group_by_id(db, group_id)
            if group is not None:
                return group

        source_nos = ProcurementAgentCallbackPayloadService.source_no_candidates(payload)
        conditions = []
        if source_nos:
            conditions.append(PurchaseRequestSplitGroup.group_no.in_(source_nos))
        if order is not None:
            conditions.append(PurchaseRequestSplitGroup.order_id == int(order.id))
            conditions.append(PurchaseRequestSplitGroup.order_no == order.order_no)
        if not conditions:
            return None
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(or_(*conditions), PurchaseRequestSplitGroup.is_deleted == 0)
            .order_by(PurchaseRequestSplitGroup.id.desc())
            .limit(1)
        )
        return result.scalars().first()

    @staticmethod
    async def get_order_by_id(db: AsyncSession, order_id: int) -> PurchaseOrder | None:
        result = await db.execute(
            select(PurchaseOrder).where(PurchaseOrder.id == int(order_id), PurchaseOrder.is_deleted == 0).limit(1)
        )
        return result.scalars().first()

    @staticmethod
    async def get_group_by_id(db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup | None:
        result = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(PurchaseRequestSplitGroup.id == int(group_id), PurchaseRequestSplitGroup.is_deleted == 0)
            .limit(1)
        )
        return result.scalars().first()

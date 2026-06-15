"""委外 AI 只读：接单前项目流程状态 + 接单后工单菜单状态。"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustInvitation,
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustProject,
)
from module_entrust.service.entrust_order_display import display_order_status_label
from module_entrust.service.order_fulfillment_constants import EFFECTIVE_ORDER_STATUSES, ORDER_STATUS_OPEN
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService

FLOW_STATUS_LABELS = {
    'pending_decision': '待决策',
    'pending_inquiry': '待询价',
    'pending_quote': '待报价',
    'pending_order': '待下单',
    'pending_accept': '待接单',
}


class OutsourceProjectFlowStatusService:
    """Derive user-facing outsource flow status for AI read paths."""

    @classmethod
    async def resolve(
        cls,
        db: AsyncSession,
        project: EntrustProject,
    ) -> dict[str, Any]:
        project_status = str(project.status or '')
        if project_status in {'drafted', 'pending_decision'}:
            return cls._project_phase('pending_decision', project)

        orders = list(
            (
                await db.scalars(
                    select(EntrustOutsourceOrder)
                    .where(EntrustOutsourceOrder.project_id == int(project.id))
                    .order_by(EntrustOutsourceOrder.id.desc())
                )
            ).all()
        )
        effective_orders = [
            order for order in orders if str(order.status or '') in EFFECTIVE_ORDER_STATUSES
        ]

        pending_accept_orders = [
            order
            for order in effective_orders
            if str(order.status or '') == ORDER_STATUS_OPEN
            and str(order.stage or '') == 'pending_accept'
        ]
        if pending_accept_orders:
            order = pending_accept_orders[0]
            payload = cls._project_phase('pending_accept', project)
            payload.update(
                {
                    'orderNo': order.order_no,
                    'orderId': order.id,
                    'statusSource': 'entrust_outsource_orders',
                }
            )
            return payload

        accepted_orders = [
            order for order in effective_orders if str(order.stage or '') != 'pending_accept'
        ]
        if accepted_orders:
            order = accepted_orders[0]
            menu_status = await cls.order_menu_status_label(db, order)
            return {
                'phase': 'order',
                'flowStatus': str(order.stage or ''),
                'flowStatusLabel': menu_status,
                'statusSource': 'entrust_outsource_orders',
                'projectNo': project.project_no,
                'projectId': project.id,
                'orderNo': order.order_no,
                'orderId': order.id,
                'orderStage': str(order.stage or ''),
            }

        inquiries = list(
            (
                await db.scalars(
                    select(EntrustOutsourceRequest)
                    .where(EntrustOutsourceRequest.project_id == int(project.id))
                    .order_by(EntrustOutsourceRequest.id.desc())
                )
            ).all()
        )
        request_ids = [int(item.id) for item in inquiries if item.id is not None]
        invitations: list[EntrustInvitation] = []
        if request_ids:
            invitations = list(
                (
                    await db.scalars(
                        select(EntrustInvitation).where(
                            EntrustInvitation.request_id.in_(request_ids)
                        )
                    )
                ).all()
            )

        invitation_statuses = {str(item.status or '') for item in invitations}
        inquiry_statuses = {str(item.status or '') for item in inquiries}
        has_quoted_invitation = 'quoted' in invitation_statuses
        has_pending_quote = bool(invitation_statuses & {'sent', 'draft_quoted'})
        has_awarded = any(item.winning_quote_id for item in inquiries) or 'awarded' in inquiry_statuses
        has_sent_inquiry = bool(invitation_statuses) or bool(inquiry_statuses & {'sent', 'closed', 'awarded'})

        if has_awarded or has_quoted_invitation:
            return cls._project_phase('pending_order', project)
        if has_pending_quote or (has_sent_inquiry and not has_quoted_invitation):
            return cls._project_phase('pending_quote', project)
        if project_status in {'confirmed', 'in_progress'} or inquiries or invitations:
            return cls._project_phase('pending_inquiry', project)
        return cls._project_phase('pending_decision', project)

    @classmethod
    async def order_menu_status_label(
        cls,
        db: AsyncSession,
        order: EntrustOutsourceOrder,
    ) -> str:
        material_preparation = None
        if order.request_id:
            material_preparation = (
                await db.execute(
                    select(EntrustOutsourceRequest.material_preparation).where(
                        EntrustOutsourceRequest.id == int(order.request_id)
                    )
                )
            ).scalar_one_or_none()
        if material_preparation == 'supplier':
            material_supply_status = 'not_required'
        else:
            material_supply_status = await OrderFulfillmentService.calc_material_supply_ship_status(
                db,
                int(order.id),
            )
        return display_order_status_label(
            {
                'status': order.status,
                'stage': str(order.stage or ''),
                'material_preparation': material_preparation,
                'material_supply_status': material_supply_status,
            }
        )

    @classmethod
    def _project_phase(cls, flow_status: str, project: EntrustProject) -> dict[str, Any]:
        return {
            'phase': 'project',
            'flowStatus': flow_status,
            'flowStatusLabel': FLOW_STATUS_LABELS.get(flow_status, flow_status),
            'statusSource': 'entrust_projects',
            'projectNo': project.project_no,
            'projectId': project.id,
        }

"""供应商发货后的仓库到货确认 workflow 投影。"""

from __future__ import annotations

import logging
from typing import Any

from backend.app.platform.tasks.service import AgentTaskAccessContext
from backend.app.platform.workflows.schemas import (
    WorkflowInstanceCreate,
    WorkflowStepCreate,
)
from backend.app.platform.workflows.service import WorkflowService

WORKFLOW_KEY = "supplier_shipment_arrival"
WORKFLOW_VERSION = "2026-06-20"
SOURCE_BIZ_TYPE = "supplier_shipment"
ARRIVAL_STEP_KEY = "warehouse_arrival_confirm"
logger = logging.getLogger(__name__)


async def ensure_supplier_shipment_arrival_workflow(
    *,
    workflows: WorkflowService | None,
    order: dict[str, Any],
    shipment: dict[str, Any],
    supplier_partner_id: int | str | None,
) -> None:
    if workflows is None:
        return
    try:
        source_biz_id = supplier_shipment_source_id(order, shipment)
        access = _system_access()
        existing = await workflows.list_workflows(
            access=access,
            domain="procurement",
            workflow_key=WORKFLOW_KEY,
            source_biz_type=SOURCE_BIZ_TYPE,
            source_biz_id=source_biz_id,
            limit=1,
        )
        if existing:
            return
        await workflows.create_workflow(
            supplier_shipment_arrival_workflow_create(
                order=order,
                shipment=shipment,
                source_biz_id=source_biz_id,
                supplier_partner_id=supplier_partner_id,
            ),
            access=access,
        )
    except Exception:  # noqa: BLE001 - 主发货流程已成功，workflow 投影失败只记录日志。
        logger.exception("supplier_shipment_arrival_workflow_projection_failed")


def supplier_shipment_arrival_workflow_create(
    *,
    order: dict[str, Any],
    shipment: dict[str, Any],
    source_biz_id: str,
    supplier_partner_id: int | str | None,
) -> WorkflowInstanceCreate:
    shipment_payload = _payload(shipment)
    erp_result = _dict(shipment.get("erpResult"))
    order_no = _order_no(order)
    return WorkflowInstanceCreate(
        workflow_key=WORKFLOW_KEY,
        workflow_version=WORKFLOW_VERSION,
        domain="procurement",
        source_system="erp_supplier_delivery",
        source_biz_type=SOURCE_BIZ_TYPE,
        source_biz_id=source_biz_id,
        status="waiting_external",
        current_step_key=ARRIVAL_STEP_KEY,
        owner_role_key="supplier",
        owner_partner_id=_text(supplier_partner_id),
        correlation_id=f"{WORKFLOW_KEY}:{source_biz_id}",
        payload={
            "orderSupplierId": _text(order.get("id")),
            "purchaseOrderId": _text(order.get("purchaseOrderId")),
            "orderNo": order_no,
            "supplierCode": _text(order.get("supplierCode")),
            "supplierName": _text(order.get("supplierName")),
            "shipment": shipment_payload,
            "erpResult": erp_result,
        },
        steps=[
            WorkflowStepCreate(
                step_key=ARRIVAL_STEP_KEY,
                step_type="task",
                role_key="warehouse_user",
                status="waiting_external",
                input_payload={
                    "orderNo": order_no,
                    "orderSupplierId": _text(order.get("id")),
                    "shipment": shipment_payload,
                    "erpResult": erp_result,
                },
            )
        ],
    )


def supplier_shipment_source_id(order: dict[str, Any], shipment: dict[str, Any]) -> str:
    shipment_payload = _payload(shipment)
    shipment_no = _first_text(
        shipment_payload.get("deliveryNo"),
        shipment_payload.get("deliveryId"),
        shipment_payload.get("deliveryCode"),
        shipment_payload.get("logisticsNo"),
        shipment_payload.get("trackingNo"),
        shipment_payload.get("billNo"),
        shipment_payload.get("recordedAt"),
    )
    order_supplier_id = _text(order.get("id")) or "unknown-order-supplier"
    return f"{order_supplier_id}:{shipment_no or 'latest-shipment'}"


def _payload(shipment: dict[str, Any]) -> dict[str, Any]:
    payload = shipment.get("payload")
    return _dict(payload if payload is not None else shipment)


def _order_no(order: dict[str, Any]) -> str | None:
    payload = _dict(order.get("payload"))
    order_body = _dict(order.get("order"))
    return _first_text(payload.get("orderNo"), order_body.get("orderNo"))


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _first_text(*values: Any) -> str | None:
    for value in values:
        text = _text(value)
        if text:
            return text
    return None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _system_access() -> AgentTaskAccessContext:
    return AgentTaskAccessContext(is_admin=True, actor_role_key="system")

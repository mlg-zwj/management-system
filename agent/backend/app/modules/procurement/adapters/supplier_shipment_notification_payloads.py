"""供应商侧发货登记通知文案。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters.shipment_notification_utils import (
    delivery_no,
    order_no,
    shipment_details,
    shipment_quantity,
)


def supplier_shipment_message(
    assignment: dict[str, Any],
    shipment_payload: dict[str, Any],
    erp_result: dict[str, Any],
) -> str:
    details = shipment_details(shipment_payload)
    delivery_no_value = delivery_no(erp_result) or "ERP 发货单"
    return (
        f"已登记发货：{order_no(assignment)}，{delivery_no_value}，"
        f"{len(details)} 条明细，数量 {shipment_quantity(details):g}。等待仓库到货确认。"
    )

"""采购执行结果压缩与提示文案。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.app.modules.procurement.adapters.query_intent_utils import list_dicts

UTC = timezone.utc


def compact_procurement_result(result: dict[str, Any]) -> dict[str, Any]:
    orders = [
        {
            "orderId": order.get("orderId") or order.get("id"),
            "orderNo": order.get("orderNo") or order.get("purchaseOrderNo"),
            "supplierId": order.get("supplierId") or order.get("partnerId"),
            "supplierName": order.get("supplierName") or order.get("partnerName"),
        }
        for order in list_dicts(result.get("orders"))
    ]
    latest_order = orders[0] if orders else None
    return {
        "workflow": "procurement",
        "requestId": result.get("request_id"),
        "requestNo": result.get("request_no"),
        "orders": orders,
        "latestOrder": latest_order,
        "decisionGroupCount": len(list_dicts(result.get("decision_groups"))),
        "completed_at": datetime.now(UTC).isoformat(),
    }


def procurement_success_message(result: dict[str, Any]) -> str:
    request_no = result.get("requestNo") or "未返回"
    orders = list_dicts(result.get("orders"))
    order_numbers = [str(order.get("orderNo")) for order in orders if order.get("orderNo")]
    order_text = "、".join(order_numbers) if order_numbers else "未返回"
    return f"下单成功。采购申请号：{request_no}；采购订单号：{order_text}。"


def procurement_failure_message(exc: Exception) -> str:
    error = str(exc)
    status_code = getattr(exc, "status_code", None)
    backend_message = str(getattr(exc, "message", "") or "").strip()
    if "langgraph is required" in error or "No module named 'langgraph'" in error:
        return (
            "已识别为采购流程，但执行失败：运行环境未安装 langgraph。"
            "请安装依赖并重启后端。"
        )
    if status_code == 404 or "failed (404)" in error or "Not Found" in error:
        return (
            "已识别为采购流程，但采购接口不存在或地址配置错误。"
            "请确认采购后台地址指向真实采购服务。"
        )
    if status_code in {401, 403} or "failed (401)" in error or "failed (403)" in error:
        return (
            "已识别为采购流程，但采购系统鉴权失败。"
            "请确认当前登录 token 能被采购系统识别，或改为配置采购系统专用 token。"
        )
    return f"已识别为采购流程，但执行失败：{backend_message or error}"

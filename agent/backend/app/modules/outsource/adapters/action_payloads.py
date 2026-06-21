"""委外写操作 action 识别和 payload 构造规则。"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

PROJECT_NO_RE = re.compile(r"(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])", re.I)
ORDER_NO_RE = re.compile(r"(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])", re.I)
MOLD_NO_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])M\d{4,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])",
    re.I,
)

DECISION_KEYWORDS = ("决策", "确认项目", "做决策", "确认委外", "进入匹配", "开始匹配")
INQUIRY_KEYWORDS = ("询价", "发询价", "邀请报价")
AWARD_KEYWORDS = ("定标", "选标", "中标", "确认下单", "下单给", "授标", "授标给", "下单", "确认订单", "选定供应商", "选定加工商")
MATERIAL_SHIP_KEYWORDS = ("发料", "原料发货", "发原料", "物料发出", "发物料")
PRODUCT_RECEIPT_KEYWORDS = ("确认收货", "成品收货", "到货确认", "确认到货", "收成品")
SUPPLIER_ID_RE = re.compile(r"(?:加工方|供应商)\s*#?\s*(\d+)", re.I)


def available_outsource_action_specs() -> list[dict[str, Any]]:
    return [
        {
            "name": "submit_decision",
            "description": "对草稿/待决策委外项目执行决策，触发拆图、核算和加工商匹配。",
        },
        {
            "name": "batch_inquiry",
            "description": "向匹配到的加工方批量发送询价邀请。",
        },
        {
            "name": "award_order",
            "description": "在加工商报价后定标/选标/下单，按项目号+加工商名称匹配报价并生成项目生产工单。",
        },
        {
            "name": "material_ship",
            "description": "为委外工单录入原料发货。",
        },
        {
            "name": "product_receipt",
            "description": "确认委外工单的成品到货/收货。",
        },
    ]


def infer_outsource_actions(question: str) -> list[str]:
    normalized = question.strip()
    actions: list[str] = []
    has_project = bool(PROJECT_NO_RE.search(normalized))
    has_order = bool(ORDER_NO_RE.search(normalized))
    has_mold = bool(extract_mold_no(normalized))
    has_scope = has_project or has_order or has_mold
    if has_scope:
        if any(keyword in normalized for keyword in AWARD_KEYWORDS):
            actions.append("award_order")
        if any(keyword in normalized for keyword in MATERIAL_SHIP_KEYWORDS):
            actions.append("material_ship")
        if any(keyword in normalized for keyword in PRODUCT_RECEIPT_KEYWORDS):
            actions.append("product_receipt")
    if any(keyword in normalized for keyword in DECISION_KEYWORDS):
        actions.append("submit_decision")
    if any(keyword in normalized for keyword in INQUIRY_KEYWORDS) or (
        has_scope and any(keyword in normalized for keyword in ("加工商", "加工方"))
    ):
        actions.append("batch_inquiry")
    return actions


def looks_like_outsource_write_action(question: str) -> bool:
    normalized = question.strip()
    if not normalized:
        return False
    if infer_outsource_actions(normalized):
        return True
    if extract_mold_no(normalized) and any(
        keyword in normalized for keyword in (*MATERIAL_SHIP_KEYWORDS, *PRODUCT_RECEIPT_KEYWORDS)
    ):
        return True
    if ORDER_NO_RE.search(normalized) and any(
        keyword in normalized for keyword in (*MATERIAL_SHIP_KEYWORDS, *PRODUCT_RECEIPT_KEYWORDS)
    ):
        return True
    return False


def extract_project_no(text: str) -> str | None:
    match = PROJECT_NO_RE.search(text)
    return match.group(0).upper() if match else None


def extract_mold_no(text: str) -> str | None:
    normalized = text.strip()
    for pattern in (
        r"模号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)",
        r"模具号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)",
        r"模具\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)",
    ):
        match = re.search(pattern, normalized, re.I)
        if match:
            return match.group(1).upper()
    match = MOLD_NO_RE.search(normalized)
    return match.group(0).upper() if match else None


def extract_supplier_ids(text: str) -> list[int]:
    return [int(match.group(1)) for match in SUPPLIER_ID_RE.finditer(text)]


def build_outsource_action_payload(
    *,
    action: str,
    question: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = dict(payload or {})
    project_no = str(data.get("projectNo") or data.get("project_no") or "").strip()
    if not project_no:
        project_no = extract_project_no(question) or ""
    request: dict[str, Any] = {
        "action": action,
        "question": question.strip(),
        "confirm": bool(data.get("confirm", True)),
    }
    if project_no:
        request["projectNo"] = project_no
    mold_no = str(data.get("moldNo") or data.get("mold_no") or "").strip()
    if not mold_no:
        mold_no = extract_mold_no(question) or ""
    if mold_no:
        request["moldNo"] = mold_no
    order_no = str(data.get("orderNo") or data.get("order_no") or "").strip()
    if not order_no:
        order_match = ORDER_NO_RE.search(question)
        if order_match:
            order_no = order_match.group(0)
    if order_no:
        request["orderNo"] = order_no
    if data.get("projectId") not in (None, ""):
        request["projectId"] = data.get("projectId")
    if data.get("orderId") not in (None, ""):
        request["orderId"] = data.get("orderId")
    if data.get("inquiryId") not in (None, ""):
        request["inquiryId"] = data.get("inquiryId")
    if data.get("quotationId") not in (None, ""):
        request["quotationId"] = data.get("quotationId")
    if data.get("shipmentId") not in (None, ""):
        request["shipmentId"] = data.get("shipmentId")
    supplier_name = str(data.get("supplierName") or data.get("supplier_name") or "").strip()
    if not supplier_name:
        supplier_name = extract_supplier_name_hint(question) or ""
    if supplier_name:
        request["supplierName"] = supplier_name
    if action == "batch_inquiry":
        supplier_ids = data.get("supplierIds") or data.get("supplier_ids") or extract_supplier_ids(question)
        if supplier_ids:
            request["supplierIds"] = [int(item) for item in supplier_ids]
        max_suppliers = data.get("maxSuppliers") or data.get("max_suppliers") or 5
        request["maxSuppliers"] = int(max_suppliers)
        title = str(data.get("title") or "").strip()
        if title:
            request["title"] = title
        deadline = data.get("deadline")
        if deadline:
            request["deadline"] = str(deadline)
        elif "截止" not in question:
            request["deadline"] = (date.today() + timedelta(days=7)).isoformat()
    if action == "material_ship":
        logistics = str(data.get("logisticsCompany") or data.get("logistics_company") or "").strip()
        tracking = str(data.get("trackingNo") or data.get("tracking_no") or "").strip()
        remark = str(data.get("remark") or "").strip()
        if logistics:
            request["logisticsCompany"] = logistics
        if tracking:
            request["trackingNo"] = tracking
        if remark:
            request["remark"] = remark
    if action == "report_exception":
        description = str(data.get("description") or data.get("remark") or "").strip()
        if description:
            request["description"] = description
        exception_type = str(data.get("exceptionType") or data.get("exception_type") or "").strip()
        if exception_type:
            request["exceptionType"] = exception_type
        severity = str(data.get("severity") or "").strip()
        if severity:
            request["severity"] = severity
    return request


def tool_action_request(arguments: dict[str, Any]) -> dict[str, Any]:
    payload = arguments.get("payload")
    skill_name = str(arguments.get("skillName") or arguments.get("skill_name") or "").strip()
    return {
        "skillName": skill_name,
        "payload": payload if isinstance(payload, dict) else {},
    }


def sequence_actions(payload: dict[str, Any]) -> list[str]:
    actions = payload.get("actions")
    return [str(item) for item in actions] if isinstance(actions, list) else []


def extract_supplier_name_hint(question: str) -> str | None:
    text = question.strip()
    if not text:
        return None
    patterns = (
        r"(?:定标给|选标给|定标|选标|下单给|授标给|中标给)\s*([^\s，,。.?？]+)",
        r"([^\s，,。.?？]{2,32})(?:的报价|加工方|供应商)",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            hint = match.group(1).strip().lstrip("给")
            if hint and not PROJECT_NO_RE.fullmatch(hint):
                return hint
    return None

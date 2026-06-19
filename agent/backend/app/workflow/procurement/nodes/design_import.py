"""设计导入阶段 workflow 节点。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.workflow.procurement.nodes.common import client_from_state
from backend.app.workflow.procurement.payloads import _first_value, _required
from backend.app.workflow.procurement.state import ProcurementWorkflowState


def parse_design_file(state: ProcurementWorkflowState) -> dict[str, Any]:
    file_path = Path(_required(state, "file_path"))
    if not file_path.exists():
        raise FileNotFoundError(file_path)
    result = client_from_state(state).parse_design_file(
        file_path,
        _required(state, "sheet_type"),
    )
    return {"parse_result": result}


def ai_check(state: ProcurementWorkflowState) -> dict[str, Any]:
    parsed = _required(state, "parse_result")
    payload = {
        "sessionId": parsed.get("sessionId"),
        "sheetType": parsed.get("sheetType") or state.get("sheet_type"),
        "moldCode": parsed.get("moldCode"),
        "previewRows": parsed.get("previewRows") or [],
    }
    return {"ai_check_result": client_from_state(state).ai_check(payload)}


def confirm_import(state: ProcurementWorkflowState) -> dict[str, Any]:
    """确认已解析的设计行，并记录采购申请 id。"""

    parsed = _required(state, "parse_result")
    payload = {
        "sessionId": parsed.get("sessionId"),
        "sheetType": parsed.get("sheetType") or state.get("sheet_type"),
        "moldCode": parsed.get("moldCode"),
        "designOrderType": state.get("design_order_type", "new_model"),
        "designOrderSubType": state.get("design_order_sub_type"),
        "urgencyLevel": state.get("urgency_level", "normal"),
        "importMode": state.get("import_mode", "new_request"),
        "hasExistingPurchaseContext": parsed.get("hasExistingPurchaseContext", False),
        "previewRows": parsed.get("previewRows") or [],
    }
    result = client_from_state(state).confirm_import(payload)
    request_id = _first_value(result, "requestId", "id")
    if request_id is None:
        raise ValueError("confirm-import response does not contain requestId")
    return {
        "import_result": result,
        "request_id": int(request_id),
        "request_no": result.get("requestNo"),
    }


def load_design_order(state: ProcurementWorkflowState) -> dict[str, Any]:
    return {
        "design_order": client_from_state(state).get_design_order(
            _required(state, "request_id")
        )
    }

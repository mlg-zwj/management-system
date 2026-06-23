"""设计上传/修模导入的 ERP outbound 动作。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.workflow.approval.client import ApprovalWorkflowApiClient
from backend.app.workflow.procurement.client import ProcurementApiClient


def parse_and_check_design_import(
    *,
    base_url: str,
    token: str,
    file_path: Path,
    sheet_type: str,
    design_order_type: str = "new_model",
    design_order_sub_type: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    client = ProcurementApiClient(base_url=base_url, token=token)
    parse_result = client.parse_design_file(
        file_path,
        sheet_type,
        design_order_type=design_order_type,
        design_order_sub_type=design_order_sub_type,
    )
    ai_check_result = client.ai_check(parse_result)
    return parse_result, ai_check_result


def upload_mold_repair_drawing(
    *,
    base_url: str,
    token: str,
    timeout: float,
    file_path: Path,
    original_filename: str,
) -> dict[str, Any]:
    return ProcurementApiClient(
        base_url=base_url,
        token=token,
        timeout=timeout,
    ).upload_mold_repair_drawing(file_path, original_filename)


def confirm_import(
    *,
    base_url: str,
    token: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return ProcurementApiClient(base_url, token=token).confirm_import(payload)


def get_workflow_launch_config(
    *,
    base_url: str,
    token: str,
    process_code: str,
) -> dict[str, Any]:
    return ApprovalWorkflowApiClient(base_url, token=token).get_launch_config(process_code)

"""设计上传/修模导入展示适配。"""

from __future__ import annotations

from typing import Any

from backend.app.modules.procurement.adapters import design_import_payloads as payloads


def _agent_surface_message(message: str) -> str:
    return message.replace("ERP", "系统").replace("erp", "系统")


def mold_repair_message(state: dict[str, Any]) -> str:
    erp_message = str(state.get("message") or "").strip()
    total_exceptions = payloads.int_or_none(state.get("totalExceptions")) or 0
    if erp_message:
        message = _agent_surface_message(erp_message)
        return message if message.endswith(("。", ".", "！", "!", "？", "?")) else f"{message}。"
    return f"修模改模异常已上报，已创建 {total_exceptions} 条异常。"


def mold_repair_widget(state: dict[str, Any]) -> dict[str, Any]:
    exceptions = payloads.list_dicts(state.get("exceptions"))
    return {
        "id": f"design-mold-repair:{payloads.stable_hash(state)}",
        "type": "procurement.design_mold_repair.report",
        "title": f"修模改模异常上报：{state.get('fileName') or '-'}",
        "subtitle": f"模号 {state.get('factoryModel') or '-'}",
        "badges": ["已上报异常"],
        "stats": [
            {"label": "异常", "value": payloads.int_or_none(state.get("totalExceptions")) or 0},
            {"label": "修改", "value": payloads.int_or_none(state.get("summaryModify")) or 0},
            {"label": "添加", "value": payloads.int_or_none(state.get("summaryAdd")) or 0},
            {"label": "删除", "value": payloads.int_or_none(state.get("summaryDelete")) or 0},
        ],
        "sections": [
            {
                "title": "异常明细",
                "columns": [
                    {"key": "partNo", "label": "零件号"},
                    {"key": "changeType", "label": "类型"},
                    {"key": "material", "label": "材质"},
                    {"key": "summary", "label": "说明"},
                ],
                "rows": exceptions[:12],
                "total": len(exceptions),
                "truncated": len(exceptions) > 12,
                "emptyText": "暂未返回异常明细",
            }
        ],
    }


def design_import_message(state: dict[str, Any]) -> str:
    errors = payloads.list_any(state.get("errors"))
    file_name = payloads.design_import_display_filename(state)
    if state.get("canImport"):
        return f"设计文件 {file_name} 已解析完成，可提交采购申请。"
    duplicate_record = payloads.duplicate_design_upload_record(errors)
    if duplicate_record:
        duplicate_label, duplicate_no = duplicate_record
        duplicate_suffix = f"：{duplicate_no}" if duplicate_no else ""
        return (
            f"设计文件 {file_name} 检测到重复上传，"
            f"已存在{duplicate_label}{duplicate_suffix}，请勿重复提交。"
        )
    error_text = "；".join(str(error) for error in errors[:3])
    suffix = f"：{error_text}" if error_text else ""
    return f"设计文件 {file_name} 已解析，但存在 {len(errors)} 个异常{suffix}。请修正后再上传。"


def design_import_imported_message(state: dict[str, Any]) -> str:
    request_no = state.get("requestNo") or "-"
    return f"已提交采购申请：{request_no}。"


def design_import_widget(state: dict[str, Any]) -> dict[str, Any]:
    rows = payloads.list_dicts(state.get("previewRows"))
    return {
        "id": f"design-import:{state.get('idempotencyKey') or payloads.stable_hash(state)}",
        "type": "procurement.design_import.parse",
        "title": f"设计文件解析：{payloads.design_import_display_filename(state)}",
        "subtitle": "设计上传解析和 AI 校验",
        "badges": [str(state.get("importStatus") or "parsed")],
        "stats": [
            {"label": "明细", "value": len(rows)},
            {"label": "异常", "value": len(payloads.list_any(state.get("errors")))},
            {"label": "警告", "value": len(payloads.list_any(state.get("warnings")))},
        ],
        "sections": [{
            "title": "明细预览",
            "columns": [
                {"key": "materialNo", "label": "物料号"},
                {"key": "materialName", "label": "名称"},
                {"key": "specification", "label": "规格"},
                {"key": "quantity", "label": "数量"},
            ],
            "rows": [
                payloads.design_import_preview_row(row, index)
                for index, row in enumerate(rows[:12])
            ],
            "total": len(rows),
            "truncated": len(rows) > 12,
            "emptyText": "暂未返回解析明细",
        }],
    }


def design_import_interaction(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": f"design-import-confirm:{state.get('idempotencyKey') or payloads.stable_hash(state)}",
        "type": "form",
        "title": "提交采购申请",
        "message": "确认后会生成采购申请。",
        "actionType": "procurement.design_import.confirm",
        "riskLevel": "medium",
        "schema": [],
        "values": {
            "accepted": True,
            "remark": "",
            "urgencyLevel": "normal",
            "importMode": "new_request",
            "designOrderType": "new_model",
            "idempotencyKey": state.get("idempotencyKey"),
        },
        "submitLabel": "提交申请",
    }

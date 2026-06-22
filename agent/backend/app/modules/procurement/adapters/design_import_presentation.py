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
        return f"设计文件 {file_name} 已解析完成，可提交设计审批。"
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
    process_name = state.get("processName") or state.get("importResult", {}).get("processName") or "设计审批"
    selected = selected_approver_summary(state)
    prefix = f"{selected}，" if selected else ""
    return f"{prefix}设计上传申请已发起，等待审批：{request_no}（{process_name}）。"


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
            "rows": [payloads.design_import_preview_row(row, index) for index, row in enumerate(rows[:12])],
            "total": len(rows),
            "truncated": len(rows) > 12,
            "emptyText": "暂未返回解析明细",
        }],
    }


def design_import_interaction(state: dict[str, Any]) -> dict[str, Any]:
    launch_config = state.get("launchConfig") if isinstance(state.get("launchConfig"), dict) else {}
    return {
        "id": f"design-import-confirm:{state.get('idempotencyKey') or payloads.stable_hash(state)}",
        "type": "form",
        "title": "提交设计审批",
        "message": "请选择新模或修改模，再按对应审批流程添加审批人员。",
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
            "launchConfig": launch_config,
            "launchConfigs": launch_config.get("byDesignOrderType") or {},
        },
        "submitLabel": "提交设计审批",
    }


def design_import_approver_schema(state: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    launch_config = state.get("launchConfig") if isinstance(state.get("launchConfig"), dict) else {}
    fields: list[dict[str, Any]] = []
    values: dict[str, Any] = {}
    for node in payloads.list_dicts(launch_config.get("nodes")):
        if str(node.get("nodeType") or node.get("node_type") or "") != "approval":
            continue
        if str(node.get("selectionMode") or node.get("selection_mode") or "role_auto") != "role_user_select":
            continue
        node_code = str(node.get("nodeCode") or node.get("node_code") or "").strip()
        if not node_code:
            continue
        users = launch_candidate_user_options(node)
        field_name = f"approverUser:{node_code}"
        fields.append(
            {
                "name": field_name,
                "label": approval_person_label(str(node.get("nodeName") or node.get("node_name") or "审批").strip()),
                "type": "select",
                "required": True,
                "options": [{"label": "请选择审批人", "value": ""}, *users],
            }
        )
        values[field_name] = users[0]["value"] if len(users) == 1 else ""
    return fields, values


def launch_candidate_user_options(node: dict[str, Any]) -> list[dict[str, Any]]:
    options: list[dict[str, Any]] = []
    seen: set[str] = set()
    for user in payloads.list_dicts(node.get("candidateUsers") or node.get("candidate_users")):
        user_id = str(user.get("userId") or user.get("user_id") or "").strip()
        if not user_id or user_id in seen:
            continue
        seen.add(user_id)
        name = user.get("nickName") or user.get("nick_name") or user.get("userName") or user.get("user_name") or user_id
        role = user.get("roleName") or user.get("role_name") or ""
        options.append({"label": str(name), "value": user_id, "description": str(role)})
    return options


def selected_approver_summary(state: dict[str, Any]) -> str:
    launch_config = state.get("launchConfig") if isinstance(state.get("launchConfig"), dict) else {}
    confirm_payload = state.get("confirmPayload") if isinstance(state.get("confirmPayload"), dict) else {}
    design_order_type = payloads.normalize_design_order_type(confirm_payload.get("designOrderType"))
    configs_by_type = launch_config.get("byDesignOrderType") if isinstance(launch_config.get("byDesignOrderType"), dict) else {}
    typed_launch_config = configs_by_type.get(design_order_type)
    if isinstance(typed_launch_config, dict):
        launch_config = typed_launch_config
    overrides = [
        payloads.normalize_approver_override(item)
        for item in payloads.list_dicts(confirm_payload.get("approverOverrides"))
    ]
    if not overrides:
        return ""
    nodes_by_code = {
        str(node.get("nodeCode") or node.get("node_code") or "").strip(): node
        for node in payloads.list_dicts(launch_config.get("nodes"))
    }
    parts: list[str] = []
    for item in overrides:
        node_code = str(item.get("nodeCode") or "").strip()
        user_ids = payloads.normalize_id_list(item.get("userIds"))
        if not node_code or not user_ids:
            continue
        node = nodes_by_code.get(node_code, {})
        node_name = approval_person_label(str(node.get("nodeName") or node.get("node_name") or "审批").strip())
        names = [candidate_user_name(node, user_id) for user_id in user_ids]
        parts.append(f"已选择{'、'.join(name for name in names if name)}作为{node_name}")
    return "，".join(parts)


def approval_person_label(node_name: str) -> str:
    return f"{node_name}人" if node_name.endswith("审批") else f"{node_name}审批人"


def candidate_user_name(node: dict[str, Any], user_id: int) -> str:
    for user in payloads.list_dicts(node.get("candidateUsers") or node.get("candidate_users")):
        if payloads.int_or_none(user.get("userId") or user.get("user_id")) == user_id:
            return str(
                user.get("nickName")
                or user.get("nick_name")
                or user.get("userName")
                or user.get("user_name")
                or user_id
            )
    return str(user_id)

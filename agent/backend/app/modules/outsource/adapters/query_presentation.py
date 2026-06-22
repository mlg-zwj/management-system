"""委外查询和操作结果展示 payload 适配。"""

from __future__ import annotations

from typing import Any


def outsource_query_message(result: dict[str, Any], *, structured: bool = False) -> str:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        message = str(result.get("message") or "委外查询失败。")
        errors = _list_dicts(result.get("errors"))
        if errors:
            message += f" 异常信息：{_compact_status_errors(errors)}。"
        return message

    query = str(result.get("query") or "").strip() or "当前用户可见委外记录"
    orders = _list_dicts(result.get("orders"))
    batches = _list_dicts(result.get("batches"))
    projects = _list_dicts(result.get("projects"))
    suppliers = _list_dicts(result.get("suppliers"))
    total = result.get("total")
    total_count = total if isinstance(total, int) else len(orders) + len(batches) + len(projects)

    if not orders and not batches and not projects and not suppliers:
        return f"没有查到“{query}”相关的委外记录。"

    if structured:
        facts = []
        if projects:
            facts.append(f"项目 {len(projects)} 个")
        if orders:
            facts.append(f"工单 {len(orders)} 张")
        if batches:
            facts.append(f"批次 {len(batches)} 个")
        if suppliers:
            facts.append(f"候选加工商 {len(suppliers)} 家")
        quotations = _list_dicts(result.get("quotations"))
        if quotations:
            quoted = sum(1 for item in quotations if item.get("status") == "quoted")
            facts.append(f"报价 {quoted}/{len(quotations)} 家")
        summary = "；".join(facts) if facts else f"记录 {total_count} 条"
        return f"已查到“{query}”相关委外数据：{summary}。详情已整理到下方委外卡片。"

    lines = [f"已查到“{query}”相关委外数据，共 {total_count} 条。"]
    if projects:
        lines.append("委外项目：")
        for project in projects[:5]:
            project_no = _first_non_empty(project, "projectNo", "project_no") or "未返回项目号"
            name = _first_non_empty(project, "name", "projectName") or "未返回名称"
            status_text = _first_non_empty(
                project,
                "flowStatusLabel",
                "menuStatusLabel",
                "statusLabel",
                "status",
            ) or "未返回状态"
            lines.append(f"- {project_no}：{name}；状态 {status_text}。")
    if orders:
        lines.append("委外工单：")
        for order in orders[:5]:
            project_no = _first_non_empty(order, "projectNo", "project_no") or "未返回项目号"
            part = _first_non_empty(order, "partName", "partNo", "part_name") or "未返回零件"
            supplier = _first_non_empty(order, "supplierName", "supplier_name") or "未返回加工方"
            status_text = _first_non_empty(
                order,
                "menuStatusLabel",
                "stageLabel",
                "statusLabel",
                "status",
            ) or "未返回状态"
            lines.append(f"- {project_no}：{part}；加工方 {supplier}；状态 {status_text}。")
    if batches:
        lines.append("委外批次：")
        for batch in batches[:5]:
            batch_no = _first_non_empty(batch, "batchNo", "batch_no") or "未返回批次号"
            mold_no = _first_non_empty(batch, "moldNo", "mold_no") or "未返回模号"
            status_text = _first_non_empty(batch, "statusLabel", "status") or "未返回状态"
            lines.append(f"- {batch_no}：模号 {mold_no}；状态 {status_text}。")
    if suppliers:
        lines.append(
            "候选加工商："
            + "、".join(
                str(
                    _first_non_empty(supplier, "supplierName", "supplier_name", "name")
                    or f"加工方#{index + 1}"
                )
                for index, supplier in enumerate(suppliers[:8])
            )
            + "。"
        )
    quotations = _list_dicts(result.get("quotations"))
    if quotations:
        quoted_count = sum(1 for item in quotations if item.get("status") == "quoted")
        pending_count = len(quotations) - quoted_count
        lines.append(
            f"报价情况：共 {len(quotations)} 家加工商，"
            f"已报价 {quoted_count} 家，待回复 {pending_count} 家。"
        )
        for quotation in quotations[:8]:
            supplier = _first_non_empty(quotation, "supplierName", "supplier_name") or "未返回加工方"
            price = _first_non_empty(quotation, "unitPrice", "unit_price")
            delivery = _first_non_empty(quotation, "deliveryLabel", "delivery_label")
            status_text = _first_non_empty(quotation, "statusLabel", "status") or "未知"
            price_str = f"单价 {price}" if price else "未报价"
            delivery_str = f"；交期 {delivery}" if delivery else ""
            lines.append(f"- {supplier}：{price_str}{delivery_str}；{status_text}。")
    return "\n".join(lines)


def outsource_followup_message(result: dict[str, Any], *, structured: bool = False) -> str:
    intent = str(result.get("intent") or "")
    backend_message = str(result.get("message") or "").strip()
    orders = _list_dicts(result.get("orders"))
    projects = _list_dicts(result.get("projects"))

    if intent == "followup_progress" and backend_message and (orders or projects or structured):
        message = backend_message
    else:
        message = outsource_query_message(result, structured=structured)

    if result.get("sendReminder"):
        reminder_status = str(result.get("reminderStatus") or "")
        reminder_message = str(result.get("reminderMessage") or "").strip()
        if reminder_message:
            prefix = "催办已发送。" if reminder_status == "ok" else "催办未发送。"
            if reminder_status == "ok" and message.startswith("没有查到"):
                message = f"{prefix}{reminder_message}"
            elif message:
                message = f"{message}\n{prefix}{reminder_message}"
            else:
                message = f"{prefix}{reminder_message}"
    return message


def outsource_exception_message(result: dict[str, Any], *, structured: bool = False) -> str:
    if result.get("mode") == "report":
        status = str(result.get("status") or "")
        message = str(result.get("message") or "").strip()
        if status == "ok":
            return message or "委外异常已上报，请到 ERP 委外管理查看处理进度。"
        return message or "委外异常上报未成功，请补充项目号/模具号后重试。"
    status = str(result.get("status") or "ok")
    backend_message = str(result.get("message") or "").strip()
    if status not in {"ok", "partial"}:
        return backend_message or "委外异常查询失败，请补充项目号或模具号后重试。"
    exceptions = _list_dicts(result.get("exceptions"))
    if backend_message:
        if structured and exceptions:
            return backend_message
        return backend_message
    if not exceptions:
        query = str(result.get("query") or "").strip() or "当前条件"
        return f"没有查到「{query}」相关的委外异常记录。"
    if structured:
        return f"共找到 {len(exceptions)} 条委外异常记录，详情见下方卡片。"
    lines = [f"共找到 {len(exceptions)} 条委外异常记录："]
    for item in exceptions[:8]:
        title = _first_non_empty(item, "title", "description") or "未命名异常"
        order_no = _first_non_empty(item, "orderNo", "order_no") or ""
        status_text = _first_non_empty(item, "statusLabel", "status") or ""
        prefix = f"{order_no}：" if order_no else ""
        suffix = f"（{status_text}）" if status_text else ""
        lines.append(f"- {prefix}{title}{suffix}")
    return "\n".join(lines)


def outsource_query_ui_actions(result: dict[str, Any]) -> list[dict[str, Any]]:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return []
    orders = _list_dicts(result.get("orders"))
    batches = _list_dicts(result.get("batches"))
    projects = _list_dicts(result.get("projects"))
    suppliers = _list_dicts(result.get("suppliers"))
    quotations = _list_dicts(result.get("quotations"))
    action_count = len(orders) + len(batches) + len(projects) + len(suppliers)
    if action_count == 0:
        return []

    actions: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    def add_action(key: str, action: dict[str, Any]) -> None:
        if key not in seen_keys and len(actions) < 6:
            seen_keys.add(key)
            actions.append(action)

    def quoted_items_for_project(project_no: str) -> list[dict[str, Any]]:
        return [
            item
            for item in quotations
            if str(_first_non_empty(item, "projectNo", "project_no") or "").strip() == project_no
            and _first_non_empty(item, "quotationId", "quotation_id")
        ]

    def add_award_action(project_no: str) -> None:
        quoted_items = quoted_items_for_project(project_no)
        if not quoted_items:
            return
        if len(quoted_items) == 1:
            supplier_name = str(
                _first_non_empty(quoted_items[0], "supplierName", "supplier_name") or ""
            ).strip()
            award_prompt = (
                f"{project_no} {supplier_name} 帮我下单"
                if supplier_name
                else f"{project_no} 定标"
            )
            award_desc = (
                f"向 {supplier_name} 定标下单"
                if supplier_name
                else "收到报价后可定标选标"
            )
        else:
            award_prompt = f"{project_no} 定标"
            award_desc = f"已有 {len(quoted_items)} 家报价，可选择定标"
        add_action(
            f"award-{project_no}",
            {
                "id": f"suggest-award-{project_no}",
                "title": f"定标 {project_no}",
                "description": award_desc,
                "actionType": "chat.suggested_question.send",
                "prompt": award_prompt,
                "riskLevel": "medium",
            },
        )

    for project in projects:
        project_no = str(_first_non_empty(project, "projectNo", "project_no") or "").strip()
        if not project_no:
            continue
        flow_status = str(_first_non_empty(project, "flowStatus", "status", "statusLabel") or "").strip()
        label = str(_first_non_empty(project, "flowStatusLabel", "statusLabel", "status") or "").strip()

        if flow_status == "pending_decision" or label in ("待决策", "草稿"):
            add_action(
                f"decision-{project_no}",
                {
                    "id": f"suggest-decision-{project_no}",
                    "title": f"决策 {project_no}",
                    "description": "项目待决策，点击发起决策",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{project_no} 决策",
                    "riskLevel": "medium",
                },
            )
        elif flow_status == "pending_inquiry" or label == "待询价":
            add_action(
                f"inquiry-{project_no}",
                {
                    "id": f"suggest-inquiry-{project_no}",
                    "title": f"发起询价 {project_no}",
                    "description": "项目已确认，可向加工商询价",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{project_no} 询价加工商",
                    "riskLevel": "medium",
                },
            )
        elif flow_status == "pending_quote" or label == "待报价":
            add_action(
                f"check-quotes-{project_no}",
                {
                    "id": f"suggest-check-quotes-{project_no}",
                    "title": f"查看 {project_no} 报价",
                    "description": "询价已发出，查看报价和定标进度",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{project_no} 查看报价",
                    "riskLevel": "low",
                },
            )
            add_award_action(project_no)
        elif flow_status == "pending_order" or label == "待下单":
            add_award_action(project_no)
        elif flow_status == "pending_accept" or label == "待接单":
            order_no = str(_first_non_empty(project, "orderNo", "order_no") or "").strip()
            if order_no:
                add_action(
                    f"urge-{order_no}",
                    {
                        "id": f"suggest-urge-{order_no}",
                        "title": f"催办接单 {order_no}",
                        "description": "工单待加工商接单",
                        "actionType": "chat.suggested_question.send",
                        "prompt": f"{order_no} 催一下",
                        "riskLevel": "low",
                    },
                )
        elif flow_status in ("confirmed", "已确认") or label == "已确认":
            add_action(
                f"inquiry-{project_no}",
                {
                    "id": f"suggest-inquiry-{project_no}",
                    "title": f"发起询价 {project_no}",
                    "description": "项目已确认，可向加工商询价",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{project_no} 询价加工商",
                    "riskLevel": "medium",
                },
            )
            add_action(
                f"check-quotes-{project_no}",
                {
                    "id": f"suggest-check-quotes-{project_no}",
                    "title": f"查看 {project_no} 报价",
                    "description": "查看报价和定标进度",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{project_no} 查看报价",
                    "riskLevel": "low",
                },
            )
            add_award_action(project_no)

    for project_no in sorted(
        {
            str(_first_non_empty(item, "projectNo", "project_no") or "").strip()
            for item in quotations
            if _first_non_empty(item, "quotationId", "quotation_id")
        }
    ):
        if project_no and f"award-{project_no}" not in seen_keys:
            add_award_action(project_no)

    for order in orders:
        order_no = str(_first_non_empty(order, "orderNo", "order_no") or "").strip()
        if not order_no:
            continue
        stage = str(_first_non_empty(order, "stage") or "").strip()
        raw_status = str(_first_non_empty(order, "status", "statusLabel") or "").strip()

        if stage in ("pending_accept",) or "待接单" in str(_first_non_empty(order, "statusLabel") or ""):
            add_action(
                f"urge-{order_no}",
                {
                    "id": f"suggest-urge-{order_no}",
                    "title": f"催办接单 {order_no}",
                    "description": "工单待加工商接单",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{order_no} 催一下",
                    "riskLevel": "low",
                },
            )
        elif raw_status in ("open", "in_progress") or "进行中" in str(
            _first_non_empty(order, "statusLabel") or ""
        ):
            add_action(
                f"progress-{order_no}",
                {
                    "id": f"suggest-progress-{order_no}",
                    "title": f"查看 {order_no} 进度",
                    "description": "跟踪加工进度",
                    "actionType": "chat.suggested_question.send",
                    "prompt": f"{order_no} 进度怎么样",
                    "riskLevel": "low",
                },
            )

    if not actions:
        actions.append({
            "id": "outsource-query-read",
            "title": "读取委外查询结果",
            "description": (
                f"委外项目 {len(projects)} 个；工单 {len(orders)} 张；"
                f"批次 {len(batches)} 个；候选加工商 {len(suppliers)} 家。"
            ),
            "actionType": "outsource.query.read",
            "riskLevel": "low",
        })
    return actions


def outsource_query_widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    status = str(result.get("status") or "ok")
    if status not in {"ok", "partial"}:
        return []
    orders = _list_dicts(result.get("orders"))
    batches = _list_dicts(result.get("batches"))
    projects = _list_dicts(result.get("projects"))
    suppliers = _list_dicts(result.get("suppliers"))
    sections = []
    if projects:
        sections.append(
            outsource_widget_section(
                "委外项目",
                projects,
                [
                    ("projectNo", "项目号"),
                    ("moldNoList", "模号"),
                    ("partNos", "零件编号"),
                    ("outsourceTypeLabel", "委外类型"),
                    ("statusLabel", "状态"),
                ],
            )
        )
    if orders:
        sections.append(
            outsource_widget_section(
                "委外工单",
                orders,
                [
                    ("projectNo", "项目号"),
                    ("moldNo", "模号"),
                    ("partName", "零件"),
                    ("supplierName", "加工方"),
                    ("statusLabel", "状态"),
                ],
            )
        )
    if batches:
        sections.append(
            outsource_widget_section(
                "委外批次",
                batches,
                [
                    ("batchNo", "批次号"),
                    ("projectNo", "项目号"),
                    ("moldNo", "模号"),
                    ("supplierName", "加工方"),
                    ("itemCount", "明细数"),
                    ("statusLabel", "状态"),
                ],
            )
        )
    if suppliers:
        sections.append(
            outsource_widget_section(
                "候选加工商",
                suppliers,
                [
                    ("supplier_name", "加工方"),
                    ("supplierName", "加工方"),
                    ("group", "分组"),
                    ("score", "评分"),
                    ("inquiry_status", "询价状态"),
                ],
            )
        )
    quotations = _list_dicts(result.get("quotations"))
    if quotations:
        sections.append(
            outsource_widget_section(
                "报价结果",
                quotations,
                [
                    ("supplierName", "加工方"),
                    ("unitPrice", "单价"),
                    ("deliveryLabel", "交期"),
                    ("leadTimeDays", "交期天数"),
                    ("statusLabel", "状态"),
                    ("note", "备注"),
                ],
            )
        )
    exceptions = _list_dicts(result.get("exceptions"))
    if exceptions:
        sections.append(
            outsource_widget_section(
                "委外异常",
                exceptions,
                [
                    ("orderNo", "工单号"),
                    ("title", "标题"),
                    ("exceptionTypeLabel", "类型"),
                    ("statusLabel", "状态"),
                    ("severityLabel", "严重程度"),
                    ("createdAt", "创建时间"),
                ],
            )
        )
    if not sections:
        return []
    total = result.get("total")
    total_count = total if isinstance(total, int) else sum(len(section["rows"]) for section in sections)
    stats = [
        {"label": "项目", "value": len(projects)},
        {"label": "工单", "value": len(orders)},
        {"label": "批次", "value": len(batches)},
        {"label": "加工商", "value": len(suppliers)},
    ]
    if exceptions:
        stats.append({"label": "异常", "value": len(exceptions)})
    if quotations:
        quoted = sum(1 for item in quotations if item.get("status") == "quoted")
        stats.append({"label": "已报价", "value": f"{quoted}/{len(quotations)}"})
    return [
        {
            "id": f"outsource-query-{result.get('intent') or 'read'}",
            "type": "outsource.management.query",
            "title": str(result.get("query") or "委外查询"),
            "subtitle": "ERP 实时只读查询",
            "badges": ["只读", "委外主管"],
            "stats": stats,
            "sections": sections,
            "total": total_count,
        }
    ]


def outsource_widget_section(
    title: str,
    rows: list[dict[str, Any]],
    columns: list[tuple[str, str]],
) -> dict[str, Any]:
    normalized_rows: list[dict[str, Any]] = []
    normalized_columns = []
    for key, label in columns:
        if any(row.get(key) not in (None, "") for row in rows):
            normalized_columns.append({"key": key, "label": label})
    for row in rows[:10]:
        normalized_rows.append({column["key"]: row.get(column["key"]) for column in normalized_columns})
    return {
        "title": title,
        "columns": normalized_columns,
        "rows": normalized_rows,
        "total": len(rows),
        "unit": "条",
        "truncated": len(rows) > len(normalized_rows),
        "emptyText": "暂无数据",
    }


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _compact_status_errors(errors: list[dict[str, Any]]) -> str:
    return "；".join(str(error.get("step") or error.get("error") or error) for error in errors[:3])

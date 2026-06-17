import re
from pathlib import Path


AGENT_ROOT = Path(__file__).resolve().parents[1]
AI_RICH_MESSAGE = AGENT_ROOT / "frontend" / "src" / "components" / "AiRichMessage.tsx"
SESSION_CONVERSATION = AGENT_ROOT / "frontend" / "src" / "components" / "SessionConversation.tsx"
FRONTEND_API = AGENT_ROOT / "frontend" / "src" / "lib" / "api.ts"
BACKEND_SERVICE = AGENT_ROOT / "backend" / "app" / "agent" / "service.py"


def test_scheduling_order_parts_intent_is_deterministic_entry() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function schedulingOrderPartsIntent" in source
    assert "extractSchedulingOrderFromText(text)" in source
    assert "零件清单|零件明细|零件列表|零件|件号|part" in source
    assert "function showSchedulingOrderPartsFromChat" in source

    parts_entry = source.index("schedulingOrderPartsIntent(cleanContent)")
    processing_entry = source.index("partProcessingStatusIntent(cleanContent)")
    assert parts_entry < processing_entry


def test_scheduling_order_parts_frontend_uses_read_only_parts_endpoint() -> None:
    source = FRONTEND_API.read_text(encoding="utf-8")

    assert "export async function listEmbeddedSchedulingOrderParts" in source
    assert "/scheduling/api/order-scheduling/parts/?order=" in source
    assert "method: \"GET\"" in source


def test_scheduling_urgent_order_view_is_supported_after_intent_match() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert 'return "urgent_order"' in source
    assert 'view !== "urgent_order"' in source
    assert 'view === "urgent_order"' in source
    assert 'readOnly: "1",' in source

    urgent_query = source.split('view === "gantt"', 1)[1].split('const message =', 1)[0]
    urgent_branch = urgent_query.rsplit(': {', 1)[-1]
    assert 'readOnly: "1"' not in urgent_branch


def test_scheduling_suggested_question_ui_action_prompt_is_preserved() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    conversation_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "prompt?: string | null;" in rich_source

    normalize_block = conversation_source.split("function normalizeUiActions", 1)[1].split(
        "function normalizeMessageWidgets",
        1,
    )[0]
    assert re.search(r"prompt\s*:\s*getString\([^)]*action\.prompt", normalize_block)


def test_scheduling_suggested_question_action_type_exists() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")

    assert 'action.actionType === "chat.suggested_question.send"' in rich_source
    assert re.search(r'"actionType"\s*:\s*"chat\.suggested_question\.send"', backend_source)


def test_session_conversation_queues_suggested_question_prompt() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "onUiActionClick=" in source
    assert "chat.suggested_question.send" in source
    assert re.search(r"queuePreparedMessage\(\s*action\.prompt", source)


def test_scheduling_suggested_questions_move_to_top_control_panel() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    conversation_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")
    top_nav_source = (AGENT_ROOT / "frontend" / "src" / "components" / "TopFrostedNav.tsx").read_text(encoding="utf-8")
    workspace_source = (AGENT_ROOT / "frontend" / "src" / "stores" / "workspace.ts").read_text(encoding="utf-8")

    assert "suggestedActions: WorkspaceSuggestionAction[]" in workspace_source
    assert "setWorkspaceSuggestedActions(activeSuggestions" in conversation_source
    assert "latestSuggestedQuestionActions(messages)" in conversation_source
    assert "下一步建议" in top_nav_source
    assert "top-control-suggestion-chip" in top_nav_source
    assert "ai-suggested-question-chip" not in rich_source
    assert ".top-control-suggestion-list" in style_source
    assert "flex-wrap: wrap;" in style_source


def test_embedded_preplan_appends_followup_message_for_outsource_suggestions() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function embeddedPreplanFollowupMessage" in source
    assert "function embeddedPreplanFollowupActions" in source
    assert "全部工单预排产完成，下一步建议查看[委外建议](agent-action:embedded-preplan-outsource)。" in source
    assert "查看委外建议" in source
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")

    assert 'actionType: "embedded.preplan.outsource_suggestions.open"' in source
    assert 'completeBeforeOpenInteractionType: "embedded.preplan.open"' in source
    assert "completeLatestInteractionBeforeUiAction(action)" in source
    assert 'interaction?.actionType === targetActionType' in source
    assert "agent-action:" in source
    assert "isInlineOnlyAction" in rich_source
    assert "openEmbeddedPreplanOutsourceSuggestions(action)" in source
    assert "embeddedPreplanFollowupMessage(result, order)" in source
    assert "embeddedPreplanFollowupActions(result)" in source


def test_inline_agent_action_uses_primary_button_style() -> None:
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")

    inline_action_block = style_source.split(".ai-inline-action {", 1)[1].split("}", 1)[0]
    assert "display: inline-flex;" in inline_action_block
    assert "background: var(--brand);" in inline_action_block
    assert "color: #ffffff;" in inline_action_block
    assert "border-radius: 7px;" in inline_action_block
    assert "min-height: 36px;" in inline_action_block


def test_local_message_persistence_is_serialized_to_preserve_display_order() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "const localMessagePersistQueueRef = useRef<Promise<void>>(Promise.resolve());" in source
    assert "const persistTask = localMessagePersistQueueRef.current.then(() => persistLocalSessionMessage(sessionId, message));" in source
    assert "localMessagePersistQueueRef.current = persistTask.then(" in source
    assert "void persistTask" in source


def test_embedded_outsource_suggestions_append_formal_schedule_followup() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    outsource_block = source.split("function showEmbeddedOutsourceSuggestionsFromChat", 1)[1].split(
        "function openEmbeddedPreplanOutsourceSuggestions",
        1,
    )[0]
    assert "已从最近一次预排产结果中取出委外建议和候选供应商" in outsource_block
    assert "委外建议生成完毕，下一步建议转[正式排产](agent-action:embedded-preplan-formal-schedule)。" in outsource_block
    assert 'id: "embedded-preplan-formal-schedule"' in outsource_block
    assert 'actionType: "embedded.preplan.formal_schedule.open"' in outsource_block
    assert '"下一步建议"' in outsource_block
    assert "openEmbeddedPreplanFormalSchedule(action)" in source
    assert "openFormalScheduleFromEmbeddedPreplan(values)" in source
    assert outsource_block.index("已从最近一次预排产结果中取出委外建议和候选供应商") < outsource_block.index(
        "委外建议生成完毕，下一步建议转[正式排产](agent-action:embedded-preplan-formal-schedule)。"
    )


def test_embedded_preplan_operation_table_keeps_rows_single_line() -> None:
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")

    table_block = style_source.split(".embedded-preplan-table {", 1)[1].split("}", 1)[0]
    cell_block = style_source.split(".embedded-preplan-table th,", 1)[1].split("}", 1)[0]

    assert "width: max-content;" in table_block
    assert "min-width: 100%;" in table_block
    assert "table-layout: auto;" in table_block
    assert "white-space: nowrap;" in cell_block


def test_scheduling_suggested_question_shortcuts_cover_phase_one_topics() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    for phrase in ["待排产", "工单零件", "工序工时", "预排产", "委外建议", "甘特图", "机台排程"]:
        assert phrase in source


def test_scheduling_preplan_preview_and_result_suggest_safe_next_questions() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    next_question_block = source.split("def _scheduling_next_question_ui_actions", 1)[1].split(
        "def _scheduling_query_ui_actions",
        1,
    )[0]
    preplan_block = next_question_block.split('elif intent in {"preplan_preview", "preplan_result"}:', 1)[1].split(
        'elif intent in {"outsource_suggestions", "outsource_suppliers"}:',
        1,
    )[0]

    assert "查看委外建议" in preplan_block
    assert "preplan_session_id" in preplan_block
    assert "查看甘特图" in preplan_block
    assert "查看机台排程" in preplan_block
    assert "正式排产确认" in preplan_block
    assert '"high"' in preplan_block
    assert "if resource else" in preplan_block
    assert preplan_block.count("add(") >= 3

    for unsafe_phrase in [
        "scheduling.formal_schedule.confirm",
        "scheduling.batch_schedule.confirm",
        "formal_schedule",
        "batch_schedule",
        "确认正式",
        "执行正式",
        "直接执行",
        "直接正式排产",
    ]:
        assert unsafe_phrase not in preplan_block


def test_scheduling_preplan_ui_actions_keep_session_and_append_suggestions() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    query_actions_source = source.split("def _scheduling_query_ui_actions", 1)[1].split(
        "def _scheduling_query_interaction",
        1,
    )[0]
    ui_action_block = query_actions_source.split('if intent in {"preplan_preview", "preplan_result"}:', 1)[1].split(
        "total =",
        1,
    )[0]
    session_id_helper = source.split("def _scheduling_preplan_session_id", 1)[1].split(
        "def _scheduling_next_question_ui_actions",
        1,
    )[0]
    assert 'result.get("preplanSessionId")' in session_id_helper
    assert 'result.get("sessionId")' in session_id_helper
    assert "session_id = self._scheduling_preplan_session_id(result)" in ui_action_block
    assert '"actionType": f"scheduling.query.{intent}"' in ui_action_block
    assert '"riskLevel": "medium"' in ui_action_block
    assert "] + self._scheduling_next_question_ui_actions(result)" in ui_action_block

    assert 'if intent == "preplan_result" and not str(structured_filters.get("preplanSessionId")' in source
    assert 'structured_filters = {**structured_filters, "preplanSessionId": session_id}' in source
    assert 'if intent == "outsource_suggestions" and not (' in source
    assert 'next_filters["preplanSessionId"] = str(session_id)' in source


def test_scheduling_preplan_widget_suggestions_are_merged_on_frontend() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    frontend_preplan_block = source.split('messageHasWidgetType(message, ["scheduling.preplan.preview"])', 1)[1].split(
        'messageHasWidgetType(message, ["scheduling.outsource.suggestion"])',
        1,
    )[0]
    assert "查看委外建议" in frontend_preplan_block
    assert "查看甘特图" in frontend_preplan_block
    assert "查看机台排程" in frontend_preplan_block
    assert "正式排产确认" in frontend_preplan_block
    assert '"high"' in frontend_preplan_block
    assert "if (resource)" in frontend_preplan_block

    merge_block = source.split("function mergeUiActionsWithSuggestions", 1)[1].split(
        "function normalizeInteraction",
        1,
    )[0]
    assert "const suggestions = schedulingSuggestedQuestionActions(message);" in merge_block
    assert "for (const action of [...existing, ...suggestions" in merge_block
    assert "seen.has(key)" in merge_block


def test_stage3_scheduling_confirm_actions_are_guarded() -> None:
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    action_set_block = backend_source.split("if action_type in {", 1)[1].split("}:", 1)[0]
    assert '"scheduling.route_adjustment.apply"' in action_set_block
    assert '"scheduling.gantt.move.confirm"' in action_set_block

    action_map_block = backend_source.split("def _scheduling_action_for_action_type", 1)[1].split(
        "def _scheduling_action_type_for_skill",
        1,
    )[0]
    assert '"scheduling.route_adjustment.apply": "apply_route_adjustment"' in action_map_block
    assert '"scheduling.gantt.move.confirm": "move_gantt_item"' in action_map_block

    missing_scope_block = backend_source.split("def _scheduling_missing_action_scope", 1)[1].split(
        "def _ensure_scheduling_idempotency_key",
        1,
    )[0]
    assert 'if action == "move_gantt_item":' in missing_scope_block
    assert 'elif action == "apply_route_adjustment":' in missing_scope_block
    assert "targetResource" in missing_scope_block
    assert "ganttItemId" in missing_scope_block

    assert "正式排产需要通过确认卡二次确认" in frontend_source
    assert '["view_outsource", "recalculate"].includes(selectedValue)' in frontend_source


def test_stage4_outsource_guidance_and_modal_entries_are_present() -> None:
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function schedulingOutsourceScopeFromText" in frontend_source
    assert "schedulingOutsourceModalIntent(cleanContent)" in frontend_source
    assert "openSchedulingOutsourceModalCard(cleanContent)" in frontend_source
    assert 'actionType: "scheduling.outsource_modal.open"' in frontend_source
    assert "outsource_scope: scope" in frontend_source
    assert "发起工序委外" in frontend_source
    assert "发起零件委外" in frontend_source
    assert "发起模具整套委外" in frontend_source

    assert "moldWholeOutsourceIntent(cleanContent)" in frontend_source
    assert 'actionType: "management.mold_outsource.confirm"' in frontend_source
    assert "openMoldWholeOutsourceConfirmation(moldNo)" in frontend_source

    next_question_block = backend_source.split("def _scheduling_next_question_ui_actions", 1)[1].split(
        "def _scheduling_query_ui_actions",
        1,
    )[0]
    assert "发起工序委外" in next_question_block
    assert "发起零件委外" in next_question_block
    assert "发起模具整套委外" in next_question_block
    assert "阶段三" not in backend_source
    assert "阶段三" not in frontend_source


def test_outsource_suggestion_text_is_handled_before_outsource_modal() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    queue_block = frontend_source.split("function queuePreparedMessage", 1)[1].split(
        "const pendingPartProcessingPartNo",
        1,
    )[0]

    suggestion_entry = "schedulingInlineToolsEnabled && embeddedOutsourceSuggestionIntent(cleanContent)"
    modal_entry = "schedulingInlineToolsEnabled && schedulingOutsourceModalIntent(cleanContent)"
    assert suggestion_entry in queue_block
    assert modal_entry in queue_block
    assert "showEmbeddedOutsourceSuggestionsFromChat(cleanContent)" in queue_block
    assert "openSchedulingOutsourceModalCard(cleanContent)" in queue_block
    assert queue_block.index(suggestion_entry) < queue_block.index(modal_entry)


def test_route_adjustment_text_opens_scheduling_modal() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function schedulingRouteAdjustmentModalIntent" in frontend_source
    assert "schedulingRouteAdjustmentModalIntent(cleanContent)" in frontend_source
    assert "openSchedulingRouteAdjustmentModalCard(cleanContent)" in frontend_source
    assert 'actionType: "scheduling.route_adjustment_modal.open"' in frontend_source
    assert 'view: "route_adjustment"' in frontend_source
    assert 'modal: "route-adjustment"' in frontend_source
    assert "工艺路线调整弹窗" in frontend_source


def test_exception_handling_text_opens_exception_report_form() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    exception_block = frontend_source.split("function exceptionReportIntent", 1)[1].split(
        "function inferExceptionType",
        1,
    )[0]
    assert "异常处理" in exception_block
    assert "处理异常" in exception_block
    assert "exceptionReportIntent(cleanContent)" in frontend_source
    assert "openExceptionReportCard(cleanContent)" in frontend_source


def test_outsource_exception_text_opens_outsource_exception_report_form() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    queue_block = frontend_source.split("function queuePreparedMessage", 1)[1].split(
        "const pendingPartProcessingPartNo",
        1,
    )[0]

    outsource_entry = "outsourceConversationEnabled && exceptionReportIntent(cleanContent)"
    scheduling_entry = "schedulingInlineToolsEnabled && exceptionReportIntent(cleanContent)"
    assert outsource_entry in queue_block
    assert "openOutsourceExceptionReportCard(cleanContent)" in queue_block
    assert scheduling_entry in queue_block
    assert queue_block.index(outsource_entry) < queue_block.index(scheduling_entry)


def test_outsource_exception_form_links_project_order_mold_part() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    erp_source = (AGENT_ROOT.parent.parent / "ruoyi-fastapi-frontend" / "src" / "views" / "ai" / "procurementConversation" / "index.vue").read_text(encoding="utf-8")

    assert "entrustProjectLinkedValues" in frontend_source
    assert "entrustOrderOptionGroupsByProject" in frontend_source
    assert "entrustMoldOptionGroups" in frontend_source
    assert "entrustPartOptionGroups" in frontend_source
    assert "dependsOnKeys" in frontend_source
    assert 'dependsOnKeys: ["relatedDocNo", "projectNo"]' in frontend_source
    assert "listEntrustProjectParts" in frontend_source
    assert "/entrust/project/list" in erp_source
    assert "/entrust/inquiry/order/list" in erp_source
    assert "/entrust/project/" in erp_source


def test_work_order_generation_panel_is_dismissed_for_unrelated_chat_input() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function dismissWorkOrderGenerationPanelForMessage" in frontend_source

    dismiss_block = frontend_source.split("function dismissWorkOrderGenerationPanelForMessage", 1)[1].split(
        "function queuePreparedMessage",
        1,
    )[0]
    assert "workOrderGenerationPanel.visible" in dismiss_block
    assert "workOrderGenerationIntent(content)" in dismiss_block
    assert "setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL)" in dismiss_block

    queue_block = frontend_source.split("function queuePreparedMessage", 1)[1].split(
        "function handleUiActionClick",
        1,
    )[0]
    assert "dismissWorkOrderGenerationPanelForMessage(cleanContent)" in queue_block

    submit_block = frontend_source.split("function handleSubmit", 1)[1].split(
        "function handleAttachClick",
        1,
    )[0]
    assert "dismissWorkOrderGenerationPanelForMessage(content)" in submit_block


def test_stage4_outsource_confirmation_keeps_supplier_identity() -> None:
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    backend_select_block = backend_source.split('if selected == "accept":', 1)[1].split(
        'decision="scheduling.outsource.confirmation_required"',
        1,
    )[0]
    assert 'payload.get("supplierId")' in backend_select_block
    assert 'payload.get("processorId")' in backend_select_block
    assert '"supplierId": supplier_id' in backend_source

    frontend_confirm_block = frontend_source.split("function openSchedulingWriteConfirmationCard", 1)[1].split(
        "function maybeOpenSchedulingSelectionConfirmation",
        1,
    )[0]
    assert "supplierName" in frontend_confirm_block
    assert "supplierId" in frontend_confirm_block
    assert "供应商" in frontend_confirm_block


def test_embedded_preplan_formal_schedule_uses_full_part_code() -> None:
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    frontend_block = frontend_source.split("function openFormalScheduleFromEmbeddedPreplan", 1)[1].split(
        "function openEmbeddedPreplanModal",
        1,
    )[0]
    assert "function schedulingPartWithMold" in frontend_source
    assert "matchingRow" in frontend_block
    assert "schedulingPartWithMold(mold, getString(matchingRow?.part))" in frontend_block
    assert "mold," in frontend_block

    backend_block = backend_source.split("def _scheduling_values_with_context", 1)[1].split(
        "async def _scheduling_enrich_formal_action_values",
        1,
    )[0]
    assert 'preplan_rows = self._list_dicts(merged.get("preplanRows"))' in backend_block
    assert 'self._first_non_empty(matching_row, "mold", "mold_code", "moldNo")' in backend_block
    assert 'merged["part"] = self._scheduling_part_item' in backend_block


def test_embedded_preplan_chat_uses_all_explicit_orders() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    preplan_block = frontend_source.split("function runEmbeddedPreplanFromChat", 1)[1].split(
        "function partProcessingValue",
        1,
    )[0]

    assert "const orders = extractSchedulingOrdersFromText(cleanContent)" in preplan_block
    assert "orders: orders.length ? orders : undefined" in preplan_block
    assert "orders: order ? [order] : undefined" not in preplan_block


def test_embedded_preplan_chat_expands_work_order_ranges() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    extractor_block = frontend_source.split("function extractSchedulingOrdersFromText", 1)[1].split(
        "function extractSchedulingMachineFromText",
        1,
    )[0]

    assert "expandSchedulingWorkOrderRange" in frontend_source
    assert "rangeMatches" in extractor_block
    assert "expandedOrders.push(...expandSchedulingWorkOrderRange" in extractor_block


def test_role_context_participates_in_frontend_session_isolation() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    role_block = source.split("const roleResidentKey = useMemo", 1)[1].split(
        "const routeRoleResidentKey = useMemo",
        1,
    )[0]

    assert "sessionState?.roleResidentKey" in role_block
    assert "sessionState?.roleContextKey" in role_block
    assert "sessionState?.agent_profile" in role_block
    assert "activeRole?.key" in role_block
    assert "function isSchedulingConversationRole" in source
    assert "const schedulingInlineToolsEnabled = isSchedulingConversationRole(effectiveRoleResidentKey);" in source
    assert "schedulingInlineToolsEnabled && embeddedOutsourceSuggestionIntent(cleanContent)" in source

    session_page = (AGENT_ROOT / "frontend" / "src" / "app" / "session" / "[id]" / "page.tsx").read_text(
        encoding="utf-8",
    )
    assert "function sessionBoundRoleKey" in session_page
    assert "currentRole && currentRole !== routeRoleResidentKey" in session_page
    assert "不能用新的角色入口继续复用" in session_page


def test_scheduling_list_orders_does_not_suggest_same_query_again() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    list_orders_block = source.split('if intent == "list_orders":', 1)[1].split('elif intent == "order_parts":', 1)[0]

    assert "看看现在有哪些工单待排产" not in list_orders_block
    assert "查看工单零件" in list_orders_block
    assert "查看工序工时" in list_orders_block


def test_work_order_generation_suggests_preplan_next_step() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    candidate_block = source.split("async function loadProductionWorkOrderCandidates", 1)[1].split(
        "function openProductionWorkOrderGenerationPanel",
        1,
    )[0]
    direct_block = source.split("async function directGenerateProductionWorkOrders", 1)[1].split(
        "function refreshProductionWorkOrderGenerationPanel",
        1,
    )[0]
    suggestion_helper = source.split("function workOrderPreplanSuggestionActions", 1)[1].split(
        "function workOrderBlockCategory",
        1,
    )[0]
    submit_block = source.split("function submitProductionWorkOrderGeneration", 1)[1].split(
        "function handleSubmit",
        1,
    )[0]
    generation_card_block = source.split("function ProductionWorkOrderGenerationCard", 1)[1].split(
        "function GeneratedWorkOrdersCard",
        1,
    )[0]

    assert "workOrderPreplanSuggestionActions(" in source
    assert "workOrderPreplanSuggestionActions(query)" not in candidate_block
    assert "workOrderPreplanSuggestionActions(query, result)" in direct_block
    assert "const candidateQuery = workOrderGenerationPanel.query" in submit_block
    assert "workOrderPreplanSuggestionActions(candidateQuery, result)" in submit_block
    assert "setGeneratedWorkOrderCard({" in submit_block
    assert "appendLocalAssistantMessage(" in submit_block
    assert "suggestedQuestionAction(" in suggestion_helper
    assert "做预排产" in suggestion_helper
    assert "只对本次刚生成的工单" in suggestion_helper
    assert "只对本次刚生成的 ${orderNos.length} 张工单进行预排产" in suggestion_helper
    assert "工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}" in suggestion_helper
    assert 'orderNos.join("、")' not in suggestion_helper
    assert "仅预排本次刚生成的工单" in suggestion_helper
    assert "state.result ?" not in generation_card_block

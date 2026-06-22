import re
from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
AI_RICH_MESSAGE = AGENT_ROOT / "frontend" / "src" / "components" / "AiRichMessage.tsx"
SESSION_CONVERSATION = AGENT_ROOT / "frontend" / "src" / "components" / "SessionConversation.tsx"
SESSION_CONVERSATION_TIMELINE = (
    AGENT_ROOT / "frontend" / "src" / "components" / "SessionConversationTimeline.tsx"
)
SESSION_CONVERSATION_INPUT_ROUTER = (
    AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputRouter.ts"
)
SCHEDULING_CONVERSATION_INTENT = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationIntent.ts"
)
SCHEDULING_CONVERSATION_ACTIONS = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationActions.ts"
)
SCHEDULING_WRITE_CONFIRMATION_INTERACTION = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "writeConfirmationInteraction.ts"
)
SCHEDULING_FORMAL_SCHEDULE_FROM_PREPLAN = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "formalScheduleFromPreplan.ts"
)
SCHEDULING_PREPLAN_SELECTION_CONFIRMATION = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "preplanSelectionConfirmation.ts"
)
SCHEDULING_EMBEDDED_OUTSOURCE_CHOICE = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "embeddedOutsourceChoiceModel.ts"
)
PLATFORM_EVENT_MESSAGES = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "platform" / "conversation" / "eventMessages.ts"
)
PLATFORM_ERP_BRIDGE = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "platform" / "conversation" / "erpBridge.ts"
)
PRODUCTION_WORK_ORDER_CARDS = (
    AGENT_ROOT / "frontend" / "src" / "modules" / "production" / "workOrders" / "WorkOrderGenerationCards.tsx"
)
PRODUCTION_WORK_ORDER_HOOK = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "production"
    / "workOrders"
    / "useProductionWorkOrderGeneration.ts"
)
OUTSOURCE_EXCEPTION_ACTIONS = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "outsource"
    / "exceptionReport"
    / "outsourceExceptionReportActions.ts"
)
OUTSOURCE_MOLD_WHOLE_ACTIONS = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "outsource"
    / "moldWholeOutsource"
    / "moldWholeOutsourceActions.ts"
)
OUTSOURCE_MOLD_WHOLE_MODEL = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "outsource"
    / "moldWholeOutsource"
    / "moldWholeOutsourceModel.ts"
)
OUTSOURCE_MOLD_WHOLE_CONVERSATION = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "outsource"
    / "moldWholeOutsource"
    / "moldWholeOutsourceConversation.ts"
)
OUTSOURCE_EXCEPTION_MODEL = (
    AGENT_ROOT
    / "frontend"
    / "src"
    / "modules"
    / "outsource"
    / "exceptionReport"
    / "outsourceExceptionReportModel.ts"
)
FRONTEND_API = AGENT_ROOT / "frontend" / "src" / "lib" / "api.ts"
BACKEND_SERVICE = AGENT_ROOT / "backend" / "app" / "agent" / "service.py"
SCHEDULING_ACTION_PAYLOADS = (
    AGENT_ROOT / "backend" / "app" / "modules" / "scheduling" / "adapters" / "action_payloads.py"
)
SCHEDULING_QUERY_PRESENTATION = (
    AGENT_ROOT / "backend" / "app" / "modules" / "scheduling" / "adapters" / "query_presentation.py"
)
SCHEDULING_QUERY_HANDLER = (
    AGENT_ROOT / "backend" / "app" / "modules" / "scheduling" / "handlers" / "query.py"
)
SCHEDULING_ACTION_HANDLER = (
    AGENT_ROOT / "backend" / "app" / "modules" / "scheduling" / "handlers" / "actions.py"
)
SCHEDULING_PREPLAN_INTERACTIONS = (
    AGENT_ROOT / "backend" / "app" / "modules" / "scheduling" / "handlers" / "preplan_interactions.py"
)
ERP_PROCUREMENT_CONVERSATION = (
    AGENT_ROOT.parent / "ruoyi-fastapi-frontend" / "src" / "views" / "ai" / "procurementConversation" / "index.vue"
)


def test_scheduling_order_parts_intent_is_deterministic_entry() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    scheduling_routes_source = (
        AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    intent_source = SCHEDULING_CONVERSATION_INTENT.read_text(encoding="utf-8")

    assert "export function schedulingOrderPartsIntent" in intent_source
    assert "extractSchedulingOrderFromText(text)" in intent_source
    assert "零件清单|零件明细|零件列表|零件|件号|part" in intent_source
    assert "function showSchedulingOrderPartsFromChat" in source

    parts_entry = scheduling_routes_source.index("schedulingOrderPartsIntent(content)")
    processing_entry = scheduling_routes_source.index("partProcessingStatusIntent(content)")
    assert parts_entry < processing_entry


def test_scheduling_order_parts_frontend_uses_read_only_parts_endpoint() -> None:
    source = FRONTEND_API.read_text(encoding="utf-8")

    assert "export async function listEmbeddedSchedulingOrderParts" in source
    assert "/scheduling/api/order-scheduling/parts/?order=" in source
    assert "method: \"GET\"" in source


def test_scheduling_urgent_order_view_is_supported_after_intent_match() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    bridge_source = PLATFORM_ERP_BRIDGE.read_text(encoding="utf-8")
    actions_source = SCHEDULING_CONVERSATION_ACTIONS.read_text(encoding="utf-8")

    assert 'return "urgent_order"' in actions_source
    assert 'value === "urgent_order"' in bridge_source
    assert 'view === "urgent_order"' in bridge_source
    assert 'readOnly: "1",' in source

    urgent_query = source.split('view === "gantt"', 1)[1].split('const message =', 1)[0]
    urgent_branch = urgent_query.rsplit(': {', 1)[-1]
    assert 'readOnly: "1"' not in urgent_branch


def test_scheduling_suggested_question_ui_action_prompt_is_preserved() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    event_messages_source = PLATFORM_EVENT_MESSAGES.read_text(encoding="utf-8")

    assert "prompt?: string | null;" in rich_source

    normalize_block = event_messages_source.split("function normalizeUiActions", 1)[1].split(
        "function normalizeMessageWidgets",
        1,
    )[0]
    assert re.search(r"prompt\s*:\s*getString\([^)]*action\.prompt", normalize_block)


def test_scheduling_suggested_question_action_type_exists() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    backend_source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")
    actions_source = SCHEDULING_CONVERSATION_ACTIONS.read_text(encoding="utf-8")

    assert 'action.actionType === "chat.suggested_question.send"' in rich_source
    assert re.search(r'"actionType"\s*:\s*"chat\.suggested_question\.send"', backend_source)
    assert 'SUGGESTED_QUESTION_ACTION = "chat.suggested_question.send"' in actions_source


def test_session_conversation_queues_suggested_question_prompt() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    timeline_source = SESSION_CONVERSATION_TIMELINE.read_text(encoding="utf-8")
    ui_actions_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")

    assert "onUiActionClick=" in timeline_source
    assert "SUGGESTED_QUESTION_ACTION" in source
    assert re.search(r"queuePreparedMessage\(\s*action\.prompt", ui_actions_source)


def test_scheduling_suggested_questions_render_as_compact_guidance() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")

    assert "下一步建议" in rich_source
    assert "ai-suggested-question-chip" in rich_source
    assert ".ai-suggested-question-list" in style_source
    assert "flex-wrap: wrap;" in style_source


def test_embedded_preplan_operation_table_keeps_rows_single_line() -> None:
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")

    table_block = style_source.split(".embedded-preplan-table {", 1)[1].split("}", 1)[0]
    cell_block = style_source.split(".embedded-preplan-table th,", 1)[1].split("}", 1)[0]

    assert "width: max-content;" in table_block
    assert "min-width: 100%;" in table_block
    assert "table-layout: auto;" in table_block
    assert "white-space: nowrap;" in cell_block


def test_scheduling_suggested_question_shortcuts_cover_phase_one_topics() -> None:
    source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")

    for phrase in ["待排产", "工单零件", "工序工时", "预排产", "委外建议", "甘特图", "机台排程"]:
        assert phrase in source


def test_scheduling_preplan_preview_and_result_suggest_safe_next_questions() -> None:
    source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")

    next_question_block = source.split("def scheduling_next_question_ui_actions", 1)[1].split(
        "def scheduling_query_ui_actions",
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
    source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")
    query_handler_source = SCHEDULING_QUERY_HANDLER.read_text(encoding="utf-8")

    query_actions_source = source.split("def scheduling_query_ui_actions", 1)[1].split(
        "def scheduling_query_interaction",
        1,
    )[0]
    ui_action_block = query_actions_source.split('if intent in {"preplan_preview", "preplan_result"}:', 1)[1].split(
        "total =",
        1,
    )[0]
    session_id_helper = source.split("def scheduling_preplan_session_id", 1)[1].split(
        "def scheduling_next_question_ui_actions",
        1,
    )[0]
    assert 'result.get("preplanSessionId")' in session_id_helper
    assert 'result.get("sessionId")' in session_id_helper
    assert "session_id = scheduling_preplan_session_id(result)" in ui_action_block
    assert '"actionType": f"scheduling.query.{intent}"' in ui_action_block
    assert '"riskLevel": "medium"' in ui_action_block
    assert "] + scheduling_next_question_ui_actions(result)" in ui_action_block

    assert 'if intent == "preplan_result" and not str(structured_filters.get("preplanSessionId")' in query_handler_source
    assert 'structured_filters = {**structured_filters, "preplanSessionId": session_id}' in query_handler_source
    assert 'if intent == "outsource_suggestions" and not (' in query_handler_source
    assert 'next_filters["preplanSessionId"] = str(session_id)' in query_handler_source


def test_scheduling_preplan_widget_suggestions_are_merged_on_frontend() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    timeline_source = SESSION_CONVERSATION_TIMELINE.read_text(encoding="utf-8")
    actions_source = SCHEDULING_CONVERSATION_ACTIONS.read_text(encoding="utf-8")

    frontend_preplan_block = actions_source.split('messageHasWidgetType(message, ["scheduling.preplan.preview"])', 1)[1].split(
        'messageHasWidgetType(message, ["scheduling.outsource.suggestion"])',
        1,
    )[0]
    assert "查看委外建议" in frontend_preplan_block
    assert "查看甘特图" in frontend_preplan_block
    assert "查看机台排程" in frontend_preplan_block
    assert "正式排产确认" in frontend_preplan_block
    assert '"high"' in frontend_preplan_block
    assert "if (resource)" in frontend_preplan_block

    merge_block = actions_source.split("export function mergeUiActionsWithSuggestions", 1)[1]
    assert "const suggestions = schedulingSuggestedQuestionActions(message);" in merge_block
    assert "for (const action of [...existing, ...suggestions" in merge_block
    assert "seen.has(key)" in merge_block
    assert "mergeUiActionsWithSuggestions" in source
    assert "mergeUiActionsWithSuggestions(" in timeline_source


def test_stage3_scheduling_confirm_actions_are_guarded() -> None:
    preplan_interactions_source = SCHEDULING_PREPLAN_INTERACTIONS.read_text(encoding="utf-8")
    action_handler_source = SCHEDULING_ACTION_HANDLER.read_text(encoding="utf-8")
    action_payloads_source = SCHEDULING_ACTION_PAYLOADS.read_text(encoding="utf-8")
    scheduling_interactions_source = (
        AGENT_ROOT
        / "frontend"
        / "src"
        / "modules"
        / "scheduling"
        / "interactionActions.ts"
    ).read_text(encoding="utf-8")

    assert "if action_type in action_payloads.ACTION_TYPE_TO_ACTION:" in preplan_interactions_source
    assert "action_payloads.action_for_action_type(action_type)" in action_handler_source
    assert "action_payloads.missing_action_scope(action, values)" in action_handler_source

    action_map_block = action_payloads_source.split("ACTION_TYPE_TO_ACTION = {", 1)[1].split("}", 1)[0]
    assert '"scheduling.route_adjustment.apply": "apply_route_adjustment"' in action_map_block
    assert '"scheduling.gantt.move.confirm": "move_gantt_item"' in action_map_block

    missing_scope_block = action_payloads_source.split("SUPPORTED_ACTIONS:", 1)[1].split(
        "ACTION_TYPE_TO_ACTION",
        1,
    )[0]
    assert '"move_gantt_item":' in missing_scope_block
    assert '"apply_route_adjustment":' in missing_scope_block
    assert "targetResource" in missing_scope_block
    assert "ganttItemId" in missing_scope_block

    assert '["view_outsource", "recalculate"].includes(selectedValue)' in scheduling_interactions_source


def test_stage4_outsource_guidance_and_modal_entries_are_present() -> None:
    backend_source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    input_router_source = SESSION_CONVERSATION_INPUT_ROUTER.read_text(encoding="utf-8")
    input_dispatch_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    scheduling_routes_source = (
        AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    intent_source = SCHEDULING_CONVERSATION_INTENT.read_text(encoding="utf-8")
    actions_source = SCHEDULING_CONVERSATION_ACTIONS.read_text(encoding="utf-8")
    mold_whole_model_source = OUTSOURCE_MOLD_WHOLE_MODEL.read_text(encoding="utf-8")
    mold_whole_conversation_source = OUTSOURCE_MOLD_WHOLE_CONVERSATION.read_text(encoding="utf-8")

    assert "export function schedulingOutsourceScopeFromText" in intent_source
    assert "schedulingOutsourceModalIntent(content)" in scheduling_routes_source
    assert "openSchedulingOutsourceModalCard(route.content)" in input_dispatch_source
    assert 'actionType: "scheduling.outsource_modal.open"' in frontend_source
    assert "outsource_scope: scope" in frontend_source
    assert "发起工序委外" in actions_source
    assert "发起零件委外" in actions_source
    assert "发起模具整套委外" in actions_source

    assert "moldWholeOutsourceIntent(content)" in scheduling_routes_source
    assert 'actionType: "management.mold_outsource.confirm"' in mold_whole_model_source
    assert "export function hasRecentMoldOutsourcePrompt" in mold_whole_conversation_source
    assert "export function isBareMoldNoText" in mold_whole_conversation_source
    assert "export function resolvePendingMoldWholeOutsourceFollowup" in mold_whole_conversation_source
    assert "requireBareContent = false" in mold_whole_conversation_source
    assert "if (requireBareContent && !bareMoldNo)" in mold_whole_conversation_source
    assert "bareMoldNo && hasRecentMoldWholeOutsourceContext" in mold_whole_conversation_source
    assert "resolvePendingMoldWholeOutsourceFollowup({" in input_router_source
    assert "requireBareContent: true" in input_router_source
    assert "function hasRecentMoldOutsourcePrompt" not in frontend_source
    assert "function isBareMoldNoText" not in frontend_source
    assert "function hasRecentMoldWholeOutsourceContext" not in frontend_source
    assert "openMoldWholeOutsourceConfirmation(route.moldNo)" in input_dispatch_source

    next_question_block = backend_source.split("def scheduling_next_question_ui_actions", 1)[1].split(
        "def scheduling_query_ui_actions",
        1,
    )[0]
    assert "发起工序委外" in next_question_block
    assert "发起零件委外" in next_question_block
    assert "发起模具整套委外" in next_question_block
    assert "阶段三" not in backend_source
    assert "阶段三" not in frontend_source


def test_outsource_suggestion_text_is_handled_before_outsource_modal() -> None:
    input_dispatch_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    scheduling_routes_source = (
        AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")

    route_block = scheduling_routes_source.split("export function registerSchedulingConversationInputRoutes", 1)[1]

    suggestion_entry = "embeddedOutsourceSuggestionIntent(content)"
    modal_entry = "schedulingOutsourceModalIntent(content)"
    assert suggestion_entry in route_block
    assert modal_entry in route_block
    assert "showEmbeddedOutsourceSuggestionsFromChat(route.content)" in input_dispatch_source
    assert "openSchedulingOutsourceModalCard(route.content)" in input_dispatch_source
    assert route_block.index(suggestion_entry) < route_block.index(modal_entry)


def test_route_adjustment_text_opens_scheduling_modal() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    input_dispatch_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    scheduling_routes_source = (
        AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    intent_source = SCHEDULING_CONVERSATION_INTENT.read_text(encoding="utf-8")

    assert "export function schedulingRouteAdjustmentModalIntent" in intent_source
    assert "schedulingRouteAdjustmentModalIntent(content)" in scheduling_routes_source
    assert "openSchedulingRouteAdjustmentModalCard(route.content)" in input_dispatch_source
    assert 'actionType: "scheduling.route_adjustment_modal.open"' in frontend_source
    assert 'view: "route_adjustment"' in frontend_source
    assert 'modal: "route-adjustment"' in frontend_source
    assert "工艺路线调整弹窗" in frontend_source


def test_exception_handling_text_opens_exception_report_form() -> None:
    input_dispatch_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    input_router_source = SESSION_CONVERSATION_INPUT_ROUTER.read_text(encoding="utf-8")
    intent_source = SCHEDULING_CONVERSATION_INTENT.read_text(encoding="utf-8")

    exception_block = intent_source.split("export function exceptionReportIntent", 1)[1].split(
        "export function inferExceptionType",
        1,
    )[0]
    assert "异常处理" in exception_block
    assert "处理异常" in exception_block
    assert "exceptionReportIntent(content)" in input_router_source
    assert "openExceptionReportCard(route.content)" in input_dispatch_source


def test_outsource_exception_text_opens_outsource_exception_report_form() -> None:
    input_dispatch_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    input_router_source = SESSION_CONVERSATION_INPUT_ROUTER.read_text(encoding="utf-8")

    route_block = input_router_source.split("export function resolveSessionConversationInputRoute", 1)[1]

    outsource_entry = "context.outsourceConversationEnabled && exceptionReportIntent(content)"
    scheduling_entry = "context.schedulingInlineToolsEnabled && exceptionReportIntent(content)"
    assert outsource_entry in route_block
    assert "openOutsourceExceptionReportCard(route.content)" in input_dispatch_source
    assert scheduling_entry in route_block
    assert route_block.index(outsource_entry) < route_block.index(scheduling_entry)


def test_outsource_exception_form_links_project_order_mold_part() -> None:
    outsource_exception_actions = OUTSOURCE_EXCEPTION_ACTIONS.read_text(encoding="utf-8")
    outsource_exception_model = OUTSOURCE_EXCEPTION_MODEL.read_text(encoding="utf-8")
    erp_source = ERP_PROCUREMENT_CONVERSATION.read_text(encoding="utf-8")

    assert "entrustProjectLinkedValues" not in outsource_exception_actions
    assert "entrustProjectLinkedValues" in outsource_exception_model
    assert "entrustOrderOptionGroupsByProject" in outsource_exception_model
    assert "entrustMoldOptionGroups" in outsource_exception_model
    assert "entrustPartOptionGroups" in outsource_exception_model
    assert "dependsOnKeys" in outsource_exception_model
    assert 'dependsOnKeys: ["relatedDocNo", "projectNo"]' in outsource_exception_model
    assert "listEntrustProjectParts" in outsource_exception_actions
    assert "/entrust/project/list" in erp_source
    assert "/entrust/inquiry/order/list" in erp_source
    assert "/entrust/project/" in erp_source


def test_work_order_generation_panel_is_dismissed_for_unrelated_chat_input() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    hook_source = PRODUCTION_WORK_ORDER_HOOK.read_text(encoding="utf-8")

    assert "dismissForMessage: dismissWorkOrderGenerationPanelForMessage" in frontend_source
    assert "const dismissForMessage" in hook_source

    dismiss_block = hook_source.split("const dismissForMessage", 1)[1].split(
        "return {",
        1,
    )[0]
    assert "current.visible" in dismiss_block
    assert "current.submitting" in dismiss_block
    assert "workOrderGenerationIntent(content)" in dismiss_block
    assert "return EMPTY_WORK_ORDER_GENERATION_PANEL" in dismiss_block

    queue_block = frontend_source.split("function queuePreparedMessage", 1)[1].split(
        "function handleUiActionClick",
        1,
    )[0]
    assert "dismissWorkOrderGenerationPanelForMessage(cleanContent)" in queue_block

    submit_block = frontend_source.split("function handleSubmit", 1)[1].split(
        "function handleAttachClick",
        1,
    )[0]
    assert "dismissWorkOrderGenerationPanelForMessage(" not in submit_block


def test_stage4_outsource_confirmation_keeps_supplier_identity() -> None:
    action_payloads_source = SCHEDULING_ACTION_PAYLOADS.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    confirmation_source = SCHEDULING_WRITE_CONFIRMATION_INTERACTION.read_text(encoding="utf-8")

    backend_select_block = action_payloads_source.split("def outsource_selection_confirmation_values", 1)[1].split(
        "def outsource_selection_confirmation_interaction",
        1,
    )[0]
    assert 'payload.get("supplierId")' in backend_select_block
    assert 'payload.get("processorId")' in backend_select_block
    assert '"supplierId": supplier_id' in action_payloads_source

    frontend_confirm_block = frontend_source.split("function openSchedulingWriteConfirmationCard", 1)[1].split(
        "function maybeOpenSchedulingSelectionConfirmation",
        1,
    )[0]
    assert "schedulingWriteConfirmationInteraction(actionType, values)" in frontend_confirm_block
    assert "supplierName" not in frontend_confirm_block
    assert "supplierId" not in frontend_confirm_block
    assert "supplierName" in confirmation_source
    assert "supplierId" in confirmation_source
    assert "供应商" in confirmation_source


def test_embedded_preplan_selection_confirmation_maps_to_write_cards() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    selection_source = SCHEDULING_PREPLAN_SELECTION_CONFIRMATION.read_text(encoding="utf-8")

    frontend_block = frontend_source.split("function maybeOpenSchedulingSelectionConfirmation", 1)[1].split(
        "function handleEmbeddedOutsourceChoice",
        1,
    )[0]
    assert "schedulingPreplanSelectionConfirmation(values, submission.value)" in frontend_block
    assert "openSchedulingWriteConfirmationCard(confirmation.actionType, confirmation.values)" in frontend_block
    assert "selectedValue === \"formal_schedule\"" not in frontend_block
    assert "selectedValue === \"batch_schedule\"" not in frontend_block

    assert "selectedValue === \"formal_schedule\"" in selection_source
    assert "selectedValue === \"batch_schedule\"" in selection_source
    assert "scheduling.formal_schedule.confirm" in selection_source
    assert "scheduling.batch_schedule.confirm" in selection_source
    assert "action: values.action ?? \"run\"" in selection_source


def test_embedded_outsource_choice_keeps_supplier_identity_in_model() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    choice_source = SCHEDULING_EMBEDDED_OUTSOURCE_CHOICE.read_text(encoding="utf-8")

    result_block = frontend_source.split("function handleEmbeddedOutsourceChoice", 1)[1].split(
        "function openFormalScheduleFromEmbeddedPreplan",
        1,
    )[0]
    assert "embeddedOutsourceChoiceResult(values)" in result_block
    assert "supplierId" not in result_block
    assert "supplierName" not in result_block

    assert "const supplierId = String(values.supplierId ?? \"\")" in choice_source
    assert "selectedSupplier" in choice_source
    assert "supplierId: supplierId || null" in choice_source
    assert "supplierName: selectedSupplier?.name ?? null" in choice_source
    assert "selectedOutsourceRows: effectiveSelectedRows" in choice_source
    assert "scheduling.outsource.confirm" in choice_source


def test_embedded_preplan_formal_schedule_uses_full_part_code() -> None:
    backend_source = SCHEDULING_ACTION_PAYLOADS.read_text(encoding="utf-8")
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    formal_schedule_source = SCHEDULING_FORMAL_SCHEDULE_FROM_PREPLAN.read_text(encoding="utf-8")

    frontend_block = frontend_source.split("function openFormalScheduleFromEmbeddedPreplan", 1)[1].split(
        "function openEmbeddedPreplanModal",
        1,
    )[0]
    assert "embeddedPreplanFormalScheduleDecision(values)" in frontend_block
    assert "function schedulingPartWithMold" not in frontend_source
    assert "matchingRow" not in frontend_block
    assert "function schedulingPartWithMold" in formal_schedule_source
    assert "matchingRow" in formal_schedule_source
    assert "schedulingPartWithMold(mold, getString(matchingRow?.part))" in formal_schedule_source
    assert "mold," in formal_schedule_source

    backend_block = backend_source.split("def values_with_context", 1)[1].split(
        "def has_part",
        1,
    )[0]
    assert 'preplan_rows = list_dicts(merged.get("preplanRows"))' in backend_block
    assert 'first_non_empty(matching_row, "mold", "mold_code", "moldNo")' in backend_block
    assert 'merged["part"] = scheduling_part_item' in backend_block


def test_embedded_preplan_chat_uses_all_explicit_orders() -> None:
    frontend_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    preplan_block = frontend_source.split("function runEmbeddedPreplanFromChat", 1)[1].split(
        "function showSchedulingOrderPartsFromChat",
        1,
    )[0]

    assert "const orders = extractSchedulingOrdersFromText(cleanContent)" in preplan_block
    assert "orders: orders.length ? orders : undefined" in preplan_block
    assert "orders: order ? [order] : undefined" not in preplan_block


def test_embedded_preplan_chat_expands_work_order_ranges() -> None:
    actions_source = SCHEDULING_CONVERSATION_ACTIONS.read_text(encoding="utf-8")

    extractor_block = actions_source.split("function extractSchedulingOrdersFromText", 1)[1].split(
        "export function extractSchedulingModeFromText",
        1,
    )[0]

    assert "function expandSchedulingWorkOrderRange" in actions_source
    assert "rangeMatches" in extractor_block
    assert "expandedOrders.push(...expandSchedulingWorkOrderRange" in extractor_block


def test_role_context_participates_in_frontend_session_isolation() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")
    input_router_source = SESSION_CONVERSATION_INPUT_ROUTER.read_text(encoding="utf-8")
    scheduling_routes_source = (
        AGENT_ROOT / "frontend" / "src" / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    role_state_source = (
        AGENT_ROOT / "frontend" / "src" / "components" / "useSessionConversationRoleState.ts"
    ).read_text(encoding="utf-8")
    role_profiles_source = (AGENT_ROOT / "frontend" / "src" / "lib" / "roleProfiles.ts").read_text(
        encoding="utf-8",
    )
    role_block = role_state_source.split("const roleResidentKey = useMemo", 1)[1].split(
        "const routeRoleResidentKey = useMemo",
        1,
    )[0]

    assert "sessionState?.roleResidentKey" in role_block
    assert "sessionState?.roleContextKey" in role_block
    assert "sessionState?.agent_profile" not in role_block
    assert "activeRole?.key" in role_block
    assert "export function isSchedulingConversationRole" in role_profiles_source
    assert "@/lib/roleProfiles" in source
    assert "const schedulingInlineToolsEnabled = isSchedulingConversationRole(effectiveRoleResidentKey);" in source
    assert "schedulingInlineToolsEnabled," in source
    assert "context.schedulingInlineToolsEnabled" in input_router_source
    assert "embeddedOutsourceSuggestionIntent(content)" in scheduling_routes_source

    session_page = (AGENT_ROOT / "frontend" / "src" / "app" / "session" / "[id]" / "page.tsx").read_text(
        encoding="utf-8",
    )
    assert "sessionBoundRoleResidentKey" in session_page
    assert "currentRole && currentRole !== routeRoleResidentKey" in session_page
    assert "不能用新的角色入口继续复用" in session_page


def test_scheduling_list_orders_does_not_suggest_same_query_again() -> None:
    source = SCHEDULING_QUERY_PRESENTATION.read_text(encoding="utf-8")

    list_orders_block = source.split('if intent == "list_orders":', 1)[1].split('elif intent == "order_parts":', 1)[0]

    assert "看看现在有哪些工单待排产" not in list_orders_block
    assert "查看工单零件" in list_orders_block
    assert "查看工序工时" in list_orders_block


def test_work_order_generation_suggests_preplan_next_step() -> None:
    source = PRODUCTION_WORK_ORDER_HOOK.read_text(encoding="utf-8")
    work_order_source = PRODUCTION_WORK_ORDER_CARDS.read_text(encoding="utf-8")

    candidate_block = source.split("const loadCandidates", 1)[1].split(
        "const openPanel",
        1,
    )[0]
    direct_block = source.split("const directGenerate", 1)[1].split(
        "const refreshPanel",
        1,
    )[0]
    suggestion_helper = work_order_source.split("export function workOrderPreplanSuggestionActions", 1)[1].split(
        "export function workOrderBlockCategory",
        1,
    )[0]
    submit_block = source.split("const submit", 1)[1].split(
        "const dismissForMessage",
        1,
    )[0]
    generation_card_block = work_order_source.split("export function ProductionWorkOrderGenerationCard", 1)[1].split(
        "export function GeneratedWorkOrdersCard",
        1,
    )[0]

    assert "workOrderPreplanSuggestionActions(" in source
    assert "workOrderPreplanSuggestionActions(query)" not in candidate_block
    assert "workOrderPreplanSuggestionActions(query, result)" in direct_block
    assert "const candidateQuery = workOrderGenerationPanel.query" in submit_block
    assert "workOrderPreplanSuggestionActions(candidateQuery, result)" in submit_block
    assert "setGeneratedWorkOrderCard({" in submit_block
    assert "appendAssistantMessage(" in submit_block
    assert "suggestedQuestionAction(" in suggestion_helper
    assert "做预排产" in suggestion_helper
    assert "只对本次刚生成的工单" in suggestion_helper
    assert "只对本次刚生成的 ${orderNos.length} 张工单进行预排产" in suggestion_helper
    assert "工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}" in suggestion_helper
    assert 'orderNos.join("、")' not in suggestion_helper
    assert "仅预排本次刚生成的工单" in suggestion_helper
    assert "state.result ?" not in generation_card_block

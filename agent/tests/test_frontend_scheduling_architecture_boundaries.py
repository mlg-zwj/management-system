from __future__ import annotations

from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"


def test_scheduling_conversation_intent_helpers_are_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    intent_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "conversationIntent.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/conversationIntent" in session_conversation
    for marker in [
        "function embeddedPreplanIntent(",
        "function formalSchedulingIntent(",
        "function batchSchedulingIntent(",
        "function embeddedOutsourceSuggestionIntent(",
        "function moldWholeOutsourceIntent(",
        "function schedulingOutsourceModalIntent(",
        "function schedulingOutsourceScopeFromText(",
        "function inferExceptionType(",
        "function inferExceptionLevel(",
        "function extractExceptionAffectedResource(",
        "function extractExceptionAffectedQty(",
        "function extractExceptionEstHours(",
        "function buildExceptionReportQuery(",
        "function buildOutsourceExceptionReportQuery(",
        "function extractMoldNoFromText(",
        "function splitMoldPartCode(",
        "function extractPartNoFromText(",
        "function resolvePartProcessingQuery(",
        "function extractSchedulingOrderFromText(",
        "function extractSchedulingMachineFromText(",
        "function schedulingPageContext(",
        "function outsourcePageContext(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function embeddedPreplanIntent(",
        "export function formalSchedulingIntent(",
        "export function batchSchedulingIntent(",
        "export function embeddedOutsourceSuggestionIntent(",
        "export function moldWholeOutsourceIntent(",
        "export function schedulingOutsourceModalIntent(",
        "export function schedulingOutsourceScopeFromText(",
        "export function inferExceptionType(",
        "export function inferExceptionLevel(",
        "export function extractExceptionAffectedResource(",
        "export function extractExceptionAffectedQty(",
        "export function extractExceptionEstHours(",
        "export function buildExceptionReportQuery(",
        "export function buildOutsourceExceptionReportQuery(",
        "export function extractMoldNoFromText(",
        "export function splitMoldPartCode(",
        "export function extractPartNoFromText(",
        "export function resolvePartProcessingQuery(",
        "export function extractSchedulingOrderFromText(",
        "export function extractSchedulingMachineFromText(",
        "export function schedulingPageContext(",
        "export function outsourcePageContext(",
    ]:
        assert marker in intent_module


def test_scheduling_conversation_actions_are_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    actions_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "conversationActions.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/conversationActions" in session_conversation
    for marker in [
        "const SUGGESTED_QUESTION_ACTION =",
        "function schedulingViewIntent(",
        "function extractSchedulingOrdersFromText(",
        "function extractSchedulingModeFromText(",
        "function schedulingSuggestedQuestionActions(",
        "function mergeUiActionsWithSuggestions(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export const SUGGESTED_QUESTION_ACTION",
        "export function schedulingViewIntent(",
        "export function extractSchedulingOrdersFromText(",
        "export function extractSchedulingModeFromText(",
        "export function schedulingSuggestedQuestionActions(",
        "export function mergeUiActionsWithSuggestions(",
    ]:
        assert marker in actions_module


def test_scheduling_write_confirmation_interaction_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    session_model = (FRONTEND_SRC / "components" / "sessionConversationModel.ts").read_text(
        encoding="utf-8"
    )
    write_confirmation_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "writeConfirmationInteraction.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/writeConfirmationInteraction" in session_conversation
    wrapper_block = session_conversation.split("function openSchedulingWriteConfirmationCard", 1)[1].split(
        "function maybeOpenSchedulingSelectionConfirmation",
        1,
    )[0]
    assert "schedulingWriteConfirmationAssistantMessage()" in wrapper_block
    assert "schedulingWriteConfirmationInteraction(actionType, values)" in wrapper_block

    for marker in [
        "const scopeItems",
        "confirmationSource",
        "supplierName",
        "supplierId",
        "确认后会提交委外处理。",
    ]:
        assert marker not in wrapper_block
        assert marker in write_confirmation_module

    assert "schedulingIdempotencyKey(" not in session_model
    for marker in [
        "export function schedulingIdempotencyKey(",
        "export function schedulingWriteConfirmationAssistantMessage(",
        "export function schedulingWriteConfirmationInteraction(",
        "confirmationSource: \"frontend_interaction_card\"",
        "确认正式排产",
        "确认批量正式排产",
        "确认委外处理",
        "供应商",
    ]:
        assert marker in write_confirmation_module

    for marker in [
        "appendLocalAssistantMessage",
        "setEmbeddedPreplanModal",
        "useEffect(",
        "useState(",
        "window.",
    ]:
        assert marker not in write_confirmation_module


def test_scheduling_selection_confirmation_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    selection_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "preplanSelectionConfirmation.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/preplanSelectionConfirmation" in session_conversation
    wrapper_block = session_conversation.split("function maybeOpenSchedulingSelectionConfirmation", 1)[1].split(
        "function handleEmbeddedOutsourceChoice",
        1,
    )[0]
    assert "schedulingPreplanSelectionConfirmation(values, submission.value)" in wrapper_block
    assert "openSchedulingWriteConfirmationCard(confirmation.actionType, confirmation.values)" in wrapper_block

    for marker in [
        "selectedValue === \"formal_schedule\"",
        "selectedValue === \"batch_schedule\"",
        "scheduling.formal_schedule.confirm",
        "scheduling.batch_schedule.confirm",
        "action: values.action ?? \"run\"",
    ]:
        assert marker not in wrapper_block
        assert marker in selection_module

    for marker in [
        "export type SchedulingPreplanSelectionConfirmation",
        "export function schedulingPreplanSelectionConfirmation(",
    ]:
        assert marker in selection_module

    for marker in [
        "openSchedulingWriteConfirmationCard",
        "appendLocalAssistantMessage",
        "setEmbeddedPreplanModal",
        "useEffect(",
        "useState(",
        "window.",
    ]:
        assert marker not in selection_module


def test_embedded_preplan_presentation_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    presentation_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "embeddedPreplanPresentation.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/embeddedPreplanPresentation" in session_conversation
    for marker in [
        "function parsePreplanDateTime(",
        "function formatPreplanDateTime(",
        "function formatPreplanFullMinute(",
        "function formatPreplanTimeRange(",
        "function formatPreplanDuration(",
        "function formatRiskLevel(",
        "function buildEmbeddedPreplanWidget(",
        "function buildEmbeddedPreplanInteraction(",
        "function embeddedPreplanAnalysisMessage(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function parsePreplanDateTime(",
        "export function formatPreplanDateTime(",
        "export function formatPreplanFullMinute(",
        "export function formatPreplanTimeRange(",
        "export function formatPreplanDuration(",
        "export function formatRiskLevel(",
        "export function buildEmbeddedPreplanWidget(",
        "export function buildEmbeddedPreplanInteraction(",
        "export function embeddedPreplanAnalysisMessage(",
    ]:
        assert marker in presentation_module


def test_embedded_preplan_formal_schedule_decision_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    formal_schedule_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "formalScheduleFromPreplan.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/formalScheduleFromPreplan" in session_conversation
    wrapper_block = session_conversation.split("function openFormalScheduleFromEmbeddedPreplan", 1)[1].split(
        "function openEmbeddedPreplanModal",
        1,
    )[0]
    assert "embeddedPreplanFormalScheduleDecision(values)" in wrapper_block
    assert "appendLocalAssistantMessage(decision.message, decision.title)" in wrapper_block
    assert "openSchedulingWriteConfirmationCard(decision.actionType, decision.values)" in wrapper_block

    for marker in [
        "preplanRows",
        "timelineRows",
        "operationRows",
        "uniqueNonEmptyStrings(",
        "schedulingPartWithMold(",
        "batchScope: \"explicit_orders\"",
        "preplanSource: \"embedded_preplan\"",
    ]:
        assert marker not in wrapper_block
        assert marker in formal_schedule_module

    for marker in [
        "export function embeddedPreplanFormalScheduleDecision(",
        "function uniqueNonEmptyStrings(",
        "function schedulingPartWithMold(",
        "scheduling.batch_schedule.confirm",
        "scheduling.formal_schedule.confirm",
        "预排结果里没有可用于正式排产的工单号",
    ]:
        assert marker in formal_schedule_module

    for marker in [
        "appendLocalAssistantMessage",
        "openSchedulingWriteConfirmationCard",
        "setEmbeddedPreplanModal",
        "useEffect(",
        "useState(",
        "window.",
    ]:
        assert marker not in formal_schedule_module


def test_embedded_preplan_modal_state_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    modal_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "embeddedPreplanModalModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/embeddedPreplanModalModel" in session_conversation
    wrapper_block = session_conversation.split("function openEmbeddedPreplanModal", 1)[1].split(
        "function resolveStandardInteractionRequest",
        1,
    )[0]
    assert "embeddedPreplanOpenDecision(submission.value, values)" in wrapper_block
    assert "openEmbeddedOutsourceChoiceCard(values)" in wrapper_block
    assert "openFormalScheduleFromEmbeddedPreplan(values)" in wrapper_block
    assert "setEmbeddedPreplanModal(decision.state)" in wrapper_block

    for marker in [
        "getRecord(values.timelineSection)",
        "getRecord(values.outsourceSection)",
        "getRecord(values.operationSection)",
        "supplierSection",
        "fallbackTitle",
        "本次预排没有委外工序或额外委外建议",
    ]:
        assert marker not in wrapper_block
        assert marker in modal_module

    for marker in [
        "export type EmbeddedPreplanModalKind",
        "export type EmbeddedPreplanModalState",
        "export type EmbeddedPreplanOpenDecision",
        "export function embeddedPreplanModalState(",
        "export function embeddedPreplanOpenDecision(",
        "{ kind: \"outsource_choice\" }",
        "{ kind: \"formal_schedule\" }",
        "{ kind: \"modal\", state: embeddedPreplanModalState(selectedValue, values) }",
    ]:
        assert marker in modal_module

    for marker in [
        "openEmbeddedOutsourceChoiceCard",
        "openFormalScheduleFromEmbeddedPreplan",
        "setEmbeddedPreplanModal",
        "useEffect(",
        "useState(",
        "window.",
    ]:
        assert marker not in modal_module


def test_embedded_preplan_dialog_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    dialog = (
        FRONTEND_SRC / "modules" / "scheduling" / "EmbeddedPreplanDialog.tsx"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/EmbeddedPreplanDialog" in session_conversation
    assert "<EmbeddedPreplanDialog" in session_conversation
    for marker in [
        "className=\"embedded-preplan-dialog",
        "<table className=\"embedded-preplan-table\">",
        "预排产分析",
    ]:
        assert marker not in session_conversation
        assert marker in dialog
    for marker in [
        "embeddedPreplanModal.stats.map",
        "embeddedPreplanModal.sections.map",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function EmbeddedPreplanDialog(",
        "import type { EmbeddedPreplanModalState",
        "state.stats.map",
        "state.sections.map",
        "section.columns ?? []",
        "section.rows ?? []",
        "onClick={(event) => event.stopPropagation()}",
    ]:
        assert marker in dialog


def test_embedded_outsource_choice_model_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    choice_module = (
        FRONTEND_SRC / "modules" / "scheduling" / "embeddedOutsourceChoiceModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/embeddedOutsourceChoiceModel" in session_conversation
    prompt_block = session_conversation.split("function openEmbeddedOutsourceChoiceCard", 1)[1].split(
        "function openSchedulingViewCard",
        1,
    )[0]
    result_block = session_conversation.split("function handleEmbeddedOutsourceChoice", 1)[1].split(
        "function openFormalScheduleFromEmbeddedPreplan",
        1,
    )[0]

    assert "embeddedOutsourceChoicePrompt(values)" in prompt_block
    assert "appendLocalAssistantMessage(prompt.message, prompt.title)" in prompt_block
    assert "appendLocalAssistantMessage(prompt.message, prompt.title, undefined, prompt.interaction)" in prompt_block
    assert "embeddedOutsourceChoiceResult(values)" in result_block
    assert "appendLocalAssistantMessage(result.message, result.title, result.widgets)" in result_block
    assert "setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey))" in result_block
    assert "openSchedulingWriteConfirmationCard(result.confirmation.actionType, result.confirmation.values)" in result_block
    assert "touchSession(sessionId)" in result_block

    for marker in [
        "supplierCandidates",
        "selectedOutsourceKeys",
        "selectedSupplier",
        "supplierName",
        "decisionText",
        "selectedOutsourceRows",
        "formatPreplanFullMinute",
        "embedded.outsource.choose",
    ]:
        assert marker not in prompt_block
        assert marker not in result_block
        assert marker in choice_module

    for marker in [
        "export type EmbeddedOutsourceChoiceResult",
        "export function embeddedOutsourceChoicePrompt(",
        "export function embeddedOutsourceChoiceResult(",
        "scheduling.outsource.confirm",
        "委外人工选择预览",
        "候选供应商",
        "确认前不会写入排产系统",
    ]:
        assert marker in choice_module

    for marker in [
        "appendLocalAssistantMessage",
        "setSubmittedInteractionKeys",
        "openSchedulingWriteConfirmationCard",
        "touchSession",
        "useEffect(",
        "useState(",
        "window.",
    ]:
        assert marker not in choice_module


def test_scheduling_query_presentation_is_owned_by_scheduling_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    query_presentation = (
        FRONTEND_SRC / "modules" / "scheduling" / "queryPresentation.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/scheduling/queryPresentation" in session_conversation
    for marker in [
        "function partProcessingValue(",
        "function partProcessingText(",
        "function partProcessingDateTimeText(",
        "function partProcessingOutsourceText(",
        "function partProcessingProgressText(",
        "function partProcessingOperationText(",
        "function partProcessingTimeRange(",
        "function partProcessingTimeValue(",
        "function buildPartProcessingWidget(",
        "function buildSchedulingOrderPartsWidget(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function partProcessingValue(",
        "export function partProcessingText(",
        "export function partProcessingDateTimeText(",
        "export function partProcessingOutsourceText(",
        "export function partProcessingProgressText(",
        "export function partProcessingOperationText(",
        "export function partProcessingTimeRange(",
        "export function partProcessingTimeValue(",
        "export function buildPartProcessingWidget(",
        "export function buildSchedulingOrderPartsWidget(",
    ]:
        assert marker in query_presentation

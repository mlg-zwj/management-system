from __future__ import annotations

from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"


def test_production_work_order_generation_is_owned_by_production_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "WorkOrderGenerationCards.tsx"
    ).read_text(encoding="utf-8")
    inline_cards = (
        FRONTEND_SRC / "components" / "SessionConversationInlineCards.tsx"
    ).read_text(encoding="utf-8")
    timeline_model = (
        FRONTEND_SRC / "components" / "sessionConversationTimelineModel.ts"
    ).read_text(encoding="utf-8")
    intent_module = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "workOrderGenerationIntent.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/workOrders/WorkOrderGenerationCards" in inline_cards + timeline_model
    for marker in [
        "type WorkOrderCandidateRow =",
        "type WorkOrderGenerationPanelState =",
        "type GeneratedWorkOrderCardState =",
        "const EMPTY_WORK_ORDER_GENERATION_PANEL",
        "function normalizeProductionWorkOrderCandidate(",
        "function workOrderGenerationIntent(",
        "function extractWorkOrderCandidateQuery(",
        "function workOrderGenerationStats(",
        "function blockedWorkOrderReasonMessage(",
        "function ProductionWorkOrderGenerationCard(",
        "function GeneratedWorkOrdersCard(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type WorkOrderCandidateRow =",
        "export type WorkOrderGenerationPanelState =",
        "export type GeneratedWorkOrderCardState =",
        "export const EMPTY_WORK_ORDER_GENERATION_PANEL",
        "export function normalizeProductionWorkOrderCandidate(",
        "export function extractWorkOrderCandidateQuery(",
        "export function workOrderGenerationStats(",
        "export function blockedWorkOrderReasonMessage(",
        "export function ProductionWorkOrderGenerationCard(",
        "export function GeneratedWorkOrdersCard(",
    ]:
        assert marker in module
    assert "workOrderGenerationIntent" in module
    assert "export function workOrderGenerationIntent(" in intent_module
    assert "export function workOrderGenerationIntentMode(" in intent_module


def test_production_work_order_generation_controller_is_owned_by_production_hook() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    hook = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "useProductionWorkOrderGeneration.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/workOrders/useProductionWorkOrderGeneration" in session_conversation
    assert "useProductionWorkOrderGeneration({" in session_conversation
    for marker in [
        "listProductionWorkOrderCandidates",
        "generateProductionWorkOrders",
        "normalizeProductionWorkOrderCandidate(",
        "setWorkOrderGenerationPanel",
        "setGeneratedWorkOrderCard",
        "blockedWorkOrderReasonMessage(",
        "workOrderPreplanSuggestionActions(",
    ]:
        assert marker not in session_conversation
        assert marker in hook
    for marker in [
        "const loadCandidates",
        "const directGenerate",
        "const submit",
        "const dismissForMessage",
        "export function useProductionWorkOrderGeneration",
    ]:
        assert marker in hook


def test_production_cost_sheet_preview_is_owned_by_production_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "costSheet"
        / "CostSheetPreview.tsx"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/costSheet/CostSheetPreview" in session_conversation
    for marker in [
        "type CostSheetPreviewColumn =",
        "type CostSheetPreviewSheet =",
        "type CostSheetPreview =",
        "function normalizeCostSheetPreview(",
        "function costSheetPreviewForMessage(",
        "function withoutCostSheetPreviewWidgets(",
        "function CostSheetPreviewTable(",
        "function CostSheetPreviewCard(",
        "function CostSheetPreviewModal(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type CostSheetPreviewColumn =",
        "export type CostSheetPreviewSheet =",
        "export type CostSheetPreview =",
        "export function normalizeCostSheetPreview(",
        "export function costSheetPreviewForMessage",
        "export function withoutCostSheetPreviewWidgets",
        "function CostSheetPreviewTable(",
        "export function CostSheetPreviewCard(",
        "export function CostSheetPreviewModal(",
    ]:
        assert marker in module


def test_production_mold_zip_progress_is_owned_by_production_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "moldZip"
        / "MoldZipImportProgress.tsx"
    ).read_text(encoding="utf-8")
    inline_cards = (
        FRONTEND_SRC / "components" / "SessionConversationInlineCards.tsx"
    ).read_text(encoding="utf-8")
    timeline_model = (
        FRONTEND_SRC / "components" / "sessionConversationTimelineModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/moldZip/MoldZipImportProgress" in inline_cards + timeline_model
    for marker in [
        "type MoldZipProgress =",
        "const MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT",
        "function normalizeMoldZipProgress(",
        "function resolveMoldZipImportStatus(",
        "function resolveMoldZipImportStage(",
        "function moldZipProgressPercent(",
        "function isMoldZipImportFinished(",
        "function moldZipPollInterval(",
        "function ProductionMoldZipImportCard(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type MoldZipProgress =",
        "const MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT",
        "export function normalizeMoldZipProgress(",
        "export function resolveMoldZipImportStatus(",
        "export function resolveMoldZipImportStage(",
        "export function moldZipProgressPercent(",
        "export function isMoldZipImportFinished(",
        "export function moldZipPollInterval(",
        "export function ProductionMoldZipImportCard(",
    ]:
        assert marker in module


def test_session_conversation_inline_cards_are_split_from_shell() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    inline_cards = (
        FRONTEND_SRC / "components" / "SessionConversationInlineCards.tsx"
    ).read_text(encoding="utf-8")
    timeline = (
        FRONTEND_SRC / "components" / "SessionConversationTimeline.tsx"
    ).read_text(encoding="utf-8")
    types = (
        FRONTEND_SRC / "components" / "sessionConversationTypes.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/SessionConversationInlineCards" in session_conversation
    assert "@/components/sessionConversationTypes" in session_conversation
    assert "@/components/sessionConversationTypes" in timeline
    assert "@/components/SessionConversation" not in timeline
    for marker in [
        "export type ChatMessage =",
        "export type WorkflowToast =",
    ]:
        assert marker not in session_conversation
        assert marker in types
    for marker in [
        "function renderMoldZipProgressCard(",
        "function renderWorkOrderGenerationPanel(",
        "function renderGeneratedWorkOrderCard(",
        "className=\"procurement-toast\"",
        "<ProductionMoldZipImportCard",
        "<ProductionWorkOrderGenerationCard",
        "<GeneratedWorkOrdersCard",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function SessionConversationWorkflowToast(",
        "export function MoldZipProgressTimelineCard(",
        "export function WorkOrderGenerationTimelineCard(",
        "export function GeneratedWorkOrderTimelineCard(",
        "className=\"procurement-toast\"",
        "<ProductionMoldZipImportCard",
        "<ProductionWorkOrderGenerationCard",
        "<GeneratedWorkOrdersCard",
    ]:
        assert marker in inline_cards

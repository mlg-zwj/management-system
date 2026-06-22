from __future__ import annotations

import re
from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = AGENT_ROOT.parent
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"
BACKEND_APP = AGENT_ROOT / "backend" / "app"
BACKEND_REGISTRATION_MODULES = {"role_queue", "sidebar_visibility"}


def _purchase_workbench_source_models_text() -> str:
    workbench = FRONTEND_SRC / "modules" / "procurement" / "workbench"
    return "\n".join(
        [
            (workbench / "purchaseWorkbenchOrderSourceModel.ts").read_text(
                encoding="utf-8"
            ),
            (workbench / "purchaseWorkbenchTaskSourceModel.ts").read_text(
                encoding="utf-8"
            ),
            (workbench / "purchaseWorkbenchQuoteSourceModel.ts").read_text(
                encoding="utf-8"
            ),
        ]
    )


def test_session_conversation_procurement_intent_uses_module() -> None:
    component = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (FRONTEND_SRC / "modules" / "procurement" / "conversationIntent.ts").read_text(
        encoding="utf-8"
    )

    assert "@/modules/procurement/conversationIntent" in component
    for marker in [
        "function extractProcurementOrderNoFromText(",
        "function inferProcurementExceptionType(",
        "function procurementPageContext(",
        "function buildProcurementExceptionReportQuery(",
    ]:
        assert marker not in component
    for marker in [
        "export function extractProcurementOrderNoFromText(",
        "export function inferProcurementExceptionType(",
        "export function procurementPageContext(",
        "export function buildProcurementExceptionReportQuery(",
    ]:
        assert marker in module


def test_design_upload_preview_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "designUpload"
        / "DesignUploadPreview.tsx"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/designUpload/DesignUploadPreview" in session_conversation
    for marker in [
        "type DesignUploadPreview =",
        "type DesignUploadPreviewColumn =",
        "type DesignUploadTechRequirements =",
        "function completedDesignImportIdempotencyKeys(",
        "function designUploadPreviewMap(",
        "function designUploadPreviewForMessage(",
        "function normalizeDesignImportAssistantContent(",
        "function DesignUploadTechRequirementsPanel(",
        "function DesignUploadFilePreview(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type DesignUploadPreview =",
        "export type DesignUploadPreviewColumn =",
        "export type DesignUploadTechRequirements =",
        "export function completedDesignImportIdempotencyKeys(",
        "export function designUploadPreviewMap(",
        "export function designUploadPreviewForMessage(",
        "export function normalizeDesignImportAssistantContent(",
        "function DesignUploadTechRequirementsPanel(",
        "export function DesignUploadFilePreview(",
    ]:
        assert marker in module


def test_session_conversation_input_routing_is_split_to_pure_router() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    input_router = (
        FRONTEND_SRC / "components" / "sessionConversationInputRouter.ts"
    ).read_text(encoding="utf-8")
    typecheck = (
        FRONTEND_SRC / "components" / "sessionConversationInputRouter.typecheck.ts"
    ).read_text(encoding="utf-8")
    work_order_intent = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "workOrderGenerationIntent.ts"
    ).read_text(encoding="utf-8")
    production_input_routes = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    scheduling_input_routes = (
        FRONTEND_SRC / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    input_route_registry = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "inputRouteRegistry.ts"
    ).read_text(encoding="utf-8")
    default_input_routes = (
        FRONTEND_SRC
        / "modules"
        / "conversationInputRoutes"
        / "registerDefaultConversationInputRoutes.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/sessionConversationInputRouter" in session_conversation
    assert "resolveSessionConversationInputRoute(cleanContent" in session_conversation
    assert "resolveSessionConversationSubmitRoute(content" in session_conversation
    assert "resolveSessionConversationPendingLaunchRoute(launch.content" in session_conversation
    assert "export type SessionConversationInputRoute" in input_router
    assert "export function resolveSessionConversationInputRoute(" in input_router
    assert "export function resolveSessionConversationSubmitRoute(" in input_router
    assert "export function resolveSessionConversationPendingLaunchRoute(" in input_router
    assert "export function resolveSessionConversationWorkOrderRoute(" in input_router
    assert 'from "react"' not in input_router
    assert "useState(" not in input_router
    assert "useEffect(" not in input_router
    queue_block = session_conversation.split("function queuePreparedMessage(", 1)[1].split(
        "function handleUiActionClick(",
        1,
    )[0]
    for marker in [
        "embeddedOutsourceSuggestionIntent(",
        "schedulingOutsourceModalIntent(",
        "schedulingRouteAdjustmentModalIntent(",
        "formalSchedulingIntent(",
        "batchSchedulingIntent(",
        "partProcessingStatusIntent(",
        "schedulingOrderPartsIntent(",
        "embeddedPreplanIntent(",
        "schedulingViewIntent(",
    ]:
        assert marker not in queue_block
        assert marker not in input_router
        assert marker in scheduling_input_routes
    submit_block = session_conversation.split("function handleSubmit(", 1)[1].split(
        "function handleAttachClick(",
        1,
    )[0]
    launch_block = session_conversation.split("function handlePendingLaunch(", 1)[1].split(
        "useEffect(() => {\n    const pendingLaunch",
        1,
    )[0]
    for marker in [
        "resolvePendingMoldWholeOutsourceFollowup(",
    ]:
        assert marker not in submit_block
        assert marker not in launch_block
        assert marker in input_router
    assert "workOrderGenerationIntentMode(" not in submit_block
    assert "workOrderGenerationIntentMode(" not in launch_block
    assert "workOrderGenerationIntentMode(" not in input_router
    assert "workOrderGenerationIntentMode(" in production_input_routes
    for marker in [
        "pending_mold_whole_outsource",
        "procurement_exception_report",
        "scheduling_write",
        "embedded_preplan",
        "Record<SessionConversationInputRoute[\"kind\"], true>",
        "Record<SessionConversationSubmitRoute[\"kind\"], true>",
        "Record<SessionConversationPendingLaunchRoute[\"kind\"], true>",
        "assertNever(route)",
    ]:
        assert marker in input_router + typecheck
    assert "export function workOrderGenerationIntentMode(" in work_order_intent
    assert "workOrderGenerationIntentMode(" not in session_conversation
    assert "ensureDefaultConversationInputRoutesRegistered();" in input_router
    assert "conversationInputRouteRegistry.resolve(stage" in input_router
    assert "class ConversationInputRouteRegistry" in input_route_registry
    assert "registerProductionWorkOrderInputRoutes" in default_input_routes
    assert "registerSchedulingConversationInputRoutes" in default_input_routes


def test_session_conversation_notifications_are_split_to_helper() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    notification_hook = (
        FRONTEND_SRC / "components" / "useSessionConversationNotifications.ts"
    ).read_text(encoding="utf-8")
    ui_actions = (
        FRONTEND_SRC / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")
    notifications = (
        FRONTEND_SRC / "components" / "sessionConversationNotifications.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationNotifications" in session_conversation
    assert "useSessionConversationNotifications({" in session_conversation
    assert "@/components/sessionConversationNotifications" in notification_hook
    assert "@/components/sessionConversationNotifications" in ui_actions
    for marker in [
        "export function agentNotificationMessageId(",
        "export function notificationToUiActions(",
        "export function agentNotificationLocalMessage(",
        "export async function persistAgentNotificationMessage(",
        "AgentNotificationLocalMessage",
        "ERP_PAGE_OPEN_ACTION",
        "CONVERSATION_FOCUS_ACTION",
        "SUGGESTED_QUESTION_ACTION",
        "routeQuery.orderNo = orderNo",
        "appendOptimisticMessage(message)",
        "updateMessageSeq(messageId, event.seq)",
    ]:
        assert marker in notifications
    for marker in [
        "function notificationToUiActions(",
        "function agentNotificationMessageId(",
        "async function persistAgentNotificationMessage(",
        "notification.payload?.uiActions",
        "routeQuery.orderNo = orderNo",
        "meta: \"系统通知\"",
        "persistAgentNotificationMessage(",
        "notificationToUiActions(notification)",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function useSessionConversationNotifications(",
        "async (notifications: AgentNotification[])",
        "useAgentNotifications({",
        "persistAgentNotificationMessage({",
        "setLocalMessages((current) =>",
        "persistLocalMessage: persistLocalSessionMessage",
        "touchSession,",
    ]:
        assert marker in notification_hook


def test_procurement_approval_conversation_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "approval"
        / "ProcurementApprovalConversation.tsx"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/approval/ProcurementApprovalConversation" in session_conversation
    for marker in [
        "type ApprovalProfile =",
        "type ApprovalTodoRow =",
        "function approvalTodoRows(",
        "function currentApprovalInbox(",
        "function approvalOpenPayload(",
        "function compactApprovalMessages(",
        "function CurrentApprovalInboxPanel(",
        "function isSilentApprovalDetailMessage(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type ApprovalProfile =",
        "export type ApprovalTodoRow =",
        "function approvalTodoRows(",
        "export function currentApprovalInbox(",
        "export function approvalOpenPayload(",
        "export function compactApprovalMessages",
        "export function CurrentApprovalInboxPanel(",
        "export function isSilentApprovalDetailMessage(",
    ]:
        assert marker in module


def test_frontend_platform_tasks_do_not_depend_on_business_modules() -> None:
    platform_tasks = FRONTEND_SRC / "platform" / "tasks"

    for source_file in platform_tasks.rglob("*"):
        if source_file.suffix not in {".ts", ".tsx"}:
            continue
        content = source_file.read_text(encoding="utf-8")
        assert "@/modules/" not in content, source_file


def test_conversation_event_messages_are_owned_by_platform_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    event_messages = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "eventMessages.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/platform/conversation/eventMessages" in session_conversation
    for marker in [
        "function normalizeMetrics(",
        "function normalizeUiActions(",
        "function normalizeMessageWidgets(",
        "function normalizeInteraction(",
        "function buildEventMessages(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function normalizeMetrics(",
        "export function normalizeUiActions(",
        "export function normalizeMessageWidgets(",
        "export function normalizeInteraction(",
        "export function buildEventMessages(",
    ]:
        assert marker in event_messages
    assert "@/modules/procurement/" not in event_messages
    assert "@/modules/scheduling/" not in event_messages


def test_backend_workflow_platform_does_not_depend_on_legacy_procurement_flow() -> None:
    workflow_platform = BACKEND_APP / "platform" / "workflows"
    forbidden_imports = [
        "backend.app.services.procurement_orders",
        "backend.app.services.buyer_procurement_tasks",
        "backend.app.workflow.procurement",
    ]

    for source_file in workflow_platform.rglob("*.py"):
        content = source_file.read_text(encoding="utf-8")
        for import_path in forbidden_imports:
            assert import_path not in content, source_file


def test_backend_platform_does_not_depend_on_business_modules() -> None:
    platform_root = BACKEND_APP / "platform"

    for source_file in platform_root.rglob("*.py"):
        content = source_file.read_text(encoding="utf-8")
        assert "backend.app.modules." not in content, source_file


def test_backend_business_modules_do_not_depend_on_agent_service_or_cross_modules() -> None:
    modules_root = BACKEND_APP / "modules"
    if not modules_root.exists():
        return
    module_names = {
        path.name
        for path in modules_root.iterdir()
        if path.is_dir() and path.name not in BACKEND_REGISTRATION_MODULES
    }
    import_pattern = re.compile(r"backend\.app\.modules\.([A-Za-z0-9_]+)\.")

    for module_dir in modules_root.iterdir():
        if not module_dir.is_dir() or module_dir.name in BACKEND_REGISTRATION_MODULES:
            continue
        for source_file in module_dir.rglob("*.py"):
            content = source_file.read_text(encoding="utf-8")
            assert "backend.app.agent.service" not in content, source_file
            imported_modules = set(import_pattern.findall(content))
            illegal_imports = sorted(
                item
                for item in imported_modules
                if item in module_names and item != module_dir.name
            )
            assert illegal_imports == [], f"{source_file} imports {illegal_imports}"


def test_global_dependencies_delegate_procurement_factories_to_domain_module() -> None:
    dependencies = (BACKEND_APP / "dependencies.py").read_text(encoding="utf-8")
    procurement_dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    procurement_getters = [
        "get_buyer_order_workflow",
        "get_external_order_workflow",
        "get_procurement_maintenance_workflow",
        "get_procurement_order_service",
        "get_procurement_supplier_inquiry_service",
        "get_procurement_trace_service",
        "get_supplier_order_query",
        "get_supplier_order_workflow",
        "get_supplier_registry_workflow",
        "get_supplier_timeout_workflow",
        "get_buyer_procurement_task_workflow",
    ]

    assert "from backend.app.modules.procurement.dependencies import (" in dependencies
    for getter in procurement_getters:
        assert getter in dependencies
        assert f"def {getter}(" not in dependencies
        assert f"def {getter}(" in procurement_dependencies

    for marker in [
        "BuyerOrderWorkflow(",
        "ExternalOrderWorkflow(",
        "ProcurementMaintenanceWorkflow(",
        "ProcurementOrderService(",
        "ProcurementSupplierInquiryService(",
        "ProcurementTraceService(",
        "SupplierOrderWorkflow(",
        "SupplierRegistryWorkflow(",
        "SupplierTimeoutWorkflow(",
        "BuyerProcurementTaskWorkflow(",
    ]:
        assert marker not in dependencies
        assert marker in procurement_dependencies

    procurement_entrypoints = [
        BACKEND_APP / "main.py",
        BACKEND_APP / "routers" / "supplier_inquiries.py",
        BACKEND_APP / "routers" / "external_procurement.py",
        BACKEND_APP / "routers" / "sessions.py",
        BACKEND_APP / "routers" / "debug_procurement.py",
        BACKEND_APP / "routers" / "buyer_procurement_tasks.py",
        BACKEND_APP / "routers" / "procurement_traces.py",
        BACKEND_APP / "routers" / "procurement_supplier_orders.py",
        BACKEND_APP / "routers" / "procurement_orders.py",
    ]
    global_dependency_import = re.compile(
        r"from backend\.app\.dependencies import\s+\((?P<body>.*?)\)",
        re.DOTALL,
    )
    for source_file in procurement_entrypoints:
        content = source_file.read_text(encoding="utf-8")
        assert "backend.app.modules.procurement.dependencies" in content, source_file
        for match in global_dependency_import.finditer(content):
            illegal_getters = [
                getter for getter in procurement_getters if getter in match.group("body")
            ]
            assert illegal_getters == [], f"{source_file} imports {illegal_getters}"


def test_procurement_workbench_presentation_is_owned_by_frontend_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    conversation_region = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchConversationRegion.tsx"
    ).read_text(encoding="utf-8")
    workbench_panel = (
        FRONTEND_SRC / "modules" / "procurement" / "workbench" / "PurchaseWorkbenchPanel.tsx"
    ).read_text(encoding="utf-8")
    workbench_tree = (
        FRONTEND_SRC / "modules" / "procurement" / "workbench" / "PurchaseWorkbenchTree.tsx"
    ).read_text(encoding="utf-8")
    order_node = (
        FRONTEND_SRC / "modules" / "procurement" / "workbench" / "PurchaseWorkbenchOrderNode.tsx"
    ).read_text(encoding="utf-8")
    order_supplier_status = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchOrderSupplierStatus.tsx"
    ).read_text(encoding="utf-8")
    supplier_progress_list = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchSupplierProgressList.tsx"
    ).read_text(encoding="utf-8")
    order_delivery_table = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchOrderDeliveryDetailTable.tsx"
    ).read_text(encoding="utf-8")
    tree_model = (
        FRONTEND_SRC / "modules" / "procurement" / "workbench" / "purchaseWorkbenchTreeModel.ts"
    ).read_text(encoding="utf-8")
    supplier_status_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSupplierStatusModel.ts"
    ).read_text(encoding="utf-8")
    supplier_task_helpers = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "supplierTaskHelpers.ts"
    ).read_text(encoding="utf-8")
    supplier_task_state_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSupplierTaskStateModel.ts"
    ).read_text(encoding="utf-8")
    supplier_progress_display_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "supplierProgressDisplayModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/PurchaseWorkbenchConversationRegion" in session_conversation
    assert "@/modules/procurement/workbench/PurchaseWorkbenchPanel" not in session_conversation
    assert "PurchaseWorkbenchPanel" in conversation_region
    assert "PurchaseWorkbenchToggleButton" in conversation_region
    assert "PurchaseWorkbenchSurface" in conversation_region
    assert "PurchaseWorkbenchToggleButton" in session_conversation
    assert "PurchaseWorkbenchSurface" in session_conversation
    assert "role-session-action-button" not in session_conversation
    assert "role-session-action-button" in conversation_region
    assert "function PurchaseWorkbenchPanel" not in session_conversation
    assert "export function PurchaseWorkbenchPanel" in workbench_panel
    assert "from \"./PurchaseWorkbenchTree\"" in workbench_panel
    assert "useState" not in workbench_panel
    for marker in [
        "function purchaseWorkbenchRelatedSplitGroups(",
        "function shouldRenderPurchaseWorkbenchGroup(",
        "function purchaseWorkbenchRelatedDetailCount(",
        "PurchaseWorkbenchOrderSupplierStatus",
        "PurchaseWorkbenchGroupDetailContent",
    ]:
        assert marker not in workbench_panel
    for marker in [
        "export function PurchaseWorkbenchTree(",
        "const [expandedProjects",
        "const [expandedOrders",
        "const [expandedGroups",
        "const [activeSplitGroupId",
        "PurchaseWorkbenchOrderNodeView",
    ]:
        assert marker in workbench_tree
    for marker in [
        "export function PurchaseWorkbenchOrderNode(",
        "function PurchaseWorkbenchGroupRow(",
        "PurchaseWorkbenchOrderSupplierStatus",
        "PurchaseWorkbenchGroupDetailContent",
    ]:
        assert marker in order_node
    for marker in [
        "export function purchaseWorkbenchRelatedSplitGroups(",
        "export function shouldRenderPurchaseWorkbenchGroup(",
        "export function purchaseWorkbenchRelatedDetailCount(",
    ]:
        assert marker in tree_model
    for marker in [
        "function PurchaseWorkbenchSupplierProgressList(",
        "function PurchaseWorkbenchOrderDeliveryDetailTable(",
        "function purchaseWorkbenchOrderGroupForSupplierTask(",
        "function purchaseWorkbenchOrderIsAcceptanceFollowup(",
        "function purchaseWorkbenchSupplierTasksFromOrder(",
        "function purchaseWorkbenchVisibleSupplierTasks(",
        "function purchaseWorkbenchSupplierStatusTitle(",
    ]:
        assert marker not in order_supplier_status
    for marker in [
        "PurchaseWorkbenchSupplierProgressList",
        "PurchaseWorkbenchOrderDeliveryDetailTable",
        "purchaseWorkbenchOrderSupplierStatusView(",
    ]:
        assert marker in order_supplier_status
    assert "export function PurchaseWorkbenchSupplierProgressList(" in supplier_progress_list
    assert "function PurchaseWorkbenchSupplierProgressRow(" in supplier_progress_list
    assert "export function PurchaseWorkbenchOrderDeliveryDetailTable(" in order_delivery_table
    assert './supplierProgressDisplayModel"' in supplier_progress_list
    for forbidden_marker in [
        './supplierTaskHelpers"',
        './purchaseWorkbenchSupplierStatusModel"',
        './utils"',
        "purchaseWorkbenchSupplierTaskIsAccepted(",
        "purchaseWorkbenchSupplierProgressSummary(",
        "formatDateTime(",
        "formatNumber(",
    ]:
        assert forbidden_marker not in supplier_progress_list
    for marker in [
        "export function supplierProgressHeaderSummary(",
        "export function supplierProgressRowView(",
    ]:
        assert marker in supplier_progress_display_model
    assert './purchaseWorkbenchSupplierTaskStateModel"' in supplier_progress_display_model
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
        "PurchaseWorkbenchSupplierProgressRow(",
    ]:
        assert forbidden_marker not in supplier_progress_display_model
    for marker in [
        "export function purchaseWorkbenchOrderGroupForSupplierTask(",
        "export function purchaseWorkbenchOrderIsAcceptanceFollowup(",
        "export function purchaseWorkbenchOrderSupplierStatusView(",
        "export function purchaseWorkbenchSupplierStatusTitle(",
        "export function purchaseWorkbenchSupplierProgressSummary(",
    ]:
        assert marker in supplier_status_model
    for marker in [
        "function purchaseWorkbenchSupplierStatusLabel(",
        "function purchaseWorkbenchSupplierTaskHasQuote(",
        "function purchaseWorkbenchSupplierTaskIsAccepted(",
        "function purchaseWorkbenchSupplierTaskIsRejectedOrClosed(",
        "function purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(",
        "function purchaseWorkbenchSupplierStatusRank(",
        "function purchaseWorkbenchVisibleSupplierTasks(",
    ]:
        assert marker not in supplier_task_helpers
        assert marker in supplier_task_state_model
    assert './supplierTaskHelpers"' in supplier_status_model
    assert './purchaseWorkbenchSupplierTaskStateModel"' in supplier_status_model


def test_procurement_workbench_model_is_owned_by_frontend_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()
    source_models = _purchase_workbench_source_models_text()
    exception_report_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "exceptionReport"
        / "procurementExceptionReportModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/purchaseWorkbenchModel" not in session_conversation
    assert "@/modules/procurement/workbench/purchaseWorkbenchOrderDeliveryModel" not in session_conversation
    for import_path in [
        "@/modules/procurement/workbench/purchaseWorkbenchSnapshotModel",
        "@/modules/procurement/workbench/purchaseWorkbenchSourceModel",
    ]:
        assert import_path not in session_conversation
        assert import_path in exception_report_model
    assert "@/modules/procurement/workbench/actionLaunchModel" not in session_conversation
    for marker in [
        "function buildPurchaseWorkbenchSnapshot(",
        "function purchaseWorkbenchGroupsFromOrder(",
        "function purchaseWorkbenchLaunchContent(",
        "function purchaseWorkbenchLaunchDisplayContent(",
        "function purchaseWorkbenchOrderDeliveryDetails(",
        "function purchaseOrderDisplayLabel(",
        "const PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS",
    ]:
        assert marker not in session_conversation
    assert "export function buildPurchaseWorkbenchSnapshot(" not in model
    assert "export function buildPurchaseWorkbenchSnapshot(" in snapshot_model
    assert "export function purchaseWorkbenchGroupsFromOrder(" not in model
    assert "export function purchaseWorkbenchGroupsFromOrder(" not in snapshot_model
    assert "export function purchaseWorkbenchGroupsFromOrder(" in source_models
    for marker in [
        "purchaseWorkbenchLaunchContent",
        "purchaseWorkbenchLaunchDisplayContent",
        "purchaseWorkbenchOrderDeliveryDetails",
        "purchaseOrderDisplayLabel",
    ]:
        assert marker in model


def test_procurement_workbench_task_component_model_is_split() -> None:
    helpers = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "groupDisplayHelpers.ts"
    ).read_text(encoding="utf-8")
    display_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchGroupDisplayModel.ts"
    ).read_text(encoding="utf-8")
    task_component_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchTaskComponentModel.ts"
    ).read_text(encoding="utf-8")
    task_components = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchTaskComponents.tsx"
    ).read_text(encoding="utf-8")
    tree = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchTree.tsx"
    ).read_text(encoding="utf-8")
    order_node = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchOrderNode.tsx"
    ).read_text(encoding="utf-8")

    for marker in [
        "export function purchaseWorkbenchTaskComponents(",
        "export function purchaseWorkbenchPrimaryAction(",
    ]:
        assert marker not in helpers
        assert marker not in display_model
        assert marker in task_component_model
    for marker in [
        "export function purchaseWorkbenchActionLabel(",
        "export function purchaseWorkbenchGroupFocusItems(",
        "export function purchaseWorkbenchGroupSupplierLabel(",
        "export function purchaseWorkbenchGroupReceiveLabel(",
    ]:
        assert marker not in helpers
        assert marker in display_model
    assert './purchaseWorkbenchGroupDisplayModel"' in helpers
    assert './purchaseWorkbenchTaskComponentModel"' in helpers
    assert './purchaseWorkbenchGroupDisplayModel"' in task_component_model
    assert './purchaseWorkbenchTaskComponentModel"' in task_components
    assert './purchaseWorkbenchTaskComponentModel"' in tree
    assert './purchaseWorkbenchTaskComponentModel"' in order_node
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
    ]:
        assert forbidden_marker not in display_model
        assert forbidden_marker not in task_component_model


def test_procurement_workbench_status_and_detail_models_are_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    group_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchGroupModel.ts"
    ).read_text(encoding="utf-8")
    status_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchStatusModel.ts"
    ).read_text(encoding="utf-8")
    route_status_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRouteStatusModel.ts"
    ).read_text(encoding="utf-8")
    detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchStatusModel"' not in model
    assert './purchaseWorkbenchStatusModel"' in snapshot_model
    assert './purchaseWorkbenchStatusModel"' in group_model
    assert './purchaseWorkbenchRouteStatusModel"' not in model
    assert './purchaseWorkbenchRouteStatusModel"' not in snapshot_model
    assert './purchaseWorkbenchRouteStatusModel"' in group_model
    assert './purchaseWorkbenchDetailModel"' not in model
    assert './purchaseWorkbenchDetailModel"' in snapshot_model
    assert './purchaseWorkbenchDetailModel"' in group_model
    assert "function compactDisplayText(" not in status_model
    assert 'import { compactDisplayText, plainText } from "./utils";' in status_model
    for marker in [
        "export const PURCHASE_WORKBENCH_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_EXPLICIT_STATUS_KEYS",
        "export function purchaseStatusFromRaw(",
        "export function purchaseWorkbenchDetailStatusLabel(",
        "export function purchaseProgressLabel(",
        "export function purchaseStatusRank(",
        "export function aggregatePurchaseStatus(",
        "export function aggregatePurchaseNode(",
    ]:
        assert marker not in model
        assert marker in status_model
        assert marker not in route_status_model
    for marker in [
        "export const PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_ROUTE_REASON_KEYS",
        "export const PURCHASE_WORKBENCH_PRICE_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS",
        "export function purchaseWorkbenchRouteStatusLabel(",
        "export function purchaseWorkbenchPriceStatusLabel(",
        "export function purchaseWorkbenchNextStepLabel(",
    ]:
        assert marker not in model
        assert marker not in status_model
        assert marker in route_status_model
    for marker in [
        "export function purchaseWorkbenchDetailInboundComplete(",
        "export function purchaseWorkbenchGroupInboundComplete(",
        "export function purchaseWorkbenchDetailMergeKey(",
        "export function purchaseWorkbenchDetailProgressScore(",
        "export function mergePurchaseWorkbenchGroupDetails(",
        "export function purchaseWorkbenchDetailsDeliveredTotal(",
        "export function purchaseWorkbenchDetailsTotalQuantity(",
    ]:
        assert marker not in model
        assert marker in detail_model


def test_procurement_workbench_action_launch_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    action_launch_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "actionLaunchModel.ts"
    ).read_text(encoding="utf-8")

    assert './actionLaunchModel"' in model
    for marker in [
        "export function purchaseWorkbenchDetailSnapshot(",
        "export function purchaseWorkbenchQueryInstruction(",
        "export function purchaseWorkbenchFollowupPayload(",
        "export function purchaseWorkbenchLaunchContent(",
        "export function purchaseWorkbenchLaunchDisplayContent(",
    ]:
        assert marker not in model
        assert marker in action_launch_model


def test_procurement_workbench_raw_detail_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    normalize_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailNormalizeModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    quantity_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailQuantityModel.ts"
    ).read_text(encoding="utf-8")
    warehouse_status_rules = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchWarehouseStatusRules.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()

    assert './purchaseWorkbenchRawDetailModel"' not in model
    assert './purchaseWorkbenchRawDetailModel"' not in snapshot_model
    assert './purchaseWorkbenchRawDetailModel"' in source_models
    assert './purchaseWorkbenchModel"' not in raw_detail_model
    assert './purchaseWorkbenchDetailNormalizeModel"' in raw_detail_model
    assert './purchaseWorkbenchDetailQuantityModel"' not in raw_detail_model
    assert './purchaseWorkbenchDetailQuantityModel"' in normalize_model
    assert './purchaseWorkbenchDetailQuantityModel"' in source_models
    assert './purchaseWorkbenchModel"' not in quantity_model
    for marker in [
        "export const PURCHASE_WORKBENCH_RECEIVE_SITE_KEYS",
        "export function normalizePurchaseWorkbenchDetail(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in normalize_model
    for marker in [
        "export function groupPurchaseWorkbenchDetails(",
    ]:
        assert marker not in model
        assert marker in raw_detail_model
    for marker in [
        "export function expandPurchaseWorkbenchRecords(",
        "export function detailRowsFromRecord(",
        "export const PURCHASE_WORKBENCH_DEADLINE_KEYS",
        "export function purchaseWorkbenchDeadlineLabel(",
        "export function purchaseWorkbenchEffectiveDetails(",
        "export function purchaseWorkbenchDeliveryMergeKey(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model


def test_procurement_workbench_raw_record_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()
    order_delivery_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchOrderDeliveryModel.ts"
    ).read_text(encoding="utf-8")
    raw_record_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawRecordModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchRawRecordModel"' not in model
    assert './purchaseWorkbenchRawRecordModel"' not in raw_detail_model
    assert './purchaseWorkbenchRawRecordModel"' not in snapshot_model
    assert './purchaseWorkbenchRawRecordModel"' in source_models
    assert './purchaseWorkbenchRawRecordModel"' in order_delivery_model
    assert './purchaseWorkbenchModel"' not in raw_record_model
    for marker in [
        "export function expandPurchaseWorkbenchRecords(",
        "export function detailRowsFromRecord(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in raw_record_model


def test_procurement_workbench_deadline_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()
    deadline_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDeadlineModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchDeadlineModel"' not in model
    assert './purchaseWorkbenchDeadlineModel"' not in raw_detail_model
    assert './purchaseWorkbenchDeadlineModel"' not in snapshot_model
    assert './purchaseWorkbenchDeadlineModel"' in source_models
    assert './purchaseWorkbenchModel"' not in deadline_model
    for marker in [
        "export const PURCHASE_WORKBENCH_DEADLINE_KEYS",
        "export function purchaseWorkbenchDeadlineLabel(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in deadline_model


def test_procurement_workbench_delivery_metric_merge_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()
    delivery_metric_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDeliveryMetricMergeModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchDeliveryMetricMergeModel"' not in model
    assert './purchaseWorkbenchDeliveryMetricMergeModel"' not in raw_detail_model
    assert './purchaseWorkbenchDeliveryMetricMergeModel"' not in snapshot_model
    assert './purchaseWorkbenchDeliveryMetricMergeModel"' in source_models
    assert './purchaseWorkbenchModel"' not in delivery_metric_model
    for marker in [
        "export function purchaseWorkbenchEffectiveDetails(",
        "export function purchaseWorkbenchDeliveryMergeKey(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in delivery_metric_model


def test_procurement_workbench_material_group_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    normalize_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailNormalizeModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    order_delivery_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchOrderDeliveryModel.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()
    material_group_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchMaterialGroupModel.ts"
    ).read_text(encoding="utf-8")
    split_group_label_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSplitGroupLabelModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchMaterialGroupModel"' not in model
    assert './purchaseWorkbenchMaterialGroupModel"' not in raw_detail_model
    assert './purchaseWorkbenchMaterialGroupModel"' in normalize_model
    assert './purchaseWorkbenchMaterialGroupModel"' in snapshot_model
    assert './purchaseWorkbenchMaterialGroupModel"' in order_delivery_model
    assert './purchaseWorkbenchSplitGroupLabelModel"' not in model
    assert './purchaseWorkbenchSplitGroupLabelModel"' not in raw_detail_model
    assert './purchaseWorkbenchSplitGroupLabelModel"' in normalize_model
    assert './purchaseWorkbenchSplitGroupLabelModel"' not in snapshot_model
    assert './purchaseWorkbenchSplitGroupLabelModel"' in order_delivery_model
    assert './purchaseWorkbenchSplitGroupLabelModel"' in source_models
    assert './purchaseWorkbenchModel"' not in material_group_model
    assert './purchaseWorkbenchModel"' not in split_group_label_model
    for marker in [
        "export const PURCHASE_WORKBENCH_MOLD_KEYS",
        "export const PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS",
        "export const PURCHASE_WORKBENCH_MATERIAL_LABELS",
        "export function firstMoldLabel(",
        "export function materialGroupLabel(",
        "export function materialGroupLabelFromRecords(",
        "export function groupedDetailsByMaterial(",
        "export function purchaseWorkbenchMaterialTypeTag(",
        "export function purchaseWorkbenchMaterialTypeLabels(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in material_group_model
        assert marker not in split_group_label_model
    for marker in [
        "export const PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS",
        "export const PURCHASE_WORKBENCH_GROUP_TITLE_KEYS",
        "export const PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS",
        "export function splitTypeLabel(",
        "export function splitTypeLabelFromRecords(",
        "export function groupTitleLabelFromRecords(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker not in material_group_model
        assert marker in split_group_label_model


def test_procurement_workbench_detail_quantity_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    normalize_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailNormalizeModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    quantity_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailQuantityModel.ts"
    ).read_text(encoding="utf-8")
    warehouse_status_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchWarehouseStatusModel.ts"
    ).read_text(encoding="utf-8")
    warehouse_status_rules = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchWarehouseStatusRules.ts"
    ).read_text(encoding="utf-8")
    source_models = _purchase_workbench_source_models_text()

    assert './purchaseWorkbenchDetailQuantityModel"' not in model
    assert './purchaseWorkbenchDetailQuantityModel"' not in raw_detail_model
    assert './purchaseWorkbenchDetailQuantityModel"' in normalize_model
    assert './purchaseWorkbenchDetailQuantityModel"' not in snapshot_model
    assert './purchaseWorkbenchDetailQuantityModel"' in source_models
    assert './purchaseWorkbenchWarehouseStatusModel"' not in model
    assert './purchaseWorkbenchWarehouseStatusModel"' not in raw_detail_model
    assert './purchaseWorkbenchWarehouseStatusModel"' in normalize_model
    assert './purchaseWorkbenchModel"' not in warehouse_status_model
    assert './purchaseWorkbenchModel"' not in quantity_model
    for marker in [
        "export const PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS",
        "export const PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS",
        "export const PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS",
        "export const PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS",
        "export const PURCHASE_WORKBENCH_STOCK_QUANTITY_KEYS",
        "export function purchaseWorkbenchProgressTotal(",
        "export function purchaseWorkbenchDeliveredTotal(",
        "export function purchaseWorkbenchQuantityLabel(",
        "export function purchaseWorkbenchShortageLabel(",
        "export function purchaseWorkbenchQuantityMetricLabel(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in quantity_model
        assert marker not in warehouse_status_model
    for marker in [
        "export const PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS",
        "export const PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker not in quantity_model
        assert marker not in warehouse_status_model
        assert marker in warehouse_status_rules
    assert "export function normalizedWarehouseStatusText(" in warehouse_status_rules
    assert "export function normalizedWarehouseStatusText(" not in warehouse_status_model
    assert "export function purchaseWorkbenchWarehouseStatusLabel(" in warehouse_status_model
    assert './purchaseWorkbenchWarehouseStatusRules"' in warehouse_status_model
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
    ]:
        assert forbidden_marker not in warehouse_status_rules


def test_procurement_workbench_detail_identity_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    raw_detail_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawDetailModel.ts"
    ).read_text(encoding="utf-8")
    raw_record_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchRawRecordModel.ts"
    ).read_text(encoding="utf-8")
    delivery_metric_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDeliveryMetricMergeModel.ts"
    ).read_text(encoding="utf-8")
    order_delivery_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchOrderDeliveryModel.ts"
    ).read_text(encoding="utf-8")
    identity_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDetailIdentityModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchDetailIdentityModel"' not in model
    assert './purchaseWorkbenchDetailIdentityModel"' not in raw_detail_model
    assert './purchaseWorkbenchDetailIdentityModel"' in raw_record_model
    assert './purchaseWorkbenchDetailIdentityModel"' in delivery_metric_model
    assert './purchaseWorkbenchDetailIdentityModel"' in order_delivery_model
    assert './purchaseWorkbenchModel"' not in identity_model
    for marker in [
        "export function purchaseWorkbenchDetailIdentity(",
        "export function purchaseWorkbenchDetailWeakIdentity(",
        "export function purchaseWorkbenchDetailCompleteness(",
        "export function dedupePurchaseWorkbenchDetails(",
    ]:
        assert marker not in model
        assert marker not in raw_detail_model
        assert marker in identity_model


def test_procurement_workbench_source_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    source_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSourceModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchSourceModel"' in model
    assert './purchaseWorkbenchSourceModel"' in snapshot_model
    assert './purchaseWorkbenchModel"' not in source_model
    for marker in [
        "export function quoteOrderFrom(",
        "export function buyerQuoteDetails(",
        "export function purchaseOrderDisplayLabel(",
        "export function buyerTaskDisplayLabel(",
        "export function buyerQuoteDisplayLabel(",
        "export function addWorkbenchLinkKeys(",
        "export function purchaseOrderLinkKeys(",
        "export function buyerTaskLinkKeys(",
        "export function hasWorkbenchLinkMatch(",
        "export function purchaseProjectLabel(",
    ]:
        assert marker not in model
        assert marker in source_model


def test_procurement_workbench_order_delivery_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    order_delivery_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchOrderDeliveryModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchOrderDeliveryModel"' in model
    assert './purchaseWorkbenchModel"' not in order_delivery_model
    assert "export function purchaseWorkbenchOrderDeliveryDetails(" not in model
    assert "export function purchaseWorkbenchOrderDeliveryDetails(" in order_delivery_model


def test_procurement_workbench_group_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    group_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchGroupModel.ts"
    ).read_text(encoding="utf-8")
    group_context_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchGroupContextModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchGroupModel"' not in model
    assert './purchaseWorkbenchGroupModel"' in snapshot_model
    assert './purchaseWorkbenchModel"' not in group_model
    for marker in [
        "export function uniqueCompactTexts(",
        "export function firstWorkbenchText(",
        "export function purchaseWorkbenchSupplierNames(",
        "export function createPurchaseWorkbenchGroup(",
        "export function mergePurchaseWorkbenchGroups(",
    ]:
        assert marker not in model
        assert marker in group_model
    assert "export function purchaseWorkbenchContextLines(" not in model
    assert "export function purchaseWorkbenchContextLines(" not in group_model
    assert "export function purchaseWorkbenchContextLines(" in group_context_model
    assert './purchaseWorkbenchGroupContextModel"' in group_model
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
    ]:
        assert forbidden_marker not in group_context_model


def test_procurement_workbench_snapshot_model_is_split() -> None:
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    snapshot_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    order_source_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchOrderSourceModel.ts"
    ).read_text(encoding="utf-8")
    task_source_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchTaskSourceModel.ts"
    ).read_text(encoding="utf-8")
    quote_source_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchQuoteSourceModel.ts"
    ).read_text(encoding="utf-8")

    assert './purchaseWorkbenchSnapshotModel"' in model
    assert './purchaseWorkbenchModel"' not in snapshot_model
    assert './purchaseWorkbenchOrderSourceModel"' in snapshot_model
    assert './purchaseWorkbenchTaskSourceModel"' in snapshot_model
    assert './purchaseWorkbenchQuoteSourceModel"' in snapshot_model
    assert "export function buildPurchaseWorkbenchSnapshot(" not in model
    assert "export function buildPurchaseWorkbenchSnapshot(" in snapshot_model
    for marker, source in [
        ("export function purchaseWorkbenchGroupsFromOrder(", order_source_model),
        ("export function purchaseWorkbenchGroupsFromTask(", task_source_model),
        ("export function purchaseWorkbenchGroupsFromQuote(", quote_source_model),
    ]:
        assert marker not in model
        assert marker not in snapshot_model
        assert marker in source


def test_buyer_quote_and_task_helpers_are_owned_by_frontend_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    timeline_hook = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerWorkbenchTimeline.ts"
    ).read_text(encoding="utf-8")
    split_actions = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerSplitTaskActions.ts"
    ).read_text(encoding="utf-8")
    model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "buyerTaskModel.ts"
    ).read_text(encoding="utf-8")
    publish_feedback_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "buyerTaskPublishFeedbackModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/buyerTaskModel" not in session_conversation
    assert "@/modules/procurement/workbench/buyerTaskModel" in timeline_hook
    assert "@/modules/procurement/workbench/buyerTaskModel" in split_actions
    assert "@/modules/procurement/workbench/buyerTaskPublishFeedbackModel" in split_actions
    assert "function compactDisplayText(" not in model
    assert "compactDisplayText" in model
    for marker in [
        "function getBuyerQuoteTimelineItems(",
        "function getBuyerProcurementTaskTimelineItems(",
        "function buyerQuoteSummary(",
        "function canSubmitBuyerQuote(",
        "function canSubmitBuyerQuoteForCurrentOrders(",
        "function buyerTaskPublishMessage(",
        "function buyerTaskPublishStep(",
        "function buyerProcurementTaskLabel(",
        "function isVisibleBuyerProcurementTask(",
        "function shouldRefreshBuyerTaskSplitDetail(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function buyerTaskPublishMessage(",
        "export function buyerTaskPublishStep(",
    ]:
        assert marker not in model
        assert marker in publish_feedback_model
    for marker in [
        "export function buyerQuoteTimelineItems(",
        "export function buyerProcurementTaskTimelineItems(",
        "export function buyerQuoteSummary(",
        "export function canSubmitBuyerQuote(",
        "export function canSubmitBuyerQuoteForCurrentOrders(",
        "export function buyerProcurementTaskLabel(",
        "export function isVisibleBuyerProcurementTask(",
        "export function shouldRefreshBuyerTaskSplitDetail(",
    ]:
        assert marker in model
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
    ]:
        assert forbidden_marker not in publish_feedback_model


def test_purchase_workbench_controller_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    controller = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseWorkbenchController.ts"
    ).read_text(encoding="utf-8")
    orders_resource = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseWorkbenchOrdersResource.ts"
    ).read_text(encoding="utf-8")
    receive_sites_resource = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerReceiveSitesResource.ts"
    ).read_text(encoding="utf-8")
    timeline_hook = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerWorkbenchTimeline.ts"
    ).read_text(encoding="utf-8")
    quote_submission = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerQuoteSubmission.ts"
    ).read_text(encoding="utf-8")
    split_actions = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerSplitTaskActions.ts"
    ).read_text(encoding="utf-8")
    conversation_bridge = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseWorkbenchConversationBridge.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/usePurchaseWorkbenchConversationBridge" in session_conversation
    assert "@/modules/procurement/workbench/usePurchaseWorkbenchController" not in session_conversation
    assert "usePurchaseWorkbenchController({" not in session_conversation
    assert "usePurchaseWorkbenchController({" in conversation_bridge
    assert "usePurchaseWorkbenchLaunch({" in conversation_bridge
    for marker in [
        "listProcurementPurchaseOrders",
        "listBuyerTaskReceiveSites",
        "submitProcurementQuotesToErp",
        "publishBuyerProcurementTaskInquiry",
        "refreshBuyerProcurementTaskSplitDetail",
        "buildPurchaseWorkbenchSnapshot",
        "refreshingBuyerTaskIdsRef",
    ]:
        assert marker not in session_conversation
        assert marker not in controller
    assert "listProcurementPurchaseOrders" in orders_resource
    assert "listBuyerTaskReceiveSites" in receive_sites_resource
    assert "submitProcurementQuotesToErp" in quote_submission
    assert "publishBuyerProcurementTaskInquiry" in split_actions
    assert "refreshBuyerProcurementTaskSplitDetail" in split_actions
    assert "buildPurchaseWorkbenchSnapshot" in timeline_hook
    assert "submittedQuoteIds" in quote_submission
    assert "submittedQuoteIds" in timeline_hook
    assert "publishedTaskIds" in split_actions
    assert "publishedTaskIds" in timeline_hook
    assert "refreshingBuyerTaskIdsRef" in split_actions
    for marker in [
        "setPurchaseWorkbenchOpen",
        "setPurchaseWorkbenchOrders",
        "setPurchaseWorkbenchLoading",
        "setPurchaseWorkbenchError",
        "setBuyerReceiveSites",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function usePurchaseWorkbenchController",
        "ensureOrders",
        "submitBuyerQuotes",
        "publishBuyerTaskInquiry",
        "refreshBuyerTaskSplitDetail",
    ]:
        assert marker in controller
    for marker in [
        "usePurchaseWorkbenchOrdersResource(",
        "useBuyerReceiveSitesResource(",
        "useBuyerQuoteSubmission(",
        "useBuyerSplitTaskActions(",
        "useBuyerWorkbenchTimeline(",
    ]:
        assert marker in controller


def test_purchase_workbench_access_rules_are_owned_by_frontend_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    session_page = (
        FRONTEND_SRC / "app" / "session" / "[id]" / "page.tsx"
    ).read_text(encoding="utf-8")
    access = (
        FRONTEND_SRC / "modules" / "procurement" / "workbench" / "access.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/access" in session_conversation
    assert "@/modules/procurement/workbench/access" in session_page
    assert "BUYER_WORKBENCH_ROLE_KEYS" not in session_conversation
    assert "BUYER_WORKBENCH_ROLE_KEYS" not in session_page
    assert "const BUYER_WORKBENCH_ROLE_KEYS" in access
    for marker in [
        "export function canUsePurchaseWorkbench(",
        "export function shouldOpenPurchaseWorkbenchForSessionState(",
        "export function isPurchaseWorkbenchRole(",
    ]:
        assert marker in access


def test_purchase_workbench_launch_is_owned_by_frontend_module_hook() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    launch_hook = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseWorkbenchLaunch.ts"
    ).read_text(encoding="utf-8")
    conversation_bridge = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseWorkbenchConversationBridge.ts"
    ).read_text(encoding="utf-8")
    session_summary = (FRONTEND_SRC / "lib" / "sessionSummary.ts").read_text(
        encoding="utf-8"
    )

    assert "@/modules/procurement/workbench/usePurchaseWorkbenchLaunch" not in session_conversation
    assert "usePurchaseWorkbenchLaunch({" not in session_conversation
    assert "@/modules/procurement/workbench/usePurchaseWorkbenchConversationBridge" in session_conversation
    assert "usePurchaseWorkbenchLaunch({" in conversation_bridge
    assert "@/lib/sessionSummary" not in session_conversation
    assert "@/lib/sessionSummary" in launch_hook
    assert "export function sessionSummaryUpdatedAt(" in session_summary
    for marker in [
        "function validSessionTime(",
        "function sessionSummaryUpdatedAt(",
    ]:
        assert marker not in session_conversation
        assert marker not in launch_hook
    for marker in [
        "purchaseWorkbenchLaunchContent(",
        "purchaseWorkbenchLaunchDisplayContent(",
        "purchaseWorkbenchActionLabel(",
        "ensureBuyerSupplierOrderSession(",
    ]:
        assert marker not in session_conversation
        assert marker in launch_hook
    assert "async function openPurchaseWorkbenchChat(" not in session_conversation
    for marker in [
        "pushSessionPath",
        "setPendingLaunch",
        "addSession",
        "appendError",
    ]:
        assert marker in launch_hook


def test_buyer_quote_panels_are_owned_by_procurement_workbench_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    timeline_state = (
        FRONTEND_SRC / "components" / "useSessionConversationTimelineState.ts"
    ).read_text(encoding="utf-8")
    buyer_timeline = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "BuyerQuoteConversationTimeline.tsx"
    ).read_text(encoding="utf-8")
    workbench_timeline = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchConversationTimeline.tsx"
    ).read_text(encoding="utf-8")
    conversation_region = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchConversationRegion.tsx"
    ).read_text(encoding="utf-8")
    quote_panels = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "BuyerQuotePanels.tsx"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/BuyerQuotePanels" not in session_conversation
    assert "@/modules/procurement/workbench/types" not in session_conversation
    assert '"buyer-quote"' not in session_conversation
    assert "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline" not in session_conversation
    assert "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline" in timeline_state
    assert "@/modules/procurement/workbench/BuyerQuoteConversationTimeline" not in session_conversation
    assert "BuyerQuoteDetailDialog" not in session_conversation
    assert "BuyerQuoteDetailDialog" in conversation_region
    for marker in [
        "function BuyerQuoteNotificationPanel(",
        "function BuyerQuoteDetailDialog(",
        "type BuyerQuoteTimelineItem",
        "buyerQuoteConversationTimelineItems(",
        "isBuyerQuoteConversationTimelineItem(",
        "BuyerQuoteConversationTimelineItemView",
    ]:
        assert marker not in session_conversation
    for marker in [
        "purchaseWorkbenchConversationTimelineItems(",
    ]:
        assert marker not in session_conversation
        assert marker in timeline_state
        assert marker in workbench_timeline
    for marker in [
        "isPurchaseWorkbenchConversationTimelineItem(",
        "PurchaseWorkbenchConversationTimelineItemView",
    ]:
        assert marker not in session_conversation
        assert marker in workbench_timeline
    assert 'from "./BuyerQuoteConversationTimeline"' in workbench_timeline
    for marker in [
        "import { BuyerQuoteNotificationPanel } from \"./BuyerQuotePanels\"",
        "export function buyerQuoteConversationTimelineItems(",
        "export function isBuyerQuoteConversationTimelineItem(",
        "export function BuyerQuoteConversationTimelineItemView(",
    ]:
        assert marker in buyer_timeline
    for marker in [
        "export function BuyerQuoteNotificationPanel(",
        "export function BuyerQuoteDetailDialog(",
    ]:
        assert marker in quote_panels


def test_supplier_order_session_panel_is_owned_by_supplier_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    timeline = (
        FRONTEND_SRC / "components" / "SessionConversationTimeline.tsx"
    ).read_text(encoding="utf-8")
    supplier_timeline_renderers = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "conversationTimelineRenderers.tsx"
    ).read_text(encoding="utf-8")
    old_panel_path = FRONTEND_SRC / "components" / "SupplierOrderSessionPanel.tsx"
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")

    assert not old_panel_path.exists()
    assert "@/components/SupplierOrderSessionPanel" not in session_conversation
    assert "@/modules/supplier/SupplierOrderSessionPanel" not in session_conversation
    assert "@/modules/supplier/SupplierOrderSessionPanel" not in timeline
    assert "@/modules/supplier/SupplierOrderSessionPanel" in supplier_timeline_renderers
    assert "registerSupplierSessionTimelineRenderers" in supplier_timeline_renderers
    for marker in [
        "replySupplierOrder",
        "createSupplierShipment",
        "listSupplierShipmentOptions",
        "export function SupplierOrderSessionPanel(",
    ]:
        assert marker in panel


def test_receive_site_prompt_model_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    auxiliary_panels = (
        FRONTEND_SRC / "components" / "SessionConversationAuxiliaryPanels.tsx"
    ).read_text(encoding="utf-8")
    receive_site_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "receiveSite"
        / "receiveSitePromptModel.ts"
    ).read_text(encoding="utf-8")
    receive_site_panel = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "receiveSite"
        / "ReceiveSiteActionPanel.tsx"
    ).read_text(encoding="utf-8")
    conversation_panel = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "receiveSite"
        / "ProcurementReceiveSiteConversationPanel.tsx"
    ).read_text(encoding="utf-8")

    assert "@/components/SessionConversationAuxiliaryPanels" in session_conversation
    assert "@/modules/procurement/receiveSite/ProcurementReceiveSiteConversationPanel" not in session_conversation
    assert "@/modules/procurement/receiveSite/ProcurementReceiveSiteConversationPanel" in auxiliary_panels
    assert "@/modules/procurement/receiveSite/receiveSitePromptModel" not in session_conversation
    assert "@/modules/procurement/receiveSite/ReceiveSiteActionPanel" not in session_conversation
    assert "submitProcurementReceiveSites" not in session_conversation
    for marker in [
        "type ReceiveSiteOption =",
        "type ReceiveSiteGroup =",
        "const FIXED_RECEIVE_SITE_OPTIONS",
        "function getReceiveSiteOptions(",
        "function getReceiveSiteGroups(",
        "function latestReceiveSitePrompt(",
        "receiveSiteForms",
        "setReceiveSiteForms",
        "function handleReceiveSiteOption(",
        "function handleReceiveSiteSubmit(",
        "请为当前显示的拆单分组选择收货点。",
    ]:
        assert marker not in session_conversation
    for marker in [
        "@/modules/procurement/receiveSite/receiveSitePromptModel",
        "@/modules/procurement/receiveSite/ReceiveSiteActionPanel",
        "submitProcurementReceiveSites",
        "latestReceiveSitePrompt(events)",
    ]:
        assert marker in conversation_panel
    for marker in [
        "export type ReceiveSiteOption =",
        "export type ReceiveSiteGroup =",
        "export const FIXED_RECEIVE_SITE_OPTIONS",
        "export function getReceiveSiteOptions(",
        "export function getReceiveSiteGroups(",
        "export function latestReceiveSitePrompt(",
    ]:
        assert marker in receive_site_model
    for marker in [
        "export function ReceiveSiteActionPanel(",
        "const [forms, setForms]",
        "function handleOption(",
        "function handleSubmit(",
        "请为当前显示的拆单分组选择收货点。",
    ]:
        assert marker in receive_site_panel


def test_buyer_procurement_task_panel_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    task_panel = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "BuyerProcurementTaskPanel.tsx"
    ).read_text(encoding="utf-8")
    workbench_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchModel.ts"
    ).read_text(encoding="utf-8")
    split_task_helpers = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "splitTaskHelpers.ts"
    ).read_text(encoding="utf-8")
    split_publish_hook = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "useBuyerSplitTaskPublishModel.ts"
    ).read_text(encoding="utf-8")
    split_display_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "splitTaskDisplayModel.ts"
    ).read_text(encoding="utf-8")
    workbench_split_card = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchSplitTaskCard.tsx"
    ).read_text(encoding="utf-8")
    source_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSourceModel.ts"
    ).read_text(encoding="utf-8")
    receive_site_helpers = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "workbench"
        / "receiveSiteHelpers.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/workbench/BuyerProcurementTaskPanel" not in session_conversation
    assert "export function PurchaseWorkbenchSplitTaskCard(" in workbench_split_card
    assert "onPublish: (task: BuyerProcurementTask" in workbench_split_card
    assert "@/modules/procurement/workbench/receiveSiteHelpers" not in session_conversation
    assert "kind: \"buyer-task\"" not in session_conversation
    assert "`buyer-task:${item.id}`" not in session_conversation
    for marker in [
        "function BuyerProcurementTaskPanel(",
        "function taskDetails(",
        "function taskSuppliers(",
        "function buildBuyerTaskPublishGroups(",
        "const BUYER_RECEIVE_SITE_FALLBACKS",
        "const DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function BuyerProcurementTaskPanel(",
        "useBuyerSplitTaskPublishModel(",
        "buyerTaskDisplayLabel(task)",
    ]:
        assert marker in task_panel
    assert './purchaseWorkbenchSourceModel"' in task_panel
    assert './splitTaskDisplayModel"' in task_panel
    assert './splitTaskDisplayModel"' in workbench_split_card
    assert "useBuyerSplitTaskPublishModel(" in workbench_split_card
    for forbidden_import in [
        'from "./receiveSiteHelpers"',
        'from "./splitTaskHelpers"',
    ]:
        assert forbidden_import not in task_panel
        assert forbidden_import not in workbench_split_card
    for forbidden_marker in [
        "receiveSiteValueFromGroup(",
        "defaultBuyerReceiveSite(",
        "taskGroupEffectiveDetails(",
        "splitGroupDetailCount(",
        "splitGroupName(",
    ]:
        assert forbidden_marker not in task_panel
        assert forbidden_marker not in workbench_split_card
    for marker in [
        "function preferWorkbenchOrderLabel(",
        "function buyerTaskDisplayLabel(",
        "function firstCompactText(",
    ]:
        assert marker not in task_panel
    assert "export function buyerTaskDisplayLabel(" in source_model
    for marker in [
        "export function rawSplitGroupKeys(",
        "export function initialBuyerTaskExpandedGroupKeys(",
        "export function nextBuyerTaskExpandedGroupKeys(",
        "export function buyerTaskSplitGroupView(",
        "export function buyerTaskSplitDetailRow(",
        "export function workbenchSplitDisplayGroups(",
        "export function workbenchSplitCurrentReceiveSite(",
        "export function splitPublishSupplierCount(",
    ]:
        assert marker in split_display_model
    for forbidden_marker in [
        '"use client"',
        'from "react"',
        "lucide-react",
        "export function BuyerProcurementTaskPanel(",
        "export function PurchaseWorkbenchSplitTaskCard(",
    ]:
        assert forbidden_marker not in split_display_model
    for marker in [
        "export function taskDetails(",
        "export function taskSuppliers(",
        "export function fallbackSupplierCandidates(",
        "export function suppliersForSplitGroup(",
        "export function taskSplitGroups(",
        "export function splitGroupDetailCount(",
        "export function splitGroupName(",
        "export function taskGroupEffectiveDetails(",
        "export function buildBuyerTaskPublishGroups(",
    ]:
        assert marker not in task_panel
        assert marker not in workbench_model
        assert marker in split_task_helpers
    for marker in [
        "buildBuyerTaskPublishGroups(",
        "groupReceiveSites",
        "setGroupReceiveSites",
        "fallbackSupplierCandidates(",
    ]:
        assert marker in split_publish_hook
    for marker in [
        "taskSupplierPool(",
        "selectedSupplierKeys",
        'BuyerReceiveSiteValue = "qingdao"',
    ]:
        assert marker not in task_panel
    for marker in [
        "export const BUYER_RECEIVE_SITE_FALLBACKS",
        "export const DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS",
        "export function normalizeBuyerReceiveSiteOptions(",
        "export function receiveSiteValueFromGroup(",
        "export function selectedReceiveSite(",
    ]:
        assert marker not in task_panel
        assert marker in receive_site_helpers


def test_procurement_exception_report_model_is_owned_by_procurement_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    exception_report_model = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "exceptionReport"
        / "procurementExceptionReportModel.ts"
    ).read_text(encoding="utf-8")
    exception_report_actions = (
        FRONTEND_SRC
        / "modules"
        / "procurement"
        / "exceptionReport"
        / "procurementExceptionReportActions.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/procurement/exceptionReport/procurementExceptionReportActions" in session_conversation
    assert "@/modules/procurement/exceptionReport/procurementExceptionReportModel" not in session_conversation
    assert "@/modules/platform/interactionOptions" not in exception_report_model
    assert "@/modules/scheduling/" not in exception_report_actions
    for marker in [
        "function buildProcurementExceptionPayload(",
        "function buildProcurementExceptionReportInteraction(",
        "function buildSupplierOrderExceptionReportInteraction(",
        "function supplierOrderDefaultExceptionValues(",
        "function supplierOrderRecordPayload(",
        "function supplierOrderDeliveryDate(",
        "function procurementOrderLinkedValues(",
    ]:
        assert marker not in session_conversation
        assert marker in exception_report_model
    for marker in [
        "export async function openProcurementExceptionReportCardAction(",
        "export function openSupplierOrderExceptionReportCardAction(",
        "export async function submitProcurementExceptionReport(",
        "export async function submitSupplierOrderExceptionReport(",
    ]:
        assert marker in exception_report_actions
    for marker in [
        "reportSupplierOrderException(",
        "buildProcurementExceptionReportQuery(",
        "buildProcurementExceptionPayload(",
        'sourceType: "supplier_order"',
        "supplier-order-exception-result",
        "采购异常已提交",
    ]:
        assert marker not in session_conversation
        assert marker in exception_report_actions
    assert "submitManagementProductionException(payload)" in exception_report_actions
    for marker in [
        "buildExceptionReportQuery",
        "buildOutsourceExceptionReportQuery",
        "machine_fault",
        "outsourceExceptionTypeOptions",
        "buildProductionExceptionPayload",
        "buildOutsourceExceptionPayload",
    ]:
        assert marker not in session_conversation


def test_management_exception_report_actions_are_owned_by_domain_modules() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    production_actions = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "exceptionReport"
        / "productionExceptionReportActions.ts"
    ).read_text(encoding="utf-8")
    production_model = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "exceptionReport"
        / "productionExceptionReportModel.ts"
    ).read_text(encoding="utf-8")
    outsource_actions = (
        FRONTEND_SRC
        / "modules"
        / "outsource"
        / "exceptionReport"
        / "outsourceExceptionReportActions.ts"
    ).read_text(encoding="utf-8")
    outsource_model = (
        FRONTEND_SRC
        / "modules"
        / "outsource"
        / "exceptionReport"
        / "outsourceExceptionReportModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/exceptionReport/productionExceptionReportActions" in session_conversation
    assert "@/modules/outsource/exceptionReport/outsourceExceptionReportActions" in session_conversation
    for marker in [
        "listManagementWorkOrders",
        "listManagementEquipment",
        "listManagementParts",
        "listEntrustProjects",
        "listEntrustOrders",
        "listEntrustProjectParts",
        "submitManagementProductionException(payload)",
        "buildProductionExceptionPayload(",
        "buildOutsourceExceptionPayload(",
        "outsourceHandleTypeOptions(",
        "outsourceSourceModuleOptions(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export async function openProductionExceptionReportCardAction(",
        "export async function submitProductionExceptionReport(",
        "submitManagementProductionException(payload)",
        "listManagementWorkOrders",
        "buildProductionExceptionReportInteraction({ query, optionsData })",
    ]:
        assert marker in production_actions
    for marker in [
        "export async function openOutsourceExceptionReportCardAction(",
        "export async function submitOutsourceExceptionReport(",
        "submitManagementProductionException(payload)",
        "listEntrustProjects",
        "listEntrustOrders",
        "listEntrustProjectParts",
        "buildOutsourceExceptionReportInteraction({ query, optionsData, levelOptions })",
    ]:
        assert marker in outsource_actions
    for marker in [
        "export function productionExceptionTypeOptions(",
        "export function exceptionLevelOptions(",
        "export function buildProductionExceptionReportQuery(",
        "export function buildProductionExceptionReportInteraction(",
        "export function buildProductionExceptionPayload(",
        "function inferExceptionType(",
        "function extractMoldNoFromText(",
        "machine_fault",
    ]:
        assert marker not in production_actions
        assert marker in production_model
    for marker in [
        "export function outsourceExceptionTypeOptions(",
        "export function outsourceHandleTypeOptions(",
        "export function outsourceSourceModuleOptions(",
        "export function buildOutsourceExceptionReportQuery(",
        "export function buildOutsourceExceptionReportInteraction(",
        "export function buildOutsourceExceptionPayload(",
        "function inferOutsourceExceptionType(",
        "function extractOutsourceProjectNoFromText(",
    ]:
        assert marker not in outsource_actions
        assert marker in outsource_model
    for marker in [
        "@/modules/platform/interactionOptions",
        "selectInteractionOptions(",
        "applyEntrustScopeDefaults(",
        "stripEmptyFields(",
        "function exceptionNumberValue(",
    ]:
        assert marker not in production_actions
        assert marker not in outsource_actions


def test_interaction_option_helpers_are_owned_by_platform_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    module = (
        FRONTEND_SRC / "modules" / "platform" / "interactionOptions.ts"
    ).read_text(encoding="utf-8")
    production_exception_actions = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "exceptionReport"
        / "productionExceptionReportActions.ts"
    ).read_text(encoding="utf-8")
    production_exception_model = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "exceptionReport"
        / "productionExceptionReportModel.ts"
    ).read_text(encoding="utf-8")
    outsource_exception_actions = (
        FRONTEND_SRC
        / "modules"
        / "outsource"
        / "exceptionReport"
        / "outsourceExceptionReportActions.ts"
    ).read_text(encoding="utf-8")
    outsource_exception_model = (
        FRONTEND_SRC
        / "modules"
        / "outsource"
        / "exceptionReport"
        / "outsourceExceptionReportModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/platform/interactionOptions" not in session_conversation
    assert "@/modules/platform/interactionOptions" not in production_exception_actions
    assert "@/modules/platform/interactionOptions" not in outsource_exception_actions
    assert "@/modules/platform/interactionOptions" in production_exception_model
    assert "@/modules/platform/interactionOptions" in outsource_exception_model
    for marker in [
        "function uniqueInteractionOptions(",
        "function workOrderInteractionOptions(",
        "function schedulingOrderInteractionOptions(",
        "function moldInteractionOptions(",
        "function entrustProjectInteractionOptions(",
        "function entrustOrderInteractionOptions(",
        "function procurementOrderInteractionOptions(",
        "function procurementOrderLinkedValues(",
        "function buildEntrustProjectScopeMap(",
        "function entrustMoldOptionGroups(",
        "function entrustPartOptionGroups(",
        "function applyEntrustScopeDefaults(",
        "function selectInteractionOptions(",
        "function singleSelectInteractionOptions(",
        "function workOrderLinkedValues(",
        "function moldOptionGroupsByWorkOrder(",
        "function partOptionGroupsByWorkOrder(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export function uniqueInteractionOptions(",
        "export function workOrderInteractionOptions(",
        "export function schedulingOrderInteractionOptions(",
        "export function moldInteractionOptions(",
        "export function entrustProjectInteractionOptions(",
        "export function entrustOrderInteractionOptions(",
        "export function procurementOrderInteractionOptions(",
        "export function procurementOrderLinkedValues(",
        "export function buildEntrustProjectScopeMap(",
        "export function entrustMoldOptionGroups(",
        "export function entrustPartOptionGroups(",
        "export function applyEntrustScopeDefaults(",
        "export function selectInteractionOptions(",
        "export function singleSelectInteractionOptions(",
        "export function workOrderLinkedValues(",
        "export function moldOptionGroupsByWorkOrder(",
        "export function partOptionGroupsByWorkOrder(",
    ]:
        assert marker in module


def test_procurement_order_payload_serializers_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    facade = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "order_payloads.py"
    ).read_text(encoding="utf-8")
    purchase_order_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "purchase_order_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_registry_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_registry_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_exception_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_exception_payloads.py"
    ).read_text(encoding="utf-8")
    snapshot_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "order_snapshot_payloads.py"
    ).read_text(encoding="utf-8")
    utils_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "order_payload_utils.py"
    ).read_text(encoding="utf-8")

    service_owned_serializers = [
        "def purchase_order_payload(",
        "def order_supplier_payload(",
        "def supplier_payload(",
        "def order_exception_payload(",
        "def _supplier_exception_payload(",
        "def _supplier_exception_callback_payload(",
        "def _erp_order_snapshot_request(",
        "def _first_erp_order(",
        "def _merge_erp_purchase_order_snapshot(",
        "def _supplier_partner_ids_from_order_payload(",
        "def _delivery_metric_material_key(",
        "def _merge_delivery_metrics_into_details(",
    ]
    for marker in service_owned_serializers:
        assert marker not in service
    assert "adapters.order_payloads import" not in service
    for marker in [
        "def purchase_order_payload(",
        "def order_supplier_payload(",
    ]:
        assert marker in purchase_order_adapter
    assert "def supplier_payload(" in supplier_registry_adapter
    for marker in [
        "def order_exception_payload(",
        "def supplier_exception_payload(",
        "def supplier_exception_callback_payload(",
        "def supplier_exception_flat_fields(",
    ]:
        assert marker in supplier_exception_adapter
    for marker in [
        "def erp_order_snapshot_request(",
        "def first_erp_order(",
        "def merge_erp_purchase_order_snapshot(",
        "def supplier_partner_ids_from_order_payload(",
        "def delivery_metric_material_key(",
        "def merge_delivery_metrics_into_details(",
    ]:
        assert marker in snapshot_adapter
    assert "def json_object_payload(" in utils_adapter
    for marker in [
        "purchase_order_payloads",
        "supplier_registry_payloads",
        "supplier_exception_payloads",
        "order_snapshot_payloads",
        "order_payload_utils",
        "__all__",
    ]:
        assert marker in facade
    for marker in [
        "def purchase_order_payload(",
        "def supplier_payload(",
        "def supplier_exception_payload(",
        "def erp_order_snapshot_request(",
        "def json_object_payload(",
    ]:
        assert marker not in facade
    for forbidden in [
        "from backend.app.config.settings import",
        "asyncpg",
        "httpx",
        "ProcurementApiClient",
    ]:
        assert forbidden not in facade
        assert forbidden not in purchase_order_adapter
        assert forbidden not in supplier_registry_adapter
        assert forbidden not in supplier_exception_adapter
        assert forbidden not in snapshot_adapter
        assert forbidden not in utils_adapter


def test_procurement_buyer_action_transport_is_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_order_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_quote_award.py"
    ).read_text(encoding="utf-8")
    payload_adapter = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "erp_buyer_actions.py"
    ).read_text(encoding="utf-8")
    transport_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "erp_procurement_actions.py"
    ).read_text(encoding="utf-8")

    assert "buyer_order_workflow.submit_purchase_order_quotes" in service
    assert "buyer_quote_award.submit_quotes_to_erp" in workflow
    assert "erp_procurement_actions.call_erp_procurement_action" in workflow
    assert "call_erp_procurement_action=call_erp_procurement_action_fn" in workflow
    assert "call_erp_procurement_action = erp_procurement_actions.call_erp_procurement_action" in workflow
    for marker in [
        "ProcurementApiClient(",
        ".call_agent_procurement_endpoint(",
        "def _call_erp_procurement_action(",
        "ProcurementApiError",
    ]:
        assert marker not in service
        assert marker not in workflow
    assert "CallErpProcurementAction" in handler
    assert "call_erp_procurement_action(" in handler
    assert "ProcurementApiClient" not in handler
    assert ".call_agent_procurement_endpoint(" not in handler
    assert "def call_erp_procurement_action(" in transport_adapter
    assert "ProcurementApiClient(" in transport_adapter
    assert ".call_agent_procurement_endpoint(" in transport_adapter
    assert "idempotencyKey" in transport_adapter
    for forbidden in [
        "ProcurementApiClient",
        "httpx",
        "from backend.app.config.settings import",
    ]:
        assert forbidden not in payload_adapter


def test_procurement_supplier_inputs_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    supplier_registry = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_registry.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "supplier_inputs.py"
    ).read_text(encoding="utf-8")

    assert "backend.app.modules.procurement.adapters.supplier_inputs" not in service
    assert "backend.app.modules.procurement.adapters.supplier_inputs" in supplier_registry
    for marker in [
        "def _assignment_payload(",
        "def _supplier_fields(",
        "acceptance_priority_round_robin",
        "batch_quote",
        "def _normalize_header(",
        "def _first(",
    ]:
        assert marker not in service
    for marker in [
        "def assignment_payload(",
        "def local_order_payload(",
        "def local_assignment_payload(",
        "def supplier_fields(",
    ]:
        assert marker in adapter


def test_procurement_supplier_registry_crud_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    procurement_router = (BACKEND_APP / "routers" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_registry_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_registry.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "supplier_registry.list_suppliers",
        "supplier_registry.create_supplier",
        "supplier_registry.update_supplier",
        "supplier_registry.import_suppliers_from_file",
    ]:
        assert marker in service
    assert "def get_supplier_registry_workflow()" in dependencies
    assert "SupplierRegistryWorkflow(" in dependencies
    assert "get_supplier_registry_workflow" in procurement_router
    assert "SupplierRegistryWorkflow" in procurement_router
    assert "ProcurementOrderService" not in procurement_router
    assert "get_procurement_order_service" not in procurement_router
    for marker in [
        "supplier_registry.list_suppliers(",
        "supplier_registry.create_supplier(",
        "supplier_registry.update_supplier(",
        "supplier_registry.import_suppliers_from_file(",
    ]:
        assert marker in workflow
    for marker in [
        "ProcurementSupplier.supplier_rank.is_(None)",
        "parse_supplier_rows(Path(file_path))",
        "supplier_fields(payload)",
        "supplier_fields(payload, partial=True)",
        "async def _sync_supplier_assignment_auth(",
    ]:
        assert marker not in service
    for marker in [
        "async def list_suppliers(",
        "async def create_supplier(",
        "async def update_supplier(",
        "async def import_suppliers_from_file(",
        "async def sync_supplier_assignment_auth(",
        "parse_supplier_rows(Path(file_path))",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in workflow
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_local_order_publish_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    agent_service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "local_order_publish.py"
    ).read_text(encoding="utf-8")
    projection_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "local_order_projection.py"
    ).read_text(encoding="utf-8")
    supplier_selection_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "local_order_supplier_selection.py"
    ).read_text(encoding="utf-8")
    edges = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_edges.py"
    ).read_text(encoding="utf-8")

    assert "local_order_publish.publish_purchase_order_from_file" in service
    assert "conversation_workflow_edges.publish_local_purchase_order_from_file" not in agent_service
    assert "conversation_workflow_edges.publish_local_purchase_order_from_file" in entrypoints
    assert "local_order_publish.publish_purchase_order_from_file" not in agent_service
    assert "local_order_publish.publish_purchase_order_from_file" in edges
    assert "ProcurementOrderService" not in agent_service
    assert "local_order_publish.select_suppliers" not in service
    assert "local_order_publish.publish_local_order_from_file" not in service
    assert "async def publish_purchase_order_from_file(" in handler
    for marker in [
        "parse_purchase_order_file(Path(file_path))",
        "供应商列表为空",
        "awaiting_supplier_acceptance\" if parsed.has_price else \"quote_collecting",
        "waiting_backend_round_robin_decision",
        "def _select_suppliers(",
        "def _category_matches(",
        "def _category_tokens(",
    ]:
        assert marker not in service
        assert marker not in agent_service
        assert marker not in edges
    for marker in [
        "parse_purchase_order_file(Path(file_path))",
        "供应商列表为空",
        "async def publish_purchase_order_from_file(",
        "publish_local_order_from_file(",
        "select_suppliers(",
    ]:
        assert marker in handler
    for marker in [
        "awaiting_supplier_acceptance\" if parsed.has_price else \"quote_collecting",
        "waiting_backend_round_robin_decision",
        "class LocalOrderPublishResult",
        "async def publish_local_order_from_file(",
        "def local_assignment_state(",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in projection_handler
    for marker in [
        "async def select_suppliers(",
        "def filter_local_order_suppliers(",
        "def supplier_category_matches(",
        "def supplier_category_tokens(",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in supplier_selection_handler
    assert "backend.app.services.procurement_orders" not in handler
    assert "backend.app.services.procurement_orders" not in projection_handler
    assert "backend.app.services.procurement_orders" not in supplier_selection_handler
    assert "backend.app.services.procurement_orders" not in edges


def test_agent_service_procurement_edges_use_module_workflows() -> None:
    agent_service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    approval_entry = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "approval_entry.py"
    ).read_text(encoding="utf-8")
    workflow_edges = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_edges.py"
    ).read_text(encoding="utf-8")

    assert "ProcurementOrderService" not in agent_service
    assert "local_order_publish.publish_purchase_order_from_file(" not in agent_service
    assert "local_order_publish.publish_purchase_order_from_file(" in workflow_edges
    assert "supplier_order_query.SupplierOrderQuery(" in agent_service
    assert "get_supplier_order_by_id=supplier_orders.get_supplier_order_by_id" in agent_service
    assert "external_order_workflow.ExternalOrderWorkflow(" not in agent_service
    assert "external_order_workflow.ExternalOrderWorkflow(" in approval_entry
    assert (
        "create_procurement_order=external_orders.create_external_procurement_order"
        in approval_entry
    )


def test_procurement_order_snapshot_enrichment_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    order_queries = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "order_queries.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "order_snapshot_enrichment.py"
    ).read_text(encoding="utf-8")
    delivery_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "order_delivery_metrics.py"
    ).read_text(encoding="utf-8")
    delivery_db_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "order_delivery_metrics_db.py"
    ).read_text(encoding="utf-8")

    assert "order_snapshot_enrichment.attach_erp_purchase_order_snapshots" not in service
    assert "order_snapshot_enrichment.attach_erp_purchase_order_snapshots" in order_queries
    for marker in [
        "def _attach_erp_purchase_order_snapshots(",
        "def _attach_erp_supplier_delivery_metrics(",
        "def _attach_erp_supplier_delivery_metrics_from_database(",
        "asyncpg.connect(",
        "list_purchase_supplier_deliveries",
        "get_purchase_supplier_delivery",
    ]:
        assert marker not in service
        assert marker not in order_queries
    for marker in [
        "def attach_erp_purchase_order_snapshots(",
    ]:
        assert marker in handler
    assert "adapters.order_delivery_metrics import" in handler
    for marker in [
        "def attach_erp_supplier_delivery_metrics(",
        "def attach_erp_supplier_delivery_metrics_from_database(",
        "list_purchase_supplier_deliveries",
        "get_purchase_supplier_delivery",
    ]:
        assert marker not in handler
        assert marker in delivery_adapter
    assert "asyncpg.connect(" not in handler
    assert "asyncpg.connect(" not in delivery_adapter
    for marker in [
        "def fetch_erp_supplier_delivery_metric_details_from_database(",
        "def _fetch_delivery_metric_rows(",
        "DELIVERY_METRICS_SQL",
        "asyncpg.connect(",
    ]:
        assert marker in delivery_db_adapter
    for forbidden in [
        "backend.app.modules.procurement.handlers",
        "backend.app.services",
    ]:
        assert forbidden not in delivery_adapter
        assert forbidden not in delivery_db_adapter
    assert "backend.app.services.procurement_orders" not in order_queries
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_order_queries_are_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_order_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "order_queries.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "order_queries.list_supplier_orders",
        "order_queries.list_supplier_orders_for_supplier",
        "order_queries.get_supplier_order",
        "order_queries.get_supplier_order_by_id",
        "order_queries.get_supplier_order_for_supplier",
    ]:
        assert marker in service
    assert "buyer_order_workflow.list_purchase_orders" in service
    assert "order_queries.list_purchase_orders" in workflow
    for marker in [
        "select(ProcurementOrderSupplier, ProcurementPurchaseOrder)",
        "ProcurementOrderSupplier.supplier_auth_user_id",
        "ProcurementPurchaseOrder.created_at.desc()",
        ".where(or_(*conditions))",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    for forbidden in [
        "backend.app.services.procurement_orders",
        "asyncpg.connect(",
        "list_purchase_supplier_deliveries",
        "get_purchase_supplier_delivery",
        "def create_supplier(",
        "def update_supplier(",
        "def import_suppliers_from_file(",
        "parse_supplier_rows",
        "supplier_fields",
    ]:
        assert forbidden not in handler


def test_procurement_order_repository_queries_are_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "order_repository.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "_get_order_by_request_key = order_repository.get_order_by_request_key",
        "_assignments_for_order = order_repository.assignments_for_order",
        "_next_queued_supplier = order_repository.next_queued_supplier",
    ]:
        assert marker in service
    for marker in [
        "def _get_order_by_request_key(",
        "def _assignments_for_order(",
        "def _next_queued_supplier(",
        "ProcurementOrderSupplier.purchase_order_id == order_id",
        "ProcurementOrderSupplier.status == \"queued\"",
        "supplierPriorityIndex",
    ]:
        assert marker not in service
    for marker in [
        "async def get_order_by_request_key(",
        "async def assignments_for_order(",
        "async def next_queued_supplier(",
        "ProcurementOrderSupplier.purchase_order_id == order_id",
        "ProcurementOrderSupplier.status == \"queued\"",
        "supplierPriorityIndex",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_erp_callback_outbox_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "maintenance_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "erp_callback_outbox.py"
    ).read_text(encoding="utf-8")

    assert "maintenance_workflow.dispatch_pending_callbacks" in service
    assert "erp_callback_outbox.dispatch_pending_callbacks" in workflow
    assert "erp_callback_outbox.queue_callback" not in service
    assert "async def _queue_callback(" not in service
    assert "queue_callback=_queue_callback" not in service
    assert "erp_callback_outbox.post_callback_to_erp" not in service
    assert "async def _post_callback(" not in service
    assert "httpx" not in service
    for marker in [
        'ExternalCallbackOutbox.status == "pending"',
        "PROCUREMENT_BASE_URL 或 callback path 未配置",
        "row.attempts += 1",
        "trust_env=False",
        "response.raise_for_status()",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    for marker in [
        "async def dispatch_pending_callbacks(",
        "async def queue_callback(",
        "async def post_callback_to_erp(",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in handler


def test_supplier_order_lifecycle_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    buyer_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_order_workflow.py"
    ).read_text(encoding="utf-8")
    supplier_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_lifecycle.py"
    ).read_text(encoding="utf-8")
    acceptance_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_acceptance_lifecycle.py"
    ).read_text(encoding="utf-8")
    backend_decision_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_backend_decision_lifecycle.py"
    ).read_text(encoding="utf-8")
    quote_rejection_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_quote_rejection_lifecycle.py"
    ).read_text(encoding="utf-8")
    shipment_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_shipment_lifecycle.py"
    ).read_text(encoding="utf-8")
    shipment_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_shipment_payloads.py"
    ).read_text(encoding="utf-8")
    exception_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_exception_lifecycle.py"
    ).read_text(encoding="utf-8")
    backend_decision_core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "supplier_order_backend_decision.py"
    ).read_text(encoding="utf-8")
    acceptance_sibling_plan_core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "supplier_acceptance_sibling_plan.py"
    ).read_text(encoding="utf-8")
    reply_plan_core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "supplier_order_reply_plan.py"
    ).read_text(encoding="utf-8")
    quote_rejection_plan_core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "supplier_quote_rejection_plan.py"
    ).read_text(encoding="utf-8")
    procurement_core = (
        BACKEND_APP / "modules" / "procurement" / "core" / "__init__.py"
    ).read_text(encoding="utf-8")
    lifecycle_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_order_lifecycle_payloads.py"
    ).read_text(encoding="utf-8")
    acceptance_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_acceptance_payloads.py"
    ).read_text(encoding="utf-8")
    quote_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_quote_payloads.py"
    ).read_text(encoding="utf-8")

    facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "order_lifecycle_facade.py"
    ).read_text(encoding="utf-8")

    assert "supplier_order_workflow.apply_quote_reply_to_order" in service
    assert "order_lifecycle_facade.apply_acceptance_to_order" in supplier_workflow
    assert "order_lifecycle_facade.apply_rejection_to_order" in supplier_workflow
    assert "supplier_order_lifecycle.apply_acceptance_to_order" not in service
    assert "supplier_order_lifecycle.apply_rejection_to_order" not in service
    assert "supplier_order_lifecycle.apply_backend_decision_request_to_order" not in service
    assert (
        "supplier_order_backend_decision_lifecycle.apply_backend_decision_request_to_order"
        not in service
    )
    assert "async def _apply_quote_reply_to_order(" not in service
    assert "async def _apply_backend_decision_request_to_order(" not in service
    assert "supplier_order_workflow.record_supplier_reply" in service
    assert "supplier_order_workflow.report_supplier_exception" in service
    assert "supplier_order_workflow.record_supplier_shipment" in service
    assert "class SupplierOrderWorkflow" in supplier_workflow
    assert "supplier_order_lifecycle.record_supplier_reply_transaction" in supplier_workflow
    assert (
        "supplier_order_shipment_lifecycle.record_supplier_shipment_transaction"
        in supplier_workflow
    )
    assert (
        "supplier_order_exception_lifecycle.record_supplier_exception_transaction"
        in supplier_workflow
    )
    for marker in [
        "supplier_order_lifecycle.record_supplier_reply_transaction",
        "supplier_order_lifecycle.record_supplier_shipment_transaction",
        "supplier_order_lifecycle.record_supplier_exception_transaction",
        "supplier_order_shipment_lifecycle.record_supplier_shipment_transaction",
        "supplier_order_exception_lifecycle.record_supplier_exception_transaction",
    ]:
        assert marker not in service
    for marker in [
        "供应商报价已回填，等待后端确认是否正式下单。",
        "quote_supplier_rejected",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker not in handler
        assert marker in quote_payloads
    for marker in [
        "supplier_reply_with_order_delivery(",
        "assignment.reply = reply",
        "await session.refresh(next_assignment)",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker in handler
    for marker in [
        "async def apply_acceptance_to_order(",
        "supplier_acceptance_sibling_closure_plan(",
        "erp_callback_outbox.queue_callback",
        "followup_task_from_acceptance(",
    ]:
        assert marker not in handler
        assert marker in acceptance_handler
    for marker in [
        "def erp_order_id_from_order(",
        "def dispatch_id_from_assignment(",
    ]:
        assert marker not in handler
        assert marker not in acceptance_handler
        assert marker in acceptance_payloads
    for marker in [
        "no_supplier_accepted",
        "backend_decision_plan(",
        "supplier_order_lifecycle_payloads.backend_decision_payload(",
        "supplier_order_lifecycle_payloads.backend_return_payload(",
        "supplier_order_lifecycle_payloads.supplier_backend_decision_callback_payload(",
        "supplier_order_lifecycle_payloads.no_supplier_accepted_callback_payload(",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker not in handler
        assert marker in backend_decision_handler
        assert marker not in quote_rejection_handler
    for marker in [
        "supplier_quote_rejection_plan(",
        "supplier_quote_payloads.supplier_quote_rejection_record_payload(",
        "supplier_quote_payloads.supplier_quote_rejection_order_payload(",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker not in handler
        assert marker not in backend_decision_handler
        assert marker in quote_rejection_handler
    for marker in [
        "只有已接单订单可以登记发货。",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker in shipment_handler
    for marker in [
        "supplier_delivery_created",
        "供应商已登记发货，等待仓库到货确认。",
        "def supplier_shipment_record_payload(",
        "def supplier_assignment_shipment_payload(",
        "def supplier_order_shipment_payload(",
    ]:
        assert marker not in shipment_handler
        assert marker in shipment_payloads
    for marker in [
        "ProcurementOrderException(",
        "latestException",
        "supplier_followup_exception",
    ]:
        assert marker not in service
        assert marker not in buyer_workflow
        assert marker not in supplier_workflow
        assert marker not in handler
        assert marker in exception_handler
    for marker in [
        "supplier_acceptance_sibling_closure_plan(",
        "supplier_acceptance_payloads.supplier_order_accepted_order_payload(",
        "supplier_acceptance_payloads.supplier_order_accepted_sibling_payload(",
        "supplier_acceptance_payloads.supplier_order_accepted_callback_payload(",
    ]:
        assert marker not in handler
        assert marker in acceptance_handler
    for marker in [
        "supplier_quote_payloads.supplier_assignment_quote_payload(",
        "supplier_quote_payloads.supplier_quote_reply_order_payload(",
    ]:
        assert marker in handler
    for marker in [
        '"decisionLogic": "auto_round_robin"',
        "buyer_quote_result_payloads.supplier_candidate_payload(next_supplier)",
        "def supplier_backend_decision_callback_payload(",
        "def no_supplier_accepted_callback_payload(",
    ]:
        assert marker not in handler
        assert marker not in backend_decision_handler
        assert marker in lifecycle_payloads
    for marker in [
        "def supplier_order_accepted_order_payload(",
        "def supplier_order_accepted_sibling_payload(",
        "def supplier_order_accepted_callback_payload(",
        '"acceptedSupplier"',
        "供应商已确认接单。",
        '"closedReason"',
    ]:
        assert marker not in handler
        assert marker in acceptance_payloads
    for marker in [
        "def supplier_assignment_quote_payload(",
        "def supplier_quote_reply_order_payload(",
        "def supplier_quote_rejection_record_payload(",
        "def supplier_quote_rejection_order_payload(",
        "def quote_results_from_payload(",
        '"quoteResults"',
        '"detailsWithQuotes"',
        '"rejectedQuoteSuppliers"',
        '"quote_all_rejected"',
    ]:
        assert marker not in handler
        assert marker in quote_payloads
    for marker in [
        "def backend_decision_plan(",
        'decision_status="next_supplier_published"',
        'return_status="no_supplier_accepted"',
        'order_status="no_supplier_accepted"',
        'return "supplier_timeout_pending_backend_decision"',
    ]:
        assert marker in backend_decision_core
    for marker in [
        "def supplier_acceptance_sibling_closure_plan(",
        "ACCEPTED_BY_OTHER_SUPPLIER_REASON",
        '"accepted_by_other_supplier"',
        "CLOSABLE_ACCEPTANCE_SIBLING_STATUSES",
    ]:
        assert marker not in handler
        assert marker in acceptance_sibling_plan_core
    for marker in ['"queued"', '"published"']:
        assert marker in acceptance_sibling_plan_core
    for marker in [
        "AsyncSession",
        "ExternalCallbackOutbox",
        "ProcurementApiClient",
        "session.",
        "queue_callback",
        "followup_task_from_acceptance",
    ]:
        assert marker not in acceptance_sibling_plan_core
    for marker in [
        "def supplier_order_reply_plan(",
        'action="quote_reply"',
        'action="acceptance"',
        'action="rejection"',
        'assignment_status="quoted"',
        'assignment_status="accepted"',
        'assignment_status="rejected"',
        "询价回复必须填写最终报价或明细报价。",
    ]:
        assert marker not in handler
        assert marker in reply_plan_core
    for marker in [
        "AsyncSession",
        "ExternalCallbackOutbox",
        "ProcurementApiClient",
        "session.",
        "queue_callback",
        "followup_task_from_acceptance",
    ]:
        assert marker not in reply_plan_core
    for marker in [
        "def supplier_quote_rejection_plan(",
        'order_status="awaiting_backend_order"',
        'order_status="quote_collecting"',
        'order_status="quote_rejected_pending_backend_decision"',
    ]:
        assert marker not in handler
        assert marker in quote_rejection_plan_core
    for marker in [
        "AsyncSession",
        "ExternalCallbackOutbox",
        "ProcurementApiClient",
        "session.",
        "queue_callback",
    ]:
        assert marker not in quote_rejection_plan_core
    for marker in [
        "SupplierSiblingClosurePatch",
        "supplier_acceptance_sibling_closure_plan",
        "SupplierQuoteRejectionPlan",
        "supplier_quote_rejection_plan",
    ]:
        assert marker in procurement_core
    for marker in [
        "class SupplierReplyTransactionResult",
        "async def record_supplier_reply_transaction(",
        "async def apply_quote_reply_to_order(",
    ]:
        assert marker in handler
    for marker in [
        "async def apply_rejection_to_order(",
        "async def apply_quote_rejection_to_order(",
        "async def apply_timeout_to_order(",
        "async def apply_backend_decision_request_to_order(",
    ]:
        assert marker not in handler
        assert marker in backend_decision_handler
    assert "supplier_order_quote_rejection_lifecycle.apply_quote_rejection_to_order(" in (
        backend_decision_handler
    )
    assert "async def apply_quote_rejection_to_order(" in quote_rejection_handler
    for marker in [
        "class SupplierShipmentTransactionResult",
        "async def record_supplier_shipment_transaction(",
    ]:
        assert marker not in handler
        assert marker in shipment_handler
    for marker in [
        "class SupplierExceptionTransactionResult",
        "async def record_supplier_exception_transaction(",
    ]:
        assert marker not in handler
        assert marker in exception_handler
    for marker in [
        "async def apply_acceptance_to_order(",
        "async def apply_rejection_to_order(",
        "supplier_order_acceptance_lifecycle.apply_acceptance_to_order(",
        "supplier_order_backend_decision_lifecycle.apply_rejection_to_order(",
        "assignments_for_order=assignments_for_order",
        "next_queued_supplier=next_queued_supplier",
    ]:
        assert marker in facade
    assert "backend.app.services.procurement_orders" not in supplier_workflow
    assert "backend.app.services.procurement_orders" not in handler
    assert "backend.app.services.procurement_orders" not in acceptance_handler
    assert "backend.app.services.procurement_orders" not in backend_decision_handler
    assert "backend.app.services.procurement_orders" not in quote_rejection_handler
    assert "backend.app.services.procurement_orders" not in shipment_handler
    assert "backend.app.services.procurement_orders" not in exception_handler
    assert "backend.app.services.procurement_orders" not in facade


def test_supplier_shipment_payload_is_owned_by_adapter() -> None:
    procurement_router = (BACKEND_APP / "routers" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_erp_actions.py"
    ).read_text(encoding="utf-8")
    api_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_workflow.py"
    ).read_text(encoding="utf-8")
    api_shipment = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_shipment.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "erp_supplier_actions.py"
    ).read_text(encoding="utf-8")

    assert "supplier_order_api_workflow.create_supplier_order_shipment(" in supplier_router
    assert "supplier_erp_actions.create_supplier_delivery_in_erp" not in supplier_router
    assert "supplier_order_api_shipment.create_supplier_order_shipment(" in api_workflow
    assert "supplier_erp_actions.create_supplier_delivery_in_erp" not in api_workflow
    assert "supplier_erp_actions.create_supplier_delivery_in_erp" in api_shipment
    assert "supplier_erp_actions.create_supplier_delivery_in_erp" not in procurement_router
    assert "supplier_shipment_detail_payload(" not in supplier_router
    assert "supplier_shipment_detail_payload(" not in procurement_router
    assert "def _shipment_detail_payload(" not in supplier_router
    assert "def _shipment_detail_payload(" not in procurement_router
    for marker in [
        "def supplier_shipment_detail_payload(",
        "def supplier_shipment_erp_payload(",
        "purchaseOrderDetailId",
        "orderDetailId",
        "deliveryQty",
    ]:
        assert marker in adapter
    for marker in [
        "def create_supplier_delivery_in_erp(",
        "supplier_shipment_erp_payload(",
        ".create_supplier_delivery",
    ]:
        assert marker in handler


def test_procurement_supplier_erp_actions_are_owned_by_handler() -> None:
    procurement_router = (BACKEND_APP / "routers" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_erp_actions.py"
    ).read_text(encoding="utf-8")
    api_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_workflow.py"
    ).read_text(encoding="utf-8")
    api_reply = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_reply.py"
    ).read_text(encoding="utf-8")
    api_shipment = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_shipment.py"
    ).read_text(encoding="utf-8")

    assert (
        "from backend.app.modules.procurement.handlers import supplier_order_api_workflow"
        in supplier_router
    )
    assert "from backend.app.modules.procurement.handlers import supplier_erp_actions" not in supplier_router
    assert (
        "from backend.app.modules.procurement.handlers import supplier_erp_actions"
        not in procurement_router
    )
    for marker in [
        "supplier_reply_erp_payload",
        "supplier_reply_idempotency_key",
        "supplier_delivery_options_query",
        "filter_supplier_delivery_rows_for_order",
        ".call_agent_procurement_endpoint",
        ".list_supplier_delivery_available_details",
    ]:
        assert marker not in supplier_router
        assert marker not in procurement_router
        assert marker in handler
    for marker in [
        "supplier_erp_actions.submit_supplier_reply_to_erp(",
        "supplier_erp_actions.list_supplier_delivery_options(",
        "supplier_erp_actions.create_supplier_delivery_in_erp(",
    ]:
        assert marker not in supplier_router
        assert marker not in api_workflow
    assert "supplier_erp_actions.submit_supplier_reply_to_erp(" in api_reply
    assert "supplier_erp_actions.list_supplier_delivery_options(" in api_shipment
    assert "supplier_erp_actions.create_supplier_delivery_in_erp(" in api_shipment


def test_procurement_supplier_order_routes_are_isolated_in_supplier_router() -> None:
    procurement_router = (BACKEND_APP / "routers" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(encoding="utf-8")
    routers_init = (BACKEND_APP / "routers" / "__init__.py").read_text(encoding="utf-8")
    main = (BACKEND_APP / "main.py").read_text(encoding="utf-8")

    for marker in [
        '@router.get("/supplier-orders")',
        '@router.post("/supplier-orders/{order_supplier_id}/buyer-session")',
        '@router.post("/supplier-orders/mark-timeouts")',
        '@router.post("/supplier-orders/{order_supplier_id}/reply")',
        '@router.post("/supplier-orders/{order_supplier_id}/exceptions")',
        '@router.get("/supplier-orders/{order_supplier_id}/shipment-options")',
        '@router.post("/supplier-orders/{order_supplier_id}/shipments")',
    ]:
        assert marker in supplier_router
        assert marker not in procurement_router
    assert "procurement_supplier_orders_router" in routers_init
    assert "app.include_router(procurement_supplier_orders_router)" in main


def test_supplier_order_write_routes_use_supplier_workflow() -> None:
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(encoding="utf-8")
    debug_router = (BACKEND_APP / "routers" / "debug_procurement.py").read_text(
        encoding="utf-8"
    )
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_workflow.py"
    ).read_text(encoding="utf-8")
    supplier_tasks = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_tasks.py"
    ).read_text(encoding="utf-8")
    api_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_workflow.py"
    ).read_text(encoding="utf-8")
    api_reply = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_reply.py"
    ).read_text(encoding="utf-8")
    api_exception = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_exception.py"
    ).read_text(encoding="utf-8")
    api_shipment = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_shipment.py"
    ).read_text(encoding="utf-8")
    api_events = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_events.py"
    ).read_text(encoding="utf-8")

    assert "def get_supplier_order_workflow()" in dependencies
    assert "SupplierOrderWorkflow(" in dependencies
    assert "get_supplier_order_workflow" in supplier_router
    assert "SupplierOrderWorkflow" in supplier_router
    assert "supplier_order_api_workflow.reply_supplier_order(" in supplier_router
    assert "supplier_order_api_workflow.report_supplier_order_exception(" in supplier_router
    assert "supplier_order_api_workflow.create_supplier_order_shipment(" in supplier_router
    assert "supplier_workflow.record_supplier_reply(" not in supplier_router
    assert "supplier_workflow.report_supplier_exception(" not in supplier_router
    assert "supplier_workflow.record_supplier_shipment(" not in supplier_router
    assert "supplier_order_api_reply.reply_supplier_order(" in api_workflow
    assert "supplier_order_api_exception.report_supplier_order_exception(" in api_workflow
    assert "supplier_order_api_shipment.create_supplier_order_shipment(" in api_workflow
    assert "supplier_workflow.record_supplier_reply(" not in api_workflow
    assert "supplier_workflow.report_supplier_exception(" not in api_workflow
    assert "supplier_workflow.record_supplier_shipment(" not in api_workflow
    assert "supplier_workflow.record_supplier_reply(" in api_reply
    assert "supplier_workflow.report_supplier_exception(" in api_exception
    assert "supplier_workflow.record_supplier_shipment(" in api_shipment
    assert "supplier_order_api_events.dispatch_supplier_reply_events(" in api_workflow
    for marker in [
        "supplier_quote_submitted_event(",
        "supplier_order_accepted_event(",
        "supplier_order_rejected_event(",
        "dispatch_next_assignment_published(",
    ]:
        assert marker not in supplier_router
        assert marker not in api_workflow
        assert marker in api_events
    assert "get_supplier_order_workflow" in debug_router
    assert "SupplierOrderWorkflow" in debug_router
    assert "supplier_workflow.record_supplier_reply(" in debug_router
    assert "service.record_supplier_reply(" not in debug_router
    assert "(supplier_workflow or service)" not in supplier_router
    for marker in [
        "service.report_supplier_exception(",
        "service.record_supplier_shipment(",
    ]:
        assert marker not in supplier_router
    for marker in [
        "class SupplierOrderWorkflow",
        "supplier_tasks.upsert_supplier_agent_tasks(",
    ]:
        assert marker in workflow
    assert "procurement_event_dispatcher" not in workflow
    assert "def default_procurement_event_dispatcher(" in supplier_tasks
    assert "procurement_event_dispatcher" in supplier_tasks
    assert "ProcurementOrderService" not in supplier_router
    assert "get_procurement_order_service" not in supplier_router


def test_procurement_package_exports_lazy_event_dispatcher() -> None:
    package = (BACKEND_APP / "modules" / "procurement" / "__init__.py").read_text(
        encoding="utf-8"
    )
    runtime = (
        BACKEND_APP / "modules" / "procurement" / "core" / "runtime.py"
    ).read_text(encoding="utf-8")

    assert "backend.app.modules.procurement.handlers" not in package
    assert "build_procurement_event_dispatcher()" not in package
    assert "procurement_event_dispatcher = build_procurement_event_dispatcher()" not in package
    assert "from backend.app.modules.procurement.core.runtime import" in package
    assert "class LazyProcurementEventDispatcher" in runtime
    assert "procurement_event_dispatcher = LazyProcurementEventDispatcher()" in runtime
    assert "def _load(" in runtime
    assert "from backend.app.modules.procurement.handlers import (" in runtime
    assert "return build_default_dispatcher()" in runtime


def test_supplier_timeout_route_uses_timeout_workflow() -> None:
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(encoding="utf-8")
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_timeout_workflow.py"
    ).read_text(encoding="utf-8")
    api_workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_workflow.py"
    ).read_text(encoding="utf-8")
    api_timeout = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_api_timeout.py"
    ).read_text(encoding="utf-8")

    assert "def get_supplier_timeout_workflow()" in dependencies
    assert "SupplierTimeoutWorkflow(" in dependencies
    assert "get_supplier_timeout_workflow" in supplier_router
    assert "SupplierTimeoutWorkflow" in supplier_router
    assert "supplier_order_api_workflow.mark_supplier_order_timeouts(" in supplier_router
    assert "timeout_workflow.mark_priced_order_timeouts(" not in supplier_router
    assert "supplier_order_api_timeout.mark_supplier_order_timeouts(" in api_workflow
    assert "timeout_workflow.mark_priced_order_timeouts(" not in api_workflow
    assert "timeout_workflow.mark_priced_order_timeouts(" in api_timeout
    assert "dispatch_next_assignment_published(" in api_timeout
    assert "service.mark_priced_order_timeouts(" not in supplier_router
    assert "supplier_timeout_workflow.mark_priced_order_timeouts(" in service
    assert "正式采购单的超时和换供应商由 ERP 决策" in workflow
    assert "backend.app.services.procurement_orders" not in workflow


def test_supplier_order_reads_use_query_facade() -> None:
    supplier_router = (
        BACKEND_APP / "routers" / "procurement_supplier_orders.py"
    ).read_text(encoding="utf-8")
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    debug_router = (BACKEND_APP / "routers" / "debug_procurement.py").read_text(
        encoding="utf-8"
    )
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    query = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_order_query.py"
    ).read_text(encoding="utf-8")

    assert "def get_supplier_order_query()" in dependencies
    assert "SupplierOrderQuery(" in dependencies
    for source in [supplier_router, sessions_router, debug_router]:
        assert "get_supplier_order_query" in source
        assert "SupplierOrderQuery" in source
        for forbidden in [
            "service.list_supplier_orders",
            "service.list_supplier_orders_for_supplier",
            "service.get_supplier_order(",
            "service.get_supplier_order_by_id(",
            "service.get_supplier_order_for_supplier(",
        ]:
            assert forbidden not in source
    assert "ProcurementOrderService" not in sessions_router
    assert "get_procurement_order_service" not in sessions_router
    assert "ProcurementOrderService" not in debug_router
    assert "get_procurement_order_service" not in debug_router
    for marker in [
        "order_queries.list_supplier_orders(",
        "order_queries.list_supplier_orders_for_supplier(",
        "order_queries.get_supplier_order(",
        "order_queries.get_supplier_order_by_id(",
        "order_queries.get_supplier_order_for_supplier(",
        "supplier_registry.supplier_identity_conditions",
        "ACTIVE_SUPPLIER_ORDER_STATUSES",
    ]:
        assert marker in query
    assert "backend.app.services.procurement_orders" not in query


def test_buyer_order_routes_and_sessions_use_buyer_workflow() -> None:
    procurement_router = (BACKEND_APP / "routers" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    debug_router = (
        BACKEND_APP / "routers" / "debug_procurement.py"
    ).read_text(encoding="utf-8")
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_order_workflow.py"
    ).read_text(encoding="utf-8")

    assert "def get_buyer_order_workflow()" in dependencies
    assert "BuyerOrderWorkflow(" in dependencies
    assert "class BuyerOrderWorkflow" in workflow
    assert "external_order_projection.award_external_procurement_order(" in workflow
    assert "supplier_tasks.upsert_supplier_agent_tasks(" in workflow

    list_block = procurement_router.split('@router.get("/purchase-orders")', 1)[1].split(
        '@router.post("/purchase-orders/{purchase_order_id}/submit-quotes")',
        1,
    )[0]
    submit_block = procurement_router.split(
        '@router.post("/purchase-orders/{purchase_order_id}/submit-quotes")',
        1,
    )[1]
    for block in [list_block, submit_block]:
        assert "BuyerOrderWorkflow" in block
        assert "get_buyer_order_workflow" in block
        assert "ProcurementOrderService" not in block
        assert "get_procurement_order_service" not in block
    assert "buyer_workflow.list_purchase_orders(" in list_block
    assert "buyer_workflow.submit_quotes_to_erp(" in submit_block

    debug_list_block = debug_router.split('@router.get("/purchase-orders")', 1)[1].split(
        '@router.get("/supplier-orders/{supplier_external_id}")',
        1,
    )[0]
    debug_award_block = debug_router.split(
        '@router.post("/purchase-orders/{order_id}/award")',
        1,
    )[1].split("def build_debug_quote_task_payload", 1)[0]
    for block in [debug_list_block, debug_award_block]:
        assert "BuyerOrderWorkflow" in block
        assert "get_buyer_order_workflow" in block
        assert "ProcurementOrderService" not in block
    assert "buyer_workflow.list_purchase_orders(" in debug_list_block
    assert "buyer_workflow.award_external_procurement_order(" in debug_award_block

    for marker in [
        "get_buyer_order_workflow",
        "BuyerOrderWorkflow",
        "buyer_orders: Annotated[",
    ]:
        assert marker in sessions_router
    role_queue_route_block = sessions_router.split('@router.get("/role-queue/{role_key}"', 1)[1].split(
        '@router.get("/sidebar-summaries/{role_key}"',
        1,
    )[0]
    assert (
        "from backend.app.modules.approval.adapters.role_queue import "
        "resident_state_queue_items"
    ) not in sessions_router
    assert (
        "from backend.app.routers import session_role_queue"
        in sessions_router
    )
    assert "from backend.app.modules.procurement.adapters.role_queue import" not in sessions_router
    assert "session_role_queue.resolve_role_queue_summary(" in role_queue_route_block
    assert "role_queue_summary.build_role_queue_summary(" not in sessions_router
    assert "resident_state_queue_items(" not in sessions_router
    assert "buyer_orders.list_purchase_orders(" not in role_queue_route_block
    for marker in [
        "purchase_user_queue_items",
        "supplier_queue_items",
        "buyer_quote_notifications_from_order",
        "role_queue_items_from_agent_tasks(",
        "procurement_role_queue_role_keys(",
        "procurement_role_queue_kind_aliases(",
        "task_access_context(",
        "extend_queue_items(",
    ]:
        assert marker not in sessions_router

    role_queue_handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "role_queue_summary.py"
    ).read_text(encoding="utf-8")
    role_queue_entry = (
        BACKEND_APP / "routers" / "session_role_queue.py"
    ).read_text(encoding="utf-8")
    role_queue_defaults = (
        BACKEND_APP / "modules" / "role_queue" / "register_default_role_queue_providers.py"
    ).read_text(encoding="utf-8")
    role_queue_registry = (
        BACKEND_APP / "platform" / "tasks" / "role_queue_registry.py"
    ).read_text(encoding="utf-8")
    approval_role_queue = (
        BACKEND_APP / "modules" / "approval" / "adapters" / "role_queue.py"
    ).read_text(encoding="utf-8")
    approval_role_queue_provider = (
        BACKEND_APP / "modules" / "approval" / "adapters" / "role_queue_provider.py"
    ).read_text(encoding="utf-8")
    role_queue_facade = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "role_queue.py"
    ).read_text(encoding="utf-8")
    buyer_role_queue = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "buyer_role_queue.py"
    ).read_text(encoding="utf-8")
    buyer_quote_notifications = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_quote_notifications.py"
    ).read_text(encoding="utf-8")
    supplier_role_queue = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "supplier_role_queue.py"
    ).read_text(encoding="utf-8")
    role_queue_policy = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "role_queue_policy.py"
    ).read_text(encoding="utf-8")
    assert "backend.app.modules.approval" not in role_queue_handler
    assert "backend.app.dependencies" not in role_queue_handler
    assert "role_access as session_role_access" in role_queue_entry
    assert "backend.app.modules.approval" not in role_queue_entry
    assert "backend.app.modules.procurement" not in role_queue_entry
    assert "ensure_default_role_queue_providers_registered()" in role_queue_entry
    assert "RoleQueueLoadContext(" in role_queue_entry
    assert "load_role_queue_summary(" in role_queue_entry
    assert "role_queue_summary.build_role_queue_summary(" not in role_queue_entry
    assert "resident_state_queue_items(" not in role_queue_entry
    assert "buyer_orders.list_purchase_orders" in role_queue_entry
    assert "RoleQueueRegistry" in role_queue_registry
    assert "role_queue_provider_failed" in role_queue_registry
    assert "dependencies: Mapping[str, Any]" in role_queue_registry
    for marker in [
        "find_role_resident_session:",
        "list_purchase_orders:",
        "supplier_order_query:",
        "agent_tasks:",
    ]:
        assert marker not in role_queue_registry
    assert "register_approval_role_queue_provider" in role_queue_defaults
    assert "register_procurement_role_queue_provider" in role_queue_defaults
    assert "RoleQueueProvider" not in approval_role_queue
    assert "RoleQueueProvider" in approval_role_queue_provider
    assert "RoleQueueProvider" in role_queue_handler
    assert "adapters.role_queue import" not in role_queue_handler
    assert "adapters.buyer_role_queue" in role_queue_handler
    assert "adapters.supplier_role_queue" in role_queue_handler
    assert "adapters.role_queue_policy" in role_queue_handler
    for marker in [
        "ProcurementOrderService",
        "get_procurement_order_service",
        "backend.app.routers.sessions",
    ]:
        assert marker not in role_queue_handler
    for marker in [
        "purchase_user_queue_items(",
        "supplier_queue_items(",
        "role_queue_items_from_agent_tasks(",
        "procurement_role_queue_role_keys(normalized)",
        "kind_aliases=procurement_role_queue_kind_aliases()",
        "task_access_context(",
        "extend_queue_items(",
    ]:
        assert marker in role_queue_handler
    for marker in [
        "def _purchase_user_queue_items(",
        "def _supplier_queue_items(",
        "def _resident_state_queue_items(",
        "def _approval_queue_items(",
        "def _buyer_quote_notifications_from_order(",
    ]:
        assert marker not in sessions_router
    for marker in [
        "def purchase_user_queue_items(",
        "def _buyer_task_dedupe_key(",
        "def _is_visible_buyer_procurement_task(",
    ]:
        assert marker not in role_queue_facade
        assert marker in buyer_role_queue
        assert marker not in supplier_role_queue
        assert marker not in role_queue_policy
    for marker in [
        "def buyer_quote_notifications_from_order(",
        "def is_actionable_buyer_quote_notification(",
    ]:
        assert marker not in role_queue_facade
        assert marker not in buyer_role_queue
        assert marker in buyer_quote_notifications
        assert marker not in supplier_role_queue
    for marker in [
        "def supplier_queue_items(",
        "def is_actionable_supplier_order(",
        "def _supplier_order_queue_hint(",
    ]:
        assert marker not in role_queue_facade
        assert marker not in buyer_role_queue
        assert marker in supplier_role_queue
        assert marker not in role_queue_policy
    for marker in [
        "PROCUREMENT_TASK_KIND_ALIASES",
        "def procurement_role_queue_kind_aliases(",
        "def procurement_role_queue_role_keys(",
    ]:
        assert marker not in buyer_role_queue
        assert marker not in supplier_role_queue
        assert marker in role_queue_policy


def test_procurement_order_erp_buyer_actions_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "buyer_quote_award.py"
    ).read_text(encoding="utf-8")
    facade = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "erp_buyer_actions.py"
    ).read_text(encoding="utf-8")
    award_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_quote_award_payloads.py"
    ).read_text(encoding="utf-8")
    result_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_quote_result_payloads.py"
    ).read_text(encoding="utf-8")
    identity_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "erp_award_identity_payloads.py"
    ).read_text(encoding="utf-8")
    payload_utils = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_quote_payload_utils.py"
    ).read_text(encoding="utf-8")

    assert "from backend.app.modules.procurement.adapters import erp_buyer_actions" not in service
    assert "from backend.app.modules.procurement.adapters import erp_buyer_actions" not in handler
    assert "buyer_quote_award_payloads" in handler
    assert "buyer_quote_result_payloads" in handler
    for marker in [
        "def _erp_quote_results_action_payload(",
        "def _erp_award_action_payload(",
        "def _local_award_payload(",
        "def _quote_action_idempotency_key(",
        "def _award_action_idempotency_key(",
        "def _details_with_quotes(",
        "def _best_quote_result(",
        "def _quote_result_payload(",
        "def _supplier_candidate_payload(",
    ]:
        assert marker not in service
    for marker in [
        "def erp_quote_results_action_payload(",
        "def erp_award_action_payload(",
        "def local_award_payload(",
        "def quote_action_idempotency_key(",
        "def award_action_idempotency_key(",
        "def selected_supplier_payload(",
        "def erp_group_id_from_order(",
        "def erp_group_no_from_order(",
    ]:
        assert marker in award_payloads
        assert marker not in facade
    for marker in [
        "def details_with_quotes(",
        "def best_quote_result(",
        "def quote_result_payload(",
        "def supplier_candidate_payload(",
    ]:
        assert marker in result_payloads
        assert marker not in facade
    for marker in [
        "def erp_award_identity_payload(",
        "def erp_award_value(",
    ]:
        assert marker in identity_payloads
        assert marker not in facade
    for marker in [
        "def dict_payload(",
        "def list_dicts(",
        "def int_or_none(",
        "def date_or_none(",
    ]:
        assert marker in payload_utils
        assert marker not in facade
    for marker in [
        "from backend.app.modules.procurement.adapters.buyer_quote_award_payloads import",
        "from backend.app.modules.procurement.adapters.buyer_quote_result_payloads import",
        "from backend.app.modules.procurement.adapters.erp_award_identity_payloads import",
        "__all__",
    ]:
        assert marker in facade


def test_procurement_buyer_quote_award_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_order_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "buyer_quote_award.py"
    ).read_text(encoding="utf-8")
    submission_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_quote_submission.py"
    ).read_text(encoding="utf-8")
    enrichment_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_quote_enrichment.py"
    ).read_text(encoding="utf-8")

    facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "order_lifecycle_facade.py"
    ).read_text(encoding="utf-8")

    assert "buyer_order_workflow.submit_purchase_order_quotes" in service
    assert "buyer_quote_award.submit_quotes_to_erp" in workflow
    assert "order_lifecycle_facade.submit_quote_results_to_erp" in workflow
    assert "order_lifecycle_facade.enriched_quote_results" in workflow
    assert "buyer_quote_award.submit_quote_results_to_erp" not in service
    assert "buyer_quote_award.enriched_quote_results" not in service
    for marker in [
        "erp_quote_results_action_payload(",
        "best_quote_result(",
        "erp_award_action_payload(",
        "quote_action_idempotency_key(",
        "award_action_idempotency_key(",
        "local_award_payload(",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    assert "缺少 ERP 登录 token，不能截单比价并下单。请重新登录后再试。" in handler
    for marker in [
        "当前订单还没有可提交给 ERP 的供应商报价。",
        "quote_results_auto_submitted",
        "报价结果已交给 ERP 排序比价，等待 ERP 返回正式下单供应商。",
        "autoSubmittedToErp",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker not in handler
        assert marker in submission_handler
    for marker in [
        "supplier = await session.get(ProcurementSupplier, assignment.supplier_id)",
        "quote_total_price(item)",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker not in handler
        assert marker in enrichment_handler
    for marker in [
        "async def submit_quotes_to_erp(",
        "AssignmentsForOrder",
        "SubmitQuoteResultsToErp",
        "AwardExternalProcurementOrder",
    ]:
        assert marker in handler
    assert "async def submit_quote_results_to_erp(" not in handler
    assert "async def enriched_quote_results(" not in handler
    for marker in [
        "async def submit_quote_results_to_erp(",
        "QueueCallback",
        "queue_callback: QueueCallback | None = None",
        "erp_callback_outbox.queue_callback",
    ]:
        assert marker in submission_handler
    assert "async def enriched_quote_results(" in enrichment_handler
    for marker in [
        "async def submit_quote_results_to_erp(",
        "async def enriched_quote_results(",
        "assignments_for_order=assignments_for_order",
    ]:
        assert marker in facade
    assert "buyer_quote_submission.submit_quote_results_to_erp(" in facade
    assert "buyer_quote_enrichment.enriched_quote_results(" in facade
    assert "buyer_quote_award.submit_quote_results_to_erp(" not in facade
    assert "buyer_quote_award.enriched_quote_results(" not in facade
    assert "backend.app.services.procurement_orders" not in workflow
    assert "backend.app.services.procurement_orders" not in handler
    assert "backend.app.services.procurement_orders" not in submission_handler
    assert "backend.app.services.procurement_orders" not in enrichment_handler
    assert "backend.app.services.procurement_orders" not in facade


def test_procurement_quote_expiry_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "maintenance_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "quote_expiry.py"
    ).read_text(encoding="utf-8")

    assert "maintenance_workflow.expire_due_quote_orders" in service
    assert "quote_expiry.expire_due_quote_orders" in workflow
    for marker in [
        "direct_award_order_ids",
        "询价窗口已过期，供应商不能继续提交报价。",
        "assignment.closed_reason = \"quote_expired\"",
        "awarded = await submit_quotes_to_erp(",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    for marker in [
        "async def expire_due_quote_orders(",
        "AssignmentsForOrder",
        "SubmitQuoteResultsToErp",
        "SubmitQuotesToErp",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in workflow
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_external_order_projection_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    external_router = (BACKEND_APP / "routers" / "external_procurement.py").read_text(
        encoding="utf-8"
    )
    debug_router = (BACKEND_APP / "routers" / "debug_procurement.py").read_text(
        encoding="utf-8"
    )
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_workflow.py"
    ).read_text(encoding="utf-8")
    facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_projection.py"
    ).read_text(encoding="utf-8")
    create_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_create.py"
    ).read_text(encoding="utf-8")
    award_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_award.py"
    ).read_text(encoding="utf-8")
    common_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_projection_common.py"
    ).read_text(encoding="utf-8")

    assert "external_order_projection.create_external_procurement_order" in service
    assert "external_order_projection.award_external_procurement_order" in service
    assert "def get_external_order_workflow()" in dependencies
    assert "ExternalOrderWorkflow(" in dependencies
    assert "get_external_order_workflow" in external_router
    assert "ExternalOrderWorkflow" in external_router
    assert "external_orders.create_external_procurement_order(" in external_router
    assert "external_orders.award_external_procurement_order(" in external_router
    assert "get_procurement_order_service" not in external_router
    assert "ProcurementOrderService" not in external_router
    assert "backend.app.services.procurement_orders" not in external_router
    assert "service.create_external_procurement_order(" not in external_router
    assert "service.award_external_procurement_order(" not in external_router
    assert "get_external_order_workflow" in debug_router
    assert "ExternalOrderWorkflow" in debug_router
    assert "external_orders.create_external_procurement_order(" in debug_router
    assert "service.create_external_procurement_order(" not in debug_router
    assert "external_order_projection.create_external_procurement_order(" in workflow
    assert "external_order_projection.award_external_procurement_order(" in workflow
    assert "async def award_external_procurement_order(" in workflow
    assert "supplier_tasks.upsert_supplier_agent_tasks(" in workflow
    assert "backend.app.services.procurement_orders" not in workflow
    assert "external_order_create" in facade
    assert "external_order_award" in facade
    assert "external_order_projection_common" in facade
    assert "external_order_inputs" in create_handler
    assert "external_order_inputs" in award_handler
    for marker in [
        "not_awarded_by_erp",
        "for assignment in changed_assignments:",
        "superseded_by_purchase_order",
    ]:
        assert marker not in service
    assert "not_awarded_by_erp" in award_handler
    assert "for assignment in changed_assignments:" in award_handler
    assert "superseded_by_purchase_order" in create_handler
    for marker in [
        "class ExternalProcurementOrderResult",
        "class AwardExternalProcurementOrderResult",
        "EnsureSupplierFromExternal",
    ]:
        assert marker in common_handler
    for marker in [
        "ExternalProcurementOrderResult",
        "AwardExternalProcurementOrderResult",
        "ExternalOrderProjectionDependencies",
        "default_external_order_projection_dependencies",
    ]:
        assert marker in facade
    for marker in [
        "async def create_external_procurement_order(",
        "async def _close_related_decision_quote_orders(",
    ]:
        assert marker in create_handler
    assert "async def award_external_procurement_order(" in award_handler
    assert "backend.app.services.procurement_orders" not in facade
    assert "backend.app.services.procurement_orders" not in create_handler
    assert "backend.app.services.procurement_orders" not in award_handler
    assert "backend.app.services.procurement_orders" not in common_handler
    for marker in [
        "external_order_payloads.external_create_order_payload(",
        "external_order_payloads.external_award_order_payload(",
        "ProcurementPurchaseOrder(",
        "ProcurementOrderSupplier(",
        "session.commit",
        "session.refresh",
    ]:
        assert marker not in facade


def test_procurement_external_order_inputs_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    create_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_create.py"
    ).read_text(encoding="utf-8")
    award_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_award.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_inputs.py"
    ).read_text(encoding="utf-8")

    assert "backend.app.modules.procurement.adapters.external_order_inputs" not in service
    assert "external_order_inputs.normalize_create_external_order_input(" in create_handler
    assert "external_order_inputs.normalize_award_external_order_input(" in award_handler
    assert "external_order_inputs.award_order_details(" in award_handler
    for marker in [
        "class CreateExternalOrderInput",
        "class AwardExternalOrderInput",
        "class RelatedDecisionQuoteInput",
        "def normalize_create_external_order_input(",
        "def normalize_award_external_order_input(",
        "def related_decision_quote_input(",
        "def award_order_details(",
        "requestKey 不能为空。",
        "供应商列表不能为空。",
        "选中的供应商列表不能为空。",
        "payload.get(\"suppliers\")",
        "payload.get(\"selectedSuppliers\")",
        "payload.get(\"supplierCode\")",
        "payload.get(\"orderType\")",
        "payload.get(\"businessType\")",
        "payload.get(\"quoteTtlHours\")",
        "payload.get(\"replyTimeoutMinutes\")",
        "payload.get(\"details\")",
        "payload.get(\"groupId\")",
        "payload.get(\"decisionGroupId\")",
        "payload.get(\"groupNo\")",
        "payload.get(\"decisionGroupNo\")",
        "dict_payload(current_payload).get(\"details\")",
        "erp-decision-group",
        "def dict_payload(",
        "def list_dicts(",
        "def str_or_none(",
        "def positive_int(",
        "def uuid_or_nil(",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "requestKey 不能为空。",
        "供应商列表不能为空。",
        "选中的供应商列表不能为空。",
        "payload.get(\"suppliers\")",
        "payload.get(\"selectedSuppliers\")",
        "payload.get(\"supplierCode\")",
        "payload.get(\"orderType\")",
        "payload.get(\"businessType\")",
        "payload.get(\"quoteTtlHours\")",
        "payload.get(\"replyTimeoutMinutes\")",
        "payload.get(\"details\")",
        "payload.get(\"groupId\")",
        "payload.get(\"decisionGroupId\")",
        "payload.get(\"groupNo\")",
        "payload.get(\"decisionGroupNo\")",
        "dict_payload(order.payload).get(\"details\")",
        "erp-decision-group",
        "def dict_payload(",
        "def list_dicts(",
        "def str_or_none(",
        "def positive_int(",
        "def uuid_or_nil(",
    ]:
        assert marker not in create_handler
        assert marker not in award_handler
    for forbidden in [
        "AsyncSession",
        "select(",
        "ProcurementPurchaseOrder",
        "ProcurementOrderSupplier",
        "session.commit",
        "session.refresh",
    ]:
        assert forbidden not in adapter


def test_procurement_external_order_assignment_state_is_owned_by_core() -> None:
    create_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_create.py"
    ).read_text(encoding="utf-8")
    award_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_award.py"
    ).read_text(encoding="utf-8")
    core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "external_order_assignment_plan.py"
    ).read_text(encoding="utf-8")

    assert "create_assignment_state_plan(" in create_handler
    assert "award_assignment_state_plan(" in award_handler
    for marker in [
        "class ExternalAssignmentStatePlan",
        "def create_assignment_state_plan(",
        "def award_assignment_state_plan(",
        "status = \"published\" if stage == \"quote\" or priority_index == 1 else \"closed\"",
        "status = \"published\" if priority_index == 1 else \"closed\"",
        "not_awarded_by_erp",
    ]:
        assert marker in core
    for marker in [
        "status = \"published\" if",
        "closed_reason=\"not_awarded_by_erp\"",
        "closed_reason = None if",
    ]:
        assert marker not in create_handler
        assert marker not in award_handler
    for forbidden in [
        "AsyncSession",
        "select(",
        "ProcurementPurchaseOrder",
        "ProcurementOrderSupplier",
        "backend.app.services",
        "backend.app.modules.procurement.handlers",
    ]:
        assert forbidden not in core


def test_procurement_external_order_state_is_owned_by_core() -> None:
    create_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_create.py"
    ).read_text(encoding="utf-8")
    award_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_award.py"
    ).read_text(encoding="utf-8")
    core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "external_order_state_plan.py"
    ).read_text(encoding="utf-8")

    assert "create_order_state_plan(" in create_handler
    assert "award_order_state_plan(" in award_handler
    assert "superseded_quote_order_state_plan(" in create_handler
    for marker in [
        "class ExternalOrderStatePlan",
        "class SupersededQuoteOrderStatePlan",
        "def create_order_state_plan(",
        "def award_order_state_plan(",
        "def superseded_quote_order_state_plan(",
        "quote_collecting",
        "awaiting_supplier_acceptance",
        "superseded_by_purchase_order",
    ]:
        assert marker in core
    for marker in [
        "\"quote_collecting\" if",
        "order.business_stage = \"purchase\"",
        "order.status = \"awaiting_supplier_acceptance\"",
        "stale_order.status = \"closed\"",
        "stale_order.closed_reason = \"superseded_by_purchase_order\"",
        "stale_order.quote_expires_at = None",
    ]:
        assert marker not in create_handler
        assert marker not in award_handler
    for forbidden in [
        "AsyncSession",
        "select(",
        "ProcurementPurchaseOrder",
        "ProcurementOrderSupplier",
        "backend.app.services",
        "backend.app.modules.procurement.handlers",
    ]:
        assert forbidden not in core


def test_supplier_resident_order_notifications_are_owned_by_handler() -> None:
    agent_service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    external_router = (BACKEND_APP / "routers" / "external_procurement.py").read_text(
        encoding="utf-8"
    )
    buyer_router = (BACKEND_APP / "routers" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    debug_router = (BACKEND_APP / "routers" / "debug_procurement.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_sessions.py"
    ).read_text(encoding="utf-8")
    messages_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_resident_messages.py"
    ).read_text(encoding="utf-8")
    targets_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_resident_targets.py"
    ).read_text(encoding="utf-8")

    assert "supplier_sessions.notify_supplier_resident_orders" in external_router
    assert "_notify_supplier_resident_sessions" in external_router
    assert "supplier_sessions.notify_supplier_resident_orders(" in agent_service
    for router in [buyer_router, debug_router]:
        assert "from backend.app.routers.external_procurement import _notify_supplier_resident_sessions" not in router
        assert "notify_supplier_resident_orders" in router
    for marker in [
        "append_role_proactive_message",
        "workflow.supplier.order_received",
        "def notify_supplier_resident_orders(",
        "supplier_resident_messages.supplier_assignment_topic(",
        "supplier_resident_messages.supplier_received_message(",
        "supplier_resident_targets.supplier_resident_sessions(",
    ]:
        assert marker not in external_router
        assert marker in handler
    for marker in [
        "def supplier_received_message(",
        "def supplier_assignment_topic(",
        "def supplier_reply_message(",
        "def supplier_exception_message(",
        "def _order_no(",
        "def _first_text(",
        "def supplier_resident_sessions(",
        "def supplier_partner_id_from_assignment(",
        "UUID(",
    ]:
        assert marker not in external_router
        assert marker not in handler
    for marker in [
        "def supplier_received_message(",
        "def supplier_assignment_topic(",
        "def supplier_reply_message(",
        "def supplier_exception_message(",
        "def _order_no(",
        "def _first_text(",
    ]:
        assert marker in messages_adapter
    for marker in [
        "def supplier_resident_sessions(",
        "def supplier_partner_id_from_assignment(",
        "UUID(",
        "find_supplier_resident_sessions_by_partner_id",
    ]:
        assert marker in targets_adapter
    for marker in [
        "ensure_supplier_resident_session(",
        "workflow.supplier.order_received",
        "_append_role_proactive_message",
        "_supplier_resident_order_message",
    ]:
        assert marker not in agent_service


def test_buyer_receive_sites_are_owned_by_procurement_adapter() -> None:
    router = (BACKEND_APP / "routers" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_receive_sites.py"
    ).read_text(encoding="utf-8")

    assert "from backend.app.modules.procurement.adapters import buyer_receive_sites" in router
    assert "buyer_receive_sites.normalize_receive_sites(" in router
    assert "buyer_receive_sites.fallback_receive_sites(" in router
    for marker in [
        "def _fallback_receive_sites(",
        "def _normalize_receive_sites(",
        "def _receive_site_rows(",
        "def _normalize_receive_site(",
        "def _receive_site_type_label(",
        "json.loads(",
    ]:
        assert marker not in router
    for marker in [
        "def fallback_receive_sites(",
        "def normalize_receive_sites(",
        "def _receive_site_rows(",
        "def _normalize_receive_site(",
        "def receive_site_type_label(",
        "json.loads(",
    ]:
        assert marker in adapter


def test_buyer_procurement_task_routes_use_domain_workflow() -> None:
    router = (BACKEND_APP / "routers" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")

    assert "BuyerProcurementTaskWorkflow" in router
    assert "get_buyer_procurement_task_workflow" in router
    assert "BuyerProcurementTaskService" not in router
    assert "get_buyer_procurement_task_service" not in router
    assert "def get_buyer_procurement_task_workflow()" in dependencies
    assert "BuyerProcurementTaskWorkflow(" in dependencies
    assert "def get_buyer_procurement_task_service()" in dependencies
    assert "return get_buyer_procurement_task_workflow()" in dependencies
    assert "class BuyerProcurementTaskWorkflow" in workflow
    assert "class BuyerProcurementTaskService(BuyerProcurementTaskWorkflow)" in service
    for marker in [
        "async def create_from_external_payload(",
        "async def refresh_split_detail(",
        "async def publish_inquiry(",
    ]:
        assert marker not in service
        assert marker in workflow


def test_procurement_external_order_payloads_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    facade_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_payloads.py"
    ).read_text(encoding="utf-8")
    order_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_order_payloads.py"
    ).read_text(encoding="utf-8")
    assignment_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_assignment_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_supplier_payloads.py"
    ).read_text(encoding="utf-8")
    trace_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_trace_payloads.py"
    ).read_text(encoding="utf-8")
    utils_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "external_order_payload_utils.py"
    ).read_text(encoding="utf-8")
    common_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_projection_common.py"
    ).read_text(encoding="utf-8")
    create_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_create.py"
    ).read_text(encoding="utf-8")
    award_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "external_order_award.py"
    ).read_text(encoding="utf-8")

    assert "external_order_payloads.external_assignment_payload" not in service
    assert "external_order_payloads.external_candidate_suppliers_payload" not in service
    assert "external_order_payloads.purchase_stage_selected_suppliers" not in service
    assert "external_order_payloads.external_create_order_payload" not in service
    assert "external_order_payloads.external_award_order_payload" not in service
    assert "external_order_payloads.external_award_assignment_payload" not in service
    assert "dependencies=_external_order_projection_dependencies()" in service
    assert (
        "external_order_assignment_payloads.external_assignment_payload"
        in common_handler
    )
    assert (
        "external_order_supplier_payloads.external_candidate_suppliers_payload"
        in common_handler
    )
    assert (
        "external_order_supplier_payloads.purchase_stage_selected_suppliers"
        in common_handler
    )
    assert "external_order_payloads." not in common_handler
    assert "external_order_order_payloads.external_create_order_payload(" in create_handler
    assert (
        "external_order_order_payloads.superseded_quote_order_payload("
        in create_handler
    )
    assert (
        "external_order_order_payloads.external_award_order_payload("
        in award_handler
    )
    assert (
        "external_order_assignment_payloads.external_award_assignment_payload("
        in award_handler
    )
    assert "external_order_trace_payloads.external_award_trace_event(" in award_handler
    assert (
        "order.payload = external_order_order_payloads.external_award_order_payload("
        in award_handler
    )
    for marker in [
        "def _external_assignment_payload(",
        "def _external_candidate_suppliers_payload(",
        "def _purchase_stage_selected_suppliers(",
        "def _supplier_payload_matches_actual(",
        "def _external_create_order_payload(",
        "def _external_award_order_payload(",
        "def _external_award_assignment_payload(",
        "def external_award_trace_event(",
        "\"source\": \"erp_candidate\"",
        "采购单接单阶段必须以 ERP 实际下单供应商为准",
    ]:
        assert marker not in service
    for marker in [
        "def external_create_order_payload(",
        "def external_award_order_payload(",
        "def external_award_order_id(",
        "def superseded_quote_order_payload(",
        "\"source\": \"erp_push\"",
        "\"erpPayload\": raw_payload",
        "erp_awarded_supplier_acceptance",
        "erp_award_received",
        "\"backendReturn\": {",
        "\"awardPayload\": award_payload",
        "\"closedReason\": \"superseded_by_purchase_order\"",
        "\"supersededBy\": {",
    ]:
        assert marker in order_adapter
    for marker in [
        "ExternalAssignmentPayloadBuilder = Callable",
        "def external_assignment_payload(",
        "def external_award_assignment_payload(",
    ]:
        assert marker in assignment_adapter
    for marker in [
        "def external_candidate_suppliers_payload(",
        "def purchase_stage_selected_suppliers(",
        "def supplier_payload_matches_actual(",
        "\"source\": \"erp_candidate\"",
        "采购单接单阶段必须以 ERP 实际下单供应商为准",
    ]:
        assert marker in supplier_adapter
    for marker in [
        "def _first_present(",
        "def _str_or_none(",
        "def _int_or_none(",
        "def _positive_int(",
    ]:
        assert marker in utils_adapter
    for marker in [
        "external_order_order_payloads",
        "external_order_assignment_payloads",
        "external_order_supplier_payloads",
        "__all__",
    ]:
        assert marker in facade_adapter
    for marker in [
        "def external_create_order_payload(",
        "def external_assignment_payload(",
        "def external_candidate_suppliers_payload(",
    ]:
        assert marker not in facade_adapter
    for marker in [
        "order_payload = {",
        "\"backendReturn\": {",
        "\"awardPayload\": payload",
        "\"closedReason\": \"superseded_by_purchase_order\"",
        "\"supersededBy\": {",
        "assignment_payload.update(",
    ]:
        assert marker not in common_handler
        assert marker not in create_handler
        assert marker not in award_handler
    for marker in [
        "def external_award_trace_event(",
        "event_type=\"ProcurementOrderPlaced\"",
        "status_label=\"已下单 / 待供应商接单\"",
        "next_action=\"待供应商接单或拒单\"",
        "visible_roles=[",
        "unread_roles=[",
    ]:
        assert marker in trace_adapter
    for forbidden in [
        "AsyncSession",
        "select(",
        "session.commit",
        "session.refresh",
        "backend.app.modules.procurement.handlers",
        "backend.app.services",
    ]:
        assert forbidden not in facade_adapter
        assert forbidden not in order_adapter
        assert forbidden not in assignment_adapter
        assert forbidden not in supplier_adapter
        assert forbidden not in trace_adapter
        assert forbidden not in utils_adapter


def test_procurement_supplier_registry_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_registry.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "supplier_registry.ensure_supplier_from_external",
        "supplier_registry.supplier_identity_conditions",
        "supplier_registry.assignment_matches_supplier_identity",
    ]:
        assert marker in service
    assert "supplier_registry.sync_supplier_assignment_auth" not in service
    for marker in [
        "\"source\": \"erp_push\"",
        "\"lastErpPayload\": payload",
        "ProcurementSupplier.external_supplier_id == supplier_external_id",
        "ProcurementOrderSupplier.supplier_code == supplier_code",
        "assignment.supplier_auth_user_id == UUID(str(auth_user_id))",
        "def _str_or_none(",
        "def _uuid_or_none(",
        "def _int_or_none(",
        "def _positive_int(",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "NIL_UUID =",
        "def _uuid_or_nil(",
    ]:
        assert marker not in service
    for marker in [
        "async def ensure_supplier_from_external(",
        "async def sync_supplier_assignment_auth(",
        "def supplier_identity_conditions(",
        "async def assignment_matches_supplier_identity(",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_followup_payloads_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    adapter = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "followup_payloads.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "def _followup_task_from_acceptance(",
        "def _followup_cadence_hours(",
        "def _acceptance_delivery_text(",
        "def _supplier_reply_with_order_delivery(",
    ]:
        assert marker not in service
    for marker in [
        "def followup_task_from_acceptance(",
        "def followup_cadence_hours(",
        "def acceptance_delivery_text(",
        "def supplier_reply_with_order_delivery(",
    ]:
        assert marker in adapter


def test_procurement_followup_tasks_are_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "maintenance_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "followup_tasks.py"
    ).read_text(encoding="utf-8")

    assert "maintenance_workflow.ensure_followup_tasks_for_accepted_orders" in service
    assert "maintenance_workflow.process_due_followup_tasks" in service
    assert "followup_tasks.ensure_followup_tasks_for_accepted_orders" in workflow
    assert "followup_tasks.process_due_followup_tasks" in workflow
    for marker in [
        "ProcurementFollowupTask.order_supplier_id == assignment_id",
        "ProcurementFollowupTask.status.in_",
        "followup_task_from_acceptance(",
        "event_type = \"followup_due\"",
        "event_type = \"followup_exception\"",
        "task.status = \"exception_pending_erp\"",
        "procurement_callback_followup_path",
        "queue_callback: QueueCallback | None = None",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    assert "erp_callback_outbox.queue_callback" in handler
    for marker in [
        "async def ensure_followup_tasks_for_accepted_orders(",
        "async def find_followup_task_for_assignment(",
        "async def process_due_followup_tasks(",
        "FollowupTaskForAssignment",
        "QueueCallback",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_maintenance_tick_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "maintenance_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "maintenance_tick.py"
    ).read_text(encoding="utf-8")

    assert "maintenance_workflow.run_maintenance_tick" in service
    assert "maintenance_tick.run_maintenance_tick" in workflow
    for marker in [
        "\"expiredQuotes\": len(expired_quotes)",
        "\"timedOutAssignments\": len(timed_out)",
        "\"callbacksDeferred\": callbacks.get(\"deferred\", 0)",
        "正式接单是否超时以 ERP 为准",
    ]:
        assert marker not in service
        assert marker not in workflow
        assert marker in handler
    for marker in [
        "ExpireDueQuoteOrders",
        "EnsureFollowupTasks",
        "ProcessDueFollowupTasks",
        "DispatchPendingCallbacks",
        "async def run_maintenance_tick(",
    ]:
        assert marker in handler
    assert "backend.app.services.procurement_orders" not in workflow
    assert "backend.app.services.procurement_orders" not in handler


def test_procurement_worker_uses_dedicated_maintenance_workflow() -> None:
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    main = (BACKEND_APP / "main.py").read_text(encoding="utf-8")
    debug_router = (
        BACKEND_APP / "routers" / "debug_procurement.py"
    ).read_text(encoding="utf-8")
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "maintenance_workflow.py"
    ).read_text(encoding="utf-8")

    assert "def get_procurement_maintenance_workflow()" in dependencies
    assert "ProcurementMaintenanceWorkflow(" in dependencies
    assert "submit_purchase_order_quotes=get_buyer_order_workflow().submit_quotes_to_erp" in dependencies
    assert "get_procurement_maintenance_workflow" in main
    assert "get_procurement_order_service" not in main
    assert "maintenance.run_maintenance_tick(settings)" in main
    assert "get_procurement_maintenance_workflow" in debug_router
    assert "ProcurementMaintenanceWorkflow" in debug_router
    assert "maintenance.run_maintenance_tick(get_settings())" in debug_router
    assert "BuyerOrderWorkflow(" not in workflow


def test_supplier_order_state_rules_are_owned_by_core() -> None:
    service = (BACKEND_APP / "services" / "procurement_orders.py").read_text(
        encoding="utf-8"
    )
    core = (
        BACKEND_APP / "modules" / "procurement" / "core" / "supplier_order_state.py"
    ).read_text(encoding="utf-8")
    backend_decision_core = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "core"
        / "supplier_order_backend_decision.py"
    ).read_text(encoding="utf-8")
    core_init = (
        BACKEND_APP / "modules" / "procurement" / "core" / "__init__.py"
    ).read_text(encoding="utf-8")

    assert "supplier_order_state" in core_init
    assert "supplier_order_backend_decision" in core_init
    for marker in [
        "def _ensure_assignment_can_reply(",
        "def _close_assignment(",
        "def _assignment_requires_price(",
        "def _reply_has_price(",
        "def _external_payload_has_price(",
    ]:
        assert marker not in service
    for marker in [
        "def ensure_assignment_can_reply(",
        "def close_assignment(",
        "def assignment_requires_price(",
        "def reply_has_price(",
        "def external_payload_has_price(",
    ]:
        assert marker in core
    for forbidden in [
        "backend.app.services.procurement_orders",
        "AsyncSession",
        "ExternalCallbackOutbox",
        "ProcurementApiClient",
    ]:
        assert forbidden not in core
        assert forbidden not in backend_decision_core


def test_buyer_resident_task_state_is_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    split_publish = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_publish.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_resident_tasks.py"
    ).read_text(encoding="utf-8")

    assert "buyer_resident_tasks" not in service
    assert "buyer_resident_tasks" in split_publish
    for marker in [
        "def _find_task(",
        "def _find_task_by_request_key(",
        "def _find_task_history_by_request_key(",
        "def _is_open_resident_task(",
        "def _upsert_task_history(",
    ]:
        assert marker not in service
    for marker in [
        "def find_task(",
        "def find_task_by_request_key(",
        "def find_task_history_by_request_key(",
        "def is_open_resident_task(",
        "def upsert_task_history(",
    ]:
        assert marker in adapter


def test_buyer_task_identity_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_identity.py"
    ).read_text(encoding="utf-8")

    assert "BuyerProcurementTaskWorkflow" in service
    assert "buyer_task_identity.resolve_buyer_user" in workflow
    for marker in [
        "select(AuthUser)",
        "AuthUser.role.in_",
        "ensure_erp_user_identity(",
        "ensure_auth_user_identity(",
        "ensure_dev_user()",
    ]:
        assert marker not in service
        assert marker in handler


def test_buyer_task_service_uses_order_projection_port() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    dependencies = (
        BACKEND_APP / "modules" / "procurement" / "dependencies.py"
    ).read_text(encoding="utf-8")
    port = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "ports"
        / "order_projection.py"
    ).read_text(encoding="utf-8")

    assert "BuyerProcurementTaskWorkflow" in service
    assert "CreateProcurementOrder" in workflow
    assert "create_procurement_order: CreateProcurementOrder" in workflow
    assert "self._create_procurement_order" in workflow
    assert (
        "create_procurement_order=(\n            get_external_order_workflow().create_external_procurement_order\n        )"
        in dependencies
    )
    assert "get_procurement_order_service().create_external_procurement_order" not in dependencies
    for forbidden in [
        "backend.app.services.procurement_orders",
        "ProcurementOrderService",
        "procurement_orders:",
        "self._procurement_orders",
    ]:
        assert forbidden not in service
        assert forbidden not in workflow
        assert forbidden not in port
    for marker in [
        "CreateProcurementOrder = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]",
    ]:
        assert marker in port


def test_buyer_task_erp_split_payloads_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    intake_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_intake_payloads.py"
    ).read_text(encoding="utf-8")
    intake_split_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_intake_split_groups.py"
    ).read_text(encoding="utf-8")
    intake_suppliers_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_intake_suppliers.py"
    ).read_text(encoding="utf-8")
    split_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_payloads.py"
    ).read_text(encoding="utf-8")
    split_assignment_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_assignment_payloads.py"
    ).read_text(encoding="utf-8")
    split_receive_site_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_receive_sites.py"
    ).read_text(encoding="utf-8")
    split_supplier_refs_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_supplier_refs.py"
    ).read_text(encoding="utf-8")
    split_inquiry_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_inquiry_groups.py"
    ).read_text(encoding="utf-8")
    split_detail_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_erp_details.py"
    ).read_text(encoding="utf-8")
    split_decision_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_decision_rows.py"
    ).read_text(encoding="utf-8")
    split_decision_matching_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_decision_matching.py"
    ).read_text(encoding="utf-8")
    facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_task_payload.py"
    ).read_text(encoding="utf-8")

    assert "backend.app.modules.procurement.adapters.buyer_intake_payloads" in workflow
    assert "backend.app.modules.procurement.adapters.buyer_split_inquiry_groups" in workflow
    assert "backend.app.modules.procurement.adapters.buyer_task_payload" not in workflow
    for marker in [
        "def _erp_split_assignments(",
        "def _receive_sites_by_erp_group_key(",
        "def _requested_group_for_erp_group(",
        "def _inquiry_groups_from_erp_split(",
        "def _supplier_refs_from_group(",
        "def _supplier_ref_key(",
        "def _suppliers_for_inquiry_group(",
    ]:
        assert marker not in service
        assert marker not in intake_adapter
        assert marker not in facade
        assert marker not in split_adapter
        assert marker not in split_detail_adapter
        assert marker not in split_decision_adapter
    assert "def _erp_split_assignments(" in split_assignment_adapter
    assert "def _receive_sites_by_erp_group_key(" in split_receive_site_adapter
    for marker in [
        "def _requested_group_for_erp_group(",
        "def _inquiry_groups_from_erp_split(",
        "DEFAULT_PRICED_REPLY_TIMEOUT_MINUTES = 30",
    ]:
        assert marker in split_inquiry_adapter
    for marker in [
        "def _supplier_refs_from_group(",
        "def _supplier_ref_key(",
        "def _suppliers_for_inquiry_group(",
    ]:
        assert marker in split_supplier_refs_adapter
    for marker in [
        "def _erp_pending_details(",
        "def _erp_detail_group_key_map(",
        "def _erp_group_detail_ids(",
        "def _erp_detail_payload(",
        "def _erp_split_summary(",
        "def _group_details(",
        "def _receive_site_from_group(",
        "def _fixed_receive_site(",
        "def _split_result_groups(",
    ]:
        assert marker not in service
        assert marker not in intake_adapter
        assert marker not in facade
        assert marker not in split_adapter
        assert marker in split_detail_adapter
        assert marker not in split_decision_adapter
    for marker in [
        "def _decision_rows_from_payload(",
        "def _decision_row_request_id(",
        "def _task_request_id(",
        "def _matching_decision_rows_for_task(",
    ]:
        assert marker not in service
        assert marker not in intake_adapter
        assert marker not in facade
        assert marker not in split_adapter
        assert marker not in split_detail_adapter
        assert marker not in split_decision_adapter
        assert marker in split_decision_matching_adapter
    for marker in [
        "def _fallback_requested_split_groups(",
        "def _matching_fallback_group(",
        "def _existing_erp_group_from_decision(",
    ]:
        assert marker not in service
        assert marker not in intake_adapter
        assert marker not in facade
        assert marker not in split_adapter
        assert marker not in split_detail_adapter
        assert marker in split_decision_adapter
        assert marker not in split_decision_matching_adapter
    assert "buyer_split_erp_details" in split_adapter
    assert "buyer_split_decision_rows" in split_adapter
    assert "buyer_split_decision_matching" in split_decision_adapter
    assert "buyer_split_assignment_payloads" in split_adapter
    assert "buyer_split_receive_sites" in split_adapter
    assert "buyer_split_supplier_refs" in split_adapter
    assert "buyer_split_inquiry_groups" in split_adapter
    for marker in [
        "def _default_split_groups(",
        "def _normalize_intake_payload(",
        "def _normalize_split_groups(",
        "def _detail_index_by_id(",
        "def _detail_indexes_from_group_ids(",
        "def _group_detail_ids(",
        "def _normalize_detail_indexes(",
        "def _suppliers_from_split_groups(",
    ]:
        assert marker not in service
        assert marker not in split_adapter
        assert marker not in facade
    assert "def _normalize_intake_payload(" in intake_adapter
    for marker in [
        "def _default_split_groups(",
        "def _normalize_split_groups(",
        "def _detail_index_by_id(",
        "def _detail_indexes_from_group_ids(",
        "def _group_detail_ids(",
        "def _normalize_detail_indexes(",
    ]:
        assert marker not in intake_adapter
        assert marker in intake_split_adapter
    assert "def _suppliers_from_split_groups(" not in intake_adapter
    assert "def _suppliers_from_split_groups(" in intake_suppliers_adapter
    for marker in [
        "buyer_intake_split_groups",
        "buyer_intake_suppliers",
    ]:
        assert marker in intake_adapter
    for marker in [
        "def _default_split_groups(",
        "def _normalize_split_groups(",
        "def _detail_index_by_id(",
        "def _detail_indexes_from_group_ids(",
        "def _group_detail_ids(",
        "def _normalize_detail_indexes(",
        "def _suppliers_from_split_groups(",
    ]:
        assert marker not in split_adapter
        assert marker not in facade
    for forbidden in [
        "backend.app.services.buyer_procurement_tasks",
        "backend.app.services.session_state",
        "EventStore",
        "ProcurementApiClient",
    ]:
        assert forbidden not in intake_adapter
        assert forbidden not in intake_split_adapter
        assert forbidden not in intake_suppliers_adapter
        assert forbidden not in split_adapter
        assert forbidden not in split_assignment_adapter
        assert forbidden not in split_receive_site_adapter
        assert forbidden not in split_supplier_refs_adapter
        assert forbidden not in split_inquiry_adapter
        assert forbidden not in split_detail_adapter
        assert forbidden not in split_decision_adapter
        assert forbidden not in facade


def test_buyer_route_actions_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_publish.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_actions.py"
    ).read_text(encoding="utf-8")

    assert "backend.app.modules.procurement.adapters.buyer_route_actions" in handler
    for marker in [
        "def _route_action_count(",
        "def _procurement_contract_identity_map(",
        "def _unique_ints(",
        "def _projection_orders(",
        "def _route_action_error(",
        "def _route_delivery_date(",
        "def _award_summary_from_route_action(",
    ]:
        assert marker not in service
        assert marker in adapter
    for forbidden in [
        "backend.app.services.buyer_procurement_tasks",
        "backend.app.services.session_state",
        "EventStore",
        "ProcurementApiClient",
    ]:
        assert forbidden not in adapter


def test_buyer_split_publish_flow_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_publish.py"
    ).read_text(encoding="utf-8")
    split_erp = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_erp.py"
    ).read_text(encoding="utf-8")
    split_erp_recovery = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_erp_recovery.py"
    ).read_text(encoding="utf-8")
    route_executor = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_executor.py"
    ).read_text(encoding="utf-8")
    route_preview = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_preview.py"
    ).read_text(encoding="utf-8")
    route_dispatch_quote = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_dispatch_quote.py"
    ).read_text(encoding="utf-8")
    route_award = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_award.py"
    ).read_text(encoding="utf-8")
    route_award_existing = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_award_existing.py"
    ).read_text(encoding="utf-8")
    route_projection = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_route_projection.py"
    ).read_text(encoding="utf-8")
    buyer_task_payload = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_task_payload.py"
    ).read_text(encoding="utf-8")
    buyer_route_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_payloads.py"
    ).read_text(encoding="utf-8")
    buyer_route_preview_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_preview_payloads.py"
    ).read_text(encoding="utf-8")
    buyer_route_decision_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_decision_payloads.py"
    ).read_text(encoding="utf-8")
    buyer_route_projection_payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_projection_payloads.py"
    ).read_text(encoding="utf-8")
    buyer_route_supplier_refs = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_route_supplier_refs.py"
    ).read_text(encoding="utf-8")

    assert "BuyerProcurementTaskWorkflow" in service
    assert "buyer_split_publish.publish_inquiry_task" in workflow
    assert "BuyerSplitPublishFlow" not in service
    for marker in [
        "async def publish_inquiry_task(",
        "BuyerSplitPublishFlow(",
        "workflow.buyer.inquiry_publish_confirmed",
        "ensure_role_resident_identity(\"purchase_user\")",
        "buyer_route_preview.preview_erp_group_routes(",
        "buyer_route_executor.route_confirmed_erp_groups(",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "async def confirm_erp_split(",
        "def task_request_id(",
        "client.confirm_split",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in split_erp
        assert marker not in split_erp_recovery
    assert "buyer_split_erp_recovery.recover_existing_erp_split(" in split_erp
    for marker in [
        "async def recover_existing_erp_split(",
        "def is_no_split_detail_error(",
        "client.list_decisions",
        "client.get_decision",
        '"alreadyConfirmed": True',
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in split_erp_recovery
    assert "buyer_split_erp.confirm_erp_split(" in handler
    assert "buyer_route_preview.preview_erp_group_routes(" in handler
    assert "buyer_route_award.confirm_order_for_route(" in route_executor
    assert "buyer_route_award.award_confirmed_or_ordered_route(" in route_executor
    assert "buyer_route_dispatch_quote.dispatch_quote_for_route(" in route_executor
    assert "async def route_confirmed_erp_groups(" in route_executor
    for marker in [
        "async def route_confirmed_erp_groups(",
        "client.preview_decision_route",
        "client.call_agent_procurement_endpoint",
        "client.confirm_decision",
        "client.create_order",
        "client.get_decision",
    ]:
        assert marker not in service
        assert marker not in handler
    assert "async def preview_erp_group_routes(" in route_preview
    assert "client.preview_decision_route" in route_preview
    assert "async def dispatch_quote_for_route(" in route_dispatch_quote
    assert "client.call_agent_procurement_endpoint" in route_dispatch_quote
    for route_handler in [
        route_preview,
        route_executor,
        route_dispatch_quote,
        route_award,
        route_award_existing,
        route_projection,
    ]:
        assert "adapters.buyer_task_payload" not in route_handler
        assert "adapters.buyer_route_payloads" not in route_handler
    assert "adapters.buyer_route_preview_payloads" in route_preview
    assert "adapters import buyer_route_preview_payloads" in route_executor
    assert "adapters.buyer_route_decision_payloads" in route_preview
    assert "adapters.buyer_route_decision_payloads" in route_award
    assert "adapters.buyer_route_decision_payloads" in route_award_existing
    assert "adapters.buyer_route_supplier_refs" in route_dispatch_quote
    assert "adapters.buyer_route_projection_payloads" in route_award
    assert "adapters.buyer_route_projection_payloads" in route_award_existing
    assert "adapters.buyer_route_projection_payloads" in route_projection
    for marker in [
        "async def confirm_order_for_route(",
        "client.confirm_decision",
        "client.create_order",
        "client.call_agent_procurement_endpoint",
    ]:
        assert marker in route_award
    assert "buyer_route_award_existing.award_confirmed_or_ordered_route(" in route_award
    assert "async def award_confirmed_or_ordered_route(" in route_award
    assert "async def award_confirmed_or_ordered_route(" in route_award_existing
    for marker in [
        "client.get_decision",
        "_confirmed_decision_route_preview(",
        "dict_or_empty(",
    ]:
        assert marker not in route_award
        assert marker in route_award_existing
    for marker in [
        "client.create_order",
        "client.call_agent_procurement_endpoint",
    ]:
        assert marker in route_award_existing
    for forbidden in [
        "client.preview_decision_route",
        "client.call_agent_procurement_endpoint",
        "client.confirm_decision",
        "client.create_order",
        "client.get_decision",
    ]:
        assert forbidden not in route_executor
    for marker in [
        "async def create_projection_for_route(",
        "create_procurement_order(payload)",
        "_projection_suppliers_for_route(",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in route_projection
    for marker in [
        "def _normalize_route_preview(",
        "def _route_blocked_reason(",
    ]:
        assert marker not in buyer_task_payload
        assert marker not in buyer_route_payloads
        assert marker in buyer_route_preview_payloads
        assert marker not in buyer_route_decision_payloads
        assert marker not in buyer_route_projection_payloads
        assert marker not in buyer_route_supplier_refs
    for marker in [
        "def _confirmed_decision_route_preview(",
        "def _decision_payload_from_route(",
        "def _already_ordered_route_preview(",
        "def _group_already_ordered(",
    ]:
        assert marker not in buyer_task_payload
        assert marker not in buyer_route_payloads
        assert marker not in buyer_route_preview_payloads
        assert marker in buyer_route_decision_payloads
        assert marker not in buyer_route_projection_payloads
        assert marker not in buyer_route_supplier_refs
    for marker in [
        "def _first_order_id(",
        "def _first_order_no(",
        "def _route_dispatch_ids(",
        "def _projection_suppliers_for_route(",
        "def _actual_supplier_for_purchase_projection(",
        "def _actual_supplier_payload_fields(",
    ]:
        assert marker not in buyer_task_payload
        assert marker not in buyer_route_payloads
        assert marker not in buyer_route_preview_payloads
        assert marker not in buyer_route_decision_payloads
        assert marker in buyer_route_projection_payloads
        assert marker not in buyer_route_supplier_refs
    for marker in [
        "def _supplier_refs_from_route_preview(",
        "def _supplier_ids_from_refs(",
        "def _supplier_ref_key(",
        "def _normalize_supplier_refs(",
        "def _supplier_ref_from_source(",
        "def _supplier_matches_actual_projection(",
    ]:
        assert marker not in buyer_task_payload
        assert marker not in buyer_route_payloads
        assert marker not in buyer_route_preview_payloads
        assert marker not in buyer_route_decision_payloads
        assert marker not in buyer_route_projection_payloads
        assert marker in buyer_route_supplier_refs
    for marker in [
        "_normalize_route_preview",
        "_decision_payload_from_route",
        "_projection_suppliers_for_route",
        "_supplier_refs_from_route_preview",
    ]:
        assert marker in buyer_route_payloads
    assert "def publish_inquiry(" in workflow
    for forbidden in [
        "backend.app.services.buyer_procurement_tasks",
        "backend.app.services.session_state",
        "backend.app.services.procurement_orders",
        "EventStore",
        "SessionStateService",
        "ProcurementApiClient",
    ]:
        assert forbidden not in handler
        assert forbidden not in split_erp
        assert forbidden not in route_executor
        assert forbidden not in route_preview
        assert forbidden not in route_dispatch_quote
        assert forbidden not in route_award
        assert forbidden not in route_projection
        assert forbidden not in buyer_route_payloads
        assert forbidden not in buyer_route_preview_payloads
        assert forbidden not in buyer_route_decision_payloads
        assert forbidden not in buyer_route_projection_payloads
        assert forbidden not in buyer_route_supplier_refs


def test_buyer_split_refresh_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_split_refresh.py"
    ).read_text(encoding="utf-8")
    split_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_payloads.py"
    ).read_text(encoding="utf-8")
    split_decision_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_decision_rows.py"
    ).read_text(encoding="utf-8")
    split_decision_matching_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_split_decision_matching.py"
    ).read_text(encoding="utf-8")
    intake_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_intake_payloads.py"
    ).read_text(encoding="utf-8")

    assert "buyer_split_refresh.refresh_split_detail" in workflow
    for marker in [
        "asyncio.to_thread(client.get_split_detail, request_id)",
        "ERP 拆单详情读取失败",
        "def _task_request_id(",
        r"(?:purchase-approval|approval|request)[:\-](\d+)",
    ]:
        assert marker not in service
    for marker in [
        "async def refresh_split_detail(",
        "asyncio.to_thread(client.get_split_detail, request_id)",
        "ERP 拆单详情读取失败",
    ]:
        assert marker in handler
    for marker in [
        "def _task_request_id(",
        r"(?:purchase-approval|approval|request)[:\-](\d+)",
    ]:
        assert marker not in split_adapter
        assert marker not in split_decision_adapter
        assert marker in split_decision_matching_adapter
        assert marker not in intake_adapter


def test_buyer_task_projection_is_owned_by_handler() -> None:
    service = (BACKEND_APP / "services" / "buyer_procurement_tasks.py").read_text(
        encoding="utf-8"
    )
    workflow = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_workflow.py"
    ).read_text(encoding="utf-8")
    agent_service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_task_projection.py"
    ).read_text(encoding="utf-8")
    supplier_handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "supplier_tasks.py"
    ).read_text(encoding="utf-8")
    facade = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "task_projection.py"
    ).read_text(encoding="utf-8")
    buyer_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_task_projection_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_task_projection_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_lifecycle_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_task_lifecycle_projection.py"
    ).read_text(encoding="utf-8")
    utils_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "task_projection_utils.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "buyer_task_projection.create_from_external_payload",
        "buyer_task_projection.upsert_task_in_resident",
        "buyer_task_projection.upsert_unified_task_projection",
    ]:
        assert marker in workflow
    assert "approval_entry.project_purchase_approval_to_buyer_task(" not in agent_service
    assert "approval_entry.project_purchase_approval_to_buyer_task(" in entrypoints
    for marker in [
        "workflow.buyer.procurement_intake_received",
        "workflow.buyer.procurement_task_updated",
        "buyer_procurement_task_to_agent_task",
        "AgentTaskCreate",
        "BuyerFlowStatus.PENDING_SPLIT",
        "buyer_procurement_task_history",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "async def create_from_external_payload(",
        "async def upsert_task_in_resident(",
        "async def upsert_unified_task_projection(",
        "async def project_purchase_approval_to_buyer_task(",
        "workflow.buyer.procurement_intake_projected",
    ]:
        assert marker in handler
    for marker in [
        "workflow.buyer.procurement_intake_projected",
        '"approval": self._json_snapshot(',
        "buyer_task_projection.project_purchase_approval_to_buyer_task(",
    ]:
        assert marker not in agent_service
    assert "adapters.buyer_task_projection_payloads" in handler
    assert "adapters.task_projection import" not in handler
    assert "adapters.supplier_task_projection_payloads" in supplier_handler
    assert "adapters.task_projection import" not in supplier_handler
    assert "backend.app.services.buyer_procurement_tasks" not in handler
    for marker in [
        "def buyer_procurement_task_to_agent_task(",
        "def buyer_procurement_tasks_to_agent_tasks(",
    ]:
        assert marker not in facade
        assert marker in buyer_adapter
        assert marker not in supplier_adapter
        assert marker not in utils_adapter
    for marker in [
        "def supplier_order_to_agent_task(",
        "def supplier_orders_to_agent_tasks(",
    ]:
        assert marker not in facade
        assert marker not in buyer_adapter
        assert marker in supplier_adapter
        assert marker not in supplier_lifecycle_adapter
        assert marker not in utils_adapter
    for marker in [
        "def supplier_lifecycle_projection(",
        "def supplier_title_prefix(",
        "def supplier_partner_id(",
    ]:
        assert marker not in facade
        assert marker not in buyer_adapter
        assert marker not in supplier_adapter
        assert marker in supplier_lifecycle_adapter
        assert marker not in utils_adapter
    for marker in [
        "_DONE_STATUSES",
        "_CANCELLED_STATUSES",
    ]:
        assert marker not in facade
        assert marker not in buyer_adapter
        assert marker not in supplier_adapter
        assert marker in supplier_lifecycle_adapter
        assert marker in utils_adapter
    assert "supplier_task_lifecycle_projection" in supplier_adapter
    assert "supplier_task_lifecycle_projection" in facade
    for marker in [
        "def normalize_procurement_task_status(",
        "_WAITING_EXTERNAL_STATUSES",
        "def _first_datetime(",
        "def _stable_legacy_id(",
    ]:
        assert marker not in facade
        assert marker not in buyer_adapter
        assert marker not in supplier_adapter
        assert marker not in supplier_lifecycle_adapter
        assert marker in utils_adapter


def test_buyer_notification_payloads_are_owned_by_adapter() -> None:
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "buyer_notifications.py"
    ).read_text(encoding="utf-8")
    session_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "buyer_notification_sessions.py"
    ).read_text(encoding="utf-8")
    supplier_sessions = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_sessions.py"
    ).read_text(encoding="utf-8")
    warehouse_notifications = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "warehouse_notifications.py"
    ).read_text(encoding="utf-8")
    facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_notification_payloads.py"
    ).read_text(encoding="utf-8")
    quote_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_quote_notification_payloads.py"
    ).read_text(encoding="utf-8")
    reply_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_supplier_reply_notification_payloads.py"
    ).read_text(encoding="utf-8")
    order_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_supplier_order_notification_payloads.py"
    ).read_text(encoding="utf-8")
    shipment_facade = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "shipment_notification_payloads.py"
    ).read_text(encoding="utf-8")
    buyer_shipment_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_shipment_notification_payloads.py"
    ).read_text(encoding="utf-8")
    supplier_shipment_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_shipment_notification_payloads.py"
    ).read_text(encoding="utf-8")
    warehouse_arrival_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "warehouse_arrival_notification_payloads.py"
    ).read_text(encoding="utf-8")
    shipment_utils = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "shipment_notification_utils.py"
    ).read_text(encoding="utf-8")

    assert "buyer_notification_payloads" not in handler
    assert "buyer_quote_notification_payloads" in handler
    assert "buyer_supplier_reply_notification_payloads" in handler
    assert "buyer_supplier_order_notification_payloads" in handler
    assert "adapters.shipment_notification_payloads" not in handler
    assert "buyer_shipment_notification_payloads" in handler
    assert "buyer_notification_sessions" in handler
    assert "buyer_notification_payloads" not in session_handler
    assert "buyer_supplier_order_notification_payloads" in session_handler
    assert "adapters.shipment_notification_payloads" not in supplier_sessions
    assert "supplier_shipment_notification_payloads" in supplier_sessions
    assert "adapters.shipment_notification_payloads" not in warehouse_notifications
    assert "warehouse_arrival_notification_payloads" in warehouse_notifications
    for marker in [
        "def _buyer_quote_notification(",
        "def _buyer_quote_message(",
        "def _buyer_supplier_reply_notification(",
        "def _buyer_supplier_reply_message(",
        "def _buyer_supplier_order_shipment_notification(",
        "def _buyer_supplier_order_shipment_message(",
        "def supplier_shipment_message(",
        "def warehouse_arrival_notification(",
        "def warehouse_arrival_message(",
        "def _buyer_supplier_order_published_notification(",
        "def _buyer_supplier_order_published_message(",
        "def _buyer_supplier_order_session_summary(",
        "async def _buyer_notification_target_user_ids(",
        "async def _notify_buyer_supplier_order_for_user(",
        "async def _notify_buyer_quote_received_for_user(",
        "async def _notify_buyer_supplier_reply_received_for_user(",
        "role_state_payload(",
        "StandardEvent(",
        '"unread": True',
        "workflow.buyer.supplier_order_session.updated",
        "patch_state(",
        "ensure_buyer_resident_session(",
        "ensure_buyer_supplier_order_session(",
        "buyer_supplier_order_notifications",
        "buyer_quote_notifications",
        "buyer_supplier_reply_notifications",
    ]:
        assert marker not in handler
    for marker in [
        "def supplier_shipment_message(",
        "def warehouse_arrival_notification(",
        "def warehouse_arrival_message(",
    ]:
        assert marker not in supplier_sessions
        assert marker not in warehouse_notifications
    for marker in [
        "buyer_quote_notification_payloads",
        "buyer_supplier_order_notification_payloads",
        "buyer_supplier_reply_notification_payloads",
        "__all__",
    ]:
        assert marker in facade
    for marker in [
        "def buyer_quote_notification(",
        "def buyer_quote_message(",
    ]:
        assert marker not in facade
        assert marker in quote_adapter
    for marker in [
        "def buyer_supplier_reply_notification(",
        "def buyer_supplier_reply_message(",
        "def _first_text(",
        "def _is_reply_on_time(",
        "def _date_prefix(",
    ]:
        assert marker not in facade
        assert marker in reply_adapter
    for marker in [
        "def buyer_supplier_order_published_notification(",
        "def buyer_supplier_order_published_message(",
        "def buyer_supplier_order_session_summary(",
    ]:
        assert marker not in facade
        assert marker in order_adapter
    for marker in [
        "buyer_shipment_notification_payloads",
        "supplier_shipment_notification_payloads",
        "warehouse_arrival_notification_payloads",
        "__all__",
    ]:
        assert marker in shipment_facade
    for marker in [
        "def buyer_supplier_order_shipment_notification(",
        "def buyer_supplier_order_shipment_message(",
    ]:
        assert marker not in facade
        assert marker not in quote_adapter
        assert marker not in reply_adapter
        assert marker not in order_adapter
        assert marker not in shipment_facade
        assert marker in buyer_shipment_adapter
    for marker in [
        "def supplier_shipment_message(",
    ]:
        assert marker not in shipment_facade
        assert marker in supplier_shipment_adapter
    for marker in [
        "def warehouse_arrival_notification(",
        "def warehouse_arrival_message(",
    ]:
        assert marker not in shipment_facade
        assert marker in warehouse_arrival_adapter
    for marker in [
        "def shipment_details(",
        "def shipment_quantity(",
        "def order_no(",
        "def float_or_zero(",
        "def delivery_no(",
        "def delivery_id(",
    ]:
        assert marker not in shipment_facade
        assert marker in shipment_utils
    for marker in [
        "async def buyer_notification_target_user_ids(",
        "async def notify_buyer_supplier_order_for_user(",
        "async def notify_buyer_quote_received_for_user(",
        "async def notify_buyer_supplier_reply_received_for_user(",
        "role_state_payload(",
        "StandardEvent(",
        '"unread": True',
        "workflow.buyer.supplier_order_session.updated",
        "patch_state(",
        "ensure_buyer_resident_session(",
        "ensure_buyer_supplier_order_session(",
        "buyer_supplier_order_notifications",
        "buyer_quote_notifications",
        "buyer_supplier_reply_notifications",
    ]:
        assert marker in session_handler


def test_agent_service_procurement_query_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_presentation.py"
    ).read_text(encoding="utf-8")
    message_formatters = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_message_formatters.py"
    ).read_text(encoding="utf-8")
    message_parts = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_message_parts.py"
    ).read_text(encoding="utf-8")
    supplier_messages = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_supplier_messages.py"
    ).read_text(encoding="utf-8")
    widgets = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_widgets.py"
    ).read_text(encoding="utf-8")
    action_presentation = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_action_presentation.py"
    ).read_text(encoding="utf-8")
    order_widgets = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_order_widgets.py"
    ).read_text(encoding="utf-8")
    order_widget_rows = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_order_widget_rows.py"
    ).read_text(encoding="utf-8")
    widget_rules = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_widget_rules.py"
    ).read_text(encoding="utf-8")
    widget_utils = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_widget_utils.py"
    ).read_text(encoding="utf-8")

    assert "procurement_agent_entrypoints" in service
    assert "procurement_query_presentation" not in service
    assert "procurement_query_presentation" in entrypoints
    assert "class ProcurementQueryPresentation" in adapter
    assert "procurement_query_message_formatters.query_message(result" in adapter
    assert "procurement_query_widgets.query_widgets(result)" in adapter
    assert "procurement_query_action_presentation.action_message(result)" in adapter
    assert "procurement_query_action_presentation.action_ui_actions(result)" in adapter
    assert 5 <= entrypoints.count("procurement_query_presentation.") <= 7
    for marker in [
        "def _procurement_query_message(",
        "def _procurement_query_widgets(",
        "def _procurement_order_list_widget(",
        "def _supplier_procurement_query_message(",
        "def _compact_status_rows(",
    ]:
        assert marker not in service
    for marker in [
        "def order_list_widget(",
        "def order_widget(",
        "def detail_widget_row(",
        "def status_widget_row(",
    ]:
        assert marker not in adapter
        assert marker in (order_widgets + order_widget_rows + widget_utils)
    for marker in [
        "def order_list_widget_row(",
        "def order_widget_sections(",
        "def order_widget_stats(",
        "def append_status_section(",
    ]:
        assert marker in order_widget_rows
        assert marker not in order_widgets
        assert marker not in adapter
    for marker in [
        "def query_widgets(",
        "PROCUREMENT_QUERY_WIDGET_ORDER_LIMIT",
    ]:
        assert marker in widgets
    for marker in [
        "def query_message(",
        "def query_structured_message(",
    ]:
        assert marker not in service
        assert marker not in widgets
        assert marker in message_formatters
    for marker in [
        "def supplier_query_message(",
        "def supplier_detail_delivery_line(",
    ]:
        assert marker in supplier_messages
        assert marker not in message_formatters
    for marker in [
        "def query_scope_text(",
        "def query_intro(",
        "def compact_order_details(",
        "def compact_status_errors(",
    ]:
        assert marker in message_parts
        assert marker not in message_formatters
        assert marker not in widgets
    for marker in [
        "def query_detail_content_allowed(",
        "def delivery_content_requested(",
    ]:
        assert marker in widget_rules
    for marker in [
        "followup_status：已向供应商",
        '"id": f"procurement-action-{skill_name}"',
    ]:
        assert marker not in adapter
        assert marker in action_presentation
    assert "def action_message(" in action_presentation
    assert "def action_ui_actions(" in action_presentation


def test_agent_service_procurement_approval_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_presentation.py"
    ).read_text(encoding="utf-8")
    common = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_presentation_common.py"
    ).read_text(encoding="utf-8")
    widgets = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_presentation_widgets.py"
    ).read_text(encoding="utf-8")

    assert "procurement_agent_entrypoints" in service
    assert "approval_presentation" not in service
    assert "approval_presentation" in entrypoints
    assert 5 <= entrypoints.count("approval_presentation.") <= 10
    for marker in {
        "canDesignApprove",
        '"split_group",',
        "暂未返回明细",
        "审批通过后会自动生成采购员拆单任务。",
        "def approval_list_widget(",
        "def approval_result_widget(",
        "def approval_list_interaction(",
        "def approval_detail_row(",
    }:
        assert marker not in service
    for marker in [
        "canDesignApprove",
        '"split_group",',
        "审批通过后会自动生成采购员拆单任务。",
        "def approval_list_interaction(",
    ]:
        assert marker in adapter
    for marker in [
        "def approval_rows(",
        "def current_approval_rows(",
        "def approval_action_interaction(",
        "def approval_list_interaction(",
    ]:
        assert marker in adapter
    for marker in [
        "暂未返回明细",
        "def approval_list_widget(",
        "def approval_detail_widget(",
        "def approval_result_widget(",
    ]:
        assert marker in widgets
        assert marker not in adapter
    for marker in [
        "def approval_request_no(",
        "def approval_request_info(",
        "def approval_detail_row(",
    ]:
        assert marker in common
        assert marker not in adapter


def test_agent_service_procurement_approval_payloads_use_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "approval_conversation.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_payloads.py"
    ).read_text(encoding="utf-8")
    submission_state = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_submission_state.py"
    ).read_text(encoding="utf-8")

    assert "procurement_agent_entrypoints" in service
    assert "approval_payloads" not in service
    assert "approval_payloads" in entrypoints
    assert entrypoints.count("approval_payloads.") <= 7
    conversation_dependencies = entrypoints.split(
        "def approval_conversation_dependencies",
        1,
    )[1].split("\ndef design_import_dependencies", 1)[0]
    assert "int_or_none=approval_payloads.int_or_none" in conversation_dependencies
    for marker in [
        "json_snapshot=approval_payloads.json_snapshot",
        "list_dicts=approval_payloads.list_dicts",
        "first_non_empty=approval_payloads.first_non_empty",
    ]:
        assert marker not in conversation_dependencies
    assert handler.count("approval_payloads.") >= 8
    assert "approval_submission_state" in handler
    for marker in [
        "agent_purchase_manager_approved",
        "purchase-approval:{request_id}",
        '"priceStatus": "requires_quote"',
        "approvalResult",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def approval_action_request_id(",
        "def approval_action_task_scope(",
        "def approval_erp_payload(",
        "def approval_success_payload(",
        "def buyer_task_payload_from_purchase_approval(",
        "def buyer_projection_summary(",
        "def list_dicts(",
        "def int_or_none(",
        "def first_non_empty(",
    ]:
        assert marker in adapter
    assert "json_snapshot" in adapter
    for marker in [
        "def fallback_rows_payload(",
        "def submitted_rows(",
        "def latest_action_snapshot(",
        "def submitted_approval_state(",
    ]:
        assert marker in submission_state
    for marker in [
        "def _json_snapshot(",
        "def _int_or_none(",
        "def _first_non_empty(",
    ]:
        assert marker not in service


def test_agent_service_procurement_query_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    wiring_surface = service + routing_dependencies + entrypoints
    adapter = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_intent.py"
    ).read_text(encoding="utf-8")
    keywords = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_intent_keywords.py"
    ).read_text(encoding="utf-8")
    auth = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_auth.py"
    ).read_text(encoding="utf-8")
    followup_action = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_followup_action.py"
    ).read_text(encoding="utf-8")
    attachments = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_attachments.py"
    ).read_text(encoding="utf-8")
    context = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "query_context.py"
    ).read_text(encoding="utf-8")
    result_messages = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "query_result_messages.py"
    ).read_text(encoding="utf-8")

    assert "query_intent as procurement_query_intent" not in service
    assert "query_intent as procurement_query_intent" in entrypoints
    assert "query_intent as procurement_query_intent" in routing_dependencies
    for marker in [
        "procurement_query_intent.procurement_token",
        "procurement_query_intent.has_procurement_intent",
        "procurement_query_intent.explicit_procurement_followup_action_route(",
        "procurement_query_intent.fallback_has_procurement_query_intent(",
        "procurement_query_intent.extract_procurement_query",
        "return procurement_query_intent.resolve_procurement_attachment(",
        "procurement_query_intent.compact_procurement_result",
        "procurement_query_intent.procurement_success_message",
        "procurement_query_intent.procurement_failure_message",
        "procurement_query_intent.resolve_procurement_followup_query(",
        "procurement_query_intent.detail_query_missing_explicit_order_no",
        "procurement_query_intent.query_context_patch",
    ]:
        assert marker in wiring_surface
    for marker in [
        "procurement_query_intent.has_procurement_intent",
        "procurement_query_intent.explicit_procurement_followup_action_route(",
        "procurement_query_intent.fallback_has_procurement_query_intent(",
    ]:
        assert marker not in service
        assert marker in routing_dependencies
    for marker in [
        "def _has_procurement_file(",
        "def _procurement_token(",
        "def _has_procurement_intent(",
        "def _explicit_procurement_followup_action_route(",
        "def _extract_procurement_followup_payload(",
        "def _fallback_has_procurement_query_intent(",
        "def _extract_procurement_query(",
        "def _compact_procurement_result(",
        "def _procurement_success_message(",
        "def _procurement_failure_message(",
        "def _resolve_procurement_followup_query(",
        "def _is_procurement_order_list_request(",
        "def _is_procurement_followup_query(",
        "def _procurement_detail_query_missing_explicit_order_no(",
        "def _procurement_user_supplied_order_code(",
        "def _procurement_query_context_patch(",
    ]:
        assert marker not in service
    for marker in [
        "PROCUREMENT_DETAIL_CONTENT_KEYWORDS",
        "PROCUREMENT_DELIVERY_CONTENT_KEYWORDS",
        "PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS",
        "PROCUREMENT_INBOUND_CONTENT_KEYWORDS",
        "PROCUREMENT_ORDER_CODE_RE",
    ]:
        assert marker not in service
        assert marker in (adapter + keywords)
    for marker in [
        "reference_markers = (",
        "topic_markers = (",
    ]:
        assert marker not in service
        assert marker in context
    for marker in [
        "from backend.app.modules.procurement.adapters.query_attachments import",
        "from backend.app.modules.procurement.adapters.query_auth import",
        "from backend.app.modules.procurement.adapters.query_context import",
        "from backend.app.modules.procurement.adapters.query_followup_action import",
        "from backend.app.modules.procurement.adapters.query_intent_keywords import",
        "from backend.app.modules.procurement.adapters.query_result_messages import",
        "__all__",
    ]:
        assert marker in adapter
    for marker in [
        "def has_procurement_file(",
        "def is_procurement_attachment(",
        "def resolve_procurement_attachment(",
    ]:
        assert marker not in adapter
        assert marker in attachments
    for marker in [
        "def procurement_token(",
    ]:
        assert marker not in adapter
        assert marker in auth
    for marker in [
        "def has_procurement_intent(",
        "def fallback_has_procurement_query_intent(",
        "def extract_procurement_query(",
        "def has_procurement_query_action(",
    ]:
        assert marker not in adapter
        assert marker in keywords
    for marker in [
        "def explicit_procurement_followup_action_route(",
        "def extract_procurement_followup_payload(",
    ]:
        assert marker not in adapter
        assert marker in followup_action
    for marker in [
        "def resolve_procurement_followup_query(",
        "def is_procurement_order_list_request(",
        "def is_procurement_followup_query(",
        "def detail_query_missing_explicit_order_no(",
        "def user_supplied_order_code(",
        "def query_detail_content_allowed(",
        "def query_context_patch(",
    ]:
        assert marker not in adapter
        assert marker in context
    for marker in [
        "def compact_procurement_result(",
        "def procurement_success_message(",
        "def procurement_failure_message(",
    ]:
        assert marker not in adapter
        assert marker in result_messages


def test_supplier_resident_presentation_not_owned_by_agent_service() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_resident_presentation.py"
    ).read_text(encoding="utf-8")
    followup_handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_followup_notifications.py"
    ).read_text(encoding="utf-8")

    assert "supplier_resident_presentation" not in service
    assert "class SupplierResidentPresentation" in adapter
    assert "supplier_resident_presentation.followup_request_message(" in followup_handler


def test_agent_service_supplier_followup_notifications_use_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_followup_notifications.py"
    ).read_text(encoding="utf-8")
    order_sessions = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "supplier_followup_order_sessions.py"
    ).read_text(encoding="utf-8")
    payloads = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_followup_notification_payloads.py"
    ).read_text(encoding="utf-8")

    assert "supplier_followup_notifications" in service
    assert "supplier_followup_notifications.notify_supplier_followup_request(" in service
    assert "supplier_followup_notification_payloads" in handler
    assert "await self.session_state.ensure_supplier_order_followup_session(" not in service
    assert "workflow.supplier.order_followup_session.updated" not in service
    assert "workflow.supplier.followup_requested" not in service
    assert "supplier_followup_order_sessions.upsert_supplier_order_followup_session(" in handler
    for marker in [
        "async def notify_supplier_followup_request(",
        "async def supplier_followup_residents(",
        "async def notify_supplier_resident_followup(",
        "async def update_order_followup_session(",
    ]:
        assert marker in handler
    for marker in [
        "async def upsert_supplier_order_followup_session(",
        "async def update_order_followup_session(",
        "ensure_supplier_order_followup_session(",
        "order_followup_projection(",
        "order_followup_session_summary(",
    ]:
        assert marker not in service
        assert marker in order_sessions
    for marker in [
        "def followup_order_supplier_id(",
        "def followup_message_record(",
        "def has_followup_message(",
        "def resident_followup_projection(",
        "def order_followup_projection(",
        "def first_text(",
        "def list_dicts(",
        '"supplier_orders": next_orders[:50]',
        '"supplier_order_sessions": next_linked_sessions[:50]',
        '"messages": next_messages[-80:]',
        '"messages": next_messages[-100:]',
    ]:
        assert marker not in handler
        assert marker in payloads
    assert "backend.app.services.session_state" not in payloads
    assert "role_state_payload" not in payloads


def test_supplier_order_session_state_contract_is_owned_by_procurement_adapter() -> None:
    session_state = (BACKEND_APP / "services" / "session_state.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "order_session_state.py"
    ).read_text(encoding="utf-8")

    assert "order_session_state import" in session_state
    for marker in (
        "buyer_supplier_order_session_spec(",
        "supplier_order_followup_session_spec(",
    ):
        assert marker in session_state
        assert f"def {marker}" in adapter
    for marker in (
        '"status": "buyer_supplier_order_active"',
        '"status": "supplier_order_followup_active"',
        '"roleContextTitle": "供应商订单跟单"',
        '"supplier_order": assignment',
        '"supplierOrder": assignment',
        'base_state["erpPartnerId"]',
    ):
        assert marker not in session_state
        assert marker in adapter, marker


def test_agent_service_approval_entry_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    entry = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "approval_entry.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "approval_conversation.py"
    ).read_text(encoding="utf-8")
    runtime = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "approval_runtime.py"
    ).read_text(encoding="utf-8")
    submission_state = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "approval_submission_state.py"
    ).read_text(encoding="utf-8")

    assert "approval_entry" in service
    assert "approval_runtime" not in service
    assert "approval_runtime" in entrypoints
    assert "def _approval_entry_dependencies(" in service
    assert "def _approval_conversation_dependencies(" in service
    assert "approval_entry.bootstrap_procurement_approval(" in service
    assert "approval_entry.open_procurement_approval_detail(" in service
    assert "approval_entry.submit_procurement_approval_action(" in service
    for marker in [
        "class ApprovalEntryDependencies",
        "def approval_profile_for_snapshot(",
        "async def bootstrap_procurement_approval(",
        "async def open_procurement_approval_detail(",
        "async def submit_procurement_approval_action(",
        "async def project_purchase_approval_to_buyer_task(",
        "async def load_purchase_split_detail(",
        "BuyerProcurementTaskWorkflow(",
        "ProcurementApiClient(base_url=base_url, token=token)",
    ]:
        assert marker in entry
    for marker in [
        "class ApprovalConversationDependencies",
        "async def bootstrap_approval_flow(",
        "async def open_approval_detail(",
        "async def submit_approval_action(",
    ]:
        assert marker in handler
    for marker in [
        "def context_reader(",
        "def query_runner(",
        "def action_runner(",
        "def state_key(",
        "def event_prefix(",
        "def status(",
        "def load_current_todos(",
        "read_purchase_approval_context",
        "run_purchase_approval_query",
        "run_purchase_approval_action",
    ]:
        assert marker not in service
        assert marker in runtime
    for marker in [
        "读取主管审批待办需要有效登录凭证",
        "请选择一条包含 requestId",
        "当前没有可提交审批动作的 requestId",
        "提交审批需要有效登录凭证",
        "approval_success_payload(",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "approval_submission_state.fallback_rows_payload(",
        "approval_submission_state.submitted_rows(",
        "approval_submission_state.submitted_approval_state(",
    ]:
        assert marker in handler
    for marker in [
        "for row in deps.list_dicts(current_state.get(\"rows\"))",
        "deps.json_snapshot(",
        "deps.first_non_empty(",
    ]:
        assert marker not in handler
    for marker in [
        "def fallback_rows_payload(",
        "def submitted_rows(",
        "def submitted_approval_state(",
        '"latestAction": latest_action_snapshot(success)',
    ]:
        assert marker in submission_state
    for marker in [
        "BuyerProcurementTaskService(",
        "backend.app.services.buyer_procurement_tasks",
        "ProcurementApiClient(base_url=base_url, token=token)",
        "async def _bootstrap_approval_flow(",
        "async def _open_approval_detail(",
        "async def _submit_approval_action(",
        "def _approval_query_runner(",
        "def _approval_action_runner(",
        "def _approval_state_key(",
        "def _load_current_approval_todos(",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
    ]:
        assert forbidden not in entry


def test_agent_service_procurement_design_import_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "design_import.py"
    ).read_text(encoding="utf-8")
    transitions = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "design_import_transitions.py"
    ).read_text(encoding="utf-8")
    mold_repair = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "design_import_mold_repair.py"
    ).read_text(encoding="utf-8")
    erp_actions = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "design_import_erp_actions.py"
    ).read_text(encoding="utf-8")

    assert "design_import" in service
    assert "def _procurement_design_import_dependencies(" in service
    assert "design_import.parse_procurement_design_upload(" in service
    assert "design_import.confirm_procurement_design_import(" in service
    for marker in [
        "class DesignImportDependencies",
        "async def parse_procurement_design_upload(",
        "async def upload_procurement_mold_repair(",
        "async def confirm_procurement_design_import(",
        "design_import_transitions.record_design_import_parsed(",
        "design_import_transitions.record_design_import_cancelled(",
        "design_import_transitions.record_design_imported(",
        "design_import_mold_repair.upload_procurement_mold_repair(",
        "upload_mold_repair_drawing",
    ]:
        assert marker in handler
    for marker in [
        "deps.upload_mold_repair_drawing",
        "design_import_payloads.mold_repair_state(",
        "design_import_transitions.record_mold_repair_reported(",
        "design_import_presentation.mold_repair_message(",
        "design_import_presentation.mold_repair_widget(",
        "workflow.procurement.design_mold_repair.report_failed",
        "workflow.procurement.design_mold_repair.reported",
    ]:
        assert marker not in handler
        assert marker in mold_repair
    for marker in [
        "async def record_design_import_parsed(",
        "async def record_mold_repair_reported(",
        "async def record_design_import_cancelled(",
        "async def record_design_imported(",
        "workflow.procurement.design_import_parsed",
        "workflow.procurement.design_mold_repair_reported",
        "workflow.procurement.design_imported",
        '"status": "procurement_design_import_parsed"',
        '"status": "procurement_design_mold_repair_reported"',
        '"status": "procurement_design_imported"',
    ]:
        assert marker not in handler
        assert marker in transitions
    for marker in [
        "workflow.procurement.design_import_parsed",
        "workflow.procurement.design_mold_repair_reported",
        "def _parse_and_check_design_import(",
        "async def _upload_procurement_mold_repair(",
        "def _design_import_state(",
        "def _mold_repair_state(",
        "def _design_import_confirm_payload(",
        "upload_mold_repair_drawing",
    ]:
        assert marker not in service
    assert "from backend.app.agent.service import AgentService" not in handler
    assert "from backend.app.agent.service import AgentService" not in transitions
    assert "from backend.app.agent.service import AgentService" not in mold_repair
    assert "ProcurementApiClient" not in handler
    assert "ProcurementApiClient" not in transitions
    assert "ProcurementApiClient" not in mold_repair
    for forbidden in [
        "design_import_erp_actions",
        "design_import_payloads",
        "design_import_presentation",
    ]:
        assert forbidden not in transitions
    for marker in [
        "def parse_and_check_design_import(",
        "def upload_mold_repair_drawing(",
        "def confirm_import(",
        "ProcurementApiClient",
    ]:
        assert marker in erp_actions


def test_procurement_design_import_payloads_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "design_import_payloads.py"
    ).read_text(encoding="utf-8")
    mold_adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "design_import_mold_repair_payloads.py"
    ).read_text(encoding="utf-8")
    utils = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "design_import_payload_utils.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "def design_import_state(",
        "def design_import_confirm_payload(",
        "def design_import_display_filename(",
        "def strip_generated_upload_prefix(",
        "def duplicate_design_upload_record(",
        "def design_import_preview_row(",
    ]:
        assert marker in adapter
        assert marker.replace("def ", "def _") not in service
        assert marker not in mold_adapter
    assert "design_import_mold_repair_payloads import" in adapter
    for marker in [
        "def mold_repair_state(",
        "def mold_repair_display_filename(",
        "def mold_repair_factory_model(",
    ]:
        assert marker not in service
        assert marker not in adapter
        assert marker in mold_adapter
    for marker in [
        "def list_any(",
        "def list_dicts(",
        "def int_or_none(",
        "def first_non_empty(",
        "def stable_hash(",
        "def json_snapshot(",
    ]:
        assert marker not in service
        assert marker not in adapter
        assert marker in utils


def test_procurement_design_import_presentation_is_owned_by_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "design_import_presentation.py"
    ).read_text(encoding="utf-8")

    for marker in [
        "def design_import_message(",
        "def design_import_imported_message(",
        "def design_import_widget(",
        "def design_import_interaction(",
        "def mold_repair_message(",
        "def mold_repair_widget(",
        "procurement.design_import.confirm",
        "procurement.design_mold_repair.report",
    ]:
        assert marker in adapter
    for marker in [
        "def _design_import_message(",
        "def _design_import_imported_message(",
        "def _design_import_widget(",
        "def _design_import_interaction(",
        "def _mold_repair_message(",
        "def _mold_repair_widget(",
        "procurement.design_import.confirm",
        "procurement.design_mold_repair.report",
    ]:
        assert marker not in service


def test_agent_service_procurement_conversation_workflow_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "conversation_workflow.py"
    ).read_text(encoding="utf-8")

    assert "conversation_workflow as procurement_conversation_workflow" not in service
    assert "conversation_workflow as procurement_conversation_workflow" in entrypoints
    assert entrypoints.count("procurement_conversation_workflow.") >= 6
    for marker in [
        "procurement_conversation_workflow.procurement_receive_site_options",
        "procurement_conversation_workflow.local_purchase_order_message",
        "supplier_reply_message=procurement_conversation_workflow.supplier_reply_message",
        "procurement_conversation_workflow.supplier_range_from_content",
        "procurement_conversation_workflow.supplier_category_from_content",
        "list_dicts=procurement_conversation_workflow.list_dicts",
        "procurement_conversation_workflow.normalize_supplier_response_from_snapshot",
    ]:
        assert marker in entrypoints
    for marker in [
        "SUPPLIER_INQUIRY_REPLY_PATH",
        "DEFAULT_RECEIVE_SITE_OPTIONS",
        "询价单已包含价格，请核对订单交期后确认是否接单。",
        "请补充报价并确认是否接单，交期按订单要求执行。",
        r"(?:供应商|supplier)?\s*(?:第)?\s*(\d+)\s*(?:-|~|到|至)\s*(\d+)",
        r"钢料|钢材",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def local_purchase_order_message(",
        "def supplier_inquiry_payload(",
        "def supplier_reply_message(",
        "def normalize_supplier_response_for_resume(",
        "def normalize_supplier_response_from_snapshot(",
        "def procurement_receive_site_options(",
        "def supplier_range_from_content(",
        "def supplier_category_from_content(",
        "def list_dicts(",
    ]:
        assert marker in adapter
    for marker in [
        "def _local_purchase_order_message(",
        "def _supplier_reply_message(",
        "def _procurement_receive_site_options(",
        "def _supplier_range_from_content(",
        "def _supplier_category_from_content(",
        "def _normalize_supplier_response_for_resume(",
        "def _supplier_prompt_delivery_date(",
        "def _list_dicts(",
    ]:
        assert marker not in service


def test_agent_service_procurement_conversation_workflow_runtime_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    entrypoints = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "agent_entrypoints.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_runtime.py"
    ).read_text(encoding="utf-8")
    local_order = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_local_order.py"
    ).read_text(encoding="utf-8")
    transitions = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_transitions.py"
    ).read_text(encoding="utf-8")
    edges = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_workflow_edges.py"
    ).read_text(encoding="utf-8")

    assert "conversation_workflow_runtime" in service
    assert "conversation_workflow_edges" not in service
    assert "conversation_workflow_edges" in entrypoints
    assert "def _procurement_workflow_runtime_dependencies(" in service
    assert "supplier_inquiry_payload=conversation_workflow_edges.supplier_inquiry_payload" in entrypoints
    assert "def _supplier_inquiry_payload(" not in service
    for marker in [
        "conversation_workflow_runtime.run_procurement_workflow(",
        "conversation_workflow_runtime.resume_with_receive_sites(",
        "conversation_workflow_runtime.resume_with_supplier_response(",
    ]:
        assert marker in service
    for marker in [
        "workflow.procurement.started",
        "run_procurement_workflow_from_split",
        "ProcurementSupplierConfirmationRequired",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "workflow.procurement.receive_site_required",
        "workflow.procurement.supplier_inquiry_sent",
        "workflow.procurement.completed",
        "async def pause_for_receive_site(",
        "async def pause_for_supplier_confirmation(",
        "async def complete_procurement_workflow(",
        "async def fail_procurement_workflow(",
        "def resume_workflow_state(",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in transitions
    assert (
        "conversation_workflow_local_order import (\n    try_publish_local_purchase_order,"
        in handler
    )
    assert "conversation_workflow_transitions import (" in handler
    for marker in [
        "async def try_publish_local_purchase_order(",
        "workflow.procurement.purchase_order_published",
    ]:
        assert marker not in service
        assert marker not in handler
        assert marker in local_order
    assert "notify_supplier_resident_sessions(" not in handler
    assert "notify_supplier_resident_sessions(" in local_order
    for service_marker in [
        "async def _pause_for_receive_site(",
        "async def _pause_for_supplier_confirmation(",
        "async def _complete_procurement_workflow(",
    ]:
        assert service_marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "ProcurementSupplierInquiryService(",
        "httpx.AsyncClient",
        "local_order_publish.publish_purchase_order_from_file(",
    ]:
        assert forbidden not in service
        assert forbidden not in handler
        assert forbidden not in local_order
        assert forbidden not in transitions
    for forbidden in [
        "ProcurementSupplierInquiryService(",
        "httpx.AsyncClient",
        "local_order_publish.publish_purchase_order_from_file(",
    ]:
        assert forbidden not in service
    for marker in [
        "async def publish_local_purchase_order_from_file(",
        "def procurement_supplier_inquiry_service(",
        "def supplier_inquiry_payload(",
        "async def send_supplier_inquiry(",
        "ProcurementSupplierInquiryService(",
        "httpx.AsyncClient",
        "local_order_publish.publish_purchase_order_from_file(",
        "external_order_workflow.DEFAULT_QUOTE_TTL_HOURS",
    ]:
        assert marker in edges
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
    ]:
        assert forbidden not in edges


def test_agent_service_procurement_conversation_query_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_query.py"
    ).read_text(encoding="utf-8")

    assert "conversation_query" in service
    assert "def _procurement_conversation_query_dependencies(" in service
    assert "conversation_query.handle_procurement_query(" in service
    for marker in [
        "workflow.procurement.query.started",
        "workflow.procurement.query.completed",
        "has_structured_order_filter",
        "context_patch = deps.procurement_query_context_patch(",
        "查询订单明细需要在消息里带上具体采购订单号",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "class ProcurementConversationQueryDependencies",
        "async def handle_procurement_query(",
    ]:
        assert marker in handler
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_procurement_conversation_actions_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "handlers"
        / "conversation_actions.py"
    ).read_text(encoding="utf-8")

    assert "conversation_actions" in service
    assert "def _procurement_conversation_action_dependencies(" in service
    assert "conversation_actions.handle_procurement_action(" in service
    for marker in [
        "workflow.procurement.erp_context.loaded",
        "workflow.procurement.action.started",
        "workflow.procurement.action.completed",
        "skill_name == \"followup_status\"",
        "\"erpContext\": context_result.get(\"context\") or {},",
        "采购写操作必须使用 ERP 当前登录 token",
    ]:
        assert marker not in service
        assert marker in handler
    for marker in [
        "class ProcurementConversationActionDependencies",
        "async def handle_procurement_action(",
    ]:
        assert marker in handler
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_account_permission_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "account"
        / "handlers"
        / "permission.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "account"
        / "adapters"
        / "permission_presentation.py"
    ).read_text(encoding="utf-8")

    assert "permission_presentation" not in service
    assert "from backend.app.modules.account.adapters import permission_presentation" in handler
    assert handler.count("permission_presentation.") >= 4
    for marker in [
        "确认账户权限变更",
        "确认后会写入 ERP。",
        "账户权限操作已完成。",
        "已生成权限变更预览，请确认后再写入 ERP。",
        "账户权限操作失败，请检查返回信息。",
        "account-permission:{stable_hash(normalized)}",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def pending_change(",
        "def interaction(",
        "def change_summary(",
        "def message(",
        "def widgets(",
        "def stable_hash(",
    ]:
        assert marker in adapter


def test_agent_service_account_permission_payloads_use_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    tool_calls = (BACKEND_APP / "agent" / "routing" / "tool_calls.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "account"
        / "handlers"
        / "permission.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "account"
        / "adapters"
        / "permission_payloads.py"
    ).read_text(encoding="utf-8")

    assert "permission_payloads as account_permission_payloads" not in service
    assert "permission_payloads as account_permission_payloads" in tool_calls
    assert "permission_payloads.query_skill_kwargs(payload)" in handler
    assert "account_permission_payloads.query_payload(arguments, content)" in tool_calls
    assert "account_permission_payloads.fallback_query_payload(content)" not in service
    account_tool_block = tool_calls.split('if name == "account_permission_query":', 1)[1].split(
        "return SkillToolCallDecision()",
        1,
    )[0]
    for marker in [
        'arguments.get("targetUserId") or arguments.get("target_user_id")',
        'arguments.get("roleIds") or arguments.get("role_ids")',
        'arguments.get("roleId") or arguments.get("role_id")',
        'arguments.get("menuIds") or arguments.get("menu_ids")',
    ]:
        assert marker not in account_tool_block
        assert marker in adapter
    for marker in [
        "def query_payload(",
        "def fallback_query_payload(",
        "def query_skill_kwargs(",
    ]:
        assert marker in adapter


def test_agent_service_account_permission_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "account"
        / "adapters"
        / "permission_intent.py"
    ).read_text(encoding="utf-8")

    assert "permission_intent as account_permission_intent" not in service
    assert "permission_intent as account_permission_intent" in routing_dependencies
    assert "account_permission_intent.fallback_skill_route(" not in service
    assert "account_permission_intent.fallback_skill_route(" in routing_dependencies
    assert "def _fallback_account_permission_skill_route(" not in service
    for marker in [
        "ACCOUNT_PERMISSION_QUERY_KEYWORDS",
        "为什么不能",
        "permission_payloads.fallback_query_payload(content)",
        "def fallback_route(",
        "def fallback_skill_route(",
    ]:
        assert marker not in service
        assert marker in adapter


def test_agent_service_account_permission_apply_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "account"
        / "handlers"
        / "permission.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "account"
        / "adapters"
        / "permission_apply.py"
    ).read_text(encoding="utf-8")

    assert "from backend.app.modules.account.adapters import permission_apply" not in service
    assert "from backend.app.modules.account.adapters import permission_apply" in handler
    for marker in [
        "permission_apply.change_id(payload)",
        "permission_apply.pending_matches(change_id, pending)",
        "permission_apply.is_cancelled(payload)",
        "permission_apply.is_accepted(payload)",
    ]:
        assert marker in handler
    for marker in [
        "没有找到待确认的账户权限变更，请重新生成确认卡片。",
        "已取消账户权限变更，未写入 ERP。",
        "账户权限变更需要明确点击确认后才能写入 ERP。",
        "def change_id(",
        "def pending_matches(",
        "def is_cancelled(",
        "def is_accepted(",
    ]:
        assert marker not in service
        assert marker in adapter


def test_agent_service_account_permission_flow_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "account"
        / "handlers"
        / "permission.py"
    ).read_text(encoding="utf-8")

    assert "permission as account_permission_handler" in service
    assert "def _account_permission_dependencies(" in service
    assert "account_permission_handler.handle_account_permission_query(" in service
    assert "account_permission_handler.submit_account_permission_apply(" in service
    for marker in [
        "class AccountPermissionDependencies",
        "async def handle_account_permission_query(",
        "async def submit_account_permission_apply(",
        "async def patch_account_permission_context(",
        "workflow.account.permission.query.completed",
        "workflow.account.permission.apply.completed",
    ]:
        assert marker in handler
    for marker in [
        "workflow.account.permission.query.completed",
        "workflow.account.permission.apply.completed",
        "async def _patch_account_permission_context(",
        "permission_apply.change_id(payload)",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_part_status_query_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "part_status"
        / "adapters"
        / "query_intent.py"
    ).read_text(encoding="utf-8")

    assert "query_intent as part_status_query_intent" not in service
    assert "query_intent as part_status_query_intent" in routing_dependencies
    assert "part_status_query_intent.fallback_skill_route(" not in service
    assert "part_status_query_intent.fallback_skill_route(" in routing_dependencies
    assert "def _fallback_part_status_skill_route(" not in service
    for marker in [
        "def _part_status_query_requested(",
        "def _part_status_payload_from_context(",
        "def _extract_part_status_mold_no(",
        "def _extract_part_status_part_no(",
        "def _part_status_incomplete_code_parts(",
        "def _is_complete_part_no(",
        "def _extract_incomplete_part_no(",
        "def _part_status_missing_message(",
    ]:
        assert marker not in service
    for marker in [
        "PART_STATUS_MOLD_CODE_RE =",
        "PART_STATUS_EXPLICIT_PART_RE =",
        "PART_STATUS_QUERY_KEYWORDS =",
        "PART_STATUS_PART_CODE_EXCLUSIONS =",
        "INCOMPLETE_PART_CODE_RE =",
        "def extract_part_candidates(",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def fallback_route(",
        "def fallback_skill_route(",
        "def query_requested(",
        "def payload_from_context(",
        "def incomplete_code_parts(",
        "def extract_incomplete_part_no(",
    ]:
        assert marker in adapter


def test_agent_service_part_status_query_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "part_status"
        / "adapters"
        / "query_presentation.py"
    ).read_text(encoding="utf-8")

    assert "query_presentation as part_status_query_presentation" not in service
    for marker in [
        "查询零件状态需要先提供模具号和零件号",
        "零件状态查询失败",
        "未查询到状态来源",
        "零件名称：",
        "总数量：",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def incomplete_code_message(",
        "def missing_message(",
        "def query_message(",
        "def quantity_text(",
    ]:
        assert marker in adapter
    for marker in [
        "def _part_status_query_message(",
        "def _part_status_quantity_text(",
    ]:
        assert marker not in service


def test_agent_service_part_status_conversation_query_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "part_status"
        / "handlers"
        / "conversation_query.py"
    ).read_text(encoding="utf-8")

    assert "conversation_query as part_status_conversation_query" in service
    assert "def _part_status_conversation_query_dependencies(" in service
    assert "part_status_conversation_query.handle_part_status_query(" in service
    for marker in [
        "class PartStatusConversationQueryDependencies",
        "async def handle_part_status_query(",
        "async def patch_part_status_query_context(",
        "workflow.part_status.query.started",
        "workflow.part_status.query.completed",
        "deps.run_query_skill",
        "识别到多个可能的零件号",
    ]:
        assert marker in handler
    for marker in [
        "workflow.part_status.query.started",
        "workflow.part_status.query.completed",
        "asyncio.to_thread(\n            run_part_status_query_skill",
        "识别到多个可能的零件号",
        "async def _patch_part_status_query_context(",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_tool_calls_use_routing_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    tool_calls = (BACKEND_APP / "agent" / "routing" / "tool_calls.py").read_text(
        encoding="utf-8"
    )

    assert "from backend.app.agent.routing import tool_calls as skill_tool_calls" not in service
    assert "from backend.app.agent.routing import tool_calls as skill_tool_calls" in routing_dependencies
    assert "decision_from_tool_calls=skill_tool_calls.decision_from_tool_calls" not in service
    assert "decision_from_tool_calls=skill_tool_calls.decision_from_tool_calls" in routing_dependencies
    assert "def _decision_from_tool_calls(" not in service
    for marker in [
        'if name == "warehouse_query"',
        'if name == "scheduling_query"',
        'if name == "part_status_query"',
        'if name == "account_permission_query"',
        "outsource_action_payloads.tool_action_request(arguments)",
        "account_permission_payloads.query_payload(arguments, content)",
        "json.loads(arguments)",
    ]:
        assert marker not in service
        assert marker in tool_calls
    assert "skill_tool_calls.parse_tool_arguments(arguments)" not in service
    for marker in [
        "class SkillToolCallDecision",
        "def decision_from_tool_calls(",
        "def parse_tool_arguments(",
        "warehouse_query_routing.tool_call_route(arguments, content)",
    ]:
        assert marker in tool_calls
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in tool_calls


def test_agent_service_chat_runtime_uses_helper_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    chat_runtime = (BACKEND_APP / "agent" / "chat_runtime.py").read_text(encoding="utf-8")

    assert "from backend.app.agent import chat_runtime, role_runtime, session_runtime" in service
    assert "chat_runtime.chat_with_llm(" in service
    for marker in [
        "LLMRequest(",
        "llm.stream_complete(",
        "message.assistant.metrics",
        "message.assistant.reasoning_delta",
        "LLM 调用失败",
        "def chat_with_llm(",
    ]:
        assert marker not in service
        assert marker in chat_runtime
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "AgentService(",
        "ProcurementOrderService(",
    ]:
        assert forbidden not in chat_runtime


def test_agent_service_active_role_runtime_uses_helper_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    role_runtime = (BACKEND_APP / "agent" / "role_runtime.py").read_text(encoding="utf-8")

    assert "from backend.app.agent import chat_runtime, role_runtime, session_runtime" in service
    assert "role_runtime.ensure_explicit_active_role(" in service
    assert "role_runtime.system_prompt(" in service
    assert "role_runtime.can_run_scheduling_action(" in service
    assert "role_capability(" not in service
    for marker in [
        "build_agent_system_prompt(",
        "resolve_active_role_profile(",
        "active_role_key_from_state(",
        "role_state_payload(",
        "role_profile_payload(",
        "def can_run_scheduling_action(",
    ]:
        assert marker not in service
        assert marker in role_runtime


def test_agent_service_attachment_resolution_uses_helper_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    attachment_runtime = (BACKEND_APP / "agent" / "attachments.py").read_text(
        encoding="utf-8"
    )

    assert "from backend.app.agent import attachments as attachment_runtime" in service
    assert "attachment_runtime.resolve_attachment_path(" in service
    for marker in [
        '"uploaded_files"',
        "Path.cwd()",
        "def path_candidates(",
        "def path_from_uploaded_files(",
    ]:
        assert marker not in service
        assert marker in attachment_runtime


def test_agent_service_skill_routing_uses_router_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    router = (BACKEND_APP / "agent" / "routing" / "skill_router.py").read_text(
        encoding="utf-8"
    )

    assert "skill_router" in service
    assert "routing_dependencies.skill_router_dependencies(" in service
    assert "routing_dependencies.skill_execution_dependencies(" in service
    assert "routing_dependencies.message_preflight_dependencies(" in service
    assert "def _skill_router_dependencies(" in service
    assert "skill_router.route_skill_with_llm(" in service
    assert "skill_router.fallback_skill_route(" in service
    assert "skill_router.role_scoped_preflight_route(" in service
    route_block = service.split("async def _route_skill_with_llm(", 1)[1].split(
        "async def resume_procurement_with_receive_sites(",
        1,
    )[0]
    fallback_block = service.split("def _fallback_skill_route(", 1)[1].split(
        "def _role_scoped_preflight_route(",
        1,
    )[0]
    preflight_block = service.split("def _role_scoped_preflight_route(", 1)[1].split(
        "def _can_run_scheduling_action(",
        1,
    )[0]
    for marker in [
        "workflow.skill.routing.started",
        "workflow.skill.routing.completed",
        "available_skill_tools(active_role_key)",
        "build_skill_router_system_prompt(active_role_key)",
        "LLMRequest(",
        "response = await deps.llm.complete(request, trace_id=trace_id)",
        "role_profile_for_key(active_role_key or \"\")",
    ]:
        assert marker not in route_block
        assert marker in router
    for marker in [
        "warehouse_context_decision =",
        "account_permission_decision =",
        "outsource_route =",
        "if deps.fallback_has_procurement_query_intent(content):",
        "def fallback_skill_route(",
        "def role_scoped_preflight_route(",
        "can_use_warehouse_query(",
        "deps.production_planner_should_query_scheduling(content)",
    ]:
        assert marker not in fallback_block
        assert marker not in preflight_block
        assert marker in router
    for marker in [
        "class SkillRouterDependencies",
        "async def route_skill_with_llm(",
        "def fallback_skill_route(",
        "def role_scoped_preflight_route(",
        "async def _publish_completed(",
        "decision = deps.decision_from_tool_calls(response.tool_calls, content)",
    ]:
        assert marker in router
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in router
        assert forbidden not in routing_dependencies
    for marker in [
        "class RoutingDependencyContext",
        "def skill_router_dependencies(",
        "def skill_execution_dependencies(",
        "def message_preflight_dependencies(",
        "decision_factory=SkillRoutingDecision",
        "route_outsource_manager_message",
        "is_outsource_query_repeat_request",
        "skill_tool_calls.decision_from_tool_calls",
    ]:
        assert marker in routing_dependencies


def test_agent_service_warehouse_query_access_uses_role_runtime() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    role_runtime = (BACKEND_APP / "agent" / "role_runtime.py").read_text(encoding="utf-8")

    service_gate = service[
        service.index("def _can_use_warehouse_query(") : service.index(
            "def _resolve_procurement_attachment("
        )
    ]
    assert "role_runtime.can_use_warehouse_query(" in service_gate
    assert "WAREHOUSE_QUERY_ROLE_KEYS" not in service
    assert "WAREHOUSE_ROLE_KEYS" not in service

    for marker in [
        "WAREHOUSE_ROLE_KEYS =",
        "WAREHOUSE_QUERY_ROLE_KEYS =",
        "role_capability(active_role_profile, \"warehouseQuery\", False)",
        "normalized_actor in WAREHOUSE_QUERY_ROLE_KEYS",
    ]:
        assert marker in role_runtime


def test_agent_service_skill_execution_uses_routing_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    executor = (BACKEND_APP / "agent" / "routing" / "skill_execution.py").read_text(
        encoding="utf-8"
    )
    procurement_executor = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "skill_execution.py"
    ).read_text(encoding="utf-8")
    outsource_executor = (
        BACKEND_APP / "modules" / "outsource" / "handlers" / "skill_execution.py"
    ).read_text(encoding="utf-8")
    scheduling_executor = (
        BACKEND_APP / "modules" / "scheduling" / "handlers" / "skill_execution.py"
    ).read_text(encoding="utf-8")
    warehouse_executor = (
        BACKEND_APP / "modules" / "warehouse" / "handlers" / "skill_execution.py"
    ).read_text(encoding="utf-8")

    assert "skill_execution" in service
    assert "def _skill_execution_dependencies(" in service
    assert "skill_execution.execute_skill_decision(" in service
    handle_block = service.split("async def handle_message(", 1)[1].split(
        "def _procurement_workflow_runtime_dependencies(",
        1,
    )[0]
    for marker in [
        "permission.denied.warehouse_query",
        "permission.denied.outsource_query",
        "permission.denied.scheduling_query",
        "permission.denied.procurement_query",
        "workflow.procurement.unavailable",
        "CAPABILITY_PROCUREMENT_QUERY",
        'skill_decision.skill_name == "procurement_query"',
        'skill_decision.skill_name == "scheduling_query"',
        "skill_decision.skill_name.startswith(\"outsource_action.\")",
    ]:
        assert marker not in handle_block
        assert marker not in executor
    assert "permission.denied.role_skill" in executor
    assert "CAPABILITY_PROCUREMENT_QUERY" in procurement_executor
    assert "permission.denied.procurement_query" in procurement_executor
    assert "workflow.procurement.unavailable" in procurement_executor
    assert "permission.denied.outsource_query" in outsource_executor
    assert 'skill_decision.skill_name == "scheduling_query"' in scheduling_executor
    assert "permission.denied.scheduling_query" in scheduling_executor
    assert "permission.denied.warehouse_query" in warehouse_executor
    for marker in [
        "class SkillExecutionDependencies",
        "async def execute_skill_decision(",
        "part_status_skill_execution.execute_skill_decision",
        "account_skill_execution.execute_skill_decision",
        "warehouse_skill_execution.execute_skill_decision",
        "outsource_skill_execution.execute_skill_decision",
        "scheduling_skill_execution.execute_skill_decision",
        "procurement_skill_execution.execute_skill_decision",
    ]:
        assert marker in executor
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in executor
        assert forbidden not in procurement_executor
        assert forbidden not in outsource_executor
        assert forbidden not in scheduling_executor
        assert forbidden not in warehouse_executor


def test_agent_service_message_preflight_uses_routing_module() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    preflight = (BACKEND_APP / "agent" / "routing" / "message_preflight.py").read_text(
        encoding="utf-8"
    )

    assert "from backend.app.agent.routing import message_preflight" in service
    assert "def _message_preflight_dependencies(" in service
    assert "message_preflight.resolve_role_preflight(" in service
    handle_block = service.split("async def handle_message(", 1)[1].split(
        "def _procurement_workflow_runtime_dependencies(",
        1,
    )[0]
    for marker in [
        'active_role_key == "production_planner"',
        'active_role_key == "outsource_manager"',
        "outsource.action.missing_intent",
        "scheduling.domain_only",
        "route_outsource_manager_message(",
    ]:
        assert marker not in handle_block
        assert marker in preflight
    for marker in [
        "scheduling_should_write=dom",
        "scheduling_should_continue=dom",
        "deps.scheduling_should_write(clean_content)",
        "deps.scheduling_should_continue(",
    ]:
        assert marker not in handle_block
    for marker in [
        "deps.scheduling_should_write(clean_content)",
        "deps.scheduling_should_continue(",
    ]:
        assert marker in preflight
    for marker in [
        "class MessagePreflightDependencies",
        "class MessagePreflightResult",
        "async def resolve_role_preflight(",
        "async def _resolve_production_planner_preflight(",
        "async def _resolve_outsource_manager_preflight(",
    ]:
        assert marker in preflight
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in preflight


def test_agent_service_warehouse_query_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "warehouse"
        / "adapters"
        / "query_presentation.py"
    ).read_text(encoding="utf-8")

    assert "warehouse_query_presentation" in service
    assert 5 <= service.count("warehouse_query_presentation.") <= 7
    for marker in [
        "当前可查询仓库：",
        "warehouse.inventory.query",
        "warehouse.query.select_warehouse",
        "查看该仓库下的零件明细",
        "识别到{field_text}可能不完整",
        "没有匹配到你选择的仓库。",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def incomplete_code_message(",
        "def warehouse_selection_invalid_message(",
        "def warehouse_result_matches(",
        "def warehouse_query_message(",
        "def warehouse_query_ui_actions(",
        "def warehouse_query_widgets(",
        "def warehouse_matched_warehouses_interaction(",
    ]:
        assert marker in adapter
    for marker in [
        "def _warehouse_query_message(",
        "def _warehouse_query_widgets(",
        "def _warehouse_matched_warehouses_interaction(",
    ]:
        assert marker not in service


def test_agent_service_warehouse_query_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "warehouse"
        / "adapters"
        / "query_intent.py"
    ).read_text(encoding="utf-8")

    assert "query_intent as warehouse_query_intent" in service
    assert "query_intent as warehouse_query_intent" in routing_dependencies
    assert (service + routing_dependencies).count("warehouse_query_intent.") >= 8
    for marker in [
        "def _warehouse_context(",
        "def _warehouse_result_matches(",
        "def _warehouse_from_context_selection(",
        "def _warehouse_selection_index(",
        "def _looks_like_warehouse_selection_attempt(",
        "def _extract_warehouse_name(",
        "def _normalize_warehouse_name(",
        "def _extract_warehouse_mold_no(",
        "def _is_bare_warehouse_mold_no(",
        "def _warehouse_generic_mold_list_requested(",
        "def _extract_warehouse_item_code(",
        "def _warehouse_incomplete_code_parts(",
        "def _is_complete_mold_no(",
        "def _extract_incomplete_mold_no(",
        "def _incomplete_code_message(",
        "def _warehouse_selection_invalid_message(",
    ]:
        assert marker not in service
    for marker in [
        '"材料库": "物料库"',
        "WAREHOUSE_LIST_KEYWORDS =",
        "WAREHOUSE_ITEM_CODE_RE =",
        "WAREHOUSE_CONTEXT_MOLD_REFERENCES =",
        "COMPLETE_MOLD_CODE_RE =",
        "INCOMPLETE_MOLD_CODE_RE =",
        "ordinal_map =",
        "def warehouse_incomplete_code_parts(",
        "def extract_incomplete_mold_no(",
        "def extract_warehouse_name(",
        "def warehouse_from_context_selection(",
        "def looks_like_warehouse_selection_attempt(",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def is_warehouse_list_question(",
        "def extract_warehouse_mold_no(",
        "def warehouse_generic_mold_list_requested(",
        "def extract_warehouse_item_code(",
        "def warehouse_location_query_requested(",
        "def mentions_previous_mold(",
        "def warehouse_selection_index(",
    ]:
        assert marker in adapter


def test_agent_service_warehouse_query_routing_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    tool_calls = (BACKEND_APP / "agent" / "routing" / "tool_calls.py").read_text(
        encoding="utf-8"
    )
    adapter = (
        BACKEND_APP
        / "modules"
        / "warehouse"
        / "adapters"
        / "query_routing.py"
    ).read_text(encoding="utf-8")

    assert "query_routing as warehouse_query_routing" in service
    assert "query_routing as warehouse_query_routing" in routing_dependencies
    assert "warehouse_query_routing.tool_call_route(arguments, content)" in tool_calls
    assert "warehouse_query_routing.fallback_skill_route(" not in service
    assert "warehouse_query_routing.fallback_skill_route(" in routing_dependencies
    assert "warehouse_query_routing.decision_from_context_skill(" in service
    for marker in [
        "def _warehouse_route_decision(",
        "def _fallback_warehouse_skill_route(",
        "def _warehouse_decision_from_context(",
    ]:
        assert marker not in service
    for marker in [
        "pending.get(\"type\") == \"warehouse_for_mold\"",
        "payload={\"intent\": \"selection_invalid\", \"moldNo\": context_mold_no}",
        "context_mold_no =",
        "selected_warehouse =",
        "payload={\"intent\": \"list_parts\", \"warehouseName\": warehouse_name",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "class WarehouseRouteDecision",
        "def tool_call_route(",
        "def fallback_route(",
        "def decision_from_context(",
        "def route_decision(",
        "def fallback_skill_route(",
        "def decision_from_context_skill(",
        "def warehouse_context(",
    ]:
        assert marker in adapter
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "SkillRoutingDecision",
        "ProcurementOrderService(",
    ]:
        assert forbidden not in adapter


def test_agent_service_warehouse_conversation_query_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "warehouse"
        / "handlers"
        / "conversation_query.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "warehouse"
        / "adapters"
        / "query_intent.py"
    ).read_text(encoding="utf-8")

    assert "conversation_query as warehouse_conversation_query" in service
    assert "warehouse_conversation_query.handle_warehouse_query(" in service
    assert "def _warehouse_conversation_query_dependencies(" in service
    assert "def warehouse_list_result(" in adapter
    for marker in [
        "workflow.warehouse.query.started",
        "workflow.warehouse.query.completed",
        "warehouse_query_intent.warehouse_list_result(content)",
        "intent == \"selection_invalid\"",
        "warehouse_query_presentation.warehouse_selection_invalid_message(",
        "async def warehouse_query_response(",
        "async def patch_warehouse_query_context(",
        "查询{warehouse_name or '该仓库'}零件信息需要提供模具号。",
    ]:
        assert marker in handler
    for marker in [
        "workflow.warehouse.query.started",
        "workflow.warehouse.query.completed",
        "warehouse_list_result(clean_content)",
        "async def _warehouse_query_response(",
        "async def _patch_warehouse_query_context(",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_outsource_query_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "query.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "adapters"
        / "query_presentation.py"
    ).read_text(encoding="utf-8")

    assert "query_presentation as outsource_query_presentation" not in service
    assert "from backend.app.modules.outsource.adapters import query_presentation" in handler
    assert handler.count("query_presentation.") >= 6
    for marker in [
        "详情已整理到下方委外卡片",
        "加工方#{index + 1}",
        "outsource.management.query",
        "委外异常已上报，请到 ERP 委外管理查看处理进度。",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def outsource_query_message(",
        "def outsource_followup_message(",
        "def outsource_exception_message(",
        "def outsource_query_ui_actions(",
        "def outsource_query_widgets(",
        "def outsource_widget_section(",
    ]:
        assert marker in adapter
    for marker in [
        "def outsource_action_message(",
        "def outsource_action_ui_actions(",
        "项目已决策，可向加工商发送询价",
    ]:
        assert marker not in adapter


def test_agent_service_outsource_action_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "adapters"
        / "action_presentation.py"
    ).read_text(encoding="utf-8")

    assert "action_presentation as outsource_action_presentation" not in service
    assert "from backend.app.modules.outsource.adapters import action_presentation" in handler
    assert "action_presentation.outsource_action_message(result)" in handler
    assert "action_presentation.outsource_action_ui_actions(result)" in handler
    for marker in [
        "def outsource_action_message(",
        "def outsource_action_ui_actions(",
        "项目已决策，可向加工商发送询价",
        "/outsource/material-ship",
        "委外操作未成功，请检查项目号/模具号和动作意图后重试。",
    ]:
        assert marker not in service
        assert marker in adapter


def test_agent_service_outsource_action_flow_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")

    assert "actions as outsource_action_handler" in service
    assert "def _outsource_action_dependencies(" in service
    assert "outsource_action_handler.run_outsource_action(" in service
    for marker in [
        "class OutsourceActionDependencies",
        "async def run_outsource_action(",
        "workflow.outsource.action.started",
        "workflow.outsource.action.completed",
        "委外写操作必须使用 ERP 当前登录 token",
        "尚未配置 ERP 地址，不能执行委外写操作。",
        "deps.run_action_sequence",
        "deps.run_action_skill",
    ]:
        assert marker in handler
    for marker in [
        "workflow.outsource.action.started",
        "workflow.outsource.action.completed",
        "委外写操作必须使用 ERP 当前登录 token",
        "尚未配置 ERP 地址，不能执行委外写操作。",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_outsource_query_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "query.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "adapters"
        / "query_intent.py"
    ).read_text(encoding="utf-8")

    assert "query_intent as outsource_query_intent" not in service
    assert "query_intent as outsource_query_intent" in routing_dependencies
    assert routing_dependencies.count("outsource_query_intent.") >= 5
    assert "def _extract_outsource_query(" not in service
    assert "def _should_rerun_outsource_query(" not in service
    assert "def _resolve_outsource_repeat_question(" not in service
    assert "def _last_user_outsource_query(" not in service
    assert "outsource_query_intent.should_rerun_outsource_query_for_snapshot(" not in service
    assert "outsource_query_intent.should_rerun_outsource_query_for_snapshot(" in routing_dependencies
    assert "outsource_query_intent.resolve_outsource_repeat_question_for_snapshot(" not in service
    assert "outsource_query_intent.resolve_outsource_repeat_question_for_snapshot(" in routing_dependencies
    assert "query_intent.outsource_query_context_patch(content, result)" in handler
    assert "query_intent.extract_outsource_query(content)" in handler
    for marker in [
        "OUTSOURCE_QUERY_ACTION_KEYWORDS",
        "OUTSOURCE_QUERY_OBJECT_KEYWORDS",
        "OUTSOURCE_QUERY_STOPWORDS",
        "classify_outsource_l1(text) == \"query\"",
    ]:
        assert marker not in service
    for marker in [
        "OUTSOURCE_QUERY_ACTION_KEYWORDS",
        "OUTSOURCE_QUERY_OBJECT_KEYWORDS",
        "OUTSOURCE_QUERY_STOPWORDS",
        "def fallback_has_outsource_query_intent(",
        "def extract_outsource_query(",
        "def outsource_query_context_patch(",
        "def should_rerun_outsource_query(",
        "def should_rerun_outsource_query_for_snapshot(",
        "def resolve_outsource_repeat_question(",
        "def resolve_outsource_repeat_question_for_snapshot(",
        "def last_user_outsource_query(",
        "def last_user_outsource_query_for_snapshot(",
    ]:
        assert marker in adapter


def test_agent_service_outsource_query_flow_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "query.py"
    ).read_text(encoding="utf-8")

    assert "query as outsource_query_handler" in service
    assert "def _outsource_query_dependencies(" in service
    for marker in [
        "outsource_query_handler.query_outsource_status(",
        "outsource_query_handler.run_outsource_followup(",
        "outsource_query_handler.run_outsource_exception(",
    ]:
        assert marker in service
    for marker in [
        "class OutsourceQueryDependencies",
        "async def query_outsource_status(",
        "async def run_outsource_followup(",
        "async def run_outsource_exception(",
        "workflow.outsource.query.started",
        "workflow.outsource.query.completed",
        "workflow.outsource.followup.started",
        "workflow.outsource.followup.completed",
        "workflow.outsource.exception.started",
        "workflow.outsource.exception.completed",
    ]:
        assert marker in handler
    for marker in [
        "workflow.outsource.query.started",
        "workflow.outsource.query.completed",
        "workflow.outsource.followup.started",
        "workflow.outsource.followup.completed",
        "workflow.outsource.exception.started",
        "workflow.outsource.exception.completed",
        "def _outsource_query_context_patch(",
        "self._outsource_query_widgets(result)",
        "self._outsource_exception_message(result",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_outsource_action_payloads_are_owned_by_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    tool_calls = (BACKEND_APP / "agent" / "routing" / "tool_calls.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "outsource"
        / "adapters"
        / "action_payloads.py"
    ).read_text(encoding="utf-8")
    skill = (BACKEND_APP / "agent" / "skills" / "outsource_actions.py").read_text(
        encoding="utf-8"
    )
    router = (BACKEND_APP / "agent" / "skills" / "outsource_l1_router.py").read_text(
        encoding="utf-8"
    )
    preflight = (BACKEND_APP / "agent" / "routing" / "message_preflight.py").read_text(
        encoding="utf-8"
    )

    assert "action_payloads as outsource_action_payloads" not in service
    assert "action_payloads as outsource_action_payloads" in routing_dependencies
    assert "extract_outsource_project_no=outsource_action_payloads.extract_project_no" not in service
    assert "extract_outsource_project_no=outsource_action_payloads.extract_project_no" in routing_dependencies
    assert "deps.extract_outsource_project_no(clean_content)" in preflight
    assert "outsource_action_payloads.tool_action_request(arguments)" in tool_calls
    assert "action_payloads.sequence_actions(payload)" in handler
    assert "from backend.app.modules.outsource.adapters import action_payloads" in skill
    assert "from backend.app.modules.outsource.adapters.action_payloads import" in router
    for marker in [
        "DECISION_KEYWORDS",
        "INQUIRY_KEYWORDS",
        "AWARD_KEYWORDS",
        "MATERIAL_SHIP_KEYWORDS",
        "PRODUCT_RECEIPT_KEYWORDS",
        "def available_outsource_action_specs(",
        "def infer_outsource_actions(",
        "def looks_like_outsource_write_action(",
        "def extract_project_no(",
        "def extract_supplier_ids(",
        "def build_outsource_action_payload(",
        "def tool_action_request(",
        "def sequence_actions(",
        "def extract_supplier_name_hint(",
    ]:
        assert marker in adapter
    outsource_action_block = tool_calls.split('if name == "outsource_action":', 1)[1].split(
        'if name == "scheduling_query":',
        1,
    )[0]
    sequence_block = handler.split('if skill_name == "sequence":', 1)[1].split(
        "else:",
        1,
    )[0]
    for marker in [
        'arguments.get("skillName") or arguments.get("skill_name")',
    ]:
        assert marker not in outsource_action_block
    for marker in [
        '[str(item) for item in actions] if isinstance(actions, list) else []',
    ]:
        assert marker not in sequence_block
    for marker in [
        "def infer_outsource_actions(",
        "def looks_like_outsource_write_action(",
        "def build_outsource_action_payload(",
        "def _extract_supplier_name_hint(",
        "from datetime import date, timedelta",
        "from backend.app.agent.skills.outsource_query import _extract_mold_no",
    ]:
        assert marker not in skill


def test_agent_service_scheduling_query_intent_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "query_intent.py"
    ).read_text(encoding="utf-8")

    assert "query_intent as scheduling_query_intent" in service
    assert "query_intent as scheduling_query_intent" in routing_dependencies
    assert (service + routing_dependencies).count("scheduling_query_intent.") >= 4
    assert "def _fallback_has_scheduling_query_intent(" not in service
    assert "def _infer_scheduling_query_intent(" not in service
    for marker in [
        "route adjustment",
        "preplan result",
        "负载最高",
        "哪些工序建议委外",
        "SCHEDULING_WRITE_KEYWORDS =",
        "SCHEDULING_TEXT_CONFIRM_KEYWORDS =",
        "SCHEDULING_PREPLAN_SESSION_RE =",
        "PRODUCTION_PLANNER_SMALLTALK =",
        "PP[A-Za-z0-9_.-]{4,}",
        "def extract_scheduling_part_no(",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def fallback_has_scheduling_query_intent(",
        "def looks_like_scheduling_preplan_request(",
        "def infer_scheduling_query_intent(",
        "def production_planner_should_query_scheduling(",
        "def production_planner_should_write_scheduling(",
        "def production_planner_should_continue_scheduling(",
        "def scheduling_filters_from_text(",
        "def is_scheduling_text_confirmation(",
        "def scheduling_text_mentions_exception_action(",
    ]:
        assert marker in adapter


def test_agent_service_scheduling_query_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "query.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "query_presentation.py"
    ).read_text(encoding="utf-8")

    assert "query_presentation as scheduling_query_presentation" not in service
    assert "scheduling_query_presentation." not in service
    assert "from backend.app.modules.scheduling.adapters import query_presentation" in handler
    assert handler.count("query_presentation.") >= 4
    for marker in [
        "def _repair_common_mojibake(",
        "def _looks_like_mojibake(",
        "def _mojibake_score(",
        'risk_summary = result.get("riskSummary")',
        "for row in outsource_suggestions[:20]",
        "for row in suggestions[:20]",
    ]:
        assert marker not in service
    for marker in [
        "def scheduling_preplan_summary_message(",
        "def scheduling_query_message(",
        "def scheduling_query_ui_actions(",
        "def scheduling_query_interaction(",
        "def scheduling_query_widgets(",
        "def scheduling_preplan_widget(",
        "def scheduling_outsource_suggestion_widget(",
        "def scheduling_preplan_task_row(",
        "def scheduling_preplan_risk_row(",
        "def scheduling_preplan_outsource_row(",
        "def scheduling_query_columns(",
        "def scheduling_query_row(",
        "def translate_status(",
    ]:
        assert marker in adapter


def test_agent_service_scheduling_query_flow_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "query.py"
    ).read_text(encoding="utf-8")

    assert "query as scheduling_query_handler" in service
    assert "def _scheduling_query_dependencies(" in service
    assert "scheduling_query_handler.query_scheduling_status(" in service
    for marker in [
        "class SchedulingQueryDependencies",
        "async def query_scheduling_status(",
        "query_intent.scheduling_filters_from_text(content, context=context)",
        "query_intent.scheduling_part_item(mold, part)",
        "query_intent.SCHEDULING_ORDER_CODE_RE.search(content)",
        "def scheduling_filters_from_state(",
        "def scheduling_query_context_patch(",
        "def scheduling_context_from_result_filters(",
        "workflow.scheduling.query.started",
        "workflow.scheduling.query.completed",
        "要查模具 {mold} 的未排产工序，还需要零件号。",
        "scheduling_preplan",
    ]:
        assert marker in handler
    for marker in [
        "workflow.scheduling.query.started",
        "workflow.scheduling.query.completed",
        "def _scheduling_filters_from_state(",
        "def _scheduling_query_context_patch(",
        "def _scheduling_context_from_result_filters(",
        "self._scheduling_query_widgets(result)",
        "self._scheduling_query_message(result",
        "scheduling_filters_from_text=self._scheduling_filters_from_text",
        "scheduling_part_item=self._scheduling_part_item",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_scheduling_action_payloads_use_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    routing_dependencies = (
        BACKEND_APP / "agent" / "routing" / "dependencies.py"
    ).read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "action_payloads.py"
    ).read_text(encoding="utf-8")
    skill = (BACKEND_APP / "agent" / "skills" / "scheduling_action.py").read_text(
        encoding="utf-8"
    )

    assert "action_payloads as scheduling_action_payloads" not in service
    assert "action_payloads as scheduling_action_payloads" in routing_dependencies
    assert service.count("scheduling_action_payloads.") == 0
    assert routing_dependencies.count("scheduling_action_payloads.") <= 2
    assert "SUPPORTED_ACTIONS = action_payloads.SUPPORTED_ACTIONS" in skill
    assert "action_payloads.write_payload(payload)" in skill
    assert "action_payloads.action_values(payload)" in handler
    assert "action_payloads.confirmation_message(action, values)" in handler
    assert "action_payloads.confirmation_interaction(action_type, action, values)" in handler
    assert "action_payloads.action_skill_payload(values)" in handler
    for marker in [
        "ACTION_TYPE_TO_ACTION",
        "REQUIRED_GROUP_LABELS",
        "WRITE_CONTROL_FIELDS",
        "def values_with_context(",
        "def missing_action_scope(",
        "def ensure_idempotency_key(",
        "def confirmation_interaction(",
        "def request_summary(",
        "def write_payload(",
        "def action_skill_payload(",
        "def action_validation_errors(",
        "def parts_from_response(",
        "def order_names_from_response(",
        "def preferred_part(",
    ]:
        assert marker in adapter
    for marker in [
        '"scheduling.route_adjustment.apply": "apply_route_adjustment"',
        '"ganttItemId", "gantt_item_id", "taskId", "task_id", "operationId", "operation_id"',
        "确认后会提交到排产系统",
        '"idempotencyKey",',
    ]:
        assert marker not in service
        assert marker in adapter


def test_agent_service_scheduling_action_presentation_uses_adapter() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "action_presentation.py"
    ).read_text(encoding="utf-8")

    assert "action_presentation as scheduling_action_presentation" not in service
    assert "from backend.app.modules.scheduling.adapters import (" in handler
    assert "action_presentation," in handler
    assert handler.count("action_presentation.") >= 4
    for marker in [
        "批量正式排产结果",
        "委外写入结果",
        "紧急插单结果",
        "异常上报结果",
        "工艺调整应用结果",
        "甘特移动结果",
        "排产系统未返回明细行",
        "排产写操作失败，未确认写入成功。",
    ]:
        assert marker not in service
        assert marker in adapter
    for marker in [
        "def scheduling_action_message(",
        "def scheduling_action_ui_actions(",
        "def scheduling_action_widgets(",
        "def scheduling_action_result_widget(",
        "def scheduling_action_error_reason(",
        "def scheduling_action_result_row(",
    ]:
        assert marker in adapter


def test_agent_service_scheduling_action_flow_uses_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "actions.py"
    ).read_text(encoding="utf-8")
    runtime_context = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "runtime_context.py"
    ).read_text(encoding="utf-8")

    assert "actions as scheduling_action_handler" in service
    assert "def _scheduling_action_dependencies(" in service
    assert "scheduling_action_handler.handle_scheduling_action_interaction(" in service
    assert "scheduling_action_handler.scheduling_action_confirmation_from_text(" in service
    assert "scheduling_action_handler.run_scheduling_action_from_pending(" in service
    assert "scheduling_action_handler.scheduling_action_confirmation(" in service
    assert "scheduling_action_handler.run_confirmed_scheduling_action(" in service
    for marker in [
        "class SchedulingActionDependencies",
        "async def handle_scheduling_action_interaction(",
        "async def scheduling_action_confirmation_from_text(",
        "async def run_scheduling_action_from_pending(",
        "async def scheduling_action_confirmation(",
        "async def run_confirmed_scheduling_action(",
        "workflow.scheduling.action.confirmation_required",
        "workflow.scheduling.action.started",
        "workflow.scheduling.action.completed",
        "scheduling_pending_confirmation",
        "scheduling_last_action_result",
        "expiresAt",
        "runtime_context.scheduling_context(snapshot)",
        "runtime_context.scheduling_preplan(snapshot)",
        "query_intent.scheduling_text_mentions_exception_action(content)",
        "async def enrich_formal_action_values(",
        "action_payloads.parts_from_response(response)",
        "action_payloads.order_names_from_response(response)",
        "SchedulingApiClient",
        "deps.run_action_skill",
        "action_payloads.confirmation_message(action, values)",
        "action_payloads.confirmation_interaction(action_type, action, values)",
        "action_payloads.request_summary(values)",
        "action_payloads.action_skill_payload(values)",
    ]:
        assert marker in handler
    for marker in [
        "def scheduling_context(",
        '"scheduling_context"',
        "def scheduling_preplan(",
        '"scheduling_preplan"',
    ]:
        assert marker not in service
        assert marker in runtime_context
    for marker in [
        "workflow.scheduling.action.confirmation_required",
        "workflow.scheduling.action.started",
        "workflow.scheduling.action.completed",
        "scheduling_last_action_result",
        "action_payloads.confirmation_message(action, values)",
        "action_payloads.confirmation_interaction(action_type, action, values)",
        "self._scheduling_action_widgets(result)",
        "self._scheduling_action_message(result",
        "enrich_formal_action_values=self._scheduling_enrich_formal_action_values",
        "def _scheduling_enrich_formal_action_values(",
        "def _scheduling_fetch_order_parts(",
        "def _scheduling_parts_from_response(",
        "SchedulingApiClient",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_agent_service_scheduling_preplan_interactions_use_handler() -> None:
    service = (BACKEND_APP / "agent" / "service.py").read_text(encoding="utf-8")
    handler = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "handlers"
        / "preplan_interactions.py"
    ).read_text(encoding="utf-8")
    adapter = (
        BACKEND_APP
        / "modules"
        / "scheduling"
        / "adapters"
        / "action_payloads.py"
    ).read_text(encoding="utf-8")

    assert "preplan_interactions as scheduling_interaction_handler" in service
    assert "def _scheduling_interaction_dependencies(" in service
    assert "scheduling_interaction_handler.submit_scheduling_interaction(" in service
    for marker in [
        "class SchedulingInteractionDependencies",
        "async def submit_scheduling_interaction(",
        "scheduling.preplan.preview",
        "scheduling.outsource.select",
        "scheduling.preplan.view_outsource",
        "scheduling.outsource.confirmation_required",
        "scheduling.preplan.recalculate.pending",
        "action_handler.scheduling_action_confirmation(",
        "query_presentation.scheduling_outsource_suggestion_widget(",
        "action_payloads.preplan_preview_filters(payload)",
        "action_payloads.outsource_selection_confirmation_interaction(values)",
    ]:
        assert marker in handler
    for marker in [
        "def preplan_preview_filters(",
        "def outsource_supplier_filters(",
        "def outsource_selection_confirmation_values(",
        "def outsource_selection_confirmation_interaction(",
        "def preplan_outsource_select_interaction(",
        "def preplan_recalculate_interaction(",
    ]:
        assert marker in adapter
    for marker in [
        "decision=\"scheduling.preplan.view_outsource\"",
        "decision=\"scheduling.outsource.confirmation_required\"",
        "decision=\"scheduling.preplan.recalculate.pending\"",
        "scheduling-outsource-select:",
        "scheduling-preplan-recalculate:",
        "self._scheduling_outsource_suggestion_widget(",
    ]:
        assert marker not in service
    for forbidden in [
        "from backend.app.agent.service import AgentService",
        "ProcurementOrderService(",
        "async_session_factory",
    ]:
        assert forbidden not in handler


def test_procurement_workflow_payloads_and_state_are_split_from_workflow() -> None:
    workflow = (BACKEND_APP / "workflow" / "procurement" / "workflow.py").read_text(
        encoding="utf-8"
    )
    client = (BACKEND_APP / "workflow" / "procurement" / "client.py").read_text(
        encoding="utf-8"
    )
    client_transport = (
        BACKEND_APP / "workflow" / "procurement" / "client_transport.py"
    ).read_text(encoding="utf-8")
    client_design = (
        BACKEND_APP / "workflow" / "procurement" / "client_design_production.py"
    ).read_text(encoding="utf-8")
    client_purchase = (
        BACKEND_APP / "workflow" / "procurement" / "client_purchase_flow.py"
    ).read_text(encoding="utf-8")
    client_query = (
        BACKEND_APP / "workflow" / "procurement" / "client_query_context.py"
    ).read_text(encoding="utf-8")
    client_fulfillment = (
        BACKEND_APP / "workflow" / "procurement" / "client_fulfillment.py"
    ).read_text(encoding="utf-8")
    node_common = (
        BACKEND_APP / "workflow" / "procurement" / "nodes" / "common.py"
    ).read_text(encoding="utf-8")
    design_nodes = (
        BACKEND_APP / "workflow" / "procurement" / "nodes" / "design_import.py"
    ).read_text(encoding="utf-8")
    approval_split_nodes = (
        BACKEND_APP / "workflow" / "procurement" / "nodes" / "approval_split.py"
    ).read_text(encoding="utf-8")
    decision_nodes = (
        BACKEND_APP / "workflow" / "procurement" / "nodes" / "decision.py"
    ).read_text(encoding="utf-8")
    fulfillment_nodes = (
        BACKEND_APP / "workflow" / "procurement" / "nodes" / "fulfillment.py"
    ).read_text(encoding="utf-8")
    payloads = (BACKEND_APP / "workflow" / "procurement" / "payloads.py").read_text(
        encoding="utf-8"
    )
    state = (BACKEND_APP / "workflow" / "procurement" / "state.py").read_text(
        encoding="utf-8"
    )

    assert "from .nodes import" in workflow
    assert "from .state import" in workflow
    assert "from .payloads import" not in workflow
    assert "class ProcurementApiClient" not in workflow
    assert "ProcurementApiClient(" not in workflow
    assert "class ProcurementApiClient" in client
    assert "ProcurementApiError" in client
    assert "ProcurementHttpTransport" in client
    assert "def client_from_state(" in node_common
    assert "def list_split_requests(" not in client
    assert "def list_split_requests(" in client_purchase
    assert "import httpx" not in client
    assert "def _request(" not in client
    assert "import httpx" in client_transport
    assert "def _request(" in client_transport
    for endpoint_client in [
        client_design,
        client_purchase,
        client_query,
        client_fulfillment,
    ]:
        assert "import httpx" not in endpoint_client
        assert "def _request(" not in endpoint_client
    assert "class ProcurementWorkflowState" not in workflow
    assert "class ProcurementWorkflowState" in state
    for marker, owner in [
        ("def parse_design_file(", design_nodes),
        ("def confirm_import(", design_nodes),
        ("def approve_request(", approval_split_nodes),
        ("def confirm_split(", approval_split_nodes),
        ("def confirm_decisions_and_create_orders(", decision_nodes),
        ("def load_orders(", fulfillment_nodes),
        ("def confirm_inbounds(", fulfillment_nodes),
    ]:
        assert marker not in workflow
        assert marker in owner
    assert "def build_supplier_prompt_payload(" in payloads
    assert "def _inbound_payload(" in payloads

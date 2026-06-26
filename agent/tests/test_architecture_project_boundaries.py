from __future__ import annotations

import re
from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = AGENT_ROOT.parent
BACKEND_APP = AGENT_ROOT / "backend" / "app"
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"
DEVELOPER_DOCS = PROJECT_ROOT / "docs" / "开发者"
FRONTEND_REGISTRATION_MODULES = {
    "conversationInputRoutes",
    "conversationInteractions",
    "roleAttention",
    "sessionTimelineRenderers",
    "sidebarVisibility",
    "taskCards",
}
FRONTEND_NON_BUSINESS_MODULES = {"platform", *FRONTEND_REGISTRATION_MODULES}
BACKEND_REGISTRATION_FILES = [
    BACKEND_APP / "modules" / "role_queue" / "register_default_role_queue_providers.py",
    BACKEND_APP / "modules" / "sidebar_visibility" / "register_default_sidebar_visibility.py",
]


def test_developer_docs_are_indexed_and_cover_current_targets() -> None:
    required_files = [
        "README.md",
        "2026-06-18_最终目标与阶段验收路线.md",
        "2026-06-18_多人并行开发规则.md",
        "2026-06-18_大文件迁移与事件化协作计划.md",
        "2026-06-18_模块分工与Ownership.md",
        "2026-06-18_任务与Workflow开发模板.md",
    ]

    for file_name in required_files:
        assert (DEVELOPER_DOCS / file_name).exists(), file_name

    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    docs_rules = (PROJECT_ROOT / "docs" / "2026-06-18_文档结构与维护流程.md").read_text(
        encoding="utf-8"
    )
    roadmap = (DEVELOPER_DOCS / "2026-06-18_最终目标与阶段验收路线.md").read_text(
        encoding="utf-8"
    )
    ownership = (DEVELOPER_DOCS / "2026-06-18_模块分工与Ownership.md").read_text(
        encoding="utf-8"
    )

    assert "开发者/README.md" in docs_index
    assert "docs/开发者/" in docs_index
    assert "开发者/" in docs_rules
    assert "旧能力完整运行" in roadmap
    assert "多人员并行开发" in roadmap
    for marker in (
        "流程追踪 trace",
        "小蓝点预加载",
        "订单中心流程追踪挂载",
        "会话时间线 renderer registry",
        "侧边栏会话可见性扩展点",
        "输入路由 registry",
        "agent/frontend/src/platform/tasks/actions.ts",
        "历史业务直连 import 已冻结",
    ):
        assert marker in (DEVELOPER_DOCS / "README.md").read_text(encoding="utf-8")
    task_workflow_template = (
        DEVELOPER_DOCS / "2026-06-18_任务与Workflow开发模板.md"
    ).read_text(encoding="utf-8")
    migration_plan = (
        DEVELOPER_DOCS / "2026-06-18_大文件迁移与事件化协作计划.md"
    ).read_text(encoding="utf-8")
    for marker in (
        "Trace、提醒和会话入口",
        "modules/{domain}/.../roleAttention.ts",
        "modules/{domain}/conversationTimelineRenderers.tsx",
        "modules/{domain}/session/sidebarVisibility.ts",
        "modules/procurement/dependencies.py",
        "单个 step 写入 `agent_tasks` 失败",
        "新增 `ProcurementEventType`",
        "handler 模块导入或注册失败",
        "source id 常量",
        "registry 会归一 source id",
        "sidebar visibility 扩展",
        "timeline renderer 失败",
        "conversation interaction",
        "conversation input route resolver",
    ):
        assert marker in task_workflow_template
    assert "modules/procurement/dependencies.py" in migration_plan
    assert "get_external_order_workflow().create_external_procurement_order" in migration_plan
    assert "get_procurement_order_service().create_external_procurement_order" not in migration_plan
    for marker in (
        "订单中心流程追踪挂载",
        "session timeline renderer registry",
        "role attention",
        "conversation input route registry",
        "采购/设计当前同一维护边界",
        "业务 trace 状态映射",
    ):
        assert marker in ownership


def test_controlled_files_are_declared_in_developer_rules() -> None:
    rules = (DEVELOPER_DOCS / "2026-06-18_多人并行开发规则.md").read_text(
        encoding="utf-8"
    )

    controlled_files = [
        "agent/frontend/src/components/SessionConversation.tsx",
        "agent/frontend/src/components/OrderCenter.tsx",
        "agent/backend/app/agent/service.py",
        "agent/backend/app/services/procurement_orders.py",
        "agent/backend/app/services/buyer_procurement_tasks.py",
        "agent/backend/app/routers/procurement_orders.py",
        "agent/backend/app/routers/procurement_supplier_orders.py",
    ]
    for file_name in controlled_files:
        assert file_name in rules


def test_start_scripts_validate_agent_frontend_api_proxy_before_reuse() -> None:
    root_start = (PROJECT_ROOT / "start_all.ps1").read_text(encoding="utf-8")
    agent_toggle = (
        AGENT_ROOT / "scripts" / "startup" / "toggle_services.ps1"
    ).read_text(encoding="utf-8")
    api_probe = "/api/procurement-agent/sessions/role-queue/purchase_user"

    assert "Clear-AgentFrontendDevCache" in root_start
    assert "Wait-AgentFrontendDevAppHealthy" in root_start
    assert ".next\\dev" in root_start
    assert api_probe in root_start
    assert "Test-AgentFrontendDevAppHealthy -Port $CaiGouFrontendPort" in root_start

    assert "Clear-FrontendDevCache" in agent_toggle
    assert "Wait-FrontendHealthy" in agent_toggle
    assert ".next\\dev" in agent_toggle
    assert api_probe in agent_toggle
    assert "Test-FrontendHealthy $FrontendPort $FrontendBasePath" in agent_toggle


def test_order_center_shell_does_not_import_business_module_cards_directly() -> None:
    order_center = (FRONTEND_SRC / "components" / "OrderCenter.tsx").read_text(
        encoding="utf-8"
    )
    role_task_queue_panel = (
        FRONTEND_SRC / "components" / "RoleTaskQueuePanel.tsx"
    ).read_text(encoding="utf-8")

    direct_business_imports = [
        "@/modules/supplier/",
        "@/modules/warehouse/",
        "@/modules/approval/",
        "@/modules/outsource/",
        "@/modules/quality/",
    ]
    for import_path in direct_business_imports:
        assert import_path not in order_center
    assert "@/modules/procurement/trace/" in order_center
    assert "@/modules/procurement/taskCards/" not in order_center
    assert "@/modules/procurement/workbench/" not in order_center
    assert "@/modules/taskCards/registerDefaultTaskCards" not in order_center
    assert "@/modules/taskCards/registerDefaultTaskCards" in role_task_queue_panel


def test_business_task_cards_use_platform_task_actions() -> None:
    forbidden_action_markers = [
        "transitionAgentTask(",
        "transitionWorkflowStep(",
        "appendAgentTaskEvent(",
        "appendWorkflowEvent(",
    ]
    task_actions = (FRONTEND_SRC / "platform" / "tasks" / "actions.ts").read_text(
        encoding="utf-8"
    )

    for marker in forbidden_action_markers:
        assert marker in task_actions

    for source_file in (FRONTEND_SRC / "modules").glob("*/taskCards/*"):
        if source_file.suffix not in {".ts", ".tsx"}:
            continue
        content = source_file.read_text(encoding="utf-8")
        assert "@/platform/roleAttention" not in content, source_file
        assert not re.search(
            r"import\s+(?!type\b)[^;\n]+from\s+['\"]@/lib/api['\"]",
            content,
        ), source_file
        for marker in forbidden_action_markers:
            assert marker not in content, source_file


def test_frontend_agent_task_and_trace_api_are_split_from_legacy_api_client() -> None:
    legacy_api = (FRONTEND_SRC / "lib" / "api.ts").read_text(encoding="utf-8")
    transport = (FRONTEND_SRC / "lib" / "apiTransport.ts").read_text(encoding="utf-8")
    task_api = (FRONTEND_SRC / "platform" / "tasks" / "api.ts").read_text(
        encoding="utf-8"
    )
    trace_api = (
        FRONTEND_SRC / "modules" / "procurement" / "trace" / "api.ts"
    ).read_text(encoding="utf-8")
    task_actions = (FRONTEND_SRC / "platform" / "tasks" / "actions.ts").read_text(
        encoding="utf-8"
    )
    trace_card = (
        FRONTEND_SRC / "modules" / "procurement" / "trace" / "ProcurementTraceCard.tsx"
    ).read_text(encoding="utf-8")

    assert "export async function requestJson<" in transport
    assert "from \"@/lib/apiTransport\"" in task_api
    assert "from \"@/lib/apiTransport\"" in trace_api
    assert "export async function transitionAgentTask(" in task_api
    assert "export async function transitionWorkflowStep(" in task_api
    assert "export async function markProcurementTracesRead(" in trace_api
    assert "from \"@/platform/tasks/api\"" in task_actions
    assert "from \"@/modules/procurement/trace/api\"" in trace_card
    for marker in [
        "export async function transitionAgentTask(",
        "export async function transitionWorkflowStep(",
        "export async function markProcurementTracesRead(",
        "function agentTaskQuery(",
        "function procurementTraceQuery(",
    ]:
        assert marker not in legacy_api


def test_session_conversation_delegates_auxiliary_workflow_panels() -> None:
    session_conversation = (
        FRONTEND_SRC / "components" / "SessionConversation.tsx"
    ).read_text(encoding="utf-8")
    auxiliary_panels = (
        FRONTEND_SRC / "components" / "SessionConversationAuxiliaryPanels.tsx"
    ).read_text(encoding="utf-8")

    assert "@/components/SessionConversationAuxiliaryPanels" in session_conversation
    assert "SessionConversationAuxiliaryPanels" in session_conversation
    for marker in [
        "<MoldZipProgressTimelineCard",
        "<WorkOrderGenerationTimelineCard",
        "<GeneratedWorkOrderTimelineCard",
        "<ProcurementReceiveSiteConversationPanel",
        "<SupplierInquiryResponsePanel",
    ]:
        assert marker not in session_conversation
        assert marker in auxiliary_panels
    for marker in [
        "@/modules/procurement/receiveSite/ProcurementReceiveSiteConversationPanel",
        "@/modules/supplier/SupplierInquiryResponsePanel",
    ]:
        assert marker not in session_conversation
        assert marker in auxiliary_panels


def test_frontend_platform_layer_does_not_import_business_modules() -> None:
    platform_root = FRONTEND_SRC / "platform"
    forbidden_imports = [
        "@/modules/procurement/",
        "@/modules/supplier/",
        "@/modules/warehouse/",
        "@/modules/approval/",
        "@/modules/outsource/",
        "@/modules/quality/",
        "@/modules/scheduling/",
        "@/modules/production/",
        "@/modules/account/",
    ]

    for source_file in platform_root.rglob("*"):
        if source_file.suffix not in {".ts", ".tsx"}:
            continue
        content = source_file.read_text(encoding="utf-8")
        for marker in forbidden_imports:
            assert marker not in content, source_file


def test_frontend_business_modules_do_not_cross_import_each_other() -> None:
    modules_root = FRONTEND_SRC / "modules"
    business_modules = {
        path.name
        for path in modules_root.iterdir()
        if path.is_dir() and path.name not in FRONTEND_NON_BUSINESS_MODULES
    }
    import_pattern = re.compile(r"@/modules/([A-Za-z0-9_-]+)/")

    for module_dir in modules_root.iterdir():
        if not module_dir.is_dir() or module_dir.name in FRONTEND_NON_BUSINESS_MODULES:
            continue
        for source_file in module_dir.rglob("*"):
            if source_file.suffix not in {".ts", ".tsx"}:
                continue
            content = source_file.read_text(encoding="utf-8")
            imported_modules = set(import_pattern.findall(content))
            illegal_imports = sorted(
                item
                for item in imported_modules
                if item in business_modules and item != module_dir.name
            )
            assert illegal_imports == [], f"{source_file} imports {illegal_imports}"


def test_frontend_registration_modules_only_wire_registrars() -> None:
    registration_files = [
        FRONTEND_SRC
        / "modules"
        / "conversationInputRoutes"
        / "registerDefaultConversationInputRoutes.ts",
        FRONTEND_SRC
        / "modules"
        / "conversationInteractions"
        / "registerDefaultConversationInteractions.ts",
        FRONTEND_SRC / "modules" / "taskCards" / "registerDefaultTaskCards.ts",
        FRONTEND_SRC
        / "modules"
        / "roleAttention"
        / "registerDefaultRoleAttentionProviders.ts",
        FRONTEND_SRC
        / "modules"
        / "sessionTimelineRenderers"
        / "registerDefaultSessionTimelineRenderers.ts",
        FRONTEND_SRC
        / "modules"
        / "sidebarVisibility"
        / "registerDefaultSidebarSessionVisibility.ts",
    ]
    registration_helper = (
        FRONTEND_SRC / "modules" / "registration.ts"
    ).read_text(encoding="utf-8")
    named_import_pattern = re.compile(
        r'import\s+\{\s*(?P<names>[^}]+?)\s*\}\s+from\s+"(?P<source>[^"]+)"'
    )
    forbidden_markers = [
        "TaskCard }",
        "TraceCard }",
        "Panel }",
        "getProcurementTraceSummary",
        "taskCardRegistry",
        "roleAttentionRegistry",
        "sessionCardRegistry",
        "sessionTimelineRendererRegistry",
        "isProcurementSidebarSessionVisibleForRole",
        "sidebarSessionVisibilityExtensions",
        "accountPermissionInteractionValues",
        "procurementConversationInteractionRequest",
        "schedulingConversationInteractionRequest",
        "warehouseSelectionPrompt",
        "workOrderGenerationIntentMode",
        "schedulingViewIntent",
        "conversationInputRouteRegistry",
    ]

    for source_file in registration_files:
        content = source_file.read_text(encoding="utf-8")
        assert "registered = false" in content
        assert "registerDefaultModuleExtensions(" in content
        for marker in forbidden_markers:
            assert marker not in content, source_file
        for match in named_import_pattern.finditer(content):
            imported_names = [
                name.strip().split(" as ", 1)[0].strip()
                for name in match.group("names").split(",")
                if name.strip()
            ]
            if not match.group("source").startswith("@/modules/"):
                continue
            for imported_name in imported_names:
                assert imported_name.startswith("register"), (
                    f"{source_file} imports non-registrar {imported_name}"
                )
    assert "export function registerDefaultModuleExtensions(" in registration_helper
    assert "try {" in registration_helper
    assert "catch {" in registration_helper


def test_backend_registration_modules_only_wire_registrars() -> None:
    registration_helper = (BACKEND_APP / "modules" / "registration.py").read_text(
        encoding="utf-8"
    )
    named_import_pattern = re.compile(
        r"from\s+backend\.app\.modules\.[A-Za-z0-9_.]+\s+import\s+\((?P<names>[^)]+)\)"
        r"|from\s+backend\.app\.modules\.[A-Za-z0-9_.]+\s+import\s+(?P<single>[A-Za-z0-9_,\s]+)"
    )
    forbidden_markers = [
        "RoleQueueProvider(",
        "RoleQueueLoadContext(",
        "register_role_queue_provider(",
        "register_sidebar_conversation_kind_resolver(",
        "register_sidebar_session_visibility_extension(",
        "ProcurementTraceService",
        "get_procurement_trace",
        "getRoleQueueSummary",
    ]

    for source_file in BACKEND_REGISTRATION_FILES:
        content = source_file.read_text(encoding="utf-8")
        assert "_registered = False" in content
        assert "register_default_module_extensions(" in content
        for marker in forbidden_markers:
            assert marker not in content, source_file
        for match in named_import_pattern.finditer(content):
            imported_text = match.group("names") or match.group("single") or ""
            imported_names = [
                name.strip().split(" as ", 1)[0].strip()
                for name in imported_text.replace("\n", " ").split(",")
                if name.strip()
            ]
            for imported_name in imported_names:
                assert imported_name.startswith("register"), (
                    f"{source_file} imports non-registrar {imported_name}"
                )
    assert "def register_default_module_extensions(" in registration_helper
    assert "try:" in registration_helper
    assert "except Exception" in registration_helper


def test_backend_role_queue_entrypoint_uses_provider_registry() -> None:
    entrypoint = (BACKEND_APP / "routers" / "session_role_queue.py").read_text(
        encoding="utf-8"
    )
    registry = (BACKEND_APP / "platform" / "tasks" / "role_queue_registry.py").read_text(
        encoding="utf-8"
    )
    template = (DEVELOPER_DOCS / "2026-06-18_任务与Workflow开发模板.md").read_text(
        encoding="utf-8"
    )

    for marker in (
        "RoleQueueLoadContext(",
        "load_role_queue_summary(",
        "dependencies={",
        '"agent_tasks": agent_tasks',
    ):
        assert marker in entrypoint

    forbidden_entrypoint_markers = [
        "backend.app.modules.procurement",
        "backend.app.modules.approval",
        "RoleQueueProvider",
        "role_queue_registry,",
        "purchase_user_queue_items",
        "supplier_queue_items",
        "resident_state_queue_items",
        "RoleQueueTaskItem(",
    ]
    for marker in forbidden_entrypoint_markers:
        assert marker not in entrypoint

    for marker in (
        "except Exception",
        "role_queue_provider_failed",
        "provider.id",
        '"phase": "supports_role"',
    ):
        assert marker in registry

    for marker in (
        "后端 role queue provider 样板",
        "RoleQueueLoadContext.dependency()",
        "supports_role` 或 `load` 失败",
        "单个 provider 注册失败",
        "register_default_role_queue_providers.py",
        "session_role_queue.py",
    ):
        assert marker in template


def test_procurement_event_handler_registration_is_table_driven() -> None:
    registration = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "__init__.py"
    ).read_text(encoding="utf-8")

    for marker in (
        "DEFAULT_HANDLER_SPECS",
        "TRACE_HANDLER",
        "import_module(",
        "procurement_event_handler_registration_failed",
    ):
        assert marker in registration
    assert "from . import (" not in registration


def test_session_conversation_timeline_uses_domain_renderer_registry() -> None:
    timeline = (
        FRONTEND_SRC / "components" / "SessionConversationTimeline.tsx"
    ).read_text(encoding="utf-8")
    registry = (
        FRONTEND_SRC
        / "modules"
        / "platform"
        / "conversation"
        / "timelineRendererRegistry.ts"
    ).read_text(encoding="utf-8")
    defaults = (
        FRONTEND_SRC
        / "modules"
        / "sessionTimelineRenderers"
        / "registerDefaultSessionTimelineRenderers.ts"
    ).read_text(encoding="utf-8")

    for marker in (
        "CostSheetPreviewCard",
        "DesignUploadFilePreview",
        "PurchaseWorkbenchConversationTimelineItemView",
        "SupplierOrderSessionPanel",
        "ProductionWorkOrderGenerationCard",
        "GeneratedWorkOrdersCard",
    ):
        assert marker not in timeline
    for marker in (
        "ensureDefaultSessionTimelineRenderersRegistered();",
        "sessionTimelineRendererRegistry.render({",
        "class TimelineItemErrorBoundary",
        "getDerivedStateFromError",
        "renderMessage",
        "renderAssistantBubble",
    ):
        assert marker in timeline
    for marker in (
        "class SessionTimelineRendererRegistry",
        "register(id: string",
        "render(context: SessionTimelineRendererContext)",
        "continue;",
    ):
        assert marker in registry
    for marker in (
        "registerProcurementSessionTimelineRenderers",
        "registerProductionSessionTimelineRenderers",
        "registerSupplierSessionTimelineRenderers",
    ):
        assert marker in defaults


def test_frontend_platform_conversation_does_not_import_business_modules() -> None:
    platform_conversation = FRONTEND_SRC / "modules" / "platform" / "conversation"
    forbidden_imports = [
        "@/modules/procurement/",
        "@/modules/scheduling/",
        "@/modules/account/",
        "@/modules/outsource/",
        "@/modules/production/",
        "@/modules/supplier/",
        "confirmProcurementDesignImport",
        "submitProcurementApprovalAction",
        "submitAccountPermissionApply",
        "runSchedulingPreplan",
        "submitSchedulingInteraction",
    ]

    for source_file in platform_conversation.rglob("*"):
        if source_file.suffix not in {".ts", ".tsx"}:
            continue
        content = source_file.read_text(encoding="utf-8")
        for marker in forbidden_imports:
            assert marker not in content, source_file


def test_frontend_interaction_router_does_not_own_business_action_types() -> None:
    interaction_router = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "interactionRouter.ts"
    ).read_text(encoding="utf-8")
    interaction_registry = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "interactionRegistry.ts"
    ).read_text(encoding="utf-8")
    input_route_registry = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "inputRouteRegistry.ts"
    ).read_text(encoding="utf-8")

    business_action_markers = [
        "warehouse.query",
        "embedded.preplan",
        "embedded.outsource",
        "scheduling.",
        "management.exception_report",
        "management.mold_outsource",
        "procurement.",
        "account.permission",
    ]
    for marker in business_action_markers:
        assert marker not in interaction_router
        assert marker not in interaction_registry
        assert marker not in input_route_registry


def test_session_conversation_delegates_interaction_requests_to_domain_modules() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )

    for marker in [
        "confirmProcurementDesignImport",
        "submitProcurementApprovalAction",
        "submitAccountPermissionApply",
        "runSchedulingPreplan",
        "submitSchedulingInteraction(sessionId",
        "launchManagementMoldOutsource",
        "listManagementMolds",
        "function hasRecentMoldOutsourcePrompt",
        "function isBareMoldNoText",
        "function hasRecentMoldWholeOutsourceContext",
        "@/modules/procurement/conversationInteractionActions",
        "@/modules/account/permissionInteractionActions",
        "@/modules/scheduling/interactionActions",
    ]:
        assert marker not in session_conversation
    for marker in [
        "@/modules/platform/conversation/interactionRouter",
        "submitConversationInteraction(submission,",
        "resolveStandardInteractionRequest",
        "resolveSessionConversationStandardRequest",
    ]:
        assert marker in session_conversation


def test_session_conversation_business_imports_do_not_grow() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    allowed_legacy_imports = {
        "outsource/exceptionReport/outsourceExceptionReportActions",
        "outsource/moldWholeOutsource/moldWholeOutsourceActions",
        "outsource/moldWholeOutsource/moldWholeOutsourceModel",
        "procurement/approval/ProcurementApprovalConversation",
        "procurement/conversationIntent",
        "procurement/designUpload/DesignUploadPreview",
        "procurement/exceptionReport/procurementExceptionReportActions",
        "procurement/workbench/PurchaseWorkbenchConversationRegion",
        "procurement/workbench/access",
        "procurement/workbench/usePurchaseWorkbenchConversationBridge",
        "production/costSheet/CostSheetPreview",
        "production/exceptionReport/productionExceptionReportActions",
        "production/session/useProductionMoldZipImport",
        "production/upload/productionUploadTypes",
        "production/workOrders/useProductionWorkOrderGeneration",
        "scheduling/EmbeddedPreplanDialog",
        "scheduling/conversationActions",
        "scheduling/conversationIntent",
        "scheduling/embeddedOutsourceChoiceModel",
        "scheduling/embeddedPreplanModalModel",
        "scheduling/embeddedPreplanPresentation",
        "scheduling/formalScheduleFromPreplan",
        "scheduling/preplanSelectionConfirmation",
        "scheduling/queryPresentation",
        "scheduling/writeConfirmationInteraction",
        "supplier/useSupplierInquiryResponse",
    }
    imports = set(re.findall(r'from\s+"@/modules/([^"]+)"', session_conversation))
    business_imports = {
        item
        for item in imports
        if item.split("/", 1)[0] not in FRONTEND_NON_BUSINESS_MODULES
    }

    assert business_imports <= allowed_legacy_imports


def test_session_conversation_interactions_use_domain_registry() -> None:
    session_interactions = (
        FRONTEND_SRC / "components" / "sessionConversationInteractions.ts"
    ).read_text(encoding="utf-8")
    registry = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "interactionRegistry.ts"
    ).read_text(encoding="utf-8")
    defaults = (
        FRONTEND_SRC
        / "modules"
        / "conversationInteractions"
        / "registerDefaultConversationInteractions.ts"
    ).read_text(encoding="utf-8")

    for marker in (
        "@/modules/account/",
        "@/modules/procurement/conversationInteractionActions",
        "@/modules/scheduling/interactionActions",
        "@/modules/warehouse/",
        "accountPermissionInteractionValues",
        "warehouseSelectionPrompt",
        "schedulingInteractionValues",
    ):
        assert marker not in session_interactions
    for marker in (
        "ensureDefaultConversationInteractionsRegistered();",
        "conversationInteractionRegistry.prepareValues(context)",
        "conversationInteractionRegistry.resolveLocalAction(context, deps)",
        "conversationInteractionRegistry.resolveRequest({",
    ):
        assert marker in session_interactions
    for marker in (
        "class ConversationInteractionRegistry",
        "registerValueProvider(",
        "registerLocalActionHandler(",
        "registerRequestResolver(",
        "continue;",
    ):
        assert marker in registry
    for marker in (
        "registerAccountConversationInteraction",
        "registerProcurementConversationInteraction",
        "registerSchedulingConversationInteraction",
        "registerWarehouseConversationInteraction",
    ):
        assert marker in defaults


def test_session_conversation_input_router_uses_domain_registry() -> None:
    input_router = (
        FRONTEND_SRC / "components" / "sessionConversationInputRouter.ts"
    ).read_text(encoding="utf-8")
    registry = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "inputRouteRegistry.ts"
    ).read_text(encoding="utf-8")
    defaults = (
        FRONTEND_SRC
        / "modules"
        / "conversationInputRoutes"
        / "registerDefaultConversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    scheduling_routes = (
        FRONTEND_SRC / "modules" / "scheduling" / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")
    production_routes = (
        FRONTEND_SRC
        / "modules"
        / "production"
        / "workOrders"
        / "conversationInputRoutes.ts"
    ).read_text(encoding="utf-8")

    for marker in (
        "embeddedOutsourceSuggestionIntent(",
        "schedulingOutsourceModalIntent(",
        "schedulingRouteAdjustmentModalIntent(",
        "formalSchedulingIntent(",
        "batchSchedulingIntent(",
        "partProcessingStatusIntent(",
        "schedulingOrderPartsIntent(",
        "embeddedPreplanIntent(",
        "schedulingViewIntent(",
        "workOrderGenerationIntentMode(",
    ):
        assert marker not in input_router
    for marker in (
        "ensureDefaultConversationInputRoutesRegistered();",
        "conversationInputRouteRegistry.resolve(stage",
        "type ConversationInputRouteMessage",
    ):
        assert marker in input_router
    for marker in (
        "class ConversationInputRouteRegistry",
        "register(",
        "resolve(",
        "continue;",
    ):
        assert marker in registry
    for marker in (
        "registerProductionWorkOrderInputRoutes",
        "registerSchedulingConversationInputRoutes",
    ):
        assert marker in defaults
    for marker in (
        "embeddedOutsourceSuggestionIntent(",
        "schedulingOutsourceModalIntent(",
        "schedulingRouteAdjustmentModalIntent(",
        "formalSchedulingIntent(",
        "batchSchedulingIntent(",
        "partProcessingStatusIntent(",
        "schedulingOrderPartsIntent(",
        "embeddedPreplanIntent(",
        "schedulingViewIntent(",
    ):
        assert marker in scheduling_routes
    assert "workOrderGenerationIntentMode(" in production_routes


def test_backend_business_modules_do_not_import_services_barrel() -> None:
    modules_root = AGENT_ROOT / "backend" / "app" / "modules"
    direct_services_import = re.compile(r"(^|\n)\s*import\s+backend\.app\.services(\s|$|,|#)")

    for source_file in modules_root.rglob("*.py"):
        content = source_file.read_text(encoding="utf-8")
        assert "from backend.app.services import" not in content, source_file
        assert direct_services_import.search(content) is None, source_file


def test_workflow_platform_service_delegates_access_state_and_task_projection() -> None:
    service = (BACKEND_APP / "platform" / "workflows" / "service.py").read_text(
        encoding="utf-8"
    )
    access = (BACKEND_APP / "platform" / "workflows" / "access.py").read_text(
        encoding="utf-8"
    )
    state = (BACKEND_APP / "platform" / "workflows" / "state.py").read_text(
        encoding="utf-8"
    )
    task_projection = (
        BACKEND_APP / "platform" / "workflows" / "task_projection.py"
    ).read_text(encoding="utf-8")

    assert "from backend.app.platform.workflows import access as workflow_access" in service
    assert "from backend.app.platform.workflows import state as workflow_state" in service
    assert (
        "from backend.app.platform.workflows import task_projection as workflow_task_projection"
        in service
    )
    assert "AgentTaskCreate" not in service
    assert "AgentTaskCreate" in task_projection
    assert "workflow_step_task_projection_failed" in service
    assert "project_steps_to_tasks(" in service
    for marker in (
        "def _task_from_workflow_step(",
        "def _workflow_step_title(",
        "def _task_status_from_workflow_status(",
        "def _apply_step_transition(",
        "def _derive_instance_status(",
    ):
        assert marker not in service

    for marker in (
        "def workflow_visibility_clause(",
        "def can_view_instance(",
        "def can_transition_step(",
    ):
        assert marker in access
    for marker in (
        "def instance_from_create(",
        "def step_from_create(",
        "def apply_step_transition(",
        "def apply_instance_transition(",
        "def derive_instance_status(",
    ):
        assert marker in state
    for marker in (
        "def project_steps_to_tasks(",
        "def task_from_workflow_step(",
        "def task_status_from_workflow_status(",
        "单个步骤投影失败",
        "first_error",
    ):
        assert marker in task_projection
    for source in (access, state, task_projection):
        assert "backend.app.platform.workflows.service" not in source


def test_task_platform_keeps_business_projection_in_domain_modules() -> None:
    platform_tasks = BACKEND_APP / "platform" / "tasks"
    platform_adapter_sources = [
        source_file.read_text(encoding="utf-8")
        for source_file in (platform_tasks / "adapters").rglob("*.py")
    ]
    platform_projection = (platform_tasks / "projection.py").read_text(encoding="utf-8")
    domain_projection_files = [
        BACKEND_APP / "modules" / "procurement" / "adapters" / "task_projection.py",
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "buyer_task_projection_payloads.py",
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_task_projection_payloads.py",
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "supplier_task_lifecycle_projection.py",
        BACKEND_APP / "modules" / "warehouse" / "adapters" / "task_projection.py",
        BACKEND_APP / "modules" / "approval" / "adapters" / "task_projection.py",
        BACKEND_APP / "modules" / "quality" / "adapters" / "task_projection.py",
        BACKEND_APP / "modules" / "outsource" / "adapters" / "task_projection.py",
    ]
    domain_sources = [path.read_text(encoding="utf-8") for path in domain_projection_files]

    for marker in (
        "warehouse_payload_to_agent_task",
        "approval_payload_to_agent_task",
        "quality_payload_to_agent_task",
        "outsource_payload_to_agent_task",
        "buyer_procurement_task_to_agent_task",
        "supplier_order_to_agent_task",
    ):
        assert marker not in platform_projection
        for source in platform_adapter_sources:
            assert marker not in source
        assert any(marker in source for source in domain_sources), marker

    assert "def payload_to_agent_task(" in platform_projection
    assert "def normalize_task_status(" in platform_projection
    for source in platform_adapter_sources + [platform_projection]:
        assert "backend.app.modules." not in source


def test_task_platform_keeps_business_role_queue_in_domain_modules() -> None:
    platform_role_queue = (
        BACKEND_APP / "platform" / "tasks" / "role_queue.py"
    ).read_text(encoding="utf-8")
    procurement_role_queue = (
        BACKEND_APP / "modules" / "procurement" / "adapters" / "role_queue.py"
    ).read_text(encoding="utf-8")
    procurement_role_queue_sources = [
        source_file.read_text(encoding="utf-8")
        for source_file in [
            BACKEND_APP / "modules" / "procurement" / "adapters" / "role_queue.py",
            BACKEND_APP / "modules" / "procurement" / "adapters" / "buyer_role_queue.py",
            BACKEND_APP
            / "modules"
            / "procurement"
            / "adapters"
            / "buyer_quote_notifications.py",
            BACKEND_APP / "modules" / "procurement" / "adapters" / "supplier_role_queue.py",
            BACKEND_APP / "modules" / "procurement" / "adapters" / "role_queue_policy.py",
        ]
    ]
    approval_role_queue = (
        BACKEND_APP / "modules" / "approval" / "adapters" / "role_queue.py"
    ).read_text(encoding="utf-8")

    for marker in (
        "purchase_user_queue_items",
        "supplier_queue_items",
        "buyer_quote_notifications_from_order",
        "is_actionable_supplier_order",
        "procurement_intake",
        "supplier_order_response",
        "quote_collecting",
        "pending_split",
        "requestKey",
        "orderSupplierId",
    ):
        assert marker not in platform_role_queue
        assert any(marker in source for source in procurement_role_queue_sources), marker
    for marker in (
        "def purchase_user_queue_items(",
        "def supplier_queue_items(",
        "def buyer_quote_notifications_from_order(",
        "def procurement_role_queue_kind_aliases(",
    ):
        assert marker not in procurement_role_queue

    for marker in (
        "resident_state_queue_items",
        "approval_queue_items",
        "purchase_manager_approval",
        "design_order_transfer",
        "design_pending",
    ):
        assert marker not in platform_role_queue
        assert marker in approval_role_queue, marker


def test_sessions_router_delegates_procurement_resident_sync_to_domain_handler() -> None:
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    handler = (
        BACKEND_APP / "modules" / "procurement" / "handlers" / "role_resident_sync.py"
    ).read_text(encoding="utf-8")

    for marker in (
        "role_resident_sync.sync_purchase_manager_execution_state(",
        "role_resident_sync.sync_supplier_resident_orders(",
        "role_resident_sync.sync_buyer_resident_quotes(",
    ):
        assert marker in sessions_router

    for marker in (
        "PURCHASE_MANAGER_EXECUTION_STATE_KEYS",
        "def buyer_quote_notification_message(",
        "def supplier_resident_order_message(",
        "buyer_quote_notifications_from_order(",
        "is_actionable_buyer_quote_notification(",
    ):
        assert marker not in sessions_router
        assert marker in handler, marker
    assert "adapters.buyer_quote_notifications" in handler
    assert "adapters.role_queue import" not in handler


def test_sessions_router_delegates_sidebar_projection_to_platform_module() -> None:
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    sidebar_route = (
        BACKEND_APP / "routers" / "session_sidebar_summaries.py"
    ).read_text(encoding="utf-8")
    sidebar = (BACKEND_APP / "platform" / "sessions" / "sidebar.py").read_text(
        encoding="utf-8"
    )
    default_registry = (
        BACKEND_APP
        / "modules"
        / "sidebar_visibility"
        / "register_default_sidebar_visibility.py"
    ).read_text(encoding="utf-8")
    procurement_visibility = (
        BACKEND_APP
        / "modules"
        / "procurement"
        / "adapters"
        / "sidebar_visibility.py"
    ).read_text(encoding="utf-8")
    route_block = sessions_router.split('@router.get("/sidebar-summaries/{role_key}"', 1)[1].split(
        '@router.get("/role-resident/{role_key}"',
        1,
    )[0]

    assert "session_sidebar_summaries.resolve_sidebar_session_summaries(" in route_block
    assert "from backend.app.platform.sessions import sidebar as session_sidebar" in sidebar_route
    assert "ensure_default_sidebar_visibility_extensions_registered()" in sidebar_route
    assert "session_sidebar.sidebar_summary_payload(snapshot)" in sidebar_route
    assert "session_sidebar.sidebar_session_visible_for_role(snapshot, normalized)" in sidebar_route
    assert "session_role_access.can_open_role_resident(" in sidebar_route
    assert "session_role_access.is_supplier_actor(" in sidebar_route
    assert "backend.app.modules.procurement" not in sidebar_route
    for marker in (
        "def _sidebar_conversation_kind(",
        "def _sidebar_role_key(",
        "def _sidebar_session_visible_for_role(",
        "session_sidebar.sidebar_summary_payload(snapshot)",
        "session_sidebar.sidebar_session_visible_for_role(snapshot, normalized)",
        "session_role_access.can_open_role_resident(",
    ):
        assert marker not in route_block
    for marker in (
        "def sidebar_conversation_kind(",
        "def sidebar_role_key(",
        "def sidebar_session_visible_for_role(",
        "def register_sidebar_conversation_kind_resolver(",
        "def list_sidebar_conversation_kind_resolvers(",
        "def register_sidebar_session_visibility_extension(",
        "def list_sidebar_session_visibility_extensions(",
        "单个业务扩展失败不应阻断侧边栏",
    ):
        assert marker in sidebar, marker
    for marker in (
        "supplier_order_followup",
        "buyer_supplier_order",
    ):
        assert marker not in sidebar
        assert marker in procurement_visibility, marker
    assert "register_procurement_sidebar_session_visibility" in default_registry
    assert "DEFAULT_SIDEBAR_VISIBILITY_REGISTRARS" in default_registry
    assert "sidebar_visibility_registration_failed" in default_registry
    assert "register_sidebar_conversation_kind_resolver(" in procurement_visibility
    assert "register_sidebar_session_visibility_extension(" in procurement_visibility


def test_sessions_router_delegates_role_queue_entry_to_domain_handler() -> None:
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    role_queue_route_block = sessions_router.split(
        '@router.get("/role-queue/{role_key}"',
        1,
    )[1].split(
        '@router.get("/sidebar-summaries/{role_key}"',
        1,
    )[0]
    handler = (
        BACKEND_APP / "routers" / "session_role_queue.py"
    ).read_text(encoding="utf-8")
    default_registry = (
        BACKEND_APP / "modules" / "role_queue" / "register_default_role_queue_providers.py"
    ).read_text(encoding="utf-8")
    platform_registry = (
        BACKEND_APP / "platform" / "tasks" / "role_queue_registry.py"
    ).read_text(encoding="utf-8")

    assert "session_role_queue.resolve_role_queue_summary(" in role_queue_route_block
    for marker in (
        "resident_state_queue_items(",
        "role_queue_summary.build_role_queue_summary(",
        "session_role_access.can_open_role_resident(",
        "session_role_access.is_supplier_actor(",
    ):
        assert marker not in role_queue_route_block
    assert "session_role_access.can_open_role_resident(" in handler
    assert "session_role_access.is_supplier_actor(" in handler
    assert "resident_state_queue_items(" not in handler
    assert "role_queue_summary.build_role_queue_summary(" not in handler
    assert "ensure_default_role_queue_providers_registered()" in handler
    assert "load_role_queue_summary(" in handler
    assert "RoleQueueLoadContext(" in handler
    assert "register_approval_role_queue_provider" in default_registry
    assert "register_procurement_role_queue_provider" in default_registry
    assert "DEFAULT_ROLE_QUEUE_REGISTRARS" in default_registry
    assert "role_queue_provider_registration_failed" in default_registry
    assert "class RoleQueueRegistry" in platform_registry
    assert "dependencies: Mapping[str, Any]" in platform_registry
    for marker in (
        "find_role_resident_session:",
        "list_purchase_orders:",
        "supplier_order_query:",
        "agent_tasks:",
    ):
        assert marker not in platform_registry
    assert "backend.app.platform.tasks.role_queue" not in sessions_router
    assert "backend.app.platform.tasks.role_queue_registry" in handler


def test_sessions_router_delegates_role_access_to_platform_module() -> None:
    sessions_router = (BACKEND_APP / "routers" / "sessions.py").read_text(
        encoding="utf-8"
    )
    role_access = (BACKEND_APP / "platform" / "sessions" / "role_access.py").read_text(
        encoding="utf-8"
    )

    for marker in (
        "session_role_access.can_open_role_resident(",
        "session_role_access.active_role_state_patch(",
        "session_role_access.is_buyer_actor(",
        "session_role_access.is_supplier_actor(",
    ):
        assert marker in sessions_router

    for marker in (
        "def can_open_role_resident(",
        "def active_role_state_patch(",
        "def is_buyer_actor(",
        "def can_select_active_role(",
        "BUYER_ROLE_KEYS",
        "role_profile_for_key(",
        "user_can_access_role_resident(",
        "角色常驻会话不能切换为其他 activeRole",
    ):
        assert marker not in sessions_router
        assert marker in role_access, marker


def test_session_conversation_erp_bridge_uses_platform_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    ui_actions = (
        FRONTEND_SRC / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")
    bridge = (
        FRONTEND_SRC / "modules" / "platform" / "conversation" / "erpBridge.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/platform/conversation/erpBridge" in session_conversation
    assert "@/modules/platform/conversation/erpBridge" in ui_actions
    assert "requestErpNavigation(action)" in ui_actions
    assert "deriveErpNavigateFromSuggestedAction(action" in ui_actions
    assert "requestSchedulingView(values)" in session_conversation
    for marker in [
        "window.parent.postMessage",
        'type: "agent.erpNavigate"',
        'type: "agent.schedulingViewRequest"',
        "function normalizeOutsourceRoutePath(",
        "function buildOutsourceNavigateFromPrompt(",
        "const MATERIAL_SHIP_KEYWORDS",
        "const OUTSOURCE_IN_CHAT_KEYWORDS",
    ]:
        assert marker not in session_conversation
        assert marker not in ui_actions
        assert marker in bridge
    for marker in [
        "export const ERP_PAGE_OPEN_ACTION",
        "export function requestErpNavigation(",
        "export function requestSchedulingView(",
        "export function deriveErpNavigateFromSuggestedAction(",
    ]:
        assert marker in bridge

import re
from pathlib import Path

FRONTEND_ROOT = Path(__file__).resolve().parents[1] / "frontend" / "src"


def test_order_center_page_shows_trace_without_related_task_summary() -> None:
    component = (FRONTEND_ROOT / "components" / "OrderCenter.tsx").read_text(encoding="utf-8")

    assert "ProcurementTraceCard" in component
    assert "order-center-trace" in component
    assert "query={query}" in component
    assert "showSearch={false}" in component
    assert "useTaskQueue" not in component
    assert "order-center-related-panel" not in component
    assert "RelatedTaskSummaryPanel" not in component
    assert "buildTodoHref" not in component
    assert "去待办事项" not in component
    assert "role_key: traceRoleKey || null" not in component
    assert "limit: 100" not in component
    assert 'domain: "procurement"' not in component
    assert "taskCardRegistry" not in component
    assert "ensureDefaultTaskCardsRegistered" not in component
    assert "GenericAgentTaskCard" not in component
    assert "class TaskCardErrorBoundary" not in component
    assert "notifyRoleAttentionChanged" not in component


def test_purchase_workbench_keeps_shipped_supplier_orders_visible() -> None:
    model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSupplierTaskStateModel.ts"
    ).read_text(encoding="utf-8")

    assert "delivery_created" in model
    assert "SHIPMENT_CREATED_STATUSES.includes(normalized)" in model
    assert "return \"已发货\"" in model
    assert "FOLLOWUP_STATUSES.includes(task.status.toLowerCase())" in model
    assert "const accepted = tasks.filter(purchaseWorkbenchSupplierTaskIsAccepted)" in model


def test_purchase_workbench_hides_internal_purchase_approval_keys() -> None:
    display_labels = (
        FRONTEND_ROOT / "modules" / "procurement" / "procurementDisplayLabels.ts"
    ).read_text(encoding="utf-8")
    source_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSourceModel.ts"
    ).read_text(encoding="utf-8")
    intake_card = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "taskCards"
        / "ProcurementIntakeTaskCard.tsx"
    ).read_text(encoding="utf-8")
    assert "export function procurementBusinessKeyLabel(" in display_labels
    assert "export function procurementDocumentLabel(" in display_labels
    assert 'if (/^purchase-approval:/i.test(text))' in display_labels
    assert "return null;" in display_labels
    assert "采购审批 ${approvalId}" not in display_labels
    assert "procurementDocumentLabel(" in source_model
    assert "procurementDocumentLabel(" in intake_card
    assert "procurementBusinessKeyLabel(task.requestKey)" not in source_model
    assert "procurementBusinessKeyLabel(order.requestKey)" not in source_model
    assert "procurementBusinessKeyLabel(payload.requestKey)" not in intake_card
    assert "procurementBusinessKeyLabel(task.source_biz_id)" not in intake_card


def test_procurement_document_label_priority_is_po_pg_pr() -> None:
    display_labels = (
        FRONTEND_ROOT / "modules" / "procurement" / "procurementDisplayLabels.ts"
    ).read_text(encoding="utf-8")

    po_index = display_labels.index("labels.find((value) => /^PO/i.test(value))")
    pg_index = display_labels.index("labels.find((value) => /^PG/i.test(value))")
    pr_index = display_labels.index("labels.find((value) => /^PR/i.test(value))")
    assert po_index < pg_index < pr_index
    assert "/^(PO|PG|PR)/i.test(requestNo)" in display_labels


def test_purchase_workbench_does_not_render_internal_rule_category_labels() -> None:
    workbench_root = FRONTEND_ROOT / "modules" / "procurement" / "workbench"
    label_model = (workbench_root / "purchaseWorkbenchSplitGroupLabelModel.ts").read_text(
        encoding="utf-8"
    )

    assert "safePurchaseWorkbenchRuleLabel" in label_model
    assert "isInternalRuleCategoryLabel" in label_model
    assert '"未同步规则类别"' in label_model
    assert '"unmatched"' in label_model

    for relative_path in [
        "PurchaseWorkbenchOrderNode.tsx",
        "purchaseWorkbenchGroupDisplayModel.ts",
        "purchaseWorkbenchGroupContextModel.ts",
        "purchaseWorkbenchGroupModel.ts",
        "purchaseWorkbenchRawDetailModel.ts",
        "purchaseWorkbenchDetailNormalizeModel.ts",
        "splitTaskDisplayModel.ts",
    ]:
        source = (workbench_root / relative_path).read_text(encoding="utf-8")
        assert "未同步规则类别" not in source
        assert "未匹配规则" not in source


def test_purchase_workbench_sends_hardware_inquiry_from_supplier_row() -> None:
    proxy = (
        FRONTEND_ROOT
        / "app"
        / "api"
        / "procurement-agent"
        / "[...path]"
        / "route.ts"
    ).read_text(encoding="utf-8")
    api = (FRONTEND_ROOT / "lib" / "api.ts").read_text(encoding="utf-8")
    supplier_list = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchSupplierProgressList.tsx"
    ).read_text(encoding="utf-8")
    inquiry_hook = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "usePurchaseDecisionInquiry.ts"
    ).read_text(encoding="utf-8")

    assert '"purchase/decision"' in proxy
    assert "sendPurchaseDecisionInquiry" in api
    assert "send-inquiry" in api
    assert "<span>询价</span>" in supplier_list
    assert "已询价" in supplier_list
    assert "onSendInquiry(task)" in supplier_list
    assert "sendPurchaseDecisionInquiry(groupId, supplierId)" in inquiry_hook
    assert "创建询价会话" not in inquiry_hook


def test_purchase_workbench_quote_matching_does_not_fall_back_to_pr_when_pg_exists() -> None:
    workbench_root = FRONTEND_ROOT / "modules" / "procurement" / "workbench"
    for relative_path in ["supplierTaskHelpers.ts", "buyerTaskModel.ts"]:
        source = (workbench_root / relative_path).read_text(encoding="utf-8")
        assert "function concreteOrderIdentifiers(" in source
        assert "function concreteQuoteIdentifiers(" in source
        assert "isConcreteProcurementOrderNo(requestNo)" in source
        assert "if (orderIds.length > 0 || quoteIds.length > 0)" in source
        assert "return false;" in source


def test_purchase_workbench_supplier_progress_uses_award_price_fallbacks() -> None:
    source = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "supplierTaskHelpers.ts"
    ).read_text(encoding="utf-8")
    quote_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "supplierQuoteNotificationModel.ts"
    ).read_text(encoding="utf-8")

    assert "function assignmentFinalConfirmedPrice(" in source
    assert "getRecord(payload.awardPayload)" in source
    assert "getRecord(orderPayload?.awardPayload)" in source
    assert "record.totalAmount" in source
    assert "record.quoteAmount" in source
    assert "finalConfirmedPrice: task.finalConfirmedPrice ?? existing?.finalConfirmedPrice" in source
    assert 'from "./supplierQuoteNotificationModel"' in source
    assert "quoteNotification: quoteNotificationFromAssignment(" in source
    assert "export function quoteNotificationFromAssignment(" in quote_model
    assert 'status: "quote_collecting"' in quote_model
    assert "purchaseOrderId," in quote_model
    assert "orderSupplierId: assignment.id" in quote_model


def test_purchase_workbench_supplier_status_uses_acceptance_queue_empty_state() -> None:
    component = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseWorkbenchOrderSupplierStatus.tsx"
    ).read_text(encoding="utf-8")
    model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSupplierStatusModel.ts"
    ).read_text(encoding="utf-8")

    assert "view.title" in component
    assert "view.message" in component
    assert "供应商接单队列" in model
    assert "当前订单暂未形成供应商协同队列" in model
    assert "当前订单还没有同步到供应商询价任务" not in component
    assert "当前订单还没有同步到供应商询价任务" not in model


def test_purchase_workbench_drawing_preview_uses_erp_proxy_blob() -> None:
    preview = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "PurchaseDrawingPreview.tsx"
    ).read_text(encoding="utf-8")
    proxy = (
        FRONTEND_ROOT
        / "app"
        / "api"
        / "procurement-agent"
        / "[...path]"
        / "route.ts"
    ).read_text(encoding="utf-8")

    assert '"design/upload"' in proxy
    assert '"entrust/drawing"' in proxy
    assert '"profile"' in proxy
    assert "stripErpGatewayPrefix" in proxy
    assert "headers.set(\"authorization\", normalizeAuthorization(procurementToken))" in proxy
    assert '"/profile/"' in preview
    assert 'path.replace(/^\\/(?:dev-api|prod-api)(?=\\/)/, "")' in preview
    assert "return agentProxyPath(erpPath);" in preview
    assert "fetch(previewUrl, { headers: authHeaders() })" in preview
    assert "URL.createObjectURL(blob)" in preview
    assert "URL.revokeObjectURL(nextObjectUrl)" in preview
    assert "assertDrawingPreviewBlob(blob, contentType)" in preview
    assert 'normalizedType.includes("text/html")' in preview
    assert "接口返回了页面内容" in preview
    assert '<iframe className="purchase-drawing-preview-frame" src={frameUrl}' in preview
    assert '<img className="purchase-drawing-preview-frame" src={frameUrl}' in preview
    assert 'src={info.previewUrl}' not in preview


def test_purchase_workbench_keeps_split_tasks_for_best_source_selection() -> None:
    snapshot_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSnapshotModel.ts"
    ).read_text(encoding="utf-8")
    design_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchDesignOrderModel.ts"
    ).read_text(encoding="utf-8")
    tree_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchTreeModel.ts"
    ).read_text(encoding="utf-8")

    assert "const taskSuppressionLinkKeys = new Set<string>();" in snapshot_model
    assert (
        "if (purchaseOrderShouldHideBuyerTask(order))"
        in snapshot_model
    )
    assert 'businessStage === "split"' in snapshot_model
    assert 'status === "pending_split"' in snapshot_model
    assert 'priceStatus === "pending_split"' in snapshot_model
    assert "return false;" in snapshot_model
    assert (
        "hasWorkbenchLinkMatch(buyerTaskLinkKeys(item.task), taskSuppressionLinkKeys)"
        in snapshot_model
    )
    assert "advancedLinkKeys" not in snapshot_model
    assert "pendingSplitGroupsShareIdentity" in tree_model
    assert "preferredPendingSplitSourceFamily" in tree_model
    assert "items.length" in tree_model
    assert "purchaseWorkbenchRelatedDetailCount(items)" in tree_model
    assert "pendingSplitSourceFamilyRank(family)" in tree_model
    assert "export function purchaseWorkbenchSummaryGroups(" in tree_model
    assert "mergePurchaseWorkbenchGroups(current, item)" in tree_model
    assert "purchaseWorkbenchSummaryGroups(orderGroups)" in design_model
    assert "purchaseWorkbenchSummaryGroups(order.groups)" in design_model


def test_purchase_workbench_prefers_pg_order_label_over_request_no() -> None:
    source_model = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "workbench"
        / "purchaseWorkbenchSourceModel.ts"
    ).read_text(encoding="utf-8")

    assert "const concreteOrderNo = firstCompactText(" in source_model
    assert '/^(PO|PG)/i.test(concreteOrderNo)' in source_model
    assert "return concreteOrderNo;" in source_model
    assert "order.requestNo" in source_model


def test_role_task_queue_panel_owns_full_task_cards() -> None:
    panel = (FRONTEND_ROOT / "components" / "RoleTaskQueuePanel.tsx").read_text(encoding="utf-8")
    todo_page = (FRONTEND_ROOT / "app" / "todo" / "page.tsx").read_text(encoding="utf-8")
    styles = (FRONTEND_ROOT / "app" / "globals.css").read_text(encoding="utf-8")
    queue_hook = (FRONTEND_ROOT / "platform" / "tasks" / "useTaskQueue.ts").read_text(
        encoding="utf-8",
    )
    role_attention_source_ids = (
        FRONTEND_ROOT / "platform" / "roleAttention" / "sourceIds.ts"
    ).read_text(encoding="utf-8")

    assert "useTaskQueue" in panel
    assert "taskCardRegistry" in panel
    assert "ensureDefaultTaskCardsRegistered" in panel
    assert "GenericAgentTaskCard" in panel
    assert "class TaskCardErrorBoundary" in panel
    assert "getDerivedStateFromError" in panel
    assert "<TaskCardErrorBoundary task={task} onRefresh={onRefresh}>" in panel
    assert 'role_key: roleKey || null' in panel
    assert "ACTIVE_TASK_STATUSES" in panel
    assert "当前待办任务" in panel
    assert "const showStats = summary.total > 0" in panel
    assert "{showStats ? (" in panel
    assert "<RoleTaskQueuePanel" in todo_page
    assert "id={TODO_NOTIFICATION_ANCHORS.summary}" in todo_page
    assert "roleKey={activeRoleResident.key}" in todo_page
    assert 'summary: "todo-task-queue"' in todo_page
    assert "todo-summary-panel" not in todo_page
    assert "当前没有待处理事项" not in todo_page
    assert "todo-summary-panel" not in styles
    assert "todo-summary-items" not in styles
    assert "notifyRoleAttentionChangedSafely" in queue_hook
    assert 'ROLE_QUEUE_ATTENTION_SOURCE_ID = "role_queue"' in role_attention_source_ids
    assert "ROLE_QUEUE_ATTENTION_SOURCE_ID" in queue_hook
    assert "sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID" in queue_hook


def test_order_center_route_and_sidebar_entry_exist() -> None:
    page = (FRONTEND_ROOT / "app" / "order-center" / "page.tsx").read_text(encoding="utf-8")
    sidebar = (FRONTEND_ROOT / "components" / "AppSidebar.tsx").read_text(encoding="utf-8")

    assert "<OrderCenter />" in page
    assert "订单中心" in sidebar
    assert 'embeddedHref("/order-center")' in sidebar
    assert 'pathname === "/order-center"' in sidebar
    assert "/tasks" not in sidebar


def test_app_sidebar_uses_session_visibility_extensions_for_supplier_order() -> None:
    sidebar = (FRONTEND_ROOT / "components" / "AppSidebar.tsx").read_text(encoding="utf-8")
    platform_visibility = (
        FRONTEND_ROOT / "platform" / "sessions" / "sidebarVisibility.ts"
    ).read_text(encoding="utf-8")
    defaults = (
        FRONTEND_ROOT
        / "modules"
        / "sidebarVisibility"
        / "registerDefaultSidebarSessionVisibility.ts"
    ).read_text(encoding="utf-8")
    procurement_visibility = (
        FRONTEND_ROOT / "modules" / "procurement" / "session" / "sidebarVisibility.ts"
    ).read_text(encoding="utf-8")

    assert "@/platform/sessions/sidebarVisibility" in sidebar
    assert "@/modules/sidebarVisibility/registerDefaultSidebarSessionVisibility" in sidebar
    assert "@/modules/procurement/session/sidebarVisibility" not in sidebar
    assert "SIDEBAR_SESSION_VISIBILITY_EXTENSIONS" in sidebar
    assert "listSidebarSessionVisibilityExtensions()" in sidebar
    assert "function isSessionVisibleForRole(" not in sidebar
    assert "function isTodoSession(" not in sidebar
    assert "@/modules/procurement/workbench/access" not in sidebar
    assert "registerSidebarSessionVisibilityExtension(" in platform_visibility
    assert "listSidebarSessionVisibilityExtensions(" in platform_visibility
    assert "export function isSidebarSessionVisibleForRole(" in platform_visibility
    assert "for (const extension of extensions)" in platform_visibility
    assert "extension(session, currentRole)" in platform_visibility
    assert "catch {" in platform_visibility
    assert "isPurchaseWorkbenchRole" not in platform_visibility
    assert "registerProcurementSidebarSessionVisibility" in defaults
    assert "@/modules/procurement/workbench/access" in procurement_visibility
    assert 'session.conversationKind === "supplier_order"' in procurement_visibility
    assert "isPurchaseWorkbenchRole(roleResidentKey)" in procurement_visibility
    assert "isPurchaseWorkbenchRole(sessionRole)" in procurement_visibility
    assert "registerProcurementSidebarSessionVisibility" in procurement_visibility
    assert "purchaseConversationRoleKeys" not in sidebar


def test_app_sidebar_uses_role_attention_registry_for_attention_dot() -> None:
    sidebar = (FRONTEND_ROOT / "components" / "AppSidebar.tsx").read_text(encoding="utf-8")
    preload_hook = (FRONTEND_ROOT / "components" / "useAppSidebarPreload.ts").read_text(
        encoding="utf-8",
    )
    role_attention_hook = (
        FRONTEND_ROOT / "components" / "useAppSidebarRoleAttention.ts"
    ).read_text(encoding="utf-8")
    registry = (FRONTEND_ROOT / "platform" / "roleAttention" / "registry.ts").read_text(
        encoding="utf-8",
    )
    defaults = (
        FRONTEND_ROOT / "modules" / "roleAttention" / "registerDefaultRoleAttentionProviders.ts"
    ).read_text(encoding="utf-8")
    registration_helper = (FRONTEND_ROOT / "modules" / "registration.ts").read_text(
        encoding="utf-8",
    )
    procurement = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "roleAttention.ts"
    ).read_text(encoding="utf-8")
    role_queue_provider = (
        FRONTEND_ROOT / "platform" / "roleAttention" / "providers" / "roleQueueAttention.ts"
    ).read_text(encoding="utf-8")
    role_attention_source_ids = (
        FRONTEND_ROOT / "platform" / "roleAttention" / "sourceIds.ts"
    ).read_text(encoding="utf-8")
    procurement_source_ids = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "sourceIds.ts"
    ).read_text(encoding="utf-8")
    events = (FRONTEND_ROOT / "platform" / "roleAttention" / "events.ts").read_text(
        encoding="utf-8",
    )
    title = (FRONTEND_ROOT / "platform" / "roleAttention" / "summaryTitle.ts").read_text(
        encoding="utf-8",
    )

    assert "@/components/useAppSidebarPreload" in sidebar
    assert "@/modules/roleAttention/registerDefaultRoleAttentionProviders" in sidebar
    assert "useAppSidebarPreload({" in sidebar
    assert "roleAttentionCount" in sidebar
    assert "roleAttentionTooltip" in sidebar
    assert "@/platform/roleAttention" not in sidebar
    assert "loadRoleAttentionSummary({ roleKey: roleResidentKey })" not in sidebar
    assert "ROLE_ATTENTION_REFRESH_EVENT" not in sidebar
    assert "roleAttentionRefreshVersion" not in sidebar
    assert "useAppSidebarRoleAttention" in preload_hook
    for marker in (
        "@/platform/roleAttention",
        "loadRoleAttentionSummary({ roleKey: roleResidentKey })",
        "loadRoleAttentionSummary({ roleKey: roleResidentKey, sourceId })",
        "mergeRoleAttentionSourceSummary(",
        "roleAttentionTitle(roleAttentionSummaryState)",
        "ROLE_ATTENTION_REFRESH_EVENT",
        "roleAttentionRefreshRequest",
        "sourceId: sourceId || null",
        "roleAttentionRoleKeysMatch(detail.roleKey, roleResidentKey, sourceId)",
    ):
        assert marker in role_attention_hook
    assert "function normalizeRoleAttentionRoleKey(" not in role_attention_hook
    assert "listSidebarSessionSummaries(roleResidentKey)" in preload_hook
    for marker in (
        "getRoleQueueSummary(",
        "getProcurementTraceSummary(",
        "isProcurementTraceRole(",
        "procurementTraceUnreadCount",
        "todoPendingCount",
    ):
        assert marker not in sidebar
        assert marker not in preload_hook
    for marker in (
        "class RoleAttentionRegistry",
        "Promise.allSettled",
        "function roleAttentionProviderSupportsRole(",
        "roleAttentionProviderSupportsRole(provider, roleKey)",
        "export function loadRoleAttentionSummary(",
        "normalizeRoleAttentionSourceId(context.sourceId)",
        "export function mergeRoleAttentionSourceSummary(",
        "(!sourceId || provider.id === sourceId)",
        "sourceId: sourceId || null",
        "normalizeRoleAttentionSourceId(source.id, provider.id)",
        "Role attention provider already registered",
        "export function roleAttentionRoleKeysMatch(",
        'typeof provider.supportsRole === "function"',
        "roleAttentionProviderSupportsRole(provider, left)",
        "roleAttentionProviderSupportsRole(provider, right)",
    ):
        assert marker in registry
    assert "function mergeRoleAttentionSourceSummary(" not in role_attention_hook
    assert "registerRoleQueueAttentionProvider" in defaults
    assert "registerProcurementTraceRoleAttention" in defaults
    assert "registerDefaultModuleExtensions(DEFAULT_ROLE_ATTENTION_REGISTRARS)" in defaults
    assert "try {" in registration_helper
    assert "catch {" in registration_helper
    assert 'ROLE_QUEUE_ATTENTION_SOURCE_ID = "role_queue"' in role_attention_source_ids
    assert "id: ROLE_QUEUE_ATTENTION_SOURCE_ID" in role_queue_provider
    assert 'PROCUREMENT_TRACE_SOURCE_ID = "procurement_trace"' in procurement_source_ids
    assert (
        "PROCUREMENT_TRACE_ATTENTION_SOURCE_ID = PROCUREMENT_TRACE_SOURCE_ID"
        in procurement_source_ids
    )
    assert "getProcurementTraceSummary" in procurement
    assert "id: PROCUREMENT_TRACE_ATTENTION_SOURCE_ID" in procurement
    assert "supportsRole: isProcurementTraceRole" in procurement
    assert "notifyRoleAttentionChanged" in events
    assert "notifyRoleAttentionChangedSafely" in events
    assert "source.label || source.id" in title
    assert "summary.pendingCount" in title


def test_procurement_trace_card_marks_loaded_traces_read() -> None:
    card = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "ProcurementTraceCard.tsx"
    ).read_text(encoding="utf-8")
    source_ids = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "sourceIds.ts"
    ).read_text(encoding="utf-8")
    api = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "api.ts"
    ).read_text(encoding="utf-8")
    legacy_api = (FRONTEND_ROOT / "lib" / "api.ts").read_text(encoding="utf-8")

    assert "markProcurementTracesRead({ role_key: normalizedRoleKey })" in card
    assert "notifyRoleAttentionChangedSafely" in card
    assert 'PROCUREMENT_TRACE_SOURCE_ID = "procurement_trace"' in source_ids
    assert "PROCUREMENT_TRACE_ATTENTION_SOURCE_ID = PROCUREMENT_TRACE_SOURCE_ID" in source_ids
    assert "sourceId: PROCUREMENT_TRACE_ATTENTION_SOURCE_ID" in card
    assert "query?: string" in card
    assert "showSearch?: boolean" in card
    assert "const [internalTraceQuery, setInternalTraceQuery] = useState(\"\")" in card
    assert 'usesExternalQuery ? (query ?? "").trim() : internalTraceQuery' in card
    assert "q: traceQuery || null" in card
    assert "limit: traceQuery ? 20 : 6" in card
    assert "traceQuery || !hasUnreadTrace(rows)" in card
    assert "className=\"procurement-trace-search\"" in card
    assert 'placeholder="设计单 / 模号 / 采购申请 / 订单 / 零件"' in card
    assert "function traceIdentifierItems(" in card
    assert 'key: "design"' not in card
    assert "trace.identifiers.designOrderId" not in card
    assert "`设计 ${" not in card
    assert "function clearTraceUnreadForRole(" in card
    assert "export async function markProcurementTracesRead(" in api
    assert "`/api/procurement/traces/read" in api
    assert "markProcurementTracesRead" in legacy_api


def test_procurement_trace_card_groups_orders_by_mold_with_expandable_details() -> None:
    card = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "ProcurementTraceCard.tsx"
    ).read_text(encoding="utf-8")
    styles = (FRONTEND_ROOT / "app" / "globals.css").read_text(encoding="utf-8")

    for marker in (
        "groupTracesByMold(traces)",
        "function groupTracesByMold(",
        "TraceMoldGroupSection",
        "TraceOrderRow",
        "TraceOrderDetail",
        "openMoldKeys",
        "openTraceKeys",
        "retainOpenKeys(",
        "toggleOpenKey(",
        "未关联模号",
        "个订单",
        "订单明细",
        "采购申请",
        "traceDetailTimelineItems(",
    ):
        assert marker in card

    for marker in (
        ".procurement-trace-groups",
        ".procurement-trace-mold-head",
        ".procurement-trace-orders",
        ".procurement-trace-order-head",
        ".procurement-trace-order-detail",
        ".procurement-trace-detail-grid",
        ".procurement-trace-chevron",
    ):
        assert marker in styles

    assert "function TraceRow(" not in card
    assert "procurement-trace-row" not in card


def test_procurement_trace_access_keeps_only_canonical_role_keys() -> None:
    access = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "access.ts"
    ).read_text(encoding="utf-8")

    for role_key in (
        '"design_user"',
        '"purchase_user"',
        '"purchase_manager"',
        '"supplier"',
        '"warehouse_user"',
    ):
        assert role_key in access

    for marker in (
        "DESIGN_USER_ROLE_ALIASES",
        "PURCHASE_USER_ROLE_ALIASES",
        "PURCHASE_MANAGER_ROLE_ALIASES",
        "SUPPLIER_ROLE_ALIASES",
        "WAREHOUSE_ROLE_ALIASES",
        '"entrust_designer"',
        '"entrust_purchaser"',
        '"procurement_manager"',
        '"supplier_user"',
        '"supplier_manager"',
        '"entrust_supplier"',
        '"entrust_supplier_user"',
        'if (SUPPLIER_ROLE_ALIASES.has(value)) return "supplier"',
    ):
        assert marker not in access


def test_procurement_trace_is_mounted_only_in_order_center() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    order_center = (FRONTEND_ROOT / "components" / "OrderCenter.tsx").read_text(
        encoding="utf-8",
    )
    source_ids = (
        FRONTEND_ROOT / "modules" / "procurement" / "trace" / "sourceIds.ts"
    ).read_text(encoding="utf-8")

    assert "@/platform/sessionCards/SessionCardsRegion" not in conversation
    assert "@/modules/sessionCards/registerDefaultSessionCards" not in conversation
    assert "ensureDefaultSessionCardsRegistered();" not in conversation
    assert "<SessionCardsRegion" not in conversation
    assert not (FRONTEND_ROOT / "platform" / "sessionCards" / "registry.ts").exists()
    assert not (
        FRONTEND_ROOT / "platform" / "sessionCards" / "SessionCardsRegion.tsx"
    ).exists()
    assert not (
        FRONTEND_ROOT / "modules" / "sessionCards" / "registerDefaultSessionCards.ts"
    ).exists()
    assert not (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "trace"
        / ("registerProcurementTrace" + "SessionCard.tsx")
    ).exists()
    assert "@/modules/procurement/trace/ProcurementTraceCard" in order_center
    assert "@/modules/procurement/trace/access" in order_center
    assert "isProcurementTraceRole(traceRoleKey)" in order_center
    assert "<ProcurementTraceCard" in order_center
    assert "roleKey={traceRoleKey}" in order_center
    assert "query={query}" in order_center
    assert "showSearch={false}" in order_center
    assert "order-center-trace" in order_center
    assert 'PROCUREMENT_TRACE_SOURCE_ID = "procurement_trace"' in source_ids


def test_session_conversation_uses_interaction_registry_for_domain_actions() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    interactions = (
        FRONTEND_ROOT / "components" / "sessionConversationInteractions.ts"
    ).read_text(encoding="utf-8")
    defaults = (
        FRONTEND_ROOT
        / "modules"
        / "conversationInteractions"
        / "registerDefaultConversationInteractions.ts"
    ).read_text(encoding="utf-8")

    for marker in (
        "@/modules/procurement/conversationInteractionActions",
        "@/modules/account/permissionInteractionActions",
        "@/modules/scheduling/interactionActions",
        "procurementConversationInteractionRequest(",
        "accountPermissionInteractionRequest(",
        "schedulingConversationInteractionRequest(",
    ):
        assert marker not in conversation
    assert "resolveSessionConversationStandardRequest" in conversation
    assert "ensureDefaultConversationInteractionsRegistered();" in interactions
    assert "conversationInteractionRegistry.prepareValues(context)" in interactions
    assert "conversationInteractionRegistry.resolveRequest({" in interactions
    assert "registerProcurementConversationInteraction" in defaults


def test_session_conversation_uses_shared_role_profile_capabilities() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    role_state = (
        FRONTEND_ROOT / "components" / "useSessionConversationRoleState.ts"
    ).read_text(encoding="utf-8")
    role_profiles = (FRONTEND_ROOT / "lib" / "roleProfiles.ts").read_text(encoding="utf-8")

    assert 'from "@/lib/roleProfiles"' in conversation
    assert "roleCapabilities(effectiveRoleResidentKey)" in role_state
    for marker in (
        "type RoleCapabilities =",
        "DEFAULT_ROLE_CAPABILITIES",
        "ROLE_CAPABILITIES",
        "SCHEDULING_CONVERSATION_ROLE_KEYS",
        "OUTSOURCE_CONVERSATION_ROLE_KEYS",
        "function roleCapabilities(",
        "function isSchedulingConversationRole(",
        "function isOutsourceConversationRole(",
    ):
        assert marker not in conversation

    assert "const FALLBACK_ROLE_CAPABILITIES" in role_profiles
    assert "export function roleCapabilities(" in role_profiles
    assert "export function isSchedulingConversationRole(" in role_profiles
    assert "export function isOutsourceConversationRole(" in role_profiles

    for role_key in (
        "purchase_user",
        "purchase_manager",
        "production_planner",
        "outsource_manager",
    ):
        assert role_key in role_profiles

    for legacy_role_key in (
        "entrust_purchaser",
        "entrust_production_user",
        "scheduling_planner",
    ):
        assert legacy_role_key not in role_profiles
    assert re.search(r'(^|[,{]\s*)"?planner"?\s*[: ,\]]', role_profiles) is None


def test_session_conversation_composer_is_split_from_shell() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    composer = (FRONTEND_ROOT / "components" / "SessionConversationComposer.tsx").read_text(
        encoding="utf-8",
    )

    assert "@/components/SessionConversationComposer" in conversation
    assert "<SessionConversationComposer" in conversation
    for marker in (
        "className=\"chat-input-bar\"",
        "className=\"composer-attachments\"",
        "className=\"chat-send-button\"",
        "DESIGN_UPLOAD_SHEET_TYPES.map",
        "PRODUCTION_UPLOAD_TYPES.map",
        "<textarea",
        "ArrowUp",
        "Paperclip",
    ):
        assert marker not in conversation
        assert marker in composer
    for marker in (
        "export function SessionConversationComposer(",
        "designUploadAccept(designSheetType)",
        "productionUploadAccept(productionUploadType)",
        "onDraftChange(event.target.value)",
        "onSubmit={onSubmit}",
    ):
        assert marker in composer


def test_session_conversation_chrome_is_split_from_shell() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    chrome = (FRONTEND_ROOT / "components" / "SessionConversationChrome.tsx").read_text(
        encoding="utf-8",
    )

    assert "@/components/SessionConversationChrome" in conversation
    assert "<SessionRoleContextBar" in conversation
    assert "<SessionTodoNotices" in conversation
    for marker in (
        "className=\"role-session-context\"",
        "className=\"role-workspace-features compact\"",
        "className=\"todo-notice-list\"",
        "className=\"todo-notice\"",
        "workbench.featureLabels.map",
        "messages.map((message)",
    ):
        assert marker not in conversation
        assert marker in chrome
    for marker in (
        "export function SessionRoleContextBar(",
        "export function SessionTodoNotices(",
        "import type { ChatMessage }",
        "import type { RoleWorkbenchView }",
    ):
        assert marker in chrome


def test_session_conversation_timeline_model_owns_scroll_and_anchor_keys() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    timeline_state = (
        FRONTEND_ROOT / "components" / "useSessionConversationTimelineState.ts"
    ).read_text(encoding="utf-8")
    model = (FRONTEND_ROOT / "components" / "sessionConversationTimelineModel.ts").read_text(
        encoding="utf-8",
    )

    assert "@/components/useSessionConversationTimelineState" in conversation
    assert "@/components/sessionConversationTimelineModel" in timeline_state
    assert "useSessionConversationTimelineState({" in conversation
    for marker in (
        "sessionConversationMoldZipAnchorKey(",
        "sessionConversationWorkOrderGenerationAnchorKey(",
        "sessionConversationGeneratedWorkOrderAnchorKey(",
        "sessionConversationScrollKey(",
    ):
        assert marker in timeline_state
        assert marker not in conversation
        assert f"export function {marker}" in model
    for marker in (
        "isMoldZipImportFinished",
        "workOrderGenerateCount",
        "workOrderNumbersFromResult",
        "可下工单零件",
        "已下达生产工单",
        "currentPartNo",
        "selectedPartIds.join",
        "preview.fileName",
    ):
        assert marker not in conversation
        assert marker in model


def test_session_conversation_navigation_owns_role_context_session_creation() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    role_state = (
        FRONTEND_ROOT / "components" / "useSessionConversationRoleState.ts"
    ).read_text(encoding="utf-8")
    navigation = (FRONTEND_ROOT / "components" / "sessionConversationNavigation.ts").read_text(
        encoding="utf-8",
    )

    assert "@/components/sessionConversationNavigation" in conversation
    for marker in ("createSessionConversation(", "sessionConversationSessionPath("):
        assert marker in conversation
    assert "sessionConversationRoleContext(" in role_state
    for marker in (
        "export function sessionConversationRoleContext(",
        "export function sessionConversationCreateOptions(",
        "export function sessionConversationSessionPath(",
        "export async function createSessionConversation(",
        "withEmbeddedErpParams",
        "sessionSummaryUpdatedAt",
        "roleContextTitle",
        "roleResident",
        "roleTitle",
    ):
        assert marker in navigation
    for marker in (
        "function currentRoleSessionPath(",
        "withEmbeddedErpParams",
        "sessionSummaryUpdatedAt",
        "roleContextTitle:",
        "roleContextKey: effectiveRoleResidentKey",
        "createSession(",
    ):
        assert marker not in conversation


def test_session_conversation_role_state_is_owned_by_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    role_state = (
        FRONTEND_ROOT / "components" / "useSessionConversationRoleState.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationRoleState" in conversation
    assert "useSessionConversationRoleState({" in conversation
    for marker in (
        "supplierResidentState",
        "routeRoleResidentKey",
        "effectiveSessionState",
        "roleWorkbenchForRole(",
        "roleCapabilities(",
        "sessionConversationRoleContext(",
        "ensureSupplierResidentSession(",
        "供应商订单同步失败。",
    ):
        assert marker in role_state
    for marker in (
        "const [supplierResidentState",
        "const roleResidentKey",
        "const routeRoleResidentKey",
        "roleWorkbenchForRole(",
        "roleCapabilities(",
        "sessionConversationRoleContext(",
        "ensureSupplierResidentSession(",
    ):
        assert marker not in conversation


def test_session_conversation_timeline_state_is_owned_by_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    timeline_state = (
        FRONTEND_ROOT / "components" / "useSessionConversationTimelineState.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationTimelineState" in conversation
    assert "useSessionConversationTimelineState({" in conversation
    for marker in (
        "getSupplierOrderSession(",
        "getSupplierResidentOrderTimelineItems(",
        "isSupplierExceptionReportedStatus(",
        "purchaseWorkbenchConversationTimelineItems(",
        "buildTimelineItems(",
        "visibleTimelineItems",
        "lastAssistantMessageId",
        "messagesScrollKey",
    ):
        assert marker in timeline_state
    for marker in (
        "getSupplierOrderSession(",
        "getSupplierResidentOrderTimelineItems(",
        "isSupplierExceptionReportedStatus(",
        "purchaseWorkbenchConversationTimelineItems(",
        "buildTimelineItems(",
        "const visibleTimelineItems",
        "const lastAssistantMessageId",
        "const messagesScrollKey",
    ):
        assert marker not in conversation


def test_role_resident_navigation_contract_is_shared_by_entry_surfaces() -> None:
    navigation = (FRONTEND_ROOT / "lib" / "roleResidentNavigation.ts").read_text(
        encoding="utf-8",
    )
    chat = (FRONTEND_ROOT / "app" / "chat" / "page.tsx").read_text(encoding="utf-8")
    todo = (FRONTEND_ROOT / "app" / "todo" / "page.tsx").read_text(encoding="utf-8")
    sidebar = (FRONTEND_ROOT / "components" / "AppSidebar.tsx").read_text(
        encoding="utf-8",
    )
    session_page = (
        FRONTEND_ROOT / "app" / "session" / "[id]" / "page.tsx"
    ).read_text(encoding="utf-8")
    erp_bridge = (
        FRONTEND_ROOT / "components" / "EmbeddedErpConversationBridge.tsx"
    ).read_text(encoding="utf-8")

    for marker in (
        "export function roleResidentLabel(",
        "export function readRoleResidentKeyFromSearchParams(",
        "export function readRoleResidentEntryFromSearchParams(",
        "export function readRoleResidentEntryFromWindow(",
        "export function roleResidentSessionPath(",
        "export function roleResidentTodoPath(",
        "export function decoratePathWithRoleResidentSearchParams(",
        "export function sessionHrefWithRoleResident(",
        "export function sessionBoundRoleResidentKey(",
    ):
        assert marker in navigation
    for source in (chat, todo, sidebar, session_page, erp_bridge):
        assert "@/lib/roleResidentNavigation" in source
    for marker in (
        "function roleResidentLabel(",
        "function readEntryRoleResident(",
        "function roleResidentSessionPath(",
        "function roleResidentTodoPath(",
    ):
        assert marker not in chat
    for marker in (
        "const ROLE_LABELS:",
        "function roleResidentLabel(",
        "function roleTodoPath(",
    ):
        assert marker not in todo
    for marker in (
        "const roleParamKeys",
        "function normalizeRoleResidentKey(",
        "function decoratePathWithSearchParams(",
        "function sessionHref(",
    ):
        assert marker not in sidebar
    for marker in (
        "function readRoleResidentKey(",
        "function normalizedRoleKey(",
        "function sessionBoundRoleKey(",
    ):
        assert marker not in session_page
    for marker in (
        "function readRoleKeyFromSearch(",
        "function roleResidentSessionPath(",
    ):
        assert marker not in erp_bridge


def test_session_conversation_local_message_persistence_is_split_from_shell() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    local_messages = (
        FRONTEND_ROOT / "components" / "sessionConversationLocalMessages.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/sessionConversationLocalMessages" in conversation
    assert "appendSessionConversationLocalMessage({" in conversation
    for marker in (
        "export function buildSessionConversationLocalMessage(",
        "export function appendSessionConversationLocalMessage(",
        "localMessageId(role)",
        'widgets: role === "assistant"',
        'interaction: role === "assistant"',
        "const optimisticSeq = Math.max(localMessageSeq, latestEventSeq) + 1",
        "appendMessage(message)",
        "updateMessageSeq(message.id, event.seq)",
    ):
        assert marker in local_messages
    for marker in (
        "localMessageId(role)",
        'widgets: role === "assistant"',
        'interaction: role === "assistant"',
        "const optimisticSeq = Math.max(localMessageSeq",
    ):
        assert marker not in conversation


def test_session_conversation_focus_is_owned_by_focus_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    focus_hook = (FRONTEND_ROOT / "components" / "useSessionConversationFocus.ts").read_text(
        encoding="utf-8",
    )
    ui_actions = (
        FRONTEND_ROOT / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationFocus" in conversation
    assert "useSessionConversationFocus({" in conversation
    assert "applyConversationFocus(messageId, prompt)" in ui_actions
    for marker in (
        "export function scrollToSessionConversationMessage(",
        "export function useSessionConversationFocus(",
        "target.scrollIntoView",
        "is-conversation-focus",
        "window.setTimeout(tryFocus, 300)",
        "window.requestAnimationFrame",
        "stream.scrollTop = stream.scrollHeight",
    ):
        assert marker in focus_hook
    for marker in (
        "function scrollToConversationMessage(",
        "target.scrollIntoView",
        "is-conversation-focus",
        "window.setTimeout(tryFocus, 300)",
        "window.requestAnimationFrame",
        "stream.scrollTop = stream.scrollHeight",
    ):
        assert marker not in conversation


def test_session_conversation_notifications_are_owned_by_notification_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    notification_hook = (
        FRONTEND_ROOT / "components" / "useSessionConversationNotifications.ts"
    ).read_text(encoding="utf-8")
    notification_model = (
        FRONTEND_ROOT / "components" / "sessionConversationNotifications.ts"
    ).read_text(encoding="utf-8")
    ui_actions = (
        FRONTEND_ROOT / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationNotifications" in conversation
    assert "useSessionConversationNotifications({" in conversation
    assert "@/lib/useAgentNotifications" in notification_hook
    assert "@/components/sessionConversationNotifications" in notification_hook
    for marker in (
        "export function useSessionConversationNotifications(",
        "useAgentNotifications({",
        "async (notifications: AgentNotification[])",
        "persistAgentNotificationMessage({",
        "uiActions: notificationToUiActions(notification)",
        "existingMessages: messagesRef.current",
        "localMessageSeqRef.current = seq",
        "setLocalMessages((current) =>",
        "persistLocalMessage: persistLocalSessionMessage",
    ):
        assert marker in notification_hook
    for marker in (
        "export function notificationToUiActions(",
        "export async function persistAgentNotificationMessage(",
        "export function agentNotificationMessageId(",
    ):
        assert marker in notification_model
    for marker in (
        "useAgentNotifications({",
        "function handleAgentNotifications(",
        "async function handleAgentNotifications(",
        "persistAgentNotificationMessage(",
        "notificationToUiActions(notification)",
        "type AgentNotification",
    ):
        assert marker not in conversation
    assert "agentNotificationMessageId(" in ui_actions


def test_session_conversation_ui_actions_are_owned_by_dispatch_helper() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    ui_actions = (
        FRONTEND_ROOT / "components" / "sessionConversationUiActions.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/sessionConversationUiActions" in conversation
    assert "handleSessionConversationUiActionClick(action, {" in conversation
    for marker in (
        "export function handleSessionConversationUiActionClick(",
        "function conversationFocusMessageId(",
        "CONVERSATION_FOCUS_ACTION",
        "agentNotificationMessageId(action.notificationId)",
        "ERP_PAGE_OPEN_ACTION",
        "requestErpNavigation(action)",
        "deriveErpNavigateFromSuggestedAction(action",
        "SUGGESTED_QUESTION_ACTION",
        "queuePreparedMessage(action.prompt || prompt)",
    ):
        assert marker in ui_actions
    for marker in (
        "action.actionType === CONVERSATION_FOCUS_ACTION",
        "agentNotificationMessageId(",
        "requestErpNavigation(action)",
        "deriveErpNavigateFromSuggestedAction(action",
        "queuePreparedMessage(action.prompt || prompt)",
    ):
        assert marker not in conversation


def test_session_conversation_pending_prompts_are_owned_by_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    pending_prompts = (
        FRONTEND_ROOT / "components" / "useSessionConversationPendingPrompts.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/useSessionConversationPendingPrompts" in conversation
    assert "useSessionConversationPendingPrompts(sessionId)" in conversation
    for marker in (
        "export function useSessionConversationPendingPrompts(",
        "pendingMoldOutsourcePromptRef",
        "pendingPartProcessingPartNoRef",
        "writeStoredMoldOutsourcePrompt(sessionId, next)",
        "writeStoredPartProcessingPrompt(sessionId, normalized)",
        "readStoredMoldOutsourcePrompt(sessionId)",
        "readStoredPartProcessingPrompt(sessionId)",
        "getPendingMoldOutsourcePrompt",
        "getPendingPartProcessingPartNo",
    ):
        assert marker in pending_prompts
    for marker in (
        "pendingMoldOutsourcePromptRef",
        "pendingPartProcessingPartNoRef",
        "readStoredMoldOutsourcePrompt",
        "readStoredPartProcessingPrompt",
        "writeStoredMoldOutsourcePrompt",
        "writeStoredPartProcessingPrompt",
    ):
        assert marker not in conversation
    assert "pendingMoldOutsourcePrompt: getPendingMoldOutsourcePrompt()" in conversation
    assert "pendingPartProcessingPartNo: getPendingPartProcessingPartNo()" in conversation


def test_session_conversation_input_dispatch_owns_route_branching() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8",
    )
    dispatch = (
        FRONTEND_ROOT / "components" / "sessionConversationInputDispatch.ts"
    ).read_text(encoding="utf-8")
    dispatch_typecheck = (
        FRONTEND_ROOT / "components" / "sessionConversationInputDispatch.typecheck.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/sessionConversationInputDispatch" in conversation
    for marker in (
        "dispatchSessionConversationInputRoute(inputRoute,",
        "dispatchSessionConversationPendingLaunchRoute(launchRoute,",
        "dispatchSessionConversationSubmitRoute(submitRoute,",
    ):
        assert marker in conversation
    for marker in (
        "if (inputRoute.kind",
        "if (launchRoute.kind",
        "if (submitRoute.kind",
    ):
        assert marker not in conversation
    for marker in (
        "export function dispatchSessionConversationInputRoute(",
        "export function dispatchSessionConversationSubmitRoute(",
        "export function dispatchSessionConversationPendingLaunchRoute(",
        'case "scheduling_write":',
        'case "pending_part_processing":',
        'case "prepared_message":',
        "return assertNever(route)",
    ):
        assert marker in dispatch
    for marker in (
        "inputDispatchHandlers",
        "submitDispatchHandlers",
        "pendingLaunchDispatchHandlers",
        "PendingMoldWholeOutsourceRoute",
        "PendingPartProcessingRoute",
        "SchedulingViewRoute",
        "SchedulingWriteRoute",
    ):
        assert marker in dispatch_typecheck


def test_procurement_session_event_projection_is_shared_by_todo_and_session_pages() -> None:
    todo_page = (FRONTEND_ROOT / "app" / "todo" / "page.tsx").read_text(encoding="utf-8")
    session_page = (
        FRONTEND_ROOT / "app" / "session" / "[id]" / "page.tsx"
    ).read_text(encoding="utf-8")
    shared_projection = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "session"
        / "procurementSessionEvents.ts"
    ).read_text(encoding="utf-8")

    shared_import = "@/modules/procurement/session/procurementSessionEvents"
    assert shared_import in todo_page
    assert shared_import in session_page
    for marker in (
        "function buildSnapshotEvents(",
        "function mergeSessionStateFromEvent(",
        "function supplierOrderSessionFromEvent(",
        "function supplierOrderSessionsFromState(",
        "function queueRecordFingerprint(",
    ):
        assert marker not in todo_page
        assert marker not in session_page
        assert f"export {marker}" in shared_projection


def test_default_task_cards_are_registered_by_business_module() -> None:
    registry = (FRONTEND_ROOT / "modules" / "taskCards" / "registerDefaultTaskCards.ts").read_text(
        encoding="utf-8",
    )
    procurement = (
        FRONTEND_ROOT
        / "modules"
        / "procurement"
        / "taskCards"
        / "registerProcurementTaskCards.ts"
    ).read_text(encoding="utf-8")
    supplier = (
        FRONTEND_ROOT
        / "modules"
        / "supplier"
        / "taskCards"
        / "registerSupplierTaskCards.ts"
    ).read_text(encoding="utf-8")
    warehouse = (
        FRONTEND_ROOT
        / "modules"
        / "warehouse"
        / "taskCards"
        / "registerWarehouseTaskCards.ts"
    ).read_text(encoding="utf-8")
    approval = (
        FRONTEND_ROOT
        / "modules"
        / "approval"
        / "taskCards"
        / "registerApprovalTaskCards.ts"
    ).read_text(encoding="utf-8")
    quality = (
        FRONTEND_ROOT
        / "modules"
        / "quality"
        / "taskCards"
        / "registerQualityTaskCards.ts"
    ).read_text(encoding="utf-8")
    outsource = (
        FRONTEND_ROOT
        / "modules"
        / "outsource"
        / "taskCards"
        / "registerOutsourceTaskCards.ts"
    ).read_text(encoding="utf-8")

    for marker in (
        "/ProcurementIntakeTaskCard",
        "/SupplierOrderTaskCard",
        "/WarehouseTaskCard",
        "/ApprovalStepTaskCard",
        "/QualityIssueTaskCard",
        "/OutsourceExceptionTaskCard",
        'taskType: "procurement_intake"',
        'taskType: "supplier_order_response"',
        'taskType: "warehouse_inbound_confirm"',
        'taskType: "warehouse_inventory_check"',
        'taskType: "approval_step"',
        'taskType: "procurement_exception_approval"',
        'taskType: "quality_issue"',
        'taskType: "quality_inspection"',
        'taskType: "outsource_exception"',
        'taskType: "outsource_followup"',
        "taskCardRegistry.register(",
    ):
        assert marker not in registry

    for marker in (
        "registerProcurementTaskCards",
        "registerSupplierTaskCards",
        "registerWarehouseTaskCards",
        "registerApprovalTaskCards",
        "registerQualityTaskCards",
        "registerOutsourceTaskCards",
        "DEFAULT_TASK_CARD_REGISTRARS",
    ):
        assert marker in registry

    assert "ProcurementIntakeTaskCard" in procurement
    assert 'taskType: "procurement_intake"' in procurement
    assert "SupplierOrderTaskCard" in supplier
    assert 'taskType: "supplier_order_response"' in supplier
    assert "WarehouseTaskCard" in warehouse
    assert 'taskType: "warehouse_inbound_confirm"' in warehouse
    assert 'taskType: "warehouse_inventory_check"' in warehouse
    assert "ApprovalStepTaskCard" in approval
    assert 'taskType: "approval_step"' in approval
    assert 'taskType: "procurement_exception_approval"' in approval
    assert "QualityIssueTaskCard" in quality
    assert 'taskType: "quality_issue"' in quality
    assert 'taskType: "quality_inspection"' in quality
    assert "OutsourceExceptionTaskCard" in outsource
    assert 'taskType: "outsource_exception"' in outsource
    assert 'taskType: "outsource_followup"' in outsource

    registration_keys = [
        (match.group("domain"), match.group("task_type"))
        for source in (procurement, supplier, warehouse, approval, quality, outsource)
        for match in re.finditer(
            r'domain: "(?P<domain>[^"]+)".*?taskType: "(?P<task_type>[^"]+)"',
            source,
            flags=re.S,
        )
    ]
    registrations = set(registration_keys)
    assert len(registration_keys) == len(registrations)
    assert registrations == {
        ("procurement", "procurement_intake"),
        ("procurement", "supplier_order_response"),
        ("warehouse", "warehouse_inbound_confirm"),
        ("warehouse", "warehouse_inventory_check"),
        ("approval", "approval_step"),
        ("procurement", "procurement_exception_approval"),
        ("quality", "quality_issue"),
        ("quality", "quality_inspection"),
        ("outsource", "outsource_exception"),
        ("outsource", "outsource_followup"),
    }


def test_task_card_templates_keep_business_cards_out_of_task_center_shell() -> None:
    order_center = (FRONTEND_ROOT / "components" / "OrderCenter.tsx").read_text(encoding="utf-8")
    template = (
        FRONTEND_ROOT / "platform" / "tasks" / "cards" / "TaskCardTemplate.tsx"
    ).read_text(encoding="utf-8")
    procurement_card = (
        FRONTEND_ROOT / "modules" / "procurement" / "taskCards" / "ProcurementIntakeTaskCard.tsx"
    ).read_text(encoding="utf-8")
    supplier_card = (
        FRONTEND_ROOT / "modules" / "supplier" / "taskCards" / "SupplierOrderTaskCard.tsx"
    ).read_text(encoding="utf-8")
    warehouse_card = (
        FRONTEND_ROOT / "modules" / "warehouse" / "taskCards" / "WarehouseTaskCard.tsx"
    ).read_text(encoding="utf-8")
    approval_card = (
        FRONTEND_ROOT / "modules" / "approval" / "taskCards" / "ApprovalStepTaskCard.tsx"
    ).read_text(encoding="utf-8")
    quality_card = (
        FRONTEND_ROOT / "modules" / "quality" / "taskCards" / "QualityIssueTaskCard.tsx"
    ).read_text(encoding="utf-8")
    outsource_card = (
        FRONTEND_ROOT / "modules" / "outsource" / "taskCards" / "OutsourceExceptionTaskCard.tsx"
    ).read_text(encoding="utf-8")

    assert "TaskCardFrame" in template
    assert "TaskCardDetailTable" in template
    assert "料单明细" not in order_center
    assert "固定分组" not in order_center
    assert "入库确认" not in order_center
    assert "审批任务" not in order_center
    assert "质量异常" not in order_center
    assert "委外异常" not in order_center
    assert "固定分组" in procurement_card
    assert "料单明细" in supplier_card
    assert "入库确认" in warehouse_card
    assert "审批任务" in approval_card
    assert "质量异常" in quality_card
    assert "委外异常" in outsource_card


def test_approval_card_submits_workflow_step_actions() -> None:
    approval_card = (
        FRONTEND_ROOT / "modules" / "approval" / "taskCards" / "ApprovalStepTaskCard.tsx"
    ).read_text(encoding="utf-8")
    task_actions = (FRONTEND_ROOT / "platform" / "tasks" / "actions.ts").read_text(
        encoding="utf-8",
    )

    assert "transitionWorkflowStepFromCard" in approval_card
    assert 'from "@/platform/tasks"' in approval_card
    assert "transitionWorkflowStep(" not in approval_card
    assert "transitionWorkflowStep(" in task_actions
    assert "notifyRoleAttentionChangedSafely" in task_actions
    assert "sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID" in task_actions
    assert 'submit("approved")' in approval_card
    assert 'submit("rejected")' in approval_card


def test_task_card_action_helpers_refresh_role_attention() -> None:
    task_actions = (FRONTEND_ROOT / "platform" / "tasks" / "actions.ts").read_text(
        encoding="utf-8",
    )

    for helper_name in (
        "transitionTaskFromCard",
        "appendTaskEventFromCard",
        "transitionWorkflowStepFromCard",
        "appendWorkflowEventFromCard",
    ):
        match = re.search(
            rf"export async function {helper_name}\([\s\S]+?\n\}}",
            task_actions,
        )
        assert match is not None, helper_name
        assert "await refreshTaskAction(options.onRefresh)" in match.group(0), helper_name
    refresh_match = re.search(
        r"async function refreshTaskAction\([\s\S]+?\n\}",
        task_actions,
    )
    assert refresh_match is not None
    refresh_body = refresh_match.group(0)
    assert "await onRefresh?.();" in refresh_body
    assert "catch {" in refresh_body
    assert (
        "notifyRoleAttentionChangedSafely({ sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID });"
        in refresh_body
    )
    assert "sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID" in task_actions


def test_production_upload_contract_is_shared_by_entry_and_conversation() -> None:
    chat_page = (FRONTEND_ROOT / "app" / "chat" / "page.tsx").read_text(encoding="utf-8")
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    contract = (
        FRONTEND_ROOT
        / "modules"
        / "production"
        / "upload"
        / "productionUploadTypes.ts"
    ).read_text(encoding="utf-8")

    for source in (chat_page, conversation):
        assert "@/modules/production/upload/productionUploadTypes" in source
        assert "productionUploadValidationMessage(" in source
        assert 'type ProductionUploadType = "mold_zip" | "cost_sheet";' not in source
        assert "const PRODUCTION_UPLOAD_TYPES" not in source
    assert 'export type ProductionUploadType = "mold_zip" | "cost_sheet";' in contract
    assert "export const PRODUCTION_UPLOAD_TYPES" in contract
    assert "export function productionUploadValidationMessage" in contract


def test_mold_zip_import_controller_is_owned_by_production_hook() -> None:
    conversation = (FRONTEND_ROOT / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    hook = (
        FRONTEND_ROOT
        / "modules"
        / "production"
        / "session"
        / "useProductionMoldZipImport.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/production/session/useProductionMoldZipImport" in conversation
    assert "useProductionMoldZipImport({" in conversation
    for marker in (
        "moldZipPollTimerRef",
        "moldZipProgressAnimationTimerRef",
        "getProductionMoldZipImportTask",
        "importProductionMoldZip",
        "moldZipPollInterval",
        "moldZipProgressPercent",
        "normalizeMoldZipProgress(",
    ):
        assert marker not in conversation

    assert "export function useProductionMoldZipImport" in hook
    for marker in (
        "const pollTimerRef",
        "const progressAnimationTimerRef",
        "completionNotifiedRef",
        "schedulePollRef",
        "pollTaskRef",
        "getProductionMoldZipImportTask",
        "importProductionMoldZip",
        "moldZipPollInterval",
        "moldZipProgressPercent",
        "normalizeMoldZipProgress(",
    ):
        assert marker in hook

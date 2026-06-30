from __future__ import annotations

from pathlib import Path


AGENT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"


def test_supplier_order_home_is_owned_by_supplier_module() -> None:
    chat_page = (FRONTEND_SRC / "app" / "chat" / "page.tsx").read_text(
        encoding="utf-8"
    )
    home_component = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierOrderHome.tsx"
    ).read_text(encoding="utf-8")
    home_model = (
        FRONTEND_SRC / "modules" / "supplier" / "supplierOrderHomeModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/supplier/SupplierOrderHome" in chat_page
    assert "<SupplierOrderHome" in chat_page
    assert "uniqueSupplierOrders(orders)" in chat_page
    assert '"quote_pending"' in home_model
    assert '"pending_acceptance"' in home_model
    assert "export function canSupplierReplyOrder(" in home_model
    assert "const groupId = order.payload.groupId ?? order.payload.splitGroupId ?? erpItem.groupId;" in home_model
    assert "{canSupplierReplyOrder(order) ? (" in home_component
    assert "@/modules/procurement/" not in home_model
    for marker in [
        "function supplierOrderHomeSections(",
        "className=\"supplier-order-home-section-list\"",
        "className=\"supplier-session-picker-list\"",
        "function getOrderStatusLabel(",
        "function getOrderTimeLabel(",
    ]:
        assert marker not in chat_page
    for marker in [
        "export function SupplierOrderHome(",
        "role=\"tablist\"",
        "进行中订单",
        "groupSupplierOrdersByMold(orders, query)",
        "supplierTodoSections(orders)",
        "className=\"supplier-active-group\"",
        "className=\"supplier-session-picker-list\"",
    ]:
        assert marker in home_component
    for marker in [
        "export function supplierTodoSections(",
        "export function activeSupplierOrders(",
        "export function groupSupplierOrdersByMold(",
        "export function supplierOrderMoldNo(",
        "const ACTIVE_ORDER_STATUSES",
    ]:
        assert marker in home_model
    for marker in [
        'title: "发货登记"',
        'hint: "已接单订单登记发货"',
    ]:
        assert marker not in home_model


def test_supplier_resident_workbench_uses_erp_realtime_orders() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    auxiliary_panels = (
        FRONTEND_SRC / "components" / "SessionConversationAuxiliaryPanels.tsx"
    ).read_text(encoding="utf-8")
    supplier_workbench_wrapper = (
        FRONTEND_SRC / "components" / "SessionConversationSupplierWorkbench.tsx"
    ).read_text(encoding="utf-8")
    api = (FRONTEND_SRC / "lib" / "api.ts").read_text(encoding="utf-8")
    workbench = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierResidentWorkbench.tsx"
    ).read_text(encoding="utf-8")

    assert "const showSupplierResidentWorkbench = effectiveRoleResidentKey === \"supplier\";" in session_conversation
    assert "@/components/SessionConversationSupplierWorkbench" in session_conversation
    assert "<SessionConversationSupplierWorkbench" in session_conversation
    assert "showSupplierResidentWorkbench={false}" in session_conversation
    assert "supplierForm={showSupplierResidentWorkbench ? null : supplierForm}" in session_conversation
    assert "supplierPrompt={showSupplierResidentWorkbench ? null : supplierPrompt}" in session_conversation
    assert "@/modules/supplier/SupplierResidentWorkbench" in supplier_workbench_wrapper
    assert "<SupplierResidentWorkbench" in supplier_workbench_wrapper
    assert "@/modules/supplier/SupplierResidentWorkbench" in auxiliary_panels
    assert "listSupplierOrders()" in workbench
    assert "./supplierOrderHomeModel" in workbench
    assert "const uniqueOrders = uniqueSupplierOrders(nextOrders);" in workbench
    assert "setOrders(uniqueOrders);" in workbench
    assert "uniqueSupplierOrders(next.some((order) => order.id === updated.id) ? next : [updated, ...current])" in workbench
    assert "<SupplierOrderHome" in workbench
    assert "<SupplierOrderSessionPanel" in workbench
    assert "onOrderUpdated={updateOrderFromAction}" in workbench
    assert "void loadOrders();" in workbench
    assert "useSearchParams" in workbench
    assert 'searchParams.get("supplierOrderId")' in workbench
    assert "requestedOrderExists" in workbench
    assert "未在当前供应商实时订单列表中找到该订单" in workbench
    assert "supplier_orders" not in workbench
    assert "Array.isArray(orders)" in api
    assert "供应商订单接口响应格式不正确" in api


def test_supplier_order_timeline_model_is_owned_by_supplier_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    timeline_state = (
        FRONTEND_SRC / "components" / "useSessionConversationTimelineState.ts"
    ).read_text(encoding="utf-8")
    timeline_model = (
        FRONTEND_SRC / "modules" / "supplier" / "supplierOrderTimelineModel.ts"
    ).read_text(encoding="utf-8")

    assert "@/modules/supplier/supplierOrderTimelineModel" in timeline_state
    assert "@/modules/supplier/supplierOrderTimelineModel" not in session_conversation
    assert "@/modules/procurement/" not in timeline_model
    for marker in [
        "type SupplierOrderTimelineItem =",
        "type ConversationTimelineItem =",
        "function getSupplierOrderSession(",
        "function getSupplierResidentOrderTimelineItems(",
        "function buildTimelineItems(",
        "function supplierExceptionMessageSeq(",
        "function supplierExceptionTimelineOffset(",
        "function supplierOrderTimelineOrderNo(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "getSupplierOrderSession(",
        "getSupplierResidentOrderTimelineItems(",
        "buildTimelineItems(",
    ]:
        assert marker in timeline_state
    for marker in [
        "export type SupplierOrderTimelineItem =",
        "export function getSupplierOrderSession(",
        "export function getSupplierResidentOrderTimelineItems(",
        "export function buildTimelineItems<",
        "export function supplierExceptionMessageSeq(",
        "export function supplierExceptionTimelineOffset(",
        "export function supplierOrderTimelineOrderNo(",
    ]:
        assert marker in timeline_model
    assert "workflow.supplier.order_received" not in timeline_model
    assert "supplier_orders" not in timeline_model


def test_supplier_inquiry_response_form_is_owned_by_supplier_module() -> None:
    session_conversation = (FRONTEND_SRC / "components" / "SessionConversation.tsx").read_text(
        encoding="utf-8"
    )
    auxiliary_panels = (
        FRONTEND_SRC / "components" / "SessionConversationAuxiliaryPanels.tsx"
    ).read_text(encoding="utf-8")
    supplier_panel = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierInquiryResponsePanel.tsx"
    ).read_text(encoding="utf-8")
    supplier_model = (
        FRONTEND_SRC / "modules" / "supplier" / "supplierInquiryModel.ts"
    ).read_text(encoding="utf-8")
    supplier_hook = (
        FRONTEND_SRC / "modules" / "supplier" / "useSupplierInquiryResponse.ts"
    ).read_text(encoding="utf-8")

    assert "@/components/SessionConversationAuxiliaryPanels" in session_conversation
    assert "@/modules/supplier/SupplierInquiryResponsePanel" not in session_conversation
    assert "@/modules/supplier/SupplierInquiryResponsePanel" in auxiliary_panels
    assert "@/modules/supplier/useSupplierInquiryResponse" in session_conversation
    assert "function SupplierInquiryResponsePanel" not in session_conversation
    assert "export function SupplierInquiryResponsePanel" in supplier_panel
    for marker in [
        "type SupplierCandidate =",
        "type SupplierGroupDetail =",
        "type SupplierPrompt =",
        "function getSupplierPrompt(",
        "function latestSupplierPrompt(",
        "setSupplierForm",
        "function updateSupplierForm(",
        "function submitSupplierResponse(",
    ]:
        assert marker not in session_conversation
    for marker in [
        "export type SupplierCandidate =",
        "export type SupplierInquiryDetail =",
        "export type SupplierInquiryPrompt =",
        "export function latestSupplierPrompt(",
        "export function initialSupplierResponseForm(",
        "export function supplierPromptRequiresPrice(",
    ]:
        assert marker in supplier_model
    for marker in [
        "export function useSupplierInquiryResponse(",
        "submitProcurementSupplierResponse",
        "const [form, setForm]",
        "function updateForm(",
        "function submit(",
    ]:
        assert marker in supplier_hook


def test_supplier_order_session_models_are_owned_by_supplier_module() -> None:
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")
    session_model = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "supplierOrderSessionModel.ts"
    ).read_text(encoding="utf-8")
    shipment_model = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "supplierOrderShipmentModel.ts"
    ).read_text(encoding="utf-8")
    action_model = (
        FRONTEND_SRC / "modules" / "supplier" / "supplierOrderActionModel.ts"
    ).read_text(encoding="utf-8")

    assert "./supplierOrderSessionModel" in panel
    assert "./supplierOrderShipmentModel" in panel
    assert "./supplierOrderActionModel" in panel
    assert "@/modules/procurement/" not in session_model
    assert "@/modules/procurement/" not in shipment_model
    assert "@/modules/procurement/" not in action_model
    for marker in [
        "function detailDisplayRecord(",
        "function detailColumns(",
        "function detailTotals(",
        "function orderTaskHint(",
        "function existingLinePrices(",
        "function shipmentSelectionDefaults(",
        "function shipmentQtyDefaults(",
        "function shipmentRecordNo(",
    ]:
        assert marker not in panel
    for marker in [
        "export function detailDisplayRecord(",
        "export function detailColumns(",
        "export function detailTotals(",
        "export function orderTaskHint(",
        "export function existingLinePrices(",
    ]:
        assert marker in session_model
    for marker in [
        "export function supplierOrderActionSet(",
        "export function orderRequiresPrice(",
        "export function orderCanReply(",
        "export function orderCanShip(",
    ]:
        assert marker in action_model
    for marker in [
        "export function shipmentSelectionDefaults(",
        "export function shipmentQtyDefaults(",
        "export function shipmentRecordNo(",
    ]:
        assert marker in shipment_model


def test_supplier_order_detail_panel_is_split_from_session_panel() -> None:
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")
    detail_panel = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierOrderDetailPanel.tsx"
    ).read_text(encoding="utf-8")

    assert "./SupplierOrderDetailPanel" in panel
    assert "<SupplierOrderDetailPanel" in panel
    assert "const [linePrices, setLinePrices]" in panel
    assert "function setLinePrice(" in panel
    assert "const linePricePayload = rows.map(" in panel
    assert 'quotedPrice: numberOrNull(linePrices[index] ?? "")' in panel
    assert "linePrices: linePricePayload" in panel
    assert "replySupplierOrder(order.id, replyPayload)" in panel
    assert "onOrderUpdated?.(updated)" in panel
    assert "applyUpdatedOrder(updated)" in panel
    assert "applyUpdatedOrder(result.order)" in panel
    assert "const requiresPrice = orderRequiresPrice(order)" in panel
    assert "const canReply = orderCanReply(order)" in panel
    assert "const canShip = orderCanShip(order)" in panel
    assert "linePrices={linePrices}" in panel
    assert "onLinePriceChange={setLinePrice}" in panel
    for marker in [
        "export function SupplierOrderDetailPanel(",
        "type SupplierOrderDetailPanelProps =",
        "rows.map((detail, index) => detailDisplayRecord(detail, index))",
        "detailColumns(detailRecords)",
        "detailTotals(rows)",
        "料单明细",
        "逐项填价",
        "当前订单没有返回明细。",
        "placeholder=\"报价\"",
        "disabled={!canReply}",
        "requiresPrice ? <th>报价</th> : null",
        "colSpan={detailColumnKeys.length + (requiresPrice ? 1 : 0) || 1}",
        "value={linePrices[index] ?? \"\"}",
        "onLinePriceChange(index, event.target.value)",
    ]:
        assert marker in detail_panel
    for marker in [
        "detailRecords.map(",
        "detailColumnKeys.map(",
        "detailTotals(rows)",
        "料单明细",
        "逐项填价",
        "当前订单没有返回明细。",
        "placeholder=\"报价\"",
        "onLinePriceChange(index, event.target.value)",
    ]:
        assert marker not in panel
    for marker in [
        "replySupplierOrder",
        "type SupplierOrderReplyInput",
        "linePricePayload",
        "finalConfirmedPrice",
        "const [linePrices",
        "useState",
    ]:
        assert marker not in detail_panel


def test_supplier_order_header_is_split_from_session_panel() -> None:
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")
    header = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierOrderHeader.tsx"
    ).read_text(encoding="utf-8")

    assert "./SupplierOrderHeader" in panel
    assert "<SupplierOrderHeader" in panel
    for marker in [
        "function orderInfoRows(",
        "className=\"supplier-order-hero\"",
        "className=\"supplier-order-info-grid\"",
        "orderTaskTitle(requiresPrice)",
        "orderNo(order)",
    ]:
        assert marker not in panel
        assert marker in header
    for marker in [
        "export function SupplierOrderHeader(",
        "candidateSuppliersFrom(order)",
        "orderInfoRows(order, detailCount)",
        "orderStatusLabel(order.status)",
    ]:
        assert marker in header


def test_supplier_order_reply_panel_is_split_from_session_panel() -> None:
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")
    reply_panel = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierOrderReplyPanel.tsx"
    ).read_text(encoding="utf-8")

    assert "./SupplierOrderReplyPanel" in panel
    assert "<SupplierOrderReplyPanel" in panel
    assert "async function submitReply(" in panel
    assert "replySupplierOrder(order.id, replyPayload)" in panel
    assert "type SupplierOrderReplyInput" in panel
    for marker in [
        "export function SupplierOrderReplyPanel(",
        "type SupplierOrderReplyPanelProps =",
        "报价回复",
        "接单回复",
        "要求交期",
        "订单交期",
        "orderDeliveryDate(order)",
        "placeholder={lineTotal > 0 ?",
        "onFinalPriceChange(event.target.value)",
        "onRemarkChange(event.target.value)",
        "onSubmitReply(false)",
        "onSubmitReply(true)",
        "supplier-state-note",
        "orderTaskHint(order, requiresPrice)",
    ]:
        assert marker in reply_panel
    for marker in [
        "报价回复",
        "接单回复",
        "要求交期",
        "订单交期",
        "workflow-actions",
        "onFinalPriceChange(event.target.value)",
        "onRemarkChange(event.target.value)",
        "onSubmitReply(false)",
        "onSubmitReply(true)",
        "supplier-state-note",
    ]:
        assert marker not in panel
    for marker in [
        "onDeliveryDateChange",
        "onDeliveryDaysChange",
        "setDeliveryDate",
        "setDeliveryDays",
        "placeholder=\"交期",
        "deliveryDays",
    ]:
        assert marker not in reply_panel


def test_supplier_order_shipment_panel_is_split_from_session_panel() -> None:
    panel = (
        FRONTEND_SRC
        / "modules"
        / "supplier"
        / "SupplierOrderSessionPanel.tsx"
    ).read_text(encoding="utf-8")
    shipment_panel = (
        FRONTEND_SRC / "modules" / "supplier" / "SupplierOrderShipmentPanel.tsx"
    ).read_text(encoding="utf-8")

    assert "./SupplierOrderShipmentPanel" in panel
    assert "<SupplierOrderShipmentPanel" in panel
    assert "async function submitShipment(" in panel
    assert "setShipmentOptionSelected(" in panel
    assert "setShipmentQuantity(" in panel
    for marker in [
        "export function SupplierOrderShipmentPanel(",
        "type SupplierOrderShipmentPanelProps =",
        "shipmentRecords.map(",
        "shipmentRecordPayload(record)",
        "shipmentRecordDetails(record)",
        "shipmentRecordQuantity(record)",
        "shipmentOptions.map(",
        "supplier-shipment-toolbar",
        "supplier-shipment-card",
        "onShipmentSelectionChange(key, event.target.checked)",
        "onShipmentQtyChange(key, event.target.value)",
    ]:
        assert marker in shipment_panel
    for marker in [
        "shipmentRecords.map(",
        "shipmentRecordPayload(record)",
        "shipmentRecordDetails(record)",
        "shipmentRecordQuantity(record)",
        "shipmentOptions.map(",
        "supplier-shipment-toolbar",
        "supplier-shipment-card",
        "onShipmentSelectionChange(key, event.target.checked)",
        "onShipmentQtyChange(key, event.target.value)",
    ]:
        assert marker not in panel

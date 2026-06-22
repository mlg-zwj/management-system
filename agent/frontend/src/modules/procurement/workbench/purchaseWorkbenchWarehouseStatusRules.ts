import { compactDisplayText } from "./utils";

export const PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS = [
  "warehouseStatusLabel",
  "warehouse_status_label",
  "warehouseStatus",
  "warehouse_status",
  "inventoryStatusLabel",
  "inventory_status_label",
  "inventoryStatus",
  "inventory_status",
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "allocationStatusLabel",
  "allocation_status_label",
  "allocationStatus",
  "allocation_status",
  "stockStatusLabel",
  "stock_status_label",
  "stockStatus",
  "stock_status",
  "checkStatusLabel",
  "check_status_label",
  "checkStatus",
  "check_status",
  "qualityStatusLabel",
  "quality_status_label",
  "qualityStatus",
  "quality_status",
];

export const PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS = [
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "stockInStatusLabel",
  "stock_in_status_label",
  "stockInStatus",
  "stock_in_status",
  "receiptStatusLabel",
  "receipt_status_label",
  "receiptStatus",
  "receipt_status",
];

export const PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS = [
  "arrivalStatusLabel",
  "arrival_status_label",
  "arrivalStatus",
  "arrival_status",
  "receiveStatusLabel",
  "receive_status_label",
  "receiveStatus",
  "receive_status",
];

export const PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS = [
  "deliveryStatusLabel",
  "delivery_status_label",
  "deliveryStatus",
  "delivery_status",
  "shipmentStatusLabel",
  "shipment_status_label",
  "shipmentStatus",
  "shipment_status",
  "planStatusLabel",
  "plan_status_label",
  "planStatus",
  "plan_status",
];

export function normalizedWarehouseStatusText(value: unknown) {
  const text = compactDisplayText(value);
  if (!text) {
    return null;
  }
  const normalized = text.toLowerCase();
  if (["completed", "complete", "done", "inbounded", "stocked", "received"].includes(normalized)) {
    return "已入库";
  }
  if (["partial", "partially_inbound", "partial_inbound", "partially_received"].includes(normalized)) {
    return "部分入库";
  }
  if (["not_shipped", "undelivered", "not_delivered"].includes(normalized) || text === "未发货") {
    return "未发货";
  }
  if (["partial_delivery", "partially_delivered", "partial_shipped"].includes(normalized) || text === "部分发货") {
    return "部分发货，待到货";
  }
  if (["delivered", "delivery_complete", "delivery_completed"].includes(normalized) || text === "已发货完成") {
    return "已发货，待到货";
  }
  if (["arrived", "arrival_confirmed", "received_pending_inbound"].includes(normalized)) {
    return "已到货，待入库";
  }
  if (["shipping", "shipped", "delivering", "delivery_created", "supplier_delivery_created"].includes(normalized)) {
    return "已发货，待到货";
  }
  if (["pending", "created", "draft", "waiting", "not_inbound", "not_received"].includes(normalized)) {
    return "未入库";
  }
  if (normalized === "1") {
    return "已入库";
  }
  if (normalized === "0") {
    return "未入库";
  }
  return text;
}

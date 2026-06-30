import type { ProcurementOrderAssignment } from "@/lib/api";
import { isRecord } from "./supplierOrderSessionModel";

function stringList(value: unknown) {
  return Array.isArray(value)
    ? value
        .map((item) => (typeof item === "string" ? item.trim() : ""))
        .filter((item) => item.length > 0)
    : [];
}

export function supplierOrderActionSet(order: ProcurementOrderAssignment) {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const erpItem = isRecord(order.payload.erpExecutionItem) ? order.payload.erpExecutionItem : {};
  const orderErpItem = isRecord(orderPayload.erpExecutionItem) ? orderPayload.erpExecutionItem : {};
  return new Set([
    ...stringList(order.payload.actions),
    ...stringList(orderPayload.actions),
    ...stringList(erpItem.actions),
    ...stringList(orderErpItem.actions),
  ]);
}

export function orderRequiresPrice(order: ProcurementOrderAssignment) {
  const actions = supplierOrderActionSet(order);
  if (actions.has("submit_quote")) {
    return true;
  }
  if (actions.has("accept_order") || actions.has("reject_order")) {
    return false;
  }
  return order.payload.requiresPrice !== false;
}

export function orderCanReply(order: ProcurementOrderAssignment) {
  const actions = supplierOrderActionSet(order);
  if (actions.has("submit_quote") || actions.has("accept_order") || actions.has("reject_order")) {
    return true;
  }
  return orderRequiresPrice(order)
    ? ["published", "quote_pending", "quoted", "rejected"].includes(order.status)
    : ["published", "pending_acceptance"].includes(order.status);
}

export function orderCanShip(order: ProcurementOrderAssignment) {
  return supplierOrderActionSet(order).has("create_delivery")
    || ["accepted", "exception_reported"].includes(order.status);
}

export function orderCanReportException(order: ProcurementOrderAssignment) {
  return orderCanShip(order);
}

import type {
  BuyerProcurementTask,
  BuyerQuoteNotification,
  ProcurementPurchaseOrder,
} from "@/lib/api";
import { procurementDocumentLabel } from "@/modules/procurement/procurementDisplayLabels";

import { compactDisplayText, firstCompactText, getRecord } from "./utils";

export function quoteOrderFrom(notification: BuyerQuoteNotification): ProcurementPurchaseOrder | null {
  const order = getRecord(notification.order);
  if (!order || typeof order.id !== "string") {
    return null;
  }
  return order as ProcurementPurchaseOrder;
}

export function buyerQuoteDetails(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const details = payload.details;
  return Array.isArray(details)
    ? details.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

export function purchaseOrderDisplayLabel(order: ProcurementPurchaseOrder) {
  const payload = getRecord(order.payload) ?? {};
  const concreteOrderNo = firstCompactText(
    [order as unknown as Record<string, unknown>, payload],
    ["orderNo", "externalOrderNo", "purchaseOrderNo"],
  );
  if (concreteOrderNo && /^(PO|PG)/i.test(concreteOrderNo)) {
    return concreteOrderNo;
  }
  return procurementDocumentLabel(
    [
      order.orderNo,
      firstCompactText([payload], ["orderNo", "externalOrderNo", "purchaseOrderNo"]),
      order.requestNo,
      firstCompactText([payload], ["requestNo", "purchaseRequestNo", "businessNo"]),
      order.externalOrderId,
    ],
    "当前订单",
  ) ?? "当前订单";
}

export function buyerTaskDisplayLabel(task: BuyerProcurementTask) {
  const erpPayload = getRecord(task.erpPayload) ?? {};
  const detailRecords = buyerTaskNestedRecords(task);
  const records = [task as unknown as Record<string, unknown>, erpPayload, ...detailRecords];
  return procurementDocumentLabel(
    [
      task.orderNo,
      firstCompactText(records, ["orderNo", "externalOrderNo", "purchaseOrderNo"]),
      task.requestNo,
      firstCompactText(records, ["requestNo", "purchaseRequestNo", "businessNo"]),
      task.externalOrderId,
      firstCompactText(records, [
        "groupNo",
        "group_no",
        "splitGroupNo",
        "split_group_no",
        "erpSplitGroupNo",
        "erp_split_group_no",
      ]),
    ],
    "待拆单采购任务",
  ) ?? "待拆单采购任务";
}

function buyerTaskNestedRecords(task: BuyerProcurementTask) {
  const records: Record<string, unknown>[] = [];
  if (Array.isArray(task.details)) {
    task.details.forEach((item) => {
      const record = getRecord(item);
      if (record) {
        records.push(record);
      }
    });
  }
  if (Array.isArray(task.splitGroups)) {
    task.splitGroups.forEach((group) => {
      const groupRecord = getRecord(group);
      if (groupRecord) {
        records.push(groupRecord);
      }
      const groupDetails = groupRecord?.details;
      if (Array.isArray(groupDetails)) {
        groupDetails.forEach((item) => {
          const record = getRecord(item);
          if (record) {
            records.push(record);
          }
        });
      }
    });
  }
  return records;
}

export function buyerQuoteDisplayLabel(notification: BuyerQuoteNotification) {
  const order = quoteOrderFrom(notification);
  return procurementDocumentLabel(
    [
      notification.orderNo,
      notification.requestNo,
      order ? purchaseOrderDisplayLabel(order) : null,
    ],
    "当前订单",
  ) ?? "当前订单";
}

function normalizedWorkbenchLinkKey(value: unknown) {
  const text = compactDisplayText(value);
  return text ? text.toUpperCase() : null;
}

export function addWorkbenchLinkKeys(target: Set<string>, values: unknown[]) {
  values.forEach((value) => {
    const key = normalizedWorkbenchLinkKey(value);
    if (key) {
      target.add(key);
    }
  });
}

export function purchaseOrderLinkKeys(order: ProcurementPurchaseOrder | Record<string, unknown>) {
  const payload = getRecord(order.payload);
  const erpPayload = getRecord(payload?.erpPayload);
  const buyerTask = getRecord(erpPayload?.buyerTask) ?? getRecord(payload?.buyerTask);
  const keys = new Set<string>();
  addWorkbenchLinkKeys(keys, [
    order.requestKey,
    order.requestNo,
    order.orderNo,
    order.externalOrderId,
    payload?.requestKey,
    payload?.requestNo,
    payload?.orderNo,
    payload?.externalOrderNo,
    erpPayload?.requestKey,
    erpPayload?.requestNo,
    erpPayload?.orderNo,
    erpPayload?.externalOrderNo,
    buyerTask?.requestKey,
    buyerTask?.requestNo,
    buyerTask?.orderNo,
  ]);
  return keys;
}

export function buyerTaskLinkKeys(task: BuyerProcurementTask) {
  const erpPayload = getRecord(task.erpPayload);
  const keys = new Set<string>();
  addWorkbenchLinkKeys(keys, [
    task.requestKey,
    task.requestNo,
    task.orderNo,
    task.externalOrderId,
    task.externalRequestId,
    erpPayload?.requestKey,
    erpPayload?.requestNo,
    erpPayload?.orderNo,
    erpPayload?.externalOrderNo,
    erpPayload?.requestId,
  ]);
  return keys;
}

export function hasWorkbenchLinkMatch(left: Set<string>, right: Set<string>) {
  for (const key of left) {
    if (right.has(key)) {
      return true;
    }
  }
  return false;
}

export function purchaseProjectLabel(orderLabel: string) {
  const normalized = orderLabel.trim();
  const moldMatch = normalized.match(/^(M\d{4,})(?:[.-]?P\d+)?/i);
  if (moldMatch) {
    return moldMatch[1];
  }
  const dotIndex = normalized.search(/[.-]P\d+/i);
  if (dotIndex > 0) {
    return normalized.slice(0, dotIndex);
  }
  return normalized || "当前项目";
}

import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchGroup,
} from "./types";
import {
  purchaseStatusFromRaw,
} from "./purchaseWorkbenchStatusModel";
import {
  groupPurchaseWorkbenchDetails,
} from "./purchaseWorkbenchRawDetailModel";
import {
  expandPurchaseWorkbenchRecords,
} from "./purchaseWorkbenchRawRecordModel";
import { purchaseWorkbenchDeadlineLabel } from "./purchaseWorkbenchDeadlineModel";
import {
  firstMoldLabel,
  materialGroupLabelFromRecords,
} from "./purchaseWorkbenchMaterialGroupModel";
import {
  groupTitleLabelFromRecords,
  splitTypeLabelFromRecords,
} from "./purchaseWorkbenchSplitGroupLabelModel";
import {
  buyerQuoteDetails,
  buyerQuoteDisplayLabel,
  purchaseProjectLabel,
  quoteOrderFrom,
} from "./purchaseWorkbenchSourceModel";
import {
  createPurchaseWorkbenchGroup,
  firstWorkbenchText,
  uniqueCompactTexts,
} from "./purchaseWorkbenchGroupModel";
import {
  getRecord,
} from "./utils";

export function purchaseWorkbenchGroupsFromQuote(item: BuyerQuoteTimelineItem): PurchaseWorkbenchGroup[] {
  const notification = item.notification;
  const details = buyerQuoteDetails(notification);
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const sourceRecords = expandPurchaseWorkbenchRecords([notification, order, payload, erpPayload]);
  const orderLabel = buyerQuoteDisplayLabel(notification);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const status = purchaseStatusFromRaw(notification.status ?? order?.status ?? "quoted");
  const assignments = Array.isArray(order?.assignments) ? order.assignments : [];
  const orderSupplierIds = [
    notification.orderSupplierId,
    ...assignments.map((assignment) => assignment.id),
  ].filter((id): id is string => Boolean(id));
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const quoteSourceRecords = expandPurchaseWorkbenchRecords([
    payload,
    erpPayload,
    notification.quoteResult,
    ...assignmentRecords,
  ]);
  const erpOrderId = firstWorkbenchText(
    quoteSourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id"],
  );
  const groupNo = firstWorkbenchText(
    quoteSourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  const supplierCode = firstWorkbenchText(quoteSourceRecords, ["supplierCode", "supplier_code", "partnerCode"]);
  const dispatchIds = uniqueCompactTexts(quoteSourceRecords, [
    "dispatchId",
    "dispatch_id",
    "erpDispatchId",
    "erp_dispatch_id",
    "supplierDispatchId",
    "supplier_dispatch_id",
  ]);
  const taskIds = uniqueCompactTexts(quoteSourceRecords, ["taskId", "task_id", "followupTaskId", "followup_task_id"]);
  const quoteDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  return groupPurchaseWorkbenchDetails(details, {
    sourceRecords,
    fallbackProjectLabel,
    fallbackMaterialTypeLabel: materialGroupLabelFromRecords(sourceRecords, details, "物料"),
    fallbackGroupLabel: groupTitleLabelFromRecords(sourceRecords, "拆单组"),
    fallbackSplitTypeLabel: splitTypeLabelFromRecords(sourceRecords, details),
    fallbackStatusLabel: status.label,
  }).map((group, index) =>
    createPurchaseWorkbenchGroup({
      id: `quote:${notification.id}:${group.projectLabel}:${group.materialTypeLabel}:${group.label}:${index}`,
      projectLabel: group.projectLabel,
      orderLabel,
      rawOrderLabel: orderLabel,
      label: group.label,
      ruleLabel: group.ruleLabel,
      moldNo: group.projectLabel,
      materialTypeLabel: group.materialTypeLabel,
      queryOrderNo: notification.orderNo ?? order?.orderNo,
      requestNo: notification.requestNo ?? order?.requestNo,
      requestKey: order?.requestKey,
      externalOrderId: order?.externalOrderId,
      erpOrderId,
      groupNo,
      supplierCode,
      sourceOrderId: order?.id ?? notification.purchaseOrderId,
      deadlineLabel: purchaseWorkbenchDeadlineLabel(sourceRecords, group.details) ?? quoteDeadlineLabel,
      orderSupplierIds,
      dispatchIds,
      taskIds,
      totalCount: group.details.length || notification.detailCount || 0,
      statusLabel: status.label,
      statusTone: status.tone,
      supplierName: notification.supplierName ?? notification.supplierCode,
      details: group.details,
      sourceRecords: quoteSourceRecords,
    }),
  );
}

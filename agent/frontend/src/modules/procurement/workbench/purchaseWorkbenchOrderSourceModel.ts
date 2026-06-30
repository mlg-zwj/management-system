import type { ProcurementPurchaseOrder } from "@/lib/api";
import type { PurchaseWorkbenchGroup } from "./types";
import {
  splitGroupDetailCount,
  splitGroupKey,
} from "./splitTaskHelpers";
import {
  purchaseWorkbenchEffectiveDetails,
} from "./purchaseWorkbenchDeliveryMetricMergeModel";
import {
  purchaseStatusFromRaw,
} from "./purchaseWorkbenchStatusModel";
import {
  groupPurchaseWorkbenchDetails,
} from "./purchaseWorkbenchRawDetailModel";
import {
  detailRowsFromRecord,
  expandPurchaseWorkbenchRecords,
} from "./purchaseWorkbenchRawRecordModel";
import { purchaseWorkbenchDeadlineLabel } from "./purchaseWorkbenchDeadlineModel";
import {
  firstMoldLabel,
  materialGroupLabel,
  materialGroupLabelFromRecords,
} from "./purchaseWorkbenchMaterialGroupModel";
import {
  groupTitleLabelFromRecords,
  splitTypeLabelFromRecords,
} from "./purchaseWorkbenchSplitGroupLabelModel";
import { purchaseWorkbenchDeliveredTotal, purchaseWorkbenchProgressTotal } from "./purchaseWorkbenchDetailQuantityModel";
import {
  purchaseOrderDisplayLabel,
  purchaseProjectLabel,
} from "./purchaseWorkbenchSourceModel";
import {
  createPurchaseWorkbenchGroup,
  firstWorkbenchText,
  uniqueCompactTexts,
} from "./purchaseWorkbenchGroupModel";
import {
  firstCompactText,
  firstPositiveNumber,
  getRecord,
  getRecordArray,
} from "./utils";
import { pendingSplitTaskFromOrder } from "./purchaseWorkbenchPendingSplitTaskModel";

export function purchaseWorkbenchGroupsFromOrder(order: ProcurementPurchaseOrder): PurchaseWorkbenchGroup[] {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const sourceRecords = expandPurchaseWorkbenchRecords([order, payload, erpPayload]);
  const orderLabel = purchaseOrderDisplayLabel(order);
  const details = detailRowsFromRecord(payload);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const assignments = Array.isArray(order.assignments) ? order.assignments : [];
  const assignmentStatuses = assignments.map((assignment) => assignment.status);
  const status = purchaseStatusFromRaw(order.status, {
    businessStage: order.businessStage,
    priceStatus: order.priceStatus,
    assignmentStatuses,
  });
  const supplierName =
    firstCompactText(
      assignments.map((assignment) => ({
        supplierName: assignment.supplierName,
        supplierCode: assignment.supplierCode,
      })),
      ["supplierName", "supplierCode"],
    ) ?? undefined;
  const orderSupplierIds = assignments.map((assignment) => assignment.id).filter((id): id is string => Boolean(id));
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const erpOrderId = firstWorkbenchText(
    sourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id"],
  );
  const groupNo = firstWorkbenchText(
    sourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  const supplierCode = firstWorkbenchText(assignmentRecords, ["supplierCode", "supplier_code", "partnerCode"]);
  const dispatchIds = uniqueCompactTexts(assignmentRecords, [
    "dispatchId",
    "dispatch_id",
    "erpDispatchId",
    "erp_dispatch_id",
    "supplierDispatchId",
    "supplier_dispatch_id",
  ]);
  const taskIds = uniqueCompactTexts(assignmentRecords, ["taskId", "task_id", "followupTaskId", "followup_task_id"]);
  const orderDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  const splitGroups = getRecordArray(payload.splitGroups).length
    ? getRecordArray(payload.splitGroups)
    : getRecordArray(payload.groups);
  const pendingSplitTask = pendingSplitTaskFromOrder(order, payload, erpPayload, details, splitGroups);
  const groupStatus = pendingSplitTask ? { label: "待拆单", tone: "pending" as const } : status;
  const shouldUseDetailLineCount = ["pending", "active", "success"].includes(groupStatus.tone);
  const groups =
    splitGroups.length > 0
      ? splitGroups.flatMap((group, index) => {
          const groupDetails = purchaseWorkbenchEffectiveDetails(group, details);
          const totalCount =
            firstPositiveNumber([group], ["detailCount", "itemCount", "materialCount"]) ??
            splitGroupDetailCount(group, details) ??
            groupDetails.length;
          const fallbackMaterialTypeLabel = materialGroupLabel(
            group,
            groupDetails.length > 0 ? groupDetails : details,
            "物料",
          );
          const groupSourceRecords = expandPurchaseWorkbenchRecords([group, ...sourceRecords]);
          const fallbackSplitTypeLabel = splitTypeLabelFromRecords(
            groupSourceRecords,
            groupDetails.length > 0 ? groupDetails : details,
          );
          const groupDeadlineLabel = purchaseWorkbenchDeadlineLabel(groupSourceRecords, groupDetails) ?? orderDeadlineLabel;
          const progressTotalCount = purchaseWorkbenchProgressTotal([group], groupDetails, totalCount);
          const deliveredCount = purchaseWorkbenchDeliveredTotal([group], groupDetails);
          return groupPurchaseWorkbenchDetails(groupDetails, {
            sourceRecords: groupSourceRecords,
            fallbackProjectLabel,
            fallbackMaterialTypeLabel,
            fallbackGroupLabel: groupTitleLabelFromRecords(groupSourceRecords, splitGroupKey(group, index)),
            fallbackSplitTypeLabel,
            fallbackStatusLabel: groupStatus.label,
          }).map((detailGroup, detailGroupIndex) =>
            createPurchaseWorkbenchGroup({
              id: `order:${order.id}:${splitGroupKey(group, index)}:${detailGroup.projectLabel}:${detailGroup.materialTypeLabel}:${detailGroup.label}:${detailGroupIndex}`,
              projectLabel: detailGroup.projectLabel,
              orderLabel,
              rawOrderLabel: orderLabel,
              label: detailGroup.label,
              ruleLabel: detailGroup.ruleLabel,
              moldNo: detailGroup.projectLabel,
              materialTypeLabel: detailGroup.materialTypeLabel,
              queryOrderNo: order.orderNo,
              requestNo: order.requestNo,
              requestKey: order.requestKey,
              externalOrderId: order.externalOrderId,
              erpOrderId,
              groupNo,
              supplierCode,
              sourceOrderId: order.id,
              deadlineLabel: purchaseWorkbenchDeadlineLabel(groupSourceRecords, detailGroup.details) ?? groupDeadlineLabel,
              orderSupplierIds,
              dispatchIds,
              taskIds,
              totalCount: shouldUseDetailLineCount
                ? detailGroup.details.length || totalCount
                : purchaseWorkbenchProgressTotal([group], detailGroup.details, progressTotalCount),
              completedCount: shouldUseDetailLineCount
                ? 0
                : purchaseWorkbenchDeliveredTotal([group], detailGroup.details) ?? deliveredCount,
              statusLabel: groupStatus.label,
              statusTone: groupStatus.tone,
              supplierName,
              details: detailGroup.details,
              sourceRecords: groupSourceRecords,
              buyerTask: pendingSplitTask,
              buyerTaskGroupKey: pendingSplitTask ? splitGroupKey(group, index) : undefined,
              buyerTaskGroupName: pendingSplitTask ? groupTitleLabelFromRecords(groupSourceRecords, splitGroupKey(group, index)) : undefined,
            }),
          );
        })
      : groupPurchaseWorkbenchDetails(details, {
          sourceRecords,
          fallbackProjectLabel,
          fallbackMaterialTypeLabel: materialGroupLabelFromRecords(sourceRecords, details, "物料"),
          fallbackGroupLabel: groupTitleLabelFromRecords(sourceRecords, "拆单组"),
          fallbackSplitTypeLabel: splitTypeLabelFromRecords(sourceRecords, details),
          fallbackStatusLabel: groupStatus.label,
        }).map((group, index) => {
          const fallbackTotalCount =
            group.details.length ||
            firstPositiveNumber([payload, erpPayload], ["detailCount", "itemCount", "materialCount", "totalCount"]) ||
            0;
          return createPurchaseWorkbenchGroup({
            id: `order:${order.id}:material:${group.projectLabel}:${group.materialTypeLabel}:${group.label}:${index}`,
            projectLabel: group.projectLabel,
            orderLabel,
            rawOrderLabel: orderLabel,
            label: group.label,
            ruleLabel: group.ruleLabel,
            moldNo: group.projectLabel,
            materialTypeLabel: group.materialTypeLabel,
            queryOrderNo: order.orderNo,
            requestNo: order.requestNo,
            requestKey: order.requestKey,
            externalOrderId: order.externalOrderId,
            erpOrderId,
            groupNo,
            supplierCode,
            sourceOrderId: order.id,
            deadlineLabel: purchaseWorkbenchDeadlineLabel(sourceRecords, group.details) ?? orderDeadlineLabel,
            orderSupplierIds,
            dispatchIds,
            taskIds,
            totalCount: shouldUseDetailLineCount
              ? group.details.length || fallbackTotalCount
              : purchaseWorkbenchProgressTotal([payload, erpPayload], group.details, fallbackTotalCount),
            completedCount: shouldUseDetailLineCount
              ? 0
              : purchaseWorkbenchDeliveredTotal([payload, erpPayload], group.details),
            statusLabel: groupStatus.label,
            statusTone: groupStatus.tone,
            supplierName,
            details: group.details,
            sourceRecords,
            buyerTask: pendingSplitTask,
            buyerTaskGroupKey: pendingSplitTask ? "material" : undefined,
            buyerTaskGroupName: pendingSplitTask ? group.label : undefined,
          });
        });
  return groups;
}

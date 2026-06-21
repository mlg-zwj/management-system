import type {
  BuyerProcurementTaskTimelineItem,
  PurchaseWorkbenchGroup,
} from "./types";
import {
  splitGroupDetailCount,
  splitGroupKey,
  splitGroupName,
  taskDetails,
  taskSplitGroups,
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
  buyerTaskDisplayLabel,
  purchaseProjectLabel,
} from "./purchaseWorkbenchSourceModel";
import {
  createPurchaseWorkbenchGroup,
  firstWorkbenchText,
} from "./purchaseWorkbenchGroupModel";
import {
  firstPositiveNumber,
  getRecord,
} from "./utils";

export function purchaseWorkbenchGroupsFromTask(item: BuyerProcurementTaskTimelineItem): PurchaseWorkbenchGroup[] {
  const task = item.task;
  const details = taskDetails(task);
  const groups = taskSplitGroups(task);
  const orderLabel = buyerTaskDisplayLabel(task);
  const erpPayload = getRecord(task.erpPayload);
  const sourceRecords = expandPurchaseWorkbenchRecords([task, erpPayload]);
  const fallbackProjectLabel =
    firstMoldLabel([erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const status = purchaseStatusFromRaw(task.status, {
    priceStatus: task.priceStatus,
  });
  const taskDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  const taskErpOrderId = firstWorkbenchText(
    sourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id", "requestId", "request_id"],
  );
  const taskGroupNo = firstWorkbenchText(
    sourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  return groups.flatMap((group, index) => {
    const buyerTaskGroupKey = splitGroupKey(group, index);
    const groupDetails = purchaseWorkbenchEffectiveDetails(group, details);
    const totalCount =
      firstPositiveNumber([group], ["detailCount", "itemCount", "materialCount"]) ??
      splitGroupDetailCount(group, details) ??
      groupDetails.length;
    const groupSourceRecords = expandPurchaseWorkbenchRecords([group, ...sourceRecords]);
    const buyerTaskGroupName = groupTitleLabelFromRecords(groupSourceRecords, splitGroupName(group, index));
    const fallbackLabel = materialGroupLabelFromRecords(
      groupSourceRecords,
      groupDetails.length > 0 ? groupDetails : details,
      "物料",
    );
    const groupDeadlineLabel = purchaseWorkbenchDeadlineLabel(groupSourceRecords, groupDetails) ?? taskDeadlineLabel;
    return groupPurchaseWorkbenchDetails(groupDetails, {
      sourceRecords: groupSourceRecords,
      fallbackProjectLabel,
      fallbackMaterialTypeLabel: fallbackLabel,
      fallbackGroupLabel: groupTitleLabelFromRecords(groupSourceRecords, splitGroupKey(group, index)),
      fallbackSplitTypeLabel: splitTypeLabelFromRecords(
        groupSourceRecords,
        groupDetails.length > 0 ? groupDetails : details,
      ),
      fallbackStatusLabel: status.label,
    }).map((detailGroup, detailGroupIndex) =>
      createPurchaseWorkbenchGroup({
        id: `task:${task.id}:${splitGroupKey(group, index)}:${detailGroup.projectLabel}:${detailGroup.materialTypeLabel}:${detailGroup.label}:${detailGroupIndex}`,
        projectLabel: detailGroup.projectLabel,
        orderLabel,
        rawOrderLabel: orderLabel,
        label: detailGroup.label,
        ruleLabel: detailGroup.ruleLabel,
        moldNo: detailGroup.projectLabel,
        materialTypeLabel: detailGroup.materialTypeLabel,
        queryOrderNo: task.orderNo,
        requestNo: task.requestNo,
        requestKey: task.requestKey,
        externalOrderId: task.externalOrderId,
        erpOrderId: taskErpOrderId,
        groupNo: firstWorkbenchText(groupSourceRecords, [
          "groupNo",
          "group_no",
          "splitGroupNo",
          "split_group_no",
          "erpSplitGroupNo",
          "erp_split_group_no",
        ]) ?? taskGroupNo,
        sourceOrderId: task.id,
        deadlineLabel: purchaseWorkbenchDeadlineLabel(groupSourceRecords, detailGroup.details) ?? groupDeadlineLabel,
        totalCount: detailGroup.details.length || totalCount,
        statusLabel: status.label,
        statusTone: status.tone,
        details: detailGroup.details,
        sourceRecords: groupSourceRecords,
        buyerTask: task,
        buyerTaskGroupKey,
        buyerTaskGroupName,
      }),
    );
  });
}

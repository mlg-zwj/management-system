import type { PurchaseWorkbenchDetail, PurchaseWorkbenchOrderNode } from "./types";

import {
  purchaseWorkbenchDetailMergeKey,
  purchaseWorkbenchDetailProgressScore,
} from "./purchaseWorkbenchDetailModel";
import { dedupePurchaseWorkbenchDetails } from "./purchaseWorkbenchDetailIdentityModel";
import {
  detailRowsFromRecord,
  expandPurchaseWorkbenchRecords,
} from "./purchaseWorkbenchRawRecordModel";
import {
  normalizePurchaseWorkbenchDetail,
} from "./purchaseWorkbenchDetailNormalizeModel";
import {
  firstMoldLabel,
  materialGroupLabelFromRecords,
} from "./purchaseWorkbenchMaterialGroupModel";
import { splitTypeLabelFromRecords } from "./purchaseWorkbenchSplitGroupLabelModel";
import { purchaseProjectLabel } from "./purchaseWorkbenchSourceModel";
import { getRecord } from "./utils";

export function purchaseWorkbenchOrderDeliveryDetails(order: PurchaseWorkbenchOrderNode) {
  const byId = new Map<string, PurchaseWorkbenchDetail>();
  const pushDetail = (detail: PurchaseWorkbenchDetail) => {
    const key = purchaseWorkbenchDetailMergeKey(detail) || `${detail.id}:${detail.itemName}:${detail.specification}`;
    const current = byId.get(key);
    if (!current || purchaseWorkbenchDetailProgressScore(detail) > purchaseWorkbenchDetailProgressScore(current)) {
      byId.set(key, detail);
    }
  };
  for (const group of order.groups) {
    for (const detail of group.details) {
      pushDetail(detail);
    }
  }
  if (!order.sourceOrder) {
    return Array.from(byId.values());
  }

  const sourceOrder = order.sourceOrder;
  const payload = getRecord(sourceOrder.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const assignments = Array.isArray(sourceOrder.assignments) ? sourceOrder.assignments : [];
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const rawDetails = dedupePurchaseWorkbenchDetails([
    ...detailRowsFromRecord(sourceOrder as unknown as Record<string, unknown>),
    ...detailRowsFromRecord(payload),
    ...detailRowsFromRecord(erpPayload),
    ...assignments.flatMap((assignment) => [
      ...detailRowsFromRecord(assignment as unknown as Record<string, unknown>),
      ...detailRowsFromRecord(getRecord(assignment.payload)),
      ...detailRowsFromRecord(getRecord(assignment.reply)),
      ...detailRowsFromRecord(getRecord(assignment.order)),
    ]),
  ]);
  const sourceRecords = expandPurchaseWorkbenchRecords([
    sourceOrder as unknown as Record<string, unknown>,
    payload,
    erpPayload,
    ...assignmentRecords,
  ]);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload, ...assignmentRecords], order.label) ?? purchaseProjectLabel(order.label);
  const fallbackMaterialTypeLabel = materialGroupLabelFromRecords(sourceRecords, rawDetails, "物料");
  const fallbackSplitTypeLabel = splitTypeLabelFromRecords(sourceRecords, rawDetails);
  const fallbackStatusLabel = order.statusLabel;
  rawDetails.forEach((detail, index) =>
    pushDetail(
      normalizePurchaseWorkbenchDetail(detail, index, {
        sourceRecords,
        fallbackMoldNo: fallbackProjectLabel,
        fallbackMaterialTypeLabel,
        fallbackSplitTypeLabel,
        fallbackStatusLabel,
      }),
    ),
  );
  return Array.from(byId.values());
}

import type {
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
} from "./types";
import { getNumberLike } from "./utils";

export function purchaseWorkbenchDetailInboundComplete(detail: PurchaseWorkbenchDetail) {
  const status = detail.warehouseStatusLabel.trim();
  return (
    status === "已入库" ||
    status.startsWith("已入库 ") ||
    status === "全部入库" ||
    status.startsWith("全部入库 ")
  );
}

export function purchaseWorkbenchGroupInboundComplete(group: PurchaseWorkbenchGroup) {
  return group.details.length > 0 && group.details.every(purchaseWorkbenchDetailInboundComplete);
}

export function purchaseWorkbenchDetailMergeKey(detail: PurchaseWorkbenchDetail) {
  const moldNo = detail.moldNo?.trim().toLowerCase() ?? "";
  const partNo = detail.partNo?.trim().toLowerCase();
  if (partNo) {
    return `${partNo}|${moldNo}`;
  }
  const specification = detail.specification?.trim().toLowerCase();
  if (specification && specification !== "-") {
    return `${specification}|${moldNo}`;
  }
  return `${detail.itemName.trim().toLowerCase()}|${moldNo}`;
}

export function purchaseWorkbenchDetailProgressScore(detail: PurchaseWorkbenchDetail) {
  const deliveredQuantity = getNumberLike(detail.deliveredQuantityLabel) ?? 0;
  const inboundQuantity = getNumberLike(detail.inboundQuantityLabel) ?? 0;
  const hasProgressText =
    !detail.warehouseStatusLabel.includes("未发货") &&
    !detail.warehouseStatusLabel.includes("未查到发货记录");
  return deliveredQuantity * 100 + inboundQuantity * 10 + (hasProgressText ? 1 : 0);
}

export function mergePurchaseWorkbenchGroupDetails(
  left: PurchaseWorkbenchDetail[],
  right: PurchaseWorkbenchDetail[],
) {
  const byKey = new Map<string, PurchaseWorkbenchDetail>();
  [...left, ...right].forEach((detail, index) => {
    const key = purchaseWorkbenchDetailMergeKey(detail) || `detail:${index}`;
    const current = byKey.get(key);
    if (!current || purchaseWorkbenchDetailProgressScore(detail) > purchaseWorkbenchDetailProgressScore(current)) {
      byKey.set(key, detail);
    }
  });
  return Array.from(byKey.values());
}

export function purchaseWorkbenchDetailsDeliveredTotal(details: PurchaseWorkbenchDetail[]) {
  return details.reduce((sum, detail) => sum + (getNumberLike(detail.deliveredQuantityLabel) ?? 0), 0);
}

export function purchaseWorkbenchDetailsTotalQuantity(details: PurchaseWorkbenchDetail[]) {
  return details.reduce((sum, detail) => sum + (getNumberLike(detail.totalQuantityLabel) ?? 0), 0);
}

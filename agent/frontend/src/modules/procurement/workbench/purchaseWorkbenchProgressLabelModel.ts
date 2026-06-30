import type { PurchaseWorkbenchStatusTone } from "./types";

export function purchaseProgressLabel(
  completedCount: number,
  totalCount: number,
  tone: PurchaseWorkbenchStatusTone = "done",
) {
  if (tone === "pending") {
    return `拆单明细 ${totalCount}条`;
  }
  if (tone === "active") {
    return `询价明细 ${totalCount}条`;
  }
  if (tone === "success") {
    return `待下单 ${totalCount}条`;
  }
  if (tone === "accepting") {
    return `接单进度 ${completedCount}/${totalCount}件`;
  }
  return `发货进度 ${completedCount}/${totalCount}件`;
}

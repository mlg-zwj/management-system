import type { PurchaseWorkbenchGroup } from "./types";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";

export function purchaseWorkbenchContextLines(group: PurchaseWorkbenchGroup) {
  const ruleLabel = safePurchaseWorkbenchRuleLabel(group.ruleLabel, "拆单分组");
  return [
    `订单层级：${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`,
    group.rawOrderLabel !== group.orderLabel ? `订单号：${group.rawOrderLabel}` : "",
    group.queryOrderNo ? `采购订单号：${group.queryOrderNo}` : "",
    group.requestNo ? `采购申请号：${group.requestNo}` : "",
    group.requestKey ? `请求Key：${group.requestKey}` : "",
    group.externalOrderId ? `外部订单ID：${group.externalOrderId}` : "",
    group.erpOrderId ? `采购订单ID：${group.erpOrderId}` : "",
    group.erpGroupId ? `ERP拆单组ID：${group.erpGroupId}` : "",
    group.groupNo ? `分组号：${group.groupNo}` : "",
    group.sourceOrderId ? `Agent订单ID：${group.sourceOrderId}` : "",
    group.moldNo ? `模号：${group.moldNo}` : "",
    `物料类别：${group.materialTypeLabel}`,
    `拆单组：${group.label}`,
    `拆单规则类别：${ruleLabel}`,
    group.receiveSiteName ? `收货点：${group.receiveSiteName}` : "",
    group.receiveAddressSnapshot && group.receiveAddressSnapshot !== group.receiveSiteName
      ? `收货地址：${group.receiveAddressSnapshot}`
      : "",
    group.deadlineLabel ? `订单交期：${group.deadlineLabel}` : "",
    `发货进度：${group.progressLabel}`,
    `当前状态：${group.statusLabel}`,
    group.routeStatusLabel ? `系统流向：${group.routeStatusLabel}` : "",
    group.priceStatusLabel ? `价格状态：${group.priceStatusLabel}` : "",
    group.routeReason ? `流向依据：${group.routeReason}` : "",
    `下一步：${group.nextStepLabel}`,
    group.supplierName ? `相关供应商：${group.supplierName}` : "",
    group.candidateSupplierNames?.length
      ? `候选供应商：${group.candidateSupplierNames.join("、")}`
      : "",
    group.supplierCode ? `供应商编码：${group.supplierCode}` : "",
    group.orderSupplierIds?.length ? `供应商任务ID：${group.orderSupplierIds.join("、")}` : "",
    group.dispatchIds?.length ? `供应商任务：${group.dispatchIds.join("、")}` : "",
    group.taskIds?.length ? `跟单任务ID：${group.taskIds.join("、")}` : "",
    group.details.length > 0 ? `明细数量：${group.details.length}` : "",
  ].filter(Boolean);
}

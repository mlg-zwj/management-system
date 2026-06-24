import type {
  PurchaseWorkbenchAction,
  PurchaseWorkbenchGroup,
} from "./types";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";

export function purchaseWorkbenchActionLabel(action: PurchaseWorkbenchAction) {
  if (action === "materials") {
    return "物料分析";
  }
  if (action === "split") {
    return "拆单处理";
  }
  if (action === "inquiry") {
    return "询价跟进";
  }
  if (action === "order") {
    return "下单决策";
  }
  if (action === "acceptance") {
    return "接单跟进";
  }
  if (action === "exception") {
    return "异常上报";
  }
  return "跟单";
}

export function purchaseWorkbenchGroupSupplierLabel(group: PurchaseWorkbenchGroup) {
  const names = group.candidateSupplierNames?.length
    ? group.candidateSupplierNames
    : group.supplierName
      ? [group.supplierName]
      : [];
  if (names.length === 0) {
    return group.statusTone === "pending" ? "确认拆单后匹配" : "-";
  }
  const visible = names.slice(0, 3).join("、");
  return names.length > 3 ? `${visible} 等 ${names.length} 家` : visible;
}

export function purchaseWorkbenchGroupReceiveLabel(group: PurchaseWorkbenchGroup) {
  return group.receiveSiteName ?? group.receiveAddressSnapshot ?? "待确认";
}

export function purchaseWorkbenchGroupFocusTitle(group: PurchaseWorkbenchGroup) {
  if (group.statusTone === "pending") {
    return "拆单关注";
  }
  if (group.statusTone === "active") {
    return "询价关注";
  }
  if (group.statusTone === "success") {
    return "下单关注";
  }
  if (group.statusTone === "accepting") {
    return "接单关注";
  }
  if (group.statusTone === "done") {
    return "跟单关注";
  }
  return "当前关注";
}

export function purchaseWorkbenchGroupFocusItems(group: PurchaseWorkbenchGroup) {
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  const ruleLabel = safePurchaseWorkbenchRuleLabel(group.ruleLabel, "拆单分组");
  if (group.statusTone === "pending") {
    return [
      { label: "拆单依据", value: ruleLabel },
      { label: "收货点", value: purchaseWorkbenchGroupReceiveLabel(group) },
      { label: "候选供应商", value: supplierLabel },
      { label: "后续流向", value: group.routeStatusLabel ?? "确认后判定" },
    ];
  }
  if (group.statusTone === "active") {
    return [
      { label: "询价对象", value: supplierLabel },
      { label: "报价截止", value: group.deadlineLabel ?? "-" },
      { label: "价格状态", value: group.priceStatusLabel ?? "等待报价" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  if (group.statusTone === "success") {
    return [
      { label: "当前供应商", value: supplierLabel },
      { label: "价格状态", value: group.priceStatusLabel ?? "报价已回收" },
      { label: "系统流向", value: group.routeStatusLabel ?? "待采购决策" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  if (group.statusTone === "accepting") {
    return [
      { label: "当前供应商", value: supplierLabel },
      { label: "接单状态", value: group.statusLabel },
      { label: "供应商任务", value: group.dispatchIds?.join("、") || "-" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  return [
    { label: "当前供应商", value: supplierLabel },
    { label: "供应商任务", value: group.dispatchIds?.join("、") || "-" },
    { label: "发货进度", value: group.progressLabel },
    { label: "入库状态", value: group.details[0]?.warehouseStatusLabel ?? "待同步" },
  ];
}

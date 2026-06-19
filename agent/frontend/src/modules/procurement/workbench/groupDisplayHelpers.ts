import type {
  PurchaseWorkbenchAction,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchTaskComponent,
} from "./types";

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
  if (group.statusTone === "pending") {
    return [
      { label: "拆单依据", value: group.ruleLabel },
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
      { label: "ERP流向", value: group.routeStatusLabel ?? "待采购决策" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  if (group.statusTone === "accepting") {
    return [
      { label: "当前供应商", value: supplierLabel },
      { label: "接单状态", value: group.statusLabel },
      { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  return [
    { label: "当前供应商", value: supplierLabel },
    { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
    { label: "发货进度", value: group.progressLabel },
    { label: "入库状态", value: group.details[0]?.warehouseStatusLabel ?? "待同步" },
  ];
}

export function purchaseWorkbenchTaskComponents(group: PurchaseWorkbenchGroup): PurchaseWorkbenchTaskComponent[] {
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  const receiveLabel = purchaseWorkbenchGroupReceiveLabel(group);
  if (group.statusTone === "pending") {
    return [
      {
        kind: "split",
        title: "拆单",
        statusLabel: group.statusLabel,
        summary: "确认拆单分组、收货点和候选供应商，完成后由系统按 ERP 规则进入询价或直采。",
        actionLabel: "创建拆单会话",
        action: "split",
        meta: [
          { label: "拆单组", value: group.label },
          { label: "收货点", value: receiveLabel },
          { label: "候选供应商", value: supplierLabel },
          { label: "后续流向", value: group.routeStatusLabel ?? "确认后判定" },
        ],
      },
    ];
  }
  if (group.statusTone === "active") {
    return [
      {
        kind: "inquiry",
        title: "询价跟进",
        statusLabel: group.statusLabel,
        summary: "跟进供应商报价、报价截止和未回报价对象，必要时创建会话催办或核对报价。",
        actionLabel: "创建询价会话",
        action: "inquiry",
        meta: [
          { label: "询价对象", value: supplierLabel },
          { label: "报价截止", value: group.deadlineLabel ?? "-" },
          { label: "价格状态", value: group.priceStatusLabel ?? "等待报价" },
          { label: "供应商任务", value: group.orderSupplierIds?.length ? `${group.orderSupplierIds.length} 个` : "-" },
        ],
      },
    ];
  }
  if (group.statusTone === "success") {
    return [
      {
        kind: "order",
        title: "下单决策",
        statusLabel: group.statusLabel,
        summary: "核对报价、ERP推荐供应商和交期风险，确认后进入采购订单和供应商接单。",
        actionLabel: "创建下单会话",
        action: "order",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "价格状态", value: group.priceStatusLabel ?? "报价已回收" },
          { label: "ERP流向", value: group.routeStatusLabel ?? "待采购决策" },
          { label: "决策依据", value: group.routeReason ?? group.nextStepLabel },
        ],
      },
    ];
  }
  if (group.statusTone === "accepting") {
    return [
      {
        kind: "acceptance",
        title: "接单",
        statusLabel: group.statusLabel,
        summary: "采购订单已生成，等待供应商接单或反馈拒单，接单后才进入发货跟单。",
        actionLabel: "创建接单会话",
        action: "acceptance",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "接单状态", value: group.statusLabel },
          { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
          { label: "后续流向", value: group.nextStepLabel },
        ],
      },
    ];
  }
  if (group.statusTone === "done") {
    return [
      {
        kind: "followup",
        title: "跟单",
        statusLabel: group.statusLabel,
        summary: "跟进供应商接单、发货、到货和入库，必要时创建会话向供应商催办。",
        actionLabel: "创建跟单会话",
        action: "followup",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
          { label: "发货进度", value: group.progressLabel },
          { label: "入库状态", value: group.details[0]?.warehouseStatusLabel ?? "待同步" },
        ],
      },
    ];
  }
  return [
    {
      kind: "inquiry",
      title: "采购事项",
      statusLabel: group.statusLabel,
      summary: "当前事项状态未完整同步，可创建会话查询 ERP 最新状态。",
      actionLabel: "创建会话",
      action: "materials",
      meta: [
        { label: "订单", value: group.orderLabel },
        { label: "物料组", value: group.label },
        { label: "状态", value: group.statusLabel },
        { label: "下一步", value: group.nextStepLabel },
      ],
    },
  ];
}

export function purchaseWorkbenchPrimaryAction(group: PurchaseWorkbenchGroup): PurchaseWorkbenchAction {
  if (group.statusTone === "pending") {
    return "split";
  }
  if (group.statusTone === "active") {
    return "inquiry";
  }
  if (group.statusTone === "success") {
    return "order";
  }
  if (group.statusTone === "accepting") {
    return "acceptance";
  }
  if (group.statusTone === "done") {
    return "followup";
  }
  return "materials";
}

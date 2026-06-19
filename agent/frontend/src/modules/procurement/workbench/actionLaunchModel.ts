import type { PurchaseWorkbenchAction, PurchaseWorkbenchGroup } from "./types";

export function purchaseWorkbenchDetailSnapshot(group: PurchaseWorkbenchGroup) {
  if (group.details.length === 0) {
    return "明细：工作台当前没有同步到逐项明细。";
  }
  const lines = group.details.slice(0, 18).map((detail, index) => {
    const material = [
      detail.itemName,
      detail.specification && detail.specification !== "-" ? detail.specification : "",
      [detail.partNo, detail.moldNo].filter(Boolean).join(" / "),
    ]
      .filter(Boolean)
      .join(" / ");
    return `${index + 1}. ${material || "未命名物料"} | 总数 ${detail.totalQuantityLabel} | 已发 ${detail.deliveredQuantityLabel} | 已入 ${detail.inboundQuantityLabel}`;
  });
  const more = group.details.length > lines.length ? `\n还有 ${group.details.length - lines.length} 条明细未展开。` : "";
  return `明细快照（仅工作台现有物料；列：物料 / 总数 / 已发 / 已入）：\n${lines.join("\n")}${more}`;
}

export function purchaseWorkbenchQueryInstruction(group: PurchaseWorkbenchGroup) {
  if (group.queryOrderNo) {
    return `先调用 procurement_query 查询订单明细，intent=order_detail，filters.orderNo="${group.queryOrderNo}"，再和工作台快照对齐。`;
  }
  const query = group.requestNo || group.externalOrderId || group.rawOrderLabel || group.orderLabel || group.moldNo;
  return `先调用 procurement_query 按 "${query}" 查询当前采购记录，再和工作台快照对齐。`;
}

function cleanWorkbenchActionPayload(payload: Record<string, unknown>) {
  return Object.fromEntries(
    Object.entries(payload).filter(([, value]) => value !== null && value !== undefined && value !== ""),
  );
}

export function purchaseWorkbenchFollowupPayload(group: PurchaseWorkbenchGroup, message: string) {
  const dispatchId = group.dispatchIds?.[0];
  const taskId = group.taskIds?.[0];
  const orderSupplierId = dispatchId || taskId ? undefined : group.orderSupplierIds?.[0];
  return cleanWorkbenchActionPayload({
    eventType: "followup_inquiry_sent",
    status: "sent",
    action: "send_inquiry",
    message,
    dispatchId,
    taskId,
    orderSupplierId,
    agentOrderSupplierId: group.orderSupplierIds?.[0],
    orderNo: group.queryOrderNo ?? group.rawOrderLabel,
    requestNo: group.requestNo,
    requestKey: group.requestKey,
    externalOrderId: group.externalOrderId,
    purchaseOrderId: group.erpOrderId,
    orderId: group.erpOrderId,
    groupNo: group.groupNo,
    supplierCode: group.supplierCode,
    supplierName: group.supplierName,
    deadlineDate: group.deadlineLabel,
  });
}

export function purchaseWorkbenchLaunchContent(group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) {
  const path = `${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`;
  const context = group.contextLines.join("；");
  const snapshot = purchaseWorkbenchDetailSnapshot(group);
  const queryInstruction = purchaseWorkbenchQueryInstruction(group);
  const queryGuard =
    "请优先使用采购查询 skill 获取 ERP 当前用户范围内的真实记录；如果 ERP 二次查询暂时没有返回，也不要直接判断为没有记录，需说明工作台快照中已有记录并基于快照整理。";
  if (action === "materials") {
    return `${queryGuard}\n请分析采购工作台中 ${path} 的现有物料。${queryInstruction}输出时按“物料、总数、已发、已入”的口径说明订单内容、发货/入库差异、风险和下一步建议，不要补造工作台未出现的物料。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "followup") {
    const supplierTaskTarget = group.orderSupplierIds?.length
      ? `供应商任务ID：${group.orderSupplierIds.join("、")}`
      : "供应商任务ID请从查询结果中的 orderSupplierId、dispatchId 或 taskId 获取";
    const deadline = group.deadlineLabel ? `订单交期 ${group.deadlineLabel}` : "订单交期以查询结果为准";
    const message = `请确认该订单能否按${deadline}交付，并反馈当前发货、入库和异常情况。`;
    const payload = purchaseWorkbenchFollowupPayload(group, message);
    const actionLead = group.orderSupplierIds?.length
      ? "请先直接调用 procurement_action 的 followup_status"
      : `${queryInstruction}查到供应商任务ID后调用 procurement_action 的 followup_status`;
    const followupGuard =
      "请优先执行采购跟单 action；如果缺少真实供应商任务ID，才先用采购查询 skill 补齐 ID，不能凭空编造业务 ID。";
    return `${followupGuard}\n请跟进采购工作台中 ${path}。${actionLead}，向供应商发送跟单询问：“${message}”${supplierTaskTarget}。请使用下面的采购跟单payload调用 procurement_action.followup_status。\n采购跟单payload：${JSON.stringify(payload)}\n回复采购人员时请明确说明已向供应商发送跟单询问；如果已有供应商回复，请反馈能否按时交付、当前进度、风险和建议动作。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "exception") {
    const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
    const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
    const deadline = group.deadlineLabel ? `，交期：${group.deadlineLabel}` : "";
    return `异常上报 ${orderNo}${supplier}${deadline}。${context}。\n${snapshot}`;
  }
  if (action === "split") {
    return `当前采购工作台事项仍处于待拆单阶段，请不要按供应商跟单处理。请基于工作台中 ${path} 的拆单明细，协助采购人员确认拆单分组和收货点；如需继续执行，提示采购人员在采购工作台待拆单任务中完成“确认拆单并发布询价”。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "inquiry") {
    return `${queryGuard}\n请跟进采购工作台中 ${path} 的询价进度。${queryInstruction}重点核对询价供应商、报价截止、已报价/未报价情况和需要催办的对象；如需要催办，请先确认真实供应商任务ID，再调用采购跟单 action。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "order") {
    return `${queryGuard}\n请处理采购工作台中 ${path} 的下单决策。${queryInstruction}重点核对报价结果、ERP推荐供应商、价格状态、交期和下单风险；不要越过 ERP 当前决策状态直接编造采购订单。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "acceptance") {
    return `${queryGuard}\n请跟进采购工作台中 ${path} 的供应商接单状态。${queryInstruction}当前事项是采购订单已生成但供应商未接单，请不要按已接单后的发货跟单处理。重点核对供应商是否已接单、是否拒单、预计交付日期和需要采购介入的风险；如果需要催办，请先确认真实供应商任务ID，再发送接单确认询问。\n已知上下文：${context}。\n${snapshot}`;
  }
  return `${queryGuard}\n请分析采购工作台中 ${path} 的现有物料。${queryInstruction}输出时按“物料、总数、已发、已入”的口径说明订单内容、发货/入库差异、风险和下一步建议。\n已知上下文：${context}。\n${snapshot}`;
}

export function purchaseWorkbenchLaunchDisplayContent(group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) {
  if (action === "exception") {
    const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
    const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
    return `异常上报 ${orderNo}${supplier}。`;
  }
  if (action !== "followup") {
    return undefined;
  }
  const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
  const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
  const deadline = group.deadlineLabel ? `，交期：${group.deadlineLabel}` : "";
  return `跟单 ${orderNo}${supplier}${deadline}。`;
}

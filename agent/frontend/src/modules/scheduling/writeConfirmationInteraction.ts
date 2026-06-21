import type { InteractionRequest } from "@/components/AiRichMessage";

export type SchedulingWriteConfirmationActionType =
  | "scheduling.formal_schedule.confirm"
  | "scheduling.batch_schedule.confirm"
  | "scheduling.outsource.confirm";

function getString(value: unknown): string | null {
  if (typeof value === "string") {
    return value.trim() || null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function schedulingIdempotencyKey(
  actionType: string,
  values: Record<string, unknown>,
) {
  const existing = getString(values.idempotencyKey) ?? getString(values.idempotency_key);
  if (existing) {
    return existing;
  }
  const scope = [
    getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no),
    getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no),
    getString(values.outsourceKey) ?? getString(values.target),
  ]
    .filter(Boolean)
    .join(":");
  const nonce =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `${Date.now()}:${Math.random().toString(36).slice(2)}`;
  return `scheduling:${actionType}:${scope || "conversation"}:${nonce}`;
}

export function schedulingWriteConfirmationAssistantMessage() {
  return [
    "请核对下方排产信息。",
    "确认无误后点击按钮；如果信息不对，可以直接忽略这张卡片。",
  ].join("\n");
}

export function schedulingWriteConfirmationInteraction(
  actionType: SchedulingWriteConfirmationActionType,
  values: Record<string, unknown>,
): InteractionRequest {
  const idempotencyKey = schedulingIdempotencyKey(actionType, values);
  const order = getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no);
  const part = getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no);
  const orders = Array.isArray(values.orders) ? values.orders.filter((item) => item) : [];
  const batchScope = getString(values.batchScope);
  const selectedOutsource = getRecord(values.selectedOutsource);
  const target = getString(values.target) ?? getString(selectedOutsource?.target);
  const supplier =
    getString(values.supplier) ??
    getString(values.supplierName) ??
    getString(values.supplierId) ??
    getString(values.supplier_id);
  const scopeItems = [
    actionType === "scheduling.batch_schedule.confirm" && orders.length > 0 ? `工单 ${orders.length} 张` : null,
    actionType === "scheduling.batch_schedule.confirm" && orders.length === 0 && batchScope === "pending_orders"
      ? "当前待排产工单"
      : null,
    order ? `工单 ${order}` : null,
    part ? `零件 ${part}` : null,
    target ? `委外目标 ${target}` : null,
    actionType === "scheduling.outsource.confirm" && supplier ? `供应商 ${supplier}` : null,
  ].filter(Boolean);
  const title =
    actionType === "scheduling.outsource.confirm"
      ? "确认委外处理"
      : actionType === "scheduling.batch_schedule.confirm"
        ? "确认批量正式排产"
        : "确认正式排产";
  const actionHint =
    actionType === "scheduling.outsource.confirm"
      ? "确认后会提交委外处理。"
      : actionType === "scheduling.batch_schedule.confirm"
        ? "确认后会把选中的工单提交到正式排产。"
        : "确认后会把该工单提交到正式排产。";

  return {
    id: `${actionType}-${Date.now()}`,
    type: "approval",
    actionType,
    title,
    message: [
      actionHint,
      "未确认前不会写入排产结果。",
      scopeItems.length ? `请核对：${scopeItems.join(" / ")}。` : "请核对下方排产信息。",
    ].join("\n"),
    riskLevel: "high",
    submitLabel: title,
    values: {
      ...values,
      actionType,
      idempotencyKey,
      confirmationSource: "frontend_interaction_card",
    },
    options: [{ label: title, value: "confirm", description: "确认无误后提交" }],
  };
}

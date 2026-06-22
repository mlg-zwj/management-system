import type { SchedulingWriteConfirmationActionType } from "@/modules/scheduling/writeConfirmationInteraction";

export type EmbeddedPreplanFormalScheduleDecision =
  | {
      kind: "confirmation";
      actionType: SchedulingWriteConfirmationActionType;
      values: Record<string, unknown>;
    }
  | {
      kind: "missing_order";
      message: string;
      title: string;
    };

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function uniqueNonEmptyStrings(items: unknown[]) {
  const result: string[] = [];
  const seen = new Set<string>();
  for (const item of items) {
    const text = getString(item);
    if (!text || text === "-") {
      continue;
    }
    if (!seen.has(text)) {
      seen.add(text);
      result.push(text);
    }
  }
  return result;
}

function schedulingPartWithMold(mold: string | null | undefined, part: string | null | undefined) {
  const normalizedPart = part?.trim();
  const normalizedMold = mold?.trim();
  if (!normalizedPart) {
    return null;
  }
  if (normalizedMold && !normalizedPart.startsWith(`${normalizedMold}-`)) {
    return `${normalizedMold}-${normalizedPart}`;
  }
  return normalizedPart;
}

export function embeddedPreplanFormalScheduleDecision(
  values: Record<string, unknown>,
): EmbeddedPreplanFormalScheduleDecision {
  const preplanRows = getRecordArray(values.preplanRows);
  const timelineRows = getRecordArray(getRecord(values.timelineSection)?.rows);
  const operationRows = getRecordArray(getRecord(values.operationSection)?.rows);
  const rows = preplanRows.length ? preplanRows : timelineRows.length ? timelineRows : operationRows;
  const explicitOrder = getString(values.order);
  const requestedOrders = uniqueNonEmptyStrings(Array.isArray(values.requestedOrders) ? values.requestedOrders : []);
  const rowOrders = uniqueNonEmptyStrings(rows.map((row) => row.order));
  const orders = uniqueNonEmptyStrings([
    explicitOrder,
    ...(requestedOrders.length ? requestedOrders : rowOrders),
  ]);

  if (orders.length > 1) {
    return {
      kind: "confirmation",
      actionType: "scheduling.batch_schedule.confirm",
      values: {
        ...values,
        orders,
        batchScope: "explicit_orders",
        action: "run",
        preplanSessionId: values.sessionId,
        preplanSource: "embedded_preplan",
      },
    };
  }

  const order = explicitOrder ?? orders[0];
  if (!order) {
    return {
      kind: "missing_order",
      title: "排产确认",
      message: "预排结果里没有可用于正式排产的工单号，请重新生成预排产或直接说“对当前待排产工单做批量排产”。",
    };
  }

  const matchingRow = rows.find((row) => getString(row.order) === order) ?? rows[0];
  const mold = getString(values.mold) ?? getString(matchingRow?.mold);
  const part =
    schedulingPartWithMold(mold, getString(values.part)) ??
    schedulingPartWithMold(mold, getString(values.partNo)) ??
    schedulingPartWithMold(mold, getString(matchingRow?.part));

  return {
    kind: "confirmation",
    actionType: "scheduling.formal_schedule.confirm",
    values: {
      ...values,
      order,
      mold,
      part,
      action: "run",
      preplanSessionId: values.sessionId,
      preplanSource: "embedded_preplan",
    },
  };
}

import type { InteractionRequest } from "@/components/AiRichMessage";
import type {
  ProcurementOrderAssignment,
  StandardEvent,
} from "@/lib/api";

export type SupplierTimelineMessage = {
  id: string;
  seq?: number;
  interaction?: InteractionRequest;
};

export type SupplierOrderTimelineItem = {
  id: string;
  order: ProcurementOrderAssignment;
  seq: number;
};

export type SupplierMessageTimelineItem<TMessage extends SupplierTimelineMessage> = {
  kind: "message";
  key: string;
  seq: number;
  index: number;
  message: TMessage;
};

export type SupplierOrderConversationTimelineItem = {
  kind: "supplier-order";
  key: string;
  seq: number;
  index: number;
  order: ProcurementOrderAssignment;
};

type ExtraTimelineItem = {
  kind: string;
  key: string;
  seq: number;
  index: number;
};

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export function isSupplierExceptionReportedStatus(status: string | null | undefined) {
  return (status ?? "").trim().toLowerCase() === "exception_reported";
}

export function getSupplierOrderSession(
  sessionState: Record<string, unknown> | undefined,
): ProcurementOrderAssignment | null {
  const value = sessionState?.supplier_order ?? sessionState?.supplierOrder;
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }
  const record = value as Record<string, unknown>;
  return typeof record.id === "string" && record.payload && typeof record.payload === "object"
    ? (record as ProcurementOrderAssignment)
    : null;
}

export function getSupplierResidentOrderTimelineItems(
  sessionState: Record<string, unknown> | undefined,
  events: StandardEvent[],
): SupplierOrderTimelineItem[] {
  const stateById = new Map<string, ProcurementOrderAssignment>();
  const stateOrders = sessionState?.supplier_orders;
  if (Array.isArray(stateOrders)) {
    stateOrders.forEach((item) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const order = item as ProcurementOrderAssignment;
        if (typeof order.id === "string") {
          stateById.set(order.id, order);
        }
      }
    });
  }

  const byId = new Map<string, SupplierOrderTimelineItem>();
  for (const event of events) {
    if (event.type !== "workflow.supplier.order_received") {
      continue;
    }
    const assignment = event.payload.assignment;
    if (assignment && typeof assignment === "object" && !Array.isArray(assignment)) {
      const eventOrder = assignment as ProcurementOrderAssignment;
      if (typeof eventOrder.id === "string") {
        byId.set(eventOrder.id, {
          id: eventOrder.id,
          order: stateById.get(eventOrder.id) ?? eventOrder,
          seq: event.seq,
        });
      }
    }
  }

  let fallbackSeq = Number.MAX_SAFE_INTEGER - 10_000;
  for (const [id, order] of stateById.entries()) {
    if (!byId.has(id)) {
      byId.set(id, {
        id,
        order,
        seq: fallbackSeq++,
      });
    }
  }

  return Array.from(byId.values()).sort((left, right) => left.seq - right.seq);
}

export function buildTimelineItems<
  TMessage extends SupplierTimelineMessage,
  TExtraItem extends ExtraTimelineItem,
>(
  messages: TMessage[],
  supplierOrderSession: ProcurementOrderAssignment | null,
  supplierOrderItems: SupplierOrderTimelineItem[],
  extraItems: TExtraItem[],
): Array<
  | SupplierMessageTimelineItem<TMessage>
  | SupplierOrderConversationTimelineItem
  | TExtraItem
> {
  const orders = supplierOrderSession
    ? [
        {
          id: supplierOrderSession.id,
          order: supplierOrderSession,
          seq: Number.MAX_SAFE_INTEGER - 9_000,
        },
      ]
    : supplierOrderItems;
  const supplierOrderSeqById = new Map(orders.map((item) => [item.id, item.seq]));
  const supplierOrderSeqByPurchaseOrderId = new Map(orders.map((item) => [item.order.purchaseOrderId, item.seq]));
  const supplierOrderSeqByOrderNo = new Map(
    orders
      .map((item) => [supplierOrderTimelineOrderNo(item.order), item.seq] as const)
      .filter(([orderNo]) => Boolean(orderNo)),
  );
  const items: Array<
    | SupplierMessageTimelineItem<TMessage>
    | SupplierOrderConversationTimelineItem
    | TExtraItem
  > = messages.map((message, index) => ({
    kind: "message",
    key: `message:${message.id}`,
    seq: supplierExceptionMessageSeq(
      message,
      index,
      supplierOrderSeqById,
      supplierOrderSeqByPurchaseOrderId,
      supplierOrderSeqByOrderNo,
    ),
    index,
    message,
  }));
  orders.forEach((item, index) => {
    items.push({
      kind: "supplier-order",
      key: `supplier-order:${item.id}`,
      seq: item.seq,
      index,
      order: item.order,
    });
  });
  items.push(...extraItems);
  return items.sort((left, right) => {
    if (left.seq !== right.seq) {
      return left.seq - right.seq;
    }
    if (left.kind === right.kind) {
      return left.index - right.index;
    }
    return left.kind === "message" ? -1 : 1;
  });
}

export function supplierExceptionMessageSeq(
  message: SupplierTimelineMessage,
  index: number,
  supplierOrderSeqById: Map<string, number>,
  supplierOrderSeqByPurchaseOrderId: Map<string, number>,
  supplierOrderSeqByOrderNo: Map<string, number>,
) {
  if (message.interaction?.actionType !== "procurement.supplier_exception.submit") {
    return message.seq ?? Number.MAX_SAFE_INTEGER - 20_000 + index;
  }
  const values = message.interaction.values ?? {};
  const explicitAnchorSeq = getNumber(values.timelineAnchorSeq);
  const orderSupplierId = getString(values.timelineAnchorId) ?? getString(values.orderSupplierId);
  const purchaseOrderId = getString(values.purchaseOrderId);
  const orderNo =
    getString(values.purchaseOrderNo) ??
    getString(values.orderNo) ??
    getString(values.relatedDocNo);
  const anchorSeq =
    explicitAnchorSeq ??
    (orderSupplierId ? supplierOrderSeqById.get(orderSupplierId) : undefined) ??
    (purchaseOrderId ? supplierOrderSeqByPurchaseOrderId.get(purchaseOrderId) : undefined) ??
    (orderNo ? supplierOrderSeqByOrderNo.get(orderNo) : undefined);
  if (anchorSeq !== undefined) {
    return anchorSeq + supplierExceptionTimelineOffset(anchorSeq, index);
  }
  return message.seq ?? Number.MAX_SAFE_INTEGER - 20_000 + index;
}

export function supplierExceptionTimelineOffset(anchorSeq: number, index: number) {
  return Math.abs(anchorSeq) > 1_000_000_000_000 ? 1 + index : 0.1 + index / 1000;
}

export function supplierOrderTimelineOrderNo(order: ProcurementOrderAssignment) {
  return (
    getString(order.payload.orderNo) ??
    getString(order.payload.order_no) ??
    getString(order.payload.purchaseOrderNo) ??
    getString(order.payload.purchase_order_no) ??
    getString(order.order?.orderNo) ??
    getString(order.order?.order_no) ??
    ""
  );
}

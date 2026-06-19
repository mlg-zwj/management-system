import type {
  BuyerProcurementTask,
  BuyerQuoteNotification,
  BuyerTaskAwardResult,
  BuyerTaskRoutePreview,
  ProcurementPurchaseOrder,
  PublishBuyerInquiryResult,
  StandardEvent,
} from "@/lib/api";
import type {
  BuyerProcurementTaskTimelineItem,
  BuyerQuoteTimelineItem,
} from "./types";
import { compactDisplayText, formatNumber, getNumberLike, getRecord, getRecordArray, getString, plainText } from "./utils";

function quoteResultFrom(notification: BuyerQuoteNotification): Record<string, unknown> {
  return getRecord(notification.quoteResult) ?? {};
}

function quoteOrderFrom(notification: BuyerQuoteNotification): ProcurementPurchaseOrder | null {
  const order = getRecord(notification.order);
  if (!order || typeof order.id !== "string") {
    return null;
  }
  return order as ProcurementPurchaseOrder;
}

export function buyerQuoteDetails(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const details = payload.details;
  return Array.isArray(details)
    ? details.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

export function buyerQuoteLinePrices(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const quoteResult = quoteResultFrom(notification);
  return getRecordArray(quoteResult.linePrices);
}

export function buyerQuoteSummary(notification: BuyerQuoteNotification) {
  const quoteResult = quoteResultFrom(notification);
  const order = quoteOrderFrom(notification);
  return {
    orderNo: notification.orderNo ?? order?.orderNo ?? "未返回单号",
    supplierName: notification.supplierName ?? "供应商",
    supplierCode: notification.supplierCode ?? "",
    detailCount: notification.detailCount ?? buyerQuoteDetails(notification).length,
    quoteCount: notification.quoteCount ?? 1,
    supplierCount: notification.supplierCount ?? 0,
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deliveryDate: getString(quoteResult.deliveryDate),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    finalConfirmedPrice: quoteResult.finalConfirmedPrice,
    remark: getString(quoteResult.remark),
    status: notification.status ?? order?.status ?? "",
  };
}

export function canSubmitBuyerQuote(notification: BuyerQuoteNotification) {
  const status = buyerQuoteSummary(notification).status;
  return ["quote_collecting", "awaiting_backend_order", "quote_expired"].includes(status);
}

function buyerQuoteMatchesPurchaseOrder(notification: BuyerQuoteNotification, order: ProcurementPurchaseOrder) {
  const orderIds = [
    order.id,
    order.orderNo,
    order.requestNo,
    order.externalOrderId,
    order.requestKey,
  ]
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0)
    .map((value) => value.trim());
  return [
    notification.purchaseOrderId,
    notification.orderNo,
    notification.requestNo,
  ].some((value) => typeof value === "string" && orderIds.includes(value.trim()));
}

export function canSubmitBuyerQuoteForCurrentOrders(
  notification: BuyerQuoteNotification,
  orders: ProcurementPurchaseOrder[],
) {
  const currentOrder = orders.find((order) => buyerQuoteMatchesPurchaseOrder(notification, order));
  if (!currentOrder) {
    return canSubmitBuyerQuote(notification);
  }
  const payload = getRecord(currentOrder.payload) ?? {};
  const businessStage = compactDisplayText(currentOrder.businessStage ?? payload.businessStage)?.toLowerCase();
  if (businessStage && businessStage !== "quote") {
    return false;
  }
  return canSubmitBuyerQuote({
    ...notification,
    status: currentOrder.status,
    order: currentOrder,
  });
}

export function buyerQuoteTimelineItems(
  sessionState: Record<string, unknown> | undefined,
  events: StandardEvent[],
): BuyerQuoteTimelineItem[] {
  const stateById = new Map<string, BuyerQuoteNotification>();
  const stateNotifications = sessionState?.buyer_quote_notifications;
  if (Array.isArray(stateNotifications)) {
    stateNotifications.forEach((item) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const notification = item as BuyerQuoteNotification;
        if (typeof notification.id === "string") {
          stateById.set(notification.id, notification);
        }
      }
    });
  }

  const byId = new Map<string, BuyerQuoteTimelineItem>();
  for (const event of events) {
    if (event.type !== "workflow.buyer.quote_received") {
      continue;
    }
    const notification = event.payload.notification;
    if (notification && typeof notification === "object" && !Array.isArray(notification)) {
      const eventNotification = notification as BuyerQuoteNotification;
      if (typeof eventNotification.id === "string") {
        byId.set(eventNotification.id, {
          id: eventNotification.id,
          notification: stateById.get(eventNotification.id) ?? eventNotification,
          seq: event.seq,
        });
      }
    }
  }

  let fallbackSeq = Number.MAX_SAFE_INTEGER - 8_000;
  for (const [id, notification] of stateById.entries()) {
    if (!byId.has(id)) {
      byId.set(id, {
        id,
        notification,
        seq: fallbackSeq++,
      });
    }
  }

  return Array.from(byId.values()).sort((left, right) => left.seq - right.seq);
}

export function buyerProcurementTaskTimelineItems(
  sessionState: Record<string, unknown> | undefined,
): BuyerProcurementTaskTimelineItem[] {
  const stateTasks = sessionState?.buyer_procurement_tasks;
  const items: BuyerProcurementTaskTimelineItem[] = [];
  if (Array.isArray(stateTasks)) {
    stateTasks.forEach((item, index) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const task = item as BuyerProcurementTask;
        if (typeof task.id === "string" && isVisibleBuyerProcurementTask(task)) {
          items.push({
            id: task.id,
            task,
            seq: Number.MAX_SAFE_INTEGER - 7_000 + index,
          });
        }
      }
    });
  }
  return items;
}

function routePreviewLabel(route: BuyerTaskRoutePreview) {
  return plainText(route.groupNo ?? route.groupId, "当前分组");
}

function pricedRoutePreviewSummary(route: BuyerTaskRoutePreview) {
  const supplier = plainText(route.recommendedSupplierName, "推荐供应商");
  const price = formatNumber(route.finalConfirmedPrice ?? route.suggestedPrice);
  return `${routePreviewLabel(route)} ${supplier} ${price}`;
}

function awardResultSummary(award: BuyerTaskAwardResult) {
  const group = plainText(award.groupNo ?? award.groupId, "当前分组");
  const supplier = plainText(award.supplierName, "供应商");
  const price = formatNumber(award.finalConfirmedPrice);
  const orderNo = plainText(award.order?.orderNo, "");
  return [group, supplier, price, orderNo ? `订单 ${orderNo}` : ""].filter(Boolean).join(" ");
}

function isQuotePublishOrder(order: ProcurementPurchaseOrder) {
  return order.businessStage !== "purchase" && order.payload?.requiresPrice !== false;
}

export function buyerTaskPublishMessage(task: BuyerProcurementTask, result: PublishBuyerInquiryResult) {
  const routePreviews = Array.isArray(result.routePreviews) ? result.routePreviews : [];
  const awards = Array.isArray(result.awards) ? result.awards : [];
  const orderNos = result.orders
    .filter(isQuotePublishOrder)
    .map((order) => order.orderNo)
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0);
  const pricedRoutes = routePreviews.filter(
    (route) => route.priceStatus === "priced" && route.shouldDispatchQuote === false,
  );
  const quoteRoutes = routePreviews.filter((route) => route.shouldDispatchQuote === true);
  const manualRoutes = routePreviews.filter(
    (route) => route.routeStatus === "manual_review" && route.shouldDispatchQuote === false,
  );
  const blockedRoutes = routePreviews.filter((route) => route.routeStatus === "blocked");
  const previewErrors = routePreviews.filter((route) => route.routeStatus === "preview_error");
  const messages: string[] = [];

  if (awards.length > 0) {
    messages.push(
      `ERP 已识别已有价格，已自动确认供应商并推送接单：${awards.map(awardResultSummary).join("、")}`,
    );
  } else if (pricedRoutes.length > 0) {
    messages.push(
      `ERP 已识别已有价格，等待确认供应商/下单：${pricedRoutes.map(pricedRoutePreviewSummary).join("、")}`,
    );
  }
  if (orderNos.length > 0) {
    const prefix = quoteRoutes.length > 0 ? "ERP 判断需询价" : "已提交拆单";
    messages.push(`${prefix}，已开始自动询价：${orderNos.join("、")}`);
  }
  if (manualRoutes.length > 0) {
    messages.push(
      `ERP 要求人工复核：${manualRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (blockedRoutes.length > 0) {
    messages.push(
      `ERP 已阻断部分分组：${blockedRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (previewErrors.length > 0) {
    messages.push(
      `部分分组路由预览失败，已按询价兜底处理：${previewErrors.map(routePreviewLabel).join("、")}`,
    );
  }
  if (messages.length > 0) {
    return `${messages.join("；")}。`;
  }
  return `已提交拆单：${task.orderNo ?? task.requestNo ?? "当前采购任务"}。`;
}

export function buyerTaskPublishStep(result: PublishBuyerInquiryResult) {
  const routePreviews = Array.isArray(result.routePreviews) ? result.routePreviews : [];
  const awards = Array.isArray(result.awards) ? result.awards : [];
  const quoteRoutes = routePreviews.filter((route) => route.shouldDispatchQuote === true);
  const pricedRoutes = routePreviews.filter(
    (route) => route.priceStatus === "priced" && route.shouldDispatchQuote === false,
  );
  const manualRoutes = routePreviews.filter(
    (route) => route.routeStatus === "manual_review" && route.shouldDispatchQuote === false,
  );
  const blockedRoutes = routePreviews.filter((route) => route.routeStatus === "blocked");
  const previewErrors = routePreviews.filter((route) => route.routeStatus === "preview_error");
  const quoteOrders = result.orders.filter(isQuotePublishOrder);
  const purchaseOrders = result.orders.filter((order) => order.businessStage === "purchase");
  const steps: string[] = [];

  if (quoteRoutes.length > 0 || quoteOrders.length > 0 || previewErrors.length > 0) {
    steps.push("自动询价/供应商报价");
  }
  if (awards.length > 0 || purchaseOrders.length > 0) {
    steps.push("自动派单/供应商接单");
  }
  if (manualRoutes.length > 0 || pricedRoutes.length > 0) {
    steps.push("人工复核/确认供应商");
  }
  if (blockedRoutes.length > 0) {
    steps.push("异常处理");
  }
  if (steps.length === 0 && result.task.status === "route_resolved") {
    steps.push("路由完成，等待后续处理");
  }

  return `当前进入步骤：${steps.length > 0 ? steps.join("、") : "采购决策/待办刷新"}`;
}

export function buyerProcurementTaskLabel(task: BuyerProcurementTask) {
  return plainText(task.requestNo ?? task.orderNo ?? task.externalRequestId ?? task.requestKey, "");
}

export function isVisibleBuyerProcurementTask(task: BuyerProcurementTask) {
  const label = buyerProcurementTaskLabel(task);
  return task.status === "pending_split" && label.length > 0;
}

export function shouldRefreshBuyerTaskSplitDetail(task: BuyerProcurementTask) {
  const groups = Array.isArray(task.splitGroups) ? task.splitGroups : [];
  const erpPayload = getRecord(task.erpPayload);
  const requestId = plainText(
    task.externalRequestId ?? erpPayload?.externalRequestId ?? erpPayload?.requestId,
    "",
  );
  return task.status === "pending_split" && groups.length <= 1 && /^\d+$/.test(requestId);
}

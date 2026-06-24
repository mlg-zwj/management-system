import type {
  BuyerProcurementTask,
  BuyerTaskAwardResult,
  BuyerTaskRoutePreview,
  ProcurementPurchaseOrder,
  PublishBuyerInquiryResult,
} from "@/lib/api";
import { formatNumber, plainText } from "./utils";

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
      `已识别已有价格，已自动确认供应商并推送接单：${awards.map(awardResultSummary).join("、")}`,
    );
  } else if (pricedRoutes.length > 0) {
    messages.push(
      `已识别已有价格，等待确认供应商/下单：${pricedRoutes.map(pricedRoutePreviewSummary).join("、")}`,
    );
  }
  if (orderNos.length > 0) {
    const prefix = quoteRoutes.length > 0 ? "系统判断需询价" : "已提交拆单";
    messages.push(`${prefix}，已开始自动询价：${orderNos.join("、")}`);
  }
  if (manualRoutes.length > 0) {
    messages.push(
      `需要人工复核：${manualRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (blockedRoutes.length > 0) {
    messages.push(
      `部分分组暂不能继续：${blockedRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (previewErrors.length > 0) {
    messages.push(
      `部分分组路由预览失败，已转人工处理：${previewErrors.map(routePreviewLabel).join("、")}`,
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

  if (quoteRoutes.length > 0 || quoteOrders.length > 0) {
    steps.push("自动询价/供应商报价");
  }
  if (awards.length > 0 || purchaseOrders.length > 0) {
    steps.push("自动派单/供应商接单");
  }
  if (manualRoutes.length > 0 || pricedRoutes.length > 0 || previewErrors.length > 0) {
    steps.push("人工复核/确认供应商");
  }
  if (blockedRoutes.length > 0 || previewErrors.length > 0) {
    steps.push("异常处理");
  }
  if (steps.length === 0 && result.task.status === "route_resolved") {
    steps.push("路由完成，等待后续处理");
  }

  return `当前进入步骤：${steps.length > 0 ? steps.join("、") : "采购决策/待办刷新"}`;
}

import type { PurchaseWorkbenchStatusTone } from "./types";
import { compactDisplayText } from "./utils";

export const PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS = [
  "routeStatus",
  "route_status",
  "decisionRouteStatus",
  "decision_route_status",
];

export const PURCHASE_WORKBENCH_ROUTE_REASON_KEYS = [
  "routeReason",
  "route_reason",
  "decisionReason",
  "decision_reason",
  "reason",
];

export const PURCHASE_WORKBENCH_PRICE_STATUS_KEYS = [
  "priceStatus",
  "price_status",
  "pricingStatus",
  "pricing_status",
];

export const PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS = [
  "shouldDispatchQuote",
  "should_dispatch_quote",
  "requiresQuote",
  "requires_quote",
  "requiresPrice",
  "requires_price",
];

function getBooleanLike(value: unknown): boolean | null {
  if (typeof value === "boolean") {
    return value;
  }
  if (typeof value !== "string") {
    return null;
  }
  const normalized = value.trim().toLowerCase();
  if (["true", "1", "yes", "y"].includes(normalized)) {
    return true;
  }
  if (["false", "0", "no", "n"].includes(normalized)) {
    return false;
  }
  return null;
}

function firstWorkbenchText(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        return text;
      }
    }
  }
  return undefined;
}

function firstWorkbenchBoolean(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getBooleanLike(record[key]);
      if (value !== null) {
        return value;
      }
    }
  }
  return null;
}

export function purchaseWorkbenchRouteStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const status = firstWorkbenchText(records, PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS)?.toLowerCase();
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  const shouldDispatchQuote = firstWorkbenchBoolean(records, PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS);
  if (
    shouldDispatchQuote === false ||
    status === "direct_award" ||
    status === "priced_ready" ||
    priceStatus === "priced"
  ) {
    return "已有价，可直采";
  }
  if (
    shouldDispatchQuote === true ||
    status === "inquiry_required" ||
    status === "quote_required" ||
    priceStatus === "requires_quote"
  ) {
    return "需询价";
  }
  if (status === "preview_error") {
    return "路由预览失败";
  }
  if (tone === "pending") {
    return "确认拆单后判定";
  }
  if (tone === "active") {
    return "询价中";
  }
  if (tone === "success") {
    return "待采购决策";
  }
  if (tone === "accepting") {
    return "待供应商接单";
  }
  if (tone === "done") {
    return "跟单中";
  }
  return undefined;
}

export function purchaseWorkbenchPriceStatusLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  if (!priceStatus) {
    return undefined;
  }
  if (["priced", "has_price", "price_ready"].includes(priceStatus)) {
    return "已有价格";
  }
  if (["requires_quote", "quote_required", "unpriced", "missing_price"].includes(priceStatus)) {
    return "需要报价";
  }
  return firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS);
}

export function purchaseWorkbenchNextStepLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const routeLabel = purchaseWorkbenchRouteStatusLabel(records, tone);
  if (tone === "pending") {
    if (routeLabel === "已有价，可直采") {
      return "确认拆单后直接确认采购，并派给供应商接单";
    }
    if (routeLabel === "需询价") {
      return "确认拆单后发布询价，进入报价跟进";
    }
    return "确认拆单后按有价/无价规则进入直采或询价";
  }
  if (tone === "active") {
    return "等待供应商报价，到期或截单后提交比价";
  }
  if (tone === "success") {
    if (routeLabel === "已有价，可直采") {
      return "已有价格，待采购确认后生成采购订单";
    }
    return "报价或接单结果待采购确认，随后生成采购订单";
  }
  if (tone === "accepting") {
    return "等待供应商接单，接单后再跟进发货、到货和入库";
  }
  if (tone === "done") {
    return "关注供应商接单、发货、到货和入库";
  }
  return "等待采购流程同步下一步";
}

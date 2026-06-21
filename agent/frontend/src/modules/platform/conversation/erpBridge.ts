import type { UIAction } from "@/components/AiRichMessage";

export const ERP_PAGE_OPEN_ACTION = "erp.page.open";

const MATERIAL_SHIP_KEYWORDS = /(发料|原料发货|原料发出|物料发出|发原料|发物料)/;
const PRODUCT_RECEIPT_KEYWORDS = /(成品收货|确认收货|到货确认)/;
const OUTSOURCE_IN_CHAT_KEYWORDS =
  /(决策|询价|查看报价|定标|选标|催单|催办|催一下|跟进|上报异常|报异常|登记异常|匹配加工商|帮我下单|下单给|有哪些异常|异常列表|打开.*页|去.*菜单)/;

type SchedulingView =
  | "gantt"
  | "machine_schedule"
  | "outsource_batch"
  | "exception_report"
  | "urgent_order"
  | "route_adjustment";

export type SchedulingViewRequestResult =
  | { ok: true }
  | { ok: false; reason: "unsupported" | "not_embedded" };

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function isEmbeddedWindow(): boolean {
  return typeof window !== "undefined" && Boolean(window.parent) && window.parent !== window;
}

function shouldExecuteOutsourcePromptInChat(prompt = ""): boolean {
  return OUTSOURCE_IN_CHAT_KEYWORDS.test(String(prompt || "").trim());
}

export function normalizeOutsourceRoutePath(routePath = ""): string {
  const path = String(routePath || "").trim();
  if (!path) {
    return "";
  }
  return path.replace(/^\/entrust\//, "/outsource/");
}

export function buildOutsourceNavigateFromPrompt(
  prompt = "",
  payload: Record<string, unknown> = {},
): UIAction | null {
  const text = String(prompt || "").trim();
  if (shouldExecuteOutsourcePromptInChat(text)) {
    return null;
  }
  const orderId = payload.orderId ?? payload.order_id;
  const eoMatch = text.match(/\b(EO|SO)-\d{10}-\d{4}\b/i);
  const projectMatch = text.match(/\bE\d{2}-\d{4}\b/i);
  const routeQuery: Record<string, string> = { from: "agent", autoOpen: "1" };
  if (orderId != null && orderId !== "") {
    routeQuery.order_id = String(orderId);
  } else if (eoMatch) {
    routeQuery.orderNo = eoMatch[0];
  } else if (projectMatch) {
    routeQuery.projectNo = projectMatch[0];
  }
  if (MATERIAL_SHIP_KEYWORDS.test(text)) {
    return {
      id: `navigate-material-ship-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开原料发货",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/material-ship",
      routeQuery,
      riskLevel: "medium",
    };
  }
  if (PRODUCT_RECEIPT_KEYWORDS.test(text)) {
    return {
      id: `navigate-product-receipt-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开成品收货",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/product-receipt",
      routeQuery,
      riskLevel: "medium",
    };
  }
  if (eoMatch || (orderId != null && orderId !== "")) {
    return {
      id: `navigate-order-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开委外工单",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/order",
      routeQuery,
      riskLevel: "low",
    };
  }
  return null;
}

export function deriveErpNavigateFromSuggestedAction(
  action: UIAction,
  options: {
    suggestedQuestionActionType: string;
    actionPrompt: (action: UIAction) => string;
  },
): UIAction | null {
  const { suggestedQuestionActionType, actionPrompt } = options;
  if (action.actionType !== suggestedQuestionActionType) {
    return null;
  }
  const prompt = actionPrompt(action) || getString(action.title) || "";
  return buildOutsourceNavigateFromPrompt(prompt);
}

export function requestErpNavigation(action: UIAction): boolean {
  if (!isEmbeddedWindow()) {
    return false;
  }
  const routePath = normalizeOutsourceRoutePath(getString(action.routePath) || "");
  if (!routePath) {
    return false;
  }
  const routeQuery =
    action.routeQuery && typeof action.routeQuery === "object"
      ? action.routeQuery
      : {};
  window.parent.postMessage(
    {
      type: "agent.erpNavigate",
      routePath,
      routeQuery,
    },
    window.location.origin,
  );
  return true;
}

export function requestSchedulingView(values: Record<string, unknown>): SchedulingViewRequestResult {
  const view = getString(values.view);
  if (!isSchedulingView(view)) {
    return { ok: false, reason: "unsupported" };
  }
  if (!isEmbeddedWindow()) {
    return { ok: false, reason: "not_embedded" };
  }
  window.parent.postMessage(
    {
      type: "agent.schedulingViewRequest",
      view,
      title: schedulingViewTitle(view, values.title),
      query: getRecord(values.query) ?? {},
    },
    "*",
  );
  return { ok: true };
}

function isSchedulingView(value: string | null): value is SchedulingView {
  return (
    value === "gantt" ||
    value === "machine_schedule" ||
    value === "outsource_batch" ||
    value === "exception_report" ||
    value === "urgent_order" ||
    value === "route_adjustment"
  );
}

function schedulingViewTitle(view: SchedulingView, rawTitle: unknown): string {
  return (
    getString(rawTitle) ??
    (view === "gantt"
      ? "甘特图"
      : view === "machine_schedule"
        ? "机台排程"
        : view === "exception_report"
          ? "异常上报"
          : view === "urgent_order"
            ? "紧急插单"
            : view === "route_adjustment"
              ? "工艺路线调整"
              : "批次委外")
  );
}

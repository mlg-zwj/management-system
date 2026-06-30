"use client";

import type {
  BuyerProcurementTask,
  BuyerQuoteNotification,
  ProcurementPurchaseOrder,
  StandardEvent,
} from "@/lib/api";
import { readErpHandoff, readErpToken } from "@/lib/auth";
import type {
  BuyerProcurementTaskTimelineItem,
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchSnapshot,
  PurchaseWorkbenchSupplierTask,
  BuyerPriceApprovalDraft,
} from "@/modules/procurement/workbench/types";
import { useBuyerQuoteSubmission } from "@/modules/procurement/workbench/useBuyerQuoteSubmission";
import { useBuyerReceiveSitesResource } from "@/modules/procurement/workbench/useBuyerReceiveSitesResource";
import { useBuyerSplitTaskActions } from "@/modules/procurement/workbench/useBuyerSplitTaskActions";
import { useBuyerWorkbenchTimeline } from "@/modules/procurement/workbench/useBuyerWorkbenchTimeline";
import { usePurchaseDecisionInquiry } from "@/modules/procurement/workbench/usePurchaseDecisionInquiry";
import { usePurchaseWorkbenchOrdersResource } from "@/modules/procurement/workbench/usePurchaseWorkbenchOrdersResource";

type UsePurchaseWorkbenchControllerOptions = {
  sessionId: string;
  enabled: boolean;
  defaultOpen: boolean;
  sessionState?: Record<string, unknown>;
  events: StandardEvent[];
  appendAssistantMessage: (content: string, meta: string) => string;
  showWorkflowToast: (title: string, step: string, content: string) => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
  touchSession: (sessionId: string) => void;
};

export type UsePurchaseWorkbenchControllerResult = {
  open: boolean;
  loading: boolean;
  synced: boolean;
  error: string;
  orders: ProcurementPurchaseOrder[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  selectedBuyerQuote: BuyerQuoteNotification | null;
  priceApprovalDraft: BuyerPriceApprovalDraft | null;
  allBuyerQuoteTimelineItems: BuyerQuoteTimelineItem[];
  buyerQuoteTimelineItems: BuyerQuoteTimelineItem[];
  buyerTaskTimelineItems: BuyerProcurementTaskTimelineItem[];
  snapshot: PurchaseWorkbenchSnapshot;
  toggleOpen: () => void;
  setSelectedBuyerQuote: (notification: BuyerQuoteNotification | null) => void;
  refresh: () => void;
  ensureOrders: () => Promise<ProcurementPurchaseOrder[]>;
  submitBuyerQuotes: (notification: BuyerQuoteNotification) => void;
  submitBuyerPriceApproval: (draft: BuyerPriceApprovalDraft) => void;
  sendDecisionInquiry: (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => void;
  refreshBuyerTaskSplitDetail: (task: BuyerProcurementTask) => void;
  publishBuyerTaskInquiry: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
};

export function usePurchaseWorkbenchController({
  sessionId,
  enabled,
  defaultOpen,
  sessionState,
  events,
  appendAssistantMessage,
  showWorkflowToast,
  setWorkflowSubmitting,
  touchSession,
}: UsePurchaseWorkbenchControllerOptions): UsePurchaseWorkbenchControllerResult {
  const ordersResource = usePurchaseWorkbenchOrdersResource({ sessionId, enabled, defaultOpen });
  const receiveSites = useBuyerReceiveSitesResource({
    enabled,
    sessionId,
    onLoadError: appendAssistantMessage,
  });
  const quoteSubmission = useBuyerQuoteSubmission({
    sessionId,
    appendAssistantMessage,
    setWorkflowSubmitting,
    touchSession,
  });
  const splitTaskActions = useBuyerSplitTaskActions({
    sessionId,
    appendAssistantMessage,
    showWorkflowToast,
    setWorkflowSubmitting,
    touchSession,
  });
  const sendDecisionInquiry = usePurchaseDecisionInquiry({
    appendAssistantMessage,
    refresh: ordersResource.refresh,
    setWorkflowSubmitting,
  });
  const authoritativeOrderList = Boolean(readErpToken() || readErpHandoff());
  const timeline = useBuyerWorkbenchTimeline({
    sessionState,
    events,
    orders: ordersResource.orders,
    submittedQuoteIds: quoteSubmission.submittedQuoteIds,
    publishedTaskIds: splitTaskActions.publishedTaskIds,
    authoritativeOrderList,
  });

  return {
    ...ordersResource,
    receiveSites,
    selectedBuyerQuote: quoteSubmission.selectedBuyerQuote,
    priceApprovalDraft: quoteSubmission.priceApprovalDraft,
    allBuyerQuoteTimelineItems: timeline.allBuyerQuoteTimelineItems,
    buyerQuoteTimelineItems: timeline.buyerQuoteTimelineItems,
    buyerTaskTimelineItems: timeline.buyerTaskTimelineItems,
    snapshot: timeline.snapshot,
    setSelectedBuyerQuote: quoteSubmission.setSelectedBuyerQuote,
    submitBuyerQuotes: quoteSubmission.submitBuyerQuotes,
    submitBuyerPriceApproval: quoteSubmission.submitBuyerPriceApproval,
    sendDecisionInquiry,
    refreshBuyerTaskSplitDetail: splitTaskActions.refreshBuyerTaskSplitDetail,
    publishBuyerTaskInquiry: splitTaskActions.publishBuyerTaskInquiry,
  };
}

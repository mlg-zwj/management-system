"use client";

import { useMemo } from "react";

import type { ProcurementPurchaseOrder, StandardEvent } from "@/lib/api";
import {
  buyerProcurementTaskTimelineItems as buildBuyerProcurementTaskTimelineItems,
  buyerQuoteTimelineItems as buildBuyerQuoteTimelineItems,
  canSubmitBuyerQuoteForCurrentOrders,
} from "@/modules/procurement/workbench/buyerTaskModel";
import { buildPurchaseWorkbenchSnapshot } from "@/modules/procurement/workbench/purchaseWorkbenchSnapshotModel";

type UseBuyerWorkbenchTimelineOptions = {
  sessionState?: Record<string, unknown>;
  events: StandardEvent[];
  orders: ProcurementPurchaseOrder[];
  submittedQuoteIds: Set<string>;
  publishedTaskIds: Set<string>;
};

export function useBuyerWorkbenchTimeline({
  sessionState,
  events,
  orders,
  submittedQuoteIds,
  publishedTaskIds,
}: UseBuyerWorkbenchTimelineOptions) {
  const allBuyerQuoteTimelineItems = useMemo(
    () =>
      buildBuyerQuoteTimelineItems(sessionState, events).filter(
        (item) => !submittedQuoteIds.has(item.id),
      ),
    [events, sessionState, submittedQuoteIds],
  );

  const buyerQuoteTimelineItems = useMemo(
    () =>
      allBuyerQuoteTimelineItems.filter((item) =>
        canSubmitBuyerQuoteForCurrentOrders(item.notification, orders),
      ),
    [allBuyerQuoteTimelineItems, orders],
  );

  const buyerTaskTimelineItems = useMemo(
    () =>
      buildBuyerProcurementTaskTimelineItems(sessionState).filter(
        (item) => !publishedTaskIds.has(item.id),
      ),
    [publishedTaskIds, sessionState],
  );

  const snapshot = useMemo(
    () =>
      buildPurchaseWorkbenchSnapshot({
        orders,
        quoteItems: buyerQuoteTimelineItems,
        taskItems: buyerTaskTimelineItems,
      }),
    [buyerQuoteTimelineItems, buyerTaskTimelineItems, orders],
  );

  return {
    allBuyerQuoteTimelineItems,
    buyerQuoteTimelineItems,
    buyerTaskTimelineItems,
    snapshot,
  };
}

"use client";

import type { BuyerQuoteNotification } from "@/lib/api";
import {
  BuyerQuoteConversationTimelineItemView,
  buyerQuoteConversationTimelineItems,
  isBuyerQuoteConversationTimelineItem,
  type BuyerQuoteConversationTimelineItem,
} from "./BuyerQuoteConversationTimeline";
import type { BuyerQuoteTimelineItem } from "./types";

export function purchaseWorkbenchConversationTimelineItems({
  buyerQuoteItems,
  canShowPurchaseWorkbench,
  todoOnly,
}: {
  buyerQuoteItems: BuyerQuoteTimelineItem[];
  canShowPurchaseWorkbench: boolean;
  todoOnly: boolean;
}) {
  return buyerQuoteConversationTimelineItems(todoOnly && canShowPurchaseWorkbench ? [] : buyerQuoteItems);
}
export function isPurchaseWorkbenchConversationTimelineItem(
  item: { kind: string },
): item is BuyerQuoteConversationTimelineItem {
  return isBuyerQuoteConversationTimelineItem(item);
}

export function PurchaseWorkbenchConversationTimelineItemView({
  item,
  onOpen,
}: {
  item: BuyerQuoteConversationTimelineItem;
  onOpen: (notification: BuyerQuoteNotification) => void;
}) {
  return <BuyerQuoteConversationTimelineItemView item={item} onOpen={onOpen} />;
}

"use client";

import type { BuyerQuoteNotification } from "@/lib/api";
import { BuyerQuoteNotificationPanel } from "./BuyerQuotePanels";
import type { BuyerQuoteTimelineItem } from "./types";

export type BuyerQuoteConversationTimelineItem = {
  kind: "buyer-quote";
  key: string;
  seq: number;
  index: number;
  notification: BuyerQuoteNotification;
};

export function buyerQuoteConversationTimelineItems(
  items: BuyerQuoteTimelineItem[],
): BuyerQuoteConversationTimelineItem[] {
  return items.map((item, index) => ({
    kind: "buyer-quote",
    key: `buyer-quote:${item.id}`,
    seq: item.seq,
    index,
    notification: item.notification,
  }));
}

export function isBuyerQuoteConversationTimelineItem(
  item: { kind: string },
): item is BuyerQuoteConversationTimelineItem {
  return item.kind === "buyer-quote";
}

export function BuyerQuoteConversationTimelineItemView({
  item,
  onOpen,
}: {
  item: BuyerQuoteConversationTimelineItem;
  onOpen: (notification: BuyerQuoteNotification) => void;
}) {
  return (
    <BuyerQuoteNotificationPanel
      key={item.key}
      notification={item.notification}
      onOpen={onOpen}
    />
  );
}

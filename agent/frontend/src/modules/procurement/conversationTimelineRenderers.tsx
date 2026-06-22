"use client";

import type { ReactNode } from "react";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import { isSilentApprovalDetailMessage } from "@/modules/procurement/approval/ProcurementApprovalConversation";
import {
  DesignUploadFilePreview,
  designUploadPreviewForMessage,
  type DesignUploadPreview,
} from "@/modules/procurement/designUpload/DesignUploadPreview";
import {
  isPurchaseWorkbenchConversationTimelineItem,
  PurchaseWorkbenchConversationTimelineItemView,
} from "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline";
import {
  sessionTimelineRendererRegistry,
  type SessionTimelineRendererContext,
} from "@/modules/platform/conversation/timelineRendererRegistry";

type MessageTimelineItem = {
  kind: "message";
  key: string;
  message: ChatMessage;
};

function isMessageTimelineItem(item: unknown): item is MessageTimelineItem {
  return (
    typeof item === "object" &&
    item !== null &&
    (item as { kind?: unknown }).kind === "message" &&
    typeof (item as { key?: unknown }).key === "string" &&
    typeof (item as { message?: { id?: unknown } }).message?.id === "string"
  );
}

function renderProcurementTimelineItem(context: SessionTimelineRendererContext): ReactNode | null {
  if (isMessageTimelineItem(context.item)) {
    if (isSilentApprovalDetailMessage(context.item.message)) {
      return context.renderMessage(context.item, { variant: "bare" });
    }
    const designPreview = designUploadPreviewForMessage(
      context.item.message,
      context.data.designUploadPreviews as Map<string, DesignUploadPreview>,
    );
    return designPreview
      ? context.renderMessage(context.item, {
          beforeInteraction: <DesignUploadFilePreview preview={designPreview} />,
        })
      : null;
  }
  const workbenchItem = context.item as { kind: string };
  if (isPurchaseWorkbenchConversationTimelineItem(workbenchItem)) {
    return (
      <PurchaseWorkbenchConversationTimelineItemView
        key={workbenchItem.key}
        item={workbenchItem}
        onOpen={context.actions.setSelectedBuyerQuote}
      />
    );
  }
  return null;
}

export function registerProcurementSessionTimelineRenderers() {
  sessionTimelineRendererRegistry.register("procurement", renderProcurementTimelineItem);
}

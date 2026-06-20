"use client";

import type { ReactNode } from "react";
import type { ProcurementOrderAssignment } from "@/lib/api";
import {
  sessionTimelineRendererRegistry,
  type SessionTimelineRendererContext,
} from "@/modules/platform/conversation/timelineRendererRegistry";
import { SupplierOrderSessionPanel } from "@/modules/supplier/SupplierOrderSessionPanel";

type SupplierOrderTimelineItem = {
  kind: "supplier-order";
  key: string;
  order: ProcurementOrderAssignment;
};

function isSupplierOrderTimelineItem(item: unknown): item is SupplierOrderTimelineItem {
  return (
    typeof item === "object" &&
    item !== null &&
    (item as { kind?: unknown }).kind === "supplier-order" &&
    typeof (item as { key?: unknown }).key === "string" &&
    typeof (item as { order?: { id?: unknown } }).order?.id === "string"
  );
}

function renderSupplierTimelineItem(context: SessionTimelineRendererContext): ReactNode | null {
  if (!isSupplierOrderTimelineItem(context.item)) {
    return null;
  }
  return context.renderAssistantBubble(
    <SupplierOrderSessionPanel
      assignment={context.item.order}
      onOpenExceptionReport={context.actions.openSupplierOrderExceptionReportCard}
    />,
    {
      key: context.item.key,
      className: "workflow-message-bubble",
    },
  );
}

export function registerSupplierSessionTimelineRenderers() {
  sessionTimelineRendererRegistry.register("supplier", renderSupplierTimelineItem);
}

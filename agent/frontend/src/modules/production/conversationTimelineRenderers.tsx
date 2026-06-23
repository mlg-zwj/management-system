"use client";

import { Fragment, type ReactNode } from "react";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import {
  CostSheetPreviewCard,
  costSheetPreviewForMessage,
  withoutCostSheetPreviewWidgets,
  type CostSheetPreview,
} from "@/modules/production/costSheet/CostSheetPreview";
import {
  ProductionWorkOrderGenerationCard,
  withoutProductionWorkOrderWidgets,
  type WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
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

function renderProductionTimelineItem(context: SessionTimelineRendererContext): ReactNode | null {
  if (!isMessageTimelineItem(context.item)) {
    return null;
  }
  const costSheetPreview = costSheetPreviewForMessage(
    context.item.message,
    context.data.costSheetPreviewsByMessageId as Record<string, CostSheetPreview>,
  );
  const workOrderGenerationPanel = context.data.workOrderGenerationPanel as WorkOrderGenerationPanelState | null;
  const showWorkOrderGenerationPanel =
    context.item.key === context.data.workOrderGenerationAnchorKey && workOrderGenerationPanel !== null;
  const widgetsWithoutCostSheet = withoutCostSheetPreviewWidgets(context.item.message.widgets);
  const filteredWidgets = withoutProductionWorkOrderWidgets(widgetsWithoutCostSheet);
  const widgetRemoved = (context.item.message.widgets?.length ?? 0) !== (filteredWidgets?.length ?? 0);

  if (!costSheetPreview && !widgetRemoved && !showWorkOrderGenerationPanel) {
    return null;
  }

  return (
    <Fragment key={context.item.key}>
      {context.renderMessage(context.item, {
        beforeInteraction: costSheetPreview ? (
          <CostSheetPreviewCard preview={costSheetPreview} onOpen={context.actions.setSelectedCostSheetPreview} />
        ) : undefined,
        widgets: filteredWidgets,
      })}
      {showWorkOrderGenerationPanel ? (
        context.renderAssistantBubble(
          <ProductionWorkOrderGenerationCard
            state={workOrderGenerationPanel}
            onRefresh={context.actions.refreshProductionWorkOrderGenerationPanel}
            onSubmit={context.actions.submitProductionWorkOrderGeneration}
            onToggle={context.actions.toggleProductionWorkOrderCandidate}
            onToggleAll={context.actions.toggleAllProductionWorkOrderCandidates}
          />,
          { key: `${context.item.key}:work-order-generation` },
        )
      ) : null}
    </Fragment>
  );
}

export function registerProductionSessionTimelineRenderers() {
  sessionTimelineRendererRegistry.register("production", renderProductionTimelineItem);
}

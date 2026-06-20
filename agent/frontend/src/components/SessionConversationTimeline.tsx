"use client";

import { Component, type ReactNode } from "react";
import { Bot, UserRound } from "lucide-react";
import {
  AiRichMessage,
  type InteractionRequest,
  type InteractionState,
  type InteractionSubmission,
  type MessageWidget,
  type UIAction,
} from "@/components/AiRichMessage";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import type { CostSheetPreview } from "@/modules/production/costSheet/CostSheetPreview";
import type {
  GeneratedWorkOrderCardState,
  WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import type { DesignUploadPreview } from "@/modules/procurement/designUpload/DesignUploadPreview";
import type { BuyerQuoteNotification } from "@/lib/api";
import type { ProcurementOrderAssignment } from "@/lib/api";
import type {
  SupplierMessageTimelineItem,
  SupplierOrderConversationTimelineItem,
} from "@/modules/supplier/supplierOrderTimelineModel";
import type { BuyerQuoteConversationTimelineItem } from "@/modules/procurement/workbench/BuyerQuoteConversationTimeline";
import {
  sessionTimelineRendererRegistry,
  type SessionTimelineMessageRenderOptions,
} from "@/modules/platform/conversation/timelineRendererRegistry";
import { ensureDefaultSessionTimelineRenderersRegistered } from "@/modules/sessionTimelineRenderers/registerDefaultSessionTimelineRenderers";

type SessionTimelineItem =
  | SupplierMessageTimelineItem<ChatMessage>
  | SupplierOrderConversationTimelineItem
  | BuyerQuoteConversationTimelineItem;

type TimelineItemErrorBoundaryProps = {
  children: ReactNode;
  fallback: ReactNode;
  itemKey: string;
};

type TimelineItemErrorBoundaryState = {
  hasError: boolean;
  itemKey: string;
};

class TimelineItemErrorBoundary extends Component<
  TimelineItemErrorBoundaryProps,
  TimelineItemErrorBoundaryState
> {
  state: TimelineItemErrorBoundaryState = { hasError: false, itemKey: this.props.itemKey };

  static getDerivedStateFromError(): Partial<TimelineItemErrorBoundaryState> {
    return { hasError: true };
  }

  static getDerivedStateFromProps(
    props: TimelineItemErrorBoundaryProps,
    state: TimelineItemErrorBoundaryState,
  ): Partial<TimelineItemErrorBoundaryState> | null {
    return props.itemKey === state.itemKey ? null : { hasError: false, itemKey: props.itemKey };
  }

  render() {
    return this.state.hasError ? this.props.fallback : this.props.children;
  }
}

ensureDefaultSessionTimelineRenderersRegistered();

export function SessionConversationTimeline({
  activeSuggestions,
  approvalDetailOpenAfterSeq,
  costSheetPreviewsByMessageId,
  designUploadPreviews,
  generatedWorkOrderAnchorKey,
  generatedWorkOrderCard,
  getInteractionState,
  handleInteractionSubmit,
  handleUiActionClick,
  lastAssistantMessageId,
  mergeUiActionsWithSuggestions,
  openSupplierOrderExceptionReportCard,
  refreshProductionWorkOrderGenerationPanel,
  setSelectedBuyerQuote,
  setSelectedCostSheetPreview,
  submitProductionWorkOrderGeneration,
  timelineItems,
  toggleAllProductionWorkOrderCandidates,
  toggleProductionWorkOrderCandidate,
  workOrderGenerationAnchorKey,
  workOrderGenerationPanel,
}: {
  activeSuggestions: UIAction[];
  approvalDetailOpenAfterSeq: number | null;
  costSheetPreviewsByMessageId: Record<string, CostSheetPreview>;
  designUploadPreviews: Map<string, DesignUploadPreview>;
  generatedWorkOrderAnchorKey: string | null;
  generatedWorkOrderCard: GeneratedWorkOrderCardState | null;
  getInteractionState: (interaction?: InteractionRequest) => InteractionState | undefined;
  handleInteractionSubmit: (submission: InteractionSubmission) => void;
  handleUiActionClick: (action: UIAction) => void;
  lastAssistantMessageId: string | null;
  mergeUiActionsWithSuggestions: (message: ChatMessage, suggestions: UIAction[]) => UIAction[] | undefined;
  openSupplierOrderExceptionReportCard: (order: ProcurementOrderAssignment) => void;
  refreshProductionWorkOrderGenerationPanel: () => void;
  setSelectedBuyerQuote: (notification: BuyerQuoteNotification) => void;
  setSelectedCostSheetPreview: (preview: CostSheetPreview) => void;
  submitProductionWorkOrderGeneration: () => void;
  timelineItems: SessionTimelineItem[];
  toggleAllProductionWorkOrderCandidates: () => void;
  toggleProductionWorkOrderCandidate: (partId: number) => void;
  workOrderGenerationAnchorKey: string | null;
  workOrderGenerationPanel: WorkOrderGenerationPanelState | null;
}) {
  const renderMessage = (item: unknown, options?: SessionTimelineMessageRenderOptions) =>
    renderSessionConversationMessage(item as SupplierMessageTimelineItem<ChatMessage>, {
      activeSuggestions,
      approvalDetailOpenAfterSeq,
      getInteractionState,
      handleInteractionSubmit,
      handleUiActionClick,
      lastAssistantMessageId,
      mergeUiActionsWithSuggestions,
      options,
    });
  const renderAssistantBubble = (
    content: ReactNode,
    options: { className?: string; key: string },
  ) => (
    <article className="message-row workflow-message-row" data-role="assistant" key={options.key}>
      <div className="message-avatar" data-role="assistant">
        <Bot size={17} />
      </div>
      <div className={`message-bubble ${options.className ?? ""}`.trim()} data-role="assistant">
        {content}
      </div>
    </article>
  );

  return (
    <>
      {timelineItems.map((item) => {
        const rendered = sessionTimelineRendererRegistry.render({
          item,
          actions: {
            openSupplierOrderExceptionReportCard: openSupplierOrderExceptionReportCard as (
              order: unknown,
            ) => void,
            refreshProductionWorkOrderGenerationPanel,
            setSelectedBuyerQuote: setSelectedBuyerQuote as (notification: unknown) => void,
            setSelectedCostSheetPreview: setSelectedCostSheetPreview as (preview: unknown) => void,
            submitProductionWorkOrderGeneration,
            toggleAllProductionWorkOrderCandidates,
            toggleProductionWorkOrderCandidate,
          },
          data: {
            activeSuggestions,
            approvalDetailOpenAfterSeq,
            costSheetPreviewsByMessageId,
            designUploadPreviews: designUploadPreviews as Map<string, unknown>,
            generatedWorkOrderAnchorKey,
            generatedWorkOrderCard,
            workOrderGenerationAnchorKey,
            workOrderGenerationPanel,
          },
          renderAssistantBubble,
          renderMessage,
        });
        const itemKey = timelineItemKey(item);
        const fallback = item.kind === "message" ? renderMessage(item) : null;
        return (
          <TimelineItemErrorBoundary fallback={fallback} itemKey={itemKey} key={itemKey}>
            {rendered ?? fallback}
          </TimelineItemErrorBoundary>
        );
      })}
    </>
  );
}

function timelineItemKey(item: SessionTimelineItem): string {
  return item.key;
}

function renderSessionConversationMessage(
  item: SupplierMessageTimelineItem<ChatMessage>,
  {
    activeSuggestions,
    approvalDetailOpenAfterSeq,
    getInteractionState,
    handleInteractionSubmit,
    handleUiActionClick,
    lastAssistantMessageId,
    mergeUiActionsWithSuggestions,
    options,
  }: {
    activeSuggestions: UIAction[];
    approvalDetailOpenAfterSeq: number | null;
    getInteractionState: (interaction?: InteractionRequest) => InteractionState | undefined;
    handleInteractionSubmit: (submission: InteractionSubmission) => void;
    handleUiActionClick: (action: UIAction) => void;
    lastAssistantMessageId: string | null;
    mergeUiActionsWithSuggestions: (message: ChatMessage, suggestions: UIAction[]) => UIAction[] | undefined;
    options?: SessionTimelineMessageRenderOptions;
  },
) {
  const widgets = options?.widgets as MessageWidget[] | undefined;
  const message = (
    <AiRichMessage
      content={item.message.content}
      interaction={item.message.interaction}
      interactionState={getInteractionState(item.message.interaction)}
      autoOpenApprovalDialog={
        approvalDetailOpenAfterSeq !== null && (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
      }
      beforeInteraction={options?.beforeInteraction}
      key={options?.variant === "bare" ? item.key : undefined}
      meta={item.message.meta}
      metrics={item.message.metrics}
      reasoningContent={item.message.reasoningContent}
      role={item.message.role}
      streaming={item.message.streaming}
      uiActions={mergeUiActionsWithSuggestions(
        item.message,
        item.message.id === lastAssistantMessageId ? activeSuggestions : [],
      )}
      widgets={widgets ?? item.message.widgets}
      onUiActionClick={handleUiActionClick}
      onInteractionSubmit={handleInteractionSubmit}
    />
  );
  if (options?.variant === "bare") {
    return message;
  }
  return (
    <article className="message-row" data-role={item.message.role} key={item.key}>
      <div className="message-avatar" data-role={item.message.role}>
        {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
      </div>
      <div className="message-bubble" data-role={item.message.role}>
        {message}
      </div>
    </article>
  );
}

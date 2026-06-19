"use client";

import { Bot, UserRound } from "lucide-react";
import {
  AiRichMessage,
  type InteractionRequest,
  type InteractionState,
  type InteractionSubmission,
  type UIAction,
} from "@/components/AiRichMessage";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import {
  CostSheetPreviewCard,
  costSheetPreviewForMessage,
  withoutCostSheetPreviewWidgets,
  type CostSheetPreview,
} from "@/modules/production/costSheet/CostSheetPreview";
import {
  GeneratedWorkOrdersCard,
  ProductionWorkOrderGenerationCard,
  type GeneratedWorkOrderCardState,
  type WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import {
  DesignUploadFilePreview,
  designUploadPreviewForMessage,
  type DesignUploadPreview,
} from "@/modules/procurement/designUpload/DesignUploadPreview";
import { isSilentApprovalDetailMessage } from "@/modules/procurement/approval/ProcurementApprovalConversation";
import { PurchaseWorkbenchConversationTimelineItemView } from "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline";
import { isPurchaseWorkbenchConversationTimelineItem } from "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline";
import type { BuyerQuoteNotification } from "@/lib/api";
import type { ProcurementOrderAssignment } from "@/lib/api";
import type {
  SupplierMessageTimelineItem,
  SupplierOrderConversationTimelineItem,
} from "@/modules/supplier/supplierOrderTimelineModel";
import { SupplierOrderSessionPanel } from "@/modules/supplier/SupplierOrderSessionPanel";
import type { BuyerQuoteConversationTimelineItem } from "@/modules/procurement/workbench/BuyerQuoteConversationTimeline";

type SessionTimelineItem =
  | SupplierMessageTimelineItem<ChatMessage>
  | SupplierOrderConversationTimelineItem
  | BuyerQuoteConversationTimelineItem;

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
  return (
    <>
      {timelineItems.map((item) =>
        item.kind === "message" && isSilentApprovalDetailMessage(item.message) ? (
          <AiRichMessage
            content={item.message.content}
            interaction={item.message.interaction}
            interactionState={getInteractionState(item.message.interaction)}
            autoOpenApprovalDialog={
              approvalDetailOpenAfterSeq !== null && (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
            }
            key={item.key}
            meta={item.message.meta}
            metrics={item.message.metrics}
            reasoningContent={item.message.reasoningContent}
            role={item.message.role}
            streaming={item.message.streaming}
            uiActions={mergeUiActionsWithSuggestions(
              item.message,
              item.message.id === lastAssistantMessageId ? activeSuggestions : [],
            )}
            widgets={item.message.widgets}
            onUiActionClick={handleUiActionClick}
            onInteractionSubmit={handleInteractionSubmit}
          />
        ) : item.kind === "message" ? (
          <article className="message-row" data-role={item.message.role} key={item.key}>
            <div className="message-avatar" data-role={item.message.role}>
              {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
            </div>
            <div className="message-bubble" data-role={item.message.role}>
              <SessionConversationMessage
                activeSuggestions={activeSuggestions}
                approvalDetailOpenAfterSeq={approvalDetailOpenAfterSeq}
                costSheetPreviewsByMessageId={costSheetPreviewsByMessageId}
                designUploadPreviews={designUploadPreviews}
                generatedWorkOrderAnchorKey={generatedWorkOrderAnchorKey}
                generatedWorkOrderCard={generatedWorkOrderCard}
                getInteractionState={getInteractionState}
                handleInteractionSubmit={handleInteractionSubmit}
                handleUiActionClick={handleUiActionClick}
                item={item}
                lastAssistantMessageId={lastAssistantMessageId}
                mergeUiActionsWithSuggestions={mergeUiActionsWithSuggestions}
                refreshProductionWorkOrderGenerationPanel={refreshProductionWorkOrderGenerationPanel}
                setSelectedCostSheetPreview={setSelectedCostSheetPreview}
                submitProductionWorkOrderGeneration={submitProductionWorkOrderGeneration}
                toggleAllProductionWorkOrderCandidates={toggleAllProductionWorkOrderCandidates}
                toggleProductionWorkOrderCandidate={toggleProductionWorkOrderCandidate}
                workOrderGenerationAnchorKey={workOrderGenerationAnchorKey}
                workOrderGenerationPanel={workOrderGenerationPanel}
              />
            </div>
          </article>
        ) : item.kind === "supplier-order" ? (
          <article className="message-row workflow-message-row" data-role="assistant" key={item.key}>
            <div className="message-avatar" data-role="assistant">
              <Bot size={17} />
            </div>
            <div className="message-bubble workflow-message-bubble" data-role="assistant">
              <SupplierOrderSessionPanel
                assignment={item.order}
                onOpenExceptionReport={openSupplierOrderExceptionReportCard}
              />
            </div>
          </article>
        ) : isPurchaseWorkbenchConversationTimelineItem(item) ? (
          <PurchaseWorkbenchConversationTimelineItemView
            key={item.key}
            item={item}
            onOpen={setSelectedBuyerQuote}
          />
        ) : null,
      )}
    </>
  );
}

function SessionConversationMessage({
  activeSuggestions,
  approvalDetailOpenAfterSeq,
  costSheetPreviewsByMessageId,
  designUploadPreviews,
  generatedWorkOrderAnchorKey,
  generatedWorkOrderCard,
  getInteractionState,
  handleInteractionSubmit,
  handleUiActionClick,
  item,
  lastAssistantMessageId,
  mergeUiActionsWithSuggestions,
  refreshProductionWorkOrderGenerationPanel,
  setSelectedCostSheetPreview,
  submitProductionWorkOrderGeneration,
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
  item: SupplierMessageTimelineItem<ChatMessage>;
  lastAssistantMessageId: string | null;
  mergeUiActionsWithSuggestions: (message: ChatMessage, suggestions: UIAction[]) => UIAction[] | undefined;
  refreshProductionWorkOrderGenerationPanel: () => void;
  setSelectedCostSheetPreview: (preview: CostSheetPreview) => void;
  submitProductionWorkOrderGeneration: () => void;
  toggleAllProductionWorkOrderCandidates: () => void;
  toggleProductionWorkOrderCandidate: (partId: number) => void;
  workOrderGenerationAnchorKey: string | null;
  workOrderGenerationPanel: WorkOrderGenerationPanelState | null;
}) {
  const designPreview = designUploadPreviewForMessage(item.message, designUploadPreviews);
  const costSheetPreview = costSheetPreviewForMessage(item.message, costSheetPreviewsByMessageId);
  const showWorkOrderGenerationPanel =
    item.key === workOrderGenerationAnchorKey && workOrderGenerationPanel !== null;
  const showGeneratedWorkOrderCard =
    item.key === generatedWorkOrderAnchorKey && generatedWorkOrderCard !== null;
  return (
    <>
      <AiRichMessage
        content={item.message.content}
        interaction={item.message.interaction}
        interactionState={getInteractionState(item.message.interaction)}
        autoOpenApprovalDialog={
          approvalDetailOpenAfterSeq !== null && (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
        }
        beforeInteraction={
          designPreview ? (
            <DesignUploadFilePreview preview={designPreview} />
          ) : costSheetPreview ? (
            <CostSheetPreviewCard preview={costSheetPreview} onOpen={setSelectedCostSheetPreview} />
          ) : undefined
        }
        meta={item.message.meta}
        metrics={item.message.metrics}
        reasoningContent={item.message.reasoningContent}
        role={item.message.role}
        streaming={item.message.streaming}
        uiActions={mergeUiActionsWithSuggestions(
          item.message,
          item.message.id === lastAssistantMessageId ? activeSuggestions : [],
        )}
        widgets={withoutCostSheetPreviewWidgets(item.message.widgets)}
        onUiActionClick={handleUiActionClick}
        onInteractionSubmit={handleInteractionSubmit}
      />
      {showWorkOrderGenerationPanel ? (
        <ProductionWorkOrderGenerationCard
          state={workOrderGenerationPanel}
          onRefresh={refreshProductionWorkOrderGenerationPanel}
          onSubmit={submitProductionWorkOrderGeneration}
          onToggle={toggleProductionWorkOrderCandidate}
          onToggleAll={toggleAllProductionWorkOrderCandidates}
        />
      ) : null}
      {showGeneratedWorkOrderCard ? <GeneratedWorkOrdersCard state={generatedWorkOrderCard} /> : null}
    </>
  );
}

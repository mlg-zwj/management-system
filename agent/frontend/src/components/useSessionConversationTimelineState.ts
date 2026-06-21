"use client";

import { useMemo } from "react";
import { isSilentApprovalDetailMessage } from "@/modules/procurement/approval/ProcurementApprovalConversation";
import { purchaseWorkbenchConversationTimelineItems } from "@/modules/procurement/workbench/PurchaseWorkbenchConversationTimeline";
import type { BuyerQuoteTimelineItem } from "@/modules/procurement/workbench/types";
import type { CostSheetPreview } from "@/modules/production/costSheet/CostSheetPreview";
import type { MoldZipProgress } from "@/modules/production/moldZip/MoldZipImportProgress";
import type {
  GeneratedWorkOrderCardState,
  WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import {
  buildTimelineItems,
  getSupplierOrderSession,
  getSupplierResidentOrderTimelineItems,
  isSupplierExceptionReportedStatus,
} from "@/modules/supplier/supplierOrderTimelineModel";
import {
  sessionConversationGeneratedWorkOrderAnchorKey,
  sessionConversationMoldZipAnchorKey,
  sessionConversationScrollKey,
  sessionConversationWorkOrderGenerationAnchorKey,
} from "@/components/sessionConversationTimelineModel";
import type {
  ProcurementOrderAssignment,
  StandardEvent,
} from "@/lib/api";
import type { ChatMessage } from "@/components/sessionConversationTypes";

export function useSessionConversationTimelineState({
  approvalDetailOpenAfterSeq,
  buyerQuoteTimelineItems,
  canShowPurchaseWorkbench,
  costSheetPreviewsByMessageId,
  events,
  generatedWorkOrderCard,
  messages,
  moldZipProgress,
  sessionState,
  todoOnly,
  workOrderGenerationPanel,
}: {
  approvalDetailOpenAfterSeq: number | null;
  buyerQuoteTimelineItems: BuyerQuoteTimelineItem[];
  canShowPurchaseWorkbench: boolean;
  costSheetPreviewsByMessageId: Record<string, CostSheetPreview>;
  events: StandardEvent[];
  generatedWorkOrderCard: GeneratedWorkOrderCardState;
  messages: ChatMessage[];
  moldZipProgress: MoldZipProgress | null;
  sessionState?: Record<string, unknown>;
  todoOnly: boolean;
  workOrderGenerationPanel: WorkOrderGenerationPanelState;
}) {
  const supplierOrderSession = useMemo(
    () => getSupplierOrderSession(sessionState),
    [sessionState],
  );
  const supplierOrderTimelineItems = useMemo(
    () => getSupplierResidentOrderTimelineItems(sessionState, events),
    [events, sessionState],
  );
  const supplierExceptionSubmittedOrderIds = useMemo(() => {
    const ids = new Set<string>();
    const collect = (order: ProcurementOrderAssignment | null | undefined) => {
      if (order?.id && isSupplierExceptionReportedStatus(order.status)) {
        ids.add(order.id);
      }
    };
    collect(supplierOrderSession);
    supplierOrderTimelineItems.forEach((item) => collect(item.order));
    return ids;
  }, [supplierOrderSession, supplierOrderTimelineItems]);
  const timelineItems = useMemo(
    () =>
      buildTimelineItems(
        messages,
        supplierOrderSession,
        supplierOrderTimelineItems,
        purchaseWorkbenchConversationTimelineItems({
          buyerQuoteItems: buyerQuoteTimelineItems,
          canShowPurchaseWorkbench,
          todoOnly,
        }),
      ),
    [buyerQuoteTimelineItems, canShowPurchaseWorkbench, messages, supplierOrderSession, supplierOrderTimelineItems, todoOnly],
  );
  const visibleTimelineItems = useMemo(() => {
    if (!todoOnly) {
      return timelineItems;
    }
    return timelineItems.filter((item) => {
      if (item.kind !== "message") {
        return true;
      }
      return (
        approvalDetailOpenAfterSeq !== null &&
        isSilentApprovalDetailMessage(item.message) &&
        (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
      );
    });
  }, [approvalDetailOpenAfterSeq, timelineItems, todoOnly]);
  const lastAssistantMessageId = useMemo(() => {
    for (let i = visibleTimelineItems.length - 1; i >= 0; i--) {
      const item = visibleTimelineItems[i];
      if (item.kind === "message" && item.message.role === "assistant") {
        return item.message.id;
      }
    }
    return null;
  }, [visibleTimelineItems]);
  const moldZipCardAnchorKey = useMemo(() => {
    return sessionConversationMoldZipAnchorKey({ moldZipProgress, timelineItems });
  }, [moldZipProgress, timelineItems]);
  const workOrderGenerationAnchorKey = useMemo(() => {
    return sessionConversationWorkOrderGenerationAnchorKey({ timelineItems, workOrderGenerationPanel });
  }, [timelineItems, workOrderGenerationPanel.anchorMessageId, workOrderGenerationPanel.visible]);
  const generatedWorkOrderAnchorKey = useMemo(() => {
    return sessionConversationGeneratedWorkOrderAnchorKey({ generatedWorkOrderCard, timelineItems });
  }, [generatedWorkOrderCard.anchorMessageId, generatedWorkOrderCard.visible, timelineItems]);
  const messagesScrollKey = useMemo(() => {
    return sessionConversationScrollKey({
      buyerQuoteTimelineItems,
      costSheetPreviewsByMessageId,
      generatedWorkOrderCard,
      messages,
      moldZipProgress,
      supplierOrderSession,
      supplierOrderTimelineItems,
      workOrderGenerationPanel,
    });
  }, [
    buyerQuoteTimelineItems,
    costSheetPreviewsByMessageId,
    generatedWorkOrderCard,
    messages,
    moldZipProgress,
    supplierOrderSession,
    supplierOrderTimelineItems,
    workOrderGenerationPanel,
  ]);

  return {
    generatedWorkOrderAnchorKey,
    lastAssistantMessageId,
    messagesScrollKey,
    moldZipCardAnchorKey,
    supplierExceptionSubmittedOrderIds,
    supplierOrderSession,
    supplierOrderTimelineItems,
    timelineItems,
    visibleTimelineItems,
    workOrderGenerationAnchorKey,
  };
}

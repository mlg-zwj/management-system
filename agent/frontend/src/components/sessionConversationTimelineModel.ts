import type { CostSheetPreview } from "@/modules/production/costSheet/CostSheetPreview";
import {
  isMoldZipImportFinished,
  type MoldZipProgress,
} from "@/modules/production/moldZip/MoldZipImportProgress";
import {
  workOrderGenerateCount,
  workOrderNumbersFromResult,
  type GeneratedWorkOrderCardState,
  type WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import type { BuyerQuoteConversationTimelineItem } from "@/modules/procurement/workbench/BuyerQuoteConversationTimeline";
import type { BuyerQuoteTimelineItem } from "@/modules/procurement/workbench/types";
import type {
  SupplierMessageTimelineItem,
  SupplierOrderConversationTimelineItem,
  SupplierOrderTimelineItem,
} from "@/modules/supplier/supplierOrderTimelineModel";
import type { ProcurementOrderAssignment } from "@/lib/api";
import type { ChatMessage } from "@/components/sessionConversationTypes";

export type SessionConversationTimelineModelItem =
  | SupplierMessageTimelineItem<ChatMessage>
  | SupplierOrderConversationTimelineItem
  | BuyerQuoteConversationTimelineItem;

export function sessionConversationMoldZipAnchorKey({
  moldZipProgress,
  timelineItems,
}: {
  moldZipProgress: MoldZipProgress | null;
  timelineItems: SessionConversationTimelineModelItem[];
}) {
  if (!moldZipProgress || !isMoldZipImportFinished(moldZipProgress.status)) {
    return null;
  }
  let anchorKey: string | null = null;
  for (const item of timelineItems) {
    if (item.kind === "message" && item.message.role === "assistant" && item.message.meta === "模具ZIP导入") {
      anchorKey = item.key;
    }
  }
  return anchorKey;
}

export function sessionConversationWorkOrderGenerationAnchorKey({
  timelineItems,
  workOrderGenerationPanel,
}: {
  timelineItems: SessionConversationTimelineModelItem[];
  workOrderGenerationPanel: WorkOrderGenerationPanelState;
}) {
  if (!workOrderGenerationPanel.visible) {
    return null;
  }
  const explicitKey = workOrderGenerationPanel.anchorMessageId
    ? `message:${workOrderGenerationPanel.anchorMessageId}`
    : null;
  if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
    return explicitKey;
  }
  let fallbackKey: string | null = null;
  for (const item of timelineItems) {
    if (
      item.kind === "message" &&
      item.message.role === "assistant" &&
      item.message.meta === "生产工单" &&
      /(可下工单零件|下方卡片展示|批量下达)/.test(item.message.content)
    ) {
      fallbackKey = item.key;
    }
  }
  return fallbackKey;
}

export function sessionConversationGeneratedWorkOrderAnchorKey({
  generatedWorkOrderCard,
  timelineItems,
}: {
  generatedWorkOrderCard: GeneratedWorkOrderCardState;
  timelineItems: SessionConversationTimelineModelItem[];
}) {
  if (!generatedWorkOrderCard.visible) {
    return null;
  }
  const explicitKey = generatedWorkOrderCard.anchorMessageId
    ? `message:${generatedWorkOrderCard.anchorMessageId}`
    : null;
  if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
    return explicitKey;
  }
  let fallbackKey: string | null = null;
  for (const item of timelineItems) {
    if (
      item.kind === "message" &&
      item.message.role === "assistant" &&
      item.message.meta === "生产工单" &&
      /(已下达生产工单|本次工单|下方卡片)/.test(item.message.content)
    ) {
      fallbackKey = item.key;
    }
  }
  return fallbackKey;
}

export function sessionConversationScrollKey({
  buyerQuoteTimelineItems,
  costSheetPreviewsByMessageId,
  generatedWorkOrderCard,
  messages,
  moldZipProgress,
  supplierOrderSession,
  supplierOrderTimelineItems,
  workOrderGenerationPanel,
}: {
  buyerQuoteTimelineItems: BuyerQuoteTimelineItem[];
  costSheetPreviewsByMessageId: Record<string, CostSheetPreview>;
  generatedWorkOrderCard: GeneratedWorkOrderCardState;
  messages: ChatMessage[];
  moldZipProgress: MoldZipProgress | null;
  supplierOrderSession: ProcurementOrderAssignment | null;
  supplierOrderTimelineItems: SupplierOrderTimelineItem[];
  workOrderGenerationPanel: WorkOrderGenerationPanelState;
}) {
  const messageKey = messages
    .map(
      (message) =>
        `${message.id}:${message.content.length}:${message.reasoningContent?.length ?? 0}:${
          message.widgets?.length ?? 0
        }:${message.streaming ? "1" : "0"}`,
    )
    .join("|");
  const orderKey = supplierOrderSession
    ? supplierOrderSession.id
    : supplierOrderTimelineItems.map((item) => `${item.id}:${item.order.status}:${item.seq}`).join("|");
  const buyerQuoteKey = buyerQuoteTimelineItems
    .map((item) => `${item.id}:${item.notification.status ?? ""}:${item.seq}`)
    .join("|");
  const moldZipKey = moldZipProgress
    ? `${moldZipProgress.taskId ?? ""}:${moldZipProgress.status}:${moldZipProgress.currentStage ?? ""}:${
        moldZipProgress.currentPartNo ?? ""
      }:${moldZipProgress.processedPartCount}:${moldZipProgress.successPartCount}:${
        moldZipProgress.failedPartCount
      }:${moldZipProgress.errorSummary ?? ""}`
    : "";
  const workOrderKey = workOrderGenerationPanel.visible
    ? `${workOrderGenerationPanel.loading ? "1" : "0"}:${workOrderGenerationPanel.submitting ? "1" : "0"}:${
        workOrderGenerationPanel.candidates.length
      }:${workOrderGenerationPanel.selectedPartIds.join(",")}:${workOrderGenerationPanel.error ?? ""}:${
        workOrderGenerationPanel.result ? "result" : ""
      }`
    : "";
  const generatedWorkOrderKey = generatedWorkOrderCard.visible
    ? `${workOrderGenerateCount(
        generatedWorkOrderCard.result,
        "generatedWorkOrderCount",
        "generated_work_order_count",
      )}:${workOrderNumbersFromResult(generatedWorkOrderCard.result).join(",")}`
    : "";
  const costSheetKey = Object.keys(costSheetPreviewsByMessageId)
    .map((key) => {
      const preview = costSheetPreviewsByMessageId[key];
      return `${key}:${preview.fileName}:${preview.sheets.length}`;
    })
    .join("|");
  return `${messageKey}::${orderKey}::${buyerQuoteKey}::${moldZipKey}::${workOrderKey}::${generatedWorkOrderKey}::${costSheetKey}`;
}

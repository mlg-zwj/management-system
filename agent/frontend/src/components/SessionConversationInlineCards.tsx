"use client";

import { Bot, Check } from "lucide-react";

import {
  ProductionMoldZipImportCard,
  type MoldZipProgress,
} from "@/modules/production/moldZip/MoldZipImportProgress";
import {
  GeneratedWorkOrdersCard,
  ProductionWorkOrderGenerationCard,
  type GeneratedWorkOrderCardState,
  type WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import type { WorkflowToast } from "@/components/sessionConversationTypes";

export function SessionConversationWorkflowToast({ toast }: { toast: WorkflowToast | null }) {
  if (!toast) {
    return null;
  }
  return (
    <div aria-live="polite" className="procurement-toast" role="status">
      <span className="procurement-toast-icon">
        <Check size={16} />
      </span>
      <div>
        <strong>{toast.title}</strong>
        <span className="procurement-toast-step">{toast.step}</span>
        <span>{toast.content}</span>
      </div>
    </div>
  );
}

export function MoldZipProgressTimelineCard({
  displayPercent,
  progress,
}: {
  displayPercent: number;
  progress: MoldZipProgress | null;
}) {
  if (!progress) {
    return null;
  }
  return (
    <article className="message-row" data-role="assistant">
      <div className="message-avatar" data-role="assistant">
        <Bot size={17} />
      </div>
      <div className="message-bubble" data-role="assistant">
        <ProductionMoldZipImportCard displayPercent={displayPercent} progress={progress} />
      </div>
    </article>
  );
}

export function WorkOrderGenerationTimelineCard({
  onRefresh,
  onSubmit,
  onToggle,
  onToggleAll,
  state,
}: {
  onRefresh: () => void;
  onSubmit: () => void;
  onToggle: (partId: number) => void;
  onToggleAll: () => void;
  state: WorkOrderGenerationPanelState;
}) {
  if (!state.visible || state.mode !== "inline") {
    return null;
  }
  return (
    <article className="message-row" data-role="assistant">
      <div className="message-avatar" data-role="assistant">
        <Bot size={17} />
      </div>
      <div className="message-bubble" data-role="assistant">
        <ProductionWorkOrderGenerationCard
          state={state}
          onRefresh={onRefresh}
          onSubmit={onSubmit}
          onToggle={onToggle}
          onToggleAll={onToggleAll}
        />
      </div>
    </article>
  );
}

export function GeneratedWorkOrderTimelineCard({ state }: { state: GeneratedWorkOrderCardState }) {
  if (!state.visible) {
    return null;
  }
  return (
    <article className="message-row" data-role="assistant">
      <div className="message-avatar" data-role="assistant">
        <Bot size={17} />
      </div>
      <div className="message-bubble" data-role="assistant">
        <GeneratedWorkOrdersCard state={state} />
      </div>
    </article>
  );
}

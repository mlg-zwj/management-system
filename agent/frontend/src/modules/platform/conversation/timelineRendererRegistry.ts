import type { ReactNode } from "react";

export type SessionTimelineMessageRenderOptions = {
  beforeInteraction?: ReactNode;
  variant?: "row" | "bare";
  widgets?: unknown;
};

export type SessionTimelineRendererData = {
  activeSuggestions: unknown[];
  approvalDetailOpenAfterSeq: number | null;
  costSheetPreviewsByMessageId: Record<string, unknown>;
  designUploadPreviews: Map<string, unknown>;
  generatedWorkOrderAnchorKey: string | null;
  generatedWorkOrderCard: unknown | null;
  workOrderGenerationAnchorKey: string | null;
  workOrderGenerationPanel: unknown | null;
};

export type SessionTimelineRendererActions = {
  openSupplierOrderExceptionReportCard: (order: unknown) => void;
  refreshProductionWorkOrderGenerationPanel: () => void;
  setSelectedBuyerQuote: (notification: unknown) => void;
  setSelectedCostSheetPreview: (preview: unknown) => void;
  submitProductionWorkOrderGeneration: () => void;
  toggleAllProductionWorkOrderCandidates: () => void;
  toggleProductionWorkOrderCandidate: (partId: number) => void;
};

export type SessionTimelineAssistantBubbleOptions = {
  className?: string;
  key: string;
};

export type SessionTimelineRendererContext<TItem = unknown> = {
  item: TItem;
  actions: SessionTimelineRendererActions;
  data: SessionTimelineRendererData;
  renderAssistantBubble: (
    content: ReactNode,
    options: SessionTimelineAssistantBubbleOptions,
  ) => ReactNode;
  renderMessage: (item: unknown, options?: SessionTimelineMessageRenderOptions) => ReactNode;
};

export type SessionTimelineRenderer = (
  context: SessionTimelineRendererContext,
) => ReactNode | null | undefined;

export class SessionTimelineRendererRegistry {
  private readonly renderers = new Map<string, SessionTimelineRenderer>();

  register(id: string, renderer: SessionTimelineRenderer): () => boolean {
    const key = normalizeTimelineRendererRegistryId(id);
    this.renderers.set(key, renderer);
    return () => this.renderers.delete(key);
  }

  render(context: SessionTimelineRendererContext): ReactNode | null {
    for (const renderer of this.renderers.values()) {
      let node: ReactNode | null | undefined;
      try {
        node = renderer(context);
      } catch {
        continue;
      }
      if (node !== null && node !== undefined) {
        return node;
      }
    }
    return null;
  }

  clear(): void {
    this.renderers.clear();
  }
}

function normalizeTimelineRendererRegistryId(id: string): string {
  const key = id.trim().toLowerCase();
  if (!key) {
    throw new Error("Session timeline renderer registry id is required.");
  }
  return key;
}

export const sessionTimelineRendererRegistry = new SessionTimelineRendererRegistry();

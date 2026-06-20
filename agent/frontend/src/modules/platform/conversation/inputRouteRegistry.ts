export type ConversationInputRouteStage = "input" | "submit" | "pendingLaunch";

export type ConversationInputRouteMessage = {
  role?: string;
  content?: unknown;
  meta?: unknown;
  interaction?: {
    actionType?: unknown;
  };
};

export type ConversationInputRouteContext = {
  content: string;
  attachmentsCount: number;
  hasAttachments: boolean;
  todoOnly: boolean;
  schedulingInlineToolsEnabled: boolean;
  procurementExceptionReportEnabled: boolean;
  outsourceConversationEnabled: boolean;
  workOrderGenerationEnabled: boolean;
  messages: ConversationInputRouteMessage[];
  pendingMoldOutsourcePrompt: boolean;
  pendingPartProcessingPartNo: string | null;
};

export type ConversationInputRouteResult = {
  kind: string;
  content?: string;
  [key: string]: unknown;
};

export type ConversationInputRouteResolver = (
  context: ConversationInputRouteContext,
) => ConversationInputRouteResult | null | undefined;

export class ConversationInputRouteRegistry {
  private readonly resolvers = new Map<
    ConversationInputRouteStage,
    Map<string, ConversationInputRouteResolver>
  >();

  register(
    stage: ConversationInputRouteStage,
    id: string,
    resolver: ConversationInputRouteResolver,
  ): () => boolean {
    const key = normalizeInputRouteRegistryId(id);
    const stageResolvers = this.resolvers.get(stage) ?? new Map<string, ConversationInputRouteResolver>();
    stageResolvers.set(key, resolver);
    this.resolvers.set(stage, stageResolvers);
    return () => stageResolvers.delete(key);
  }

  resolve(
    stage: ConversationInputRouteStage,
    context: ConversationInputRouteContext,
  ): ConversationInputRouteResult | null {
    const stageResolvers = this.resolvers.get(stage);
    if (!stageResolvers) {
      return null;
    }
    for (const resolver of stageResolvers.values()) {
      let route: ConversationInputRouteResult | null | undefined;
      try {
        route = resolver(context);
      } catch {
        continue;
      }
      if (route) {
        return route;
      }
    }
    return null;
  }

  clear(): void {
    this.resolvers.clear();
  }
}

function normalizeInputRouteRegistryId(id: string): string {
  const key = id.trim().toLowerCase();
  if (!key) {
    throw new Error("Conversation input route registry id is required.");
  }
  return key;
}

export const conversationInputRouteRegistry = new ConversationInputRouteRegistry();

import type { ConversationInteractionContext } from "./interactionRouter";

export type ConversationLocalActionDeps = {
  sessionId: string;
  markInteractionSubmitted: (interactionKey: string) => void;
  appendAssistantMessage: (content: string, title: string) => void;
  touchSession: (sessionId: string) => void;
  queuePreparedMessage: (prompt: string) => void;
  openEmbeddedPreplanModal: (
    submission: ConversationInteractionContext["submission"],
    values: Record<string, unknown>,
  ) => void;
  handleEmbeddedOutsourceChoice: (values: Record<string, unknown>, interactionKey: string) => void;
  openSchedulingViewDialog: (values: Record<string, unknown>) => void;
  executeProductionExceptionReport: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  executeSupplierOrderExceptionReport: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  executeMoldWholeOutsource: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  maybeOpenSchedulingSelectionConfirmation: (
    submission: ConversationInteractionContext["submission"],
    values: Record<string, unknown>,
  ) => boolean;
};

export type ConversationInteractionRequestContext = ConversationInteractionContext & {
  sessionId: string;
};

export type ConversationInteractionValueProvider = (
  context: ConversationInteractionContext,
) => Record<string, unknown> | null | undefined;

export type ConversationLocalActionHandler = (
  context: ConversationInteractionContext,
  deps: ConversationLocalActionDeps,
) => boolean;

export type ConversationInteractionRequestResolver = (
  context: ConversationInteractionRequestContext,
) => Promise<unknown> | null;

export class ConversationInteractionRegistry {
  private readonly valueProviders = new Map<string, ConversationInteractionValueProvider>();
  private readonly localActionHandlers = new Map<string, ConversationLocalActionHandler>();
  private readonly requestResolvers = new Map<string, ConversationInteractionRequestResolver>();

  registerValueProvider(
    id: string,
    provider: ConversationInteractionValueProvider,
  ): () => boolean {
    const key = normalizeInteractionRegistryId(id);
    this.valueProviders.set(key, provider);
    return () => this.valueProviders.delete(key);
  }

  registerLocalActionHandler(
    id: string,
    handler: ConversationLocalActionHandler,
  ): () => boolean {
    const key = normalizeInteractionRegistryId(id);
    this.localActionHandlers.set(key, handler);
    return () => this.localActionHandlers.delete(key);
  }

  registerRequestResolver(
    id: string,
    resolver: ConversationInteractionRequestResolver,
  ): () => boolean {
    const key = normalizeInteractionRegistryId(id);
    this.requestResolvers.set(key, resolver);
    return () => this.requestResolvers.delete(key);
  }

  prepareValues(context: ConversationInteractionContext): Record<string, unknown> {
    let values = context.values;
    for (const provider of this.valueProviders.values()) {
      try {
        values = provider({ ...context, values }) ?? values;
      } catch {
        continue;
      }
    }
    return values;
  }

  resolveLocalAction(
    context: ConversationInteractionContext,
    deps: ConversationLocalActionDeps,
  ): boolean {
    for (const handler of this.localActionHandlers.values()) {
      try {
        if (handler(context, deps)) {
          return true;
        }
      } catch {
        continue;
      }
    }
    return false;
  }

  resolveRequest(context: ConversationInteractionRequestContext): Promise<unknown> | null {
    for (const resolver of this.requestResolvers.values()) {
      let request: Promise<unknown> | null;
      try {
        request = resolver(context);
      } catch {
        continue;
      }
      if (request) {
        return request;
      }
    }
    return null;
  }

  clear(): void {
    this.valueProviders.clear();
    this.localActionHandlers.clear();
    this.requestResolvers.clear();
  }
}

function normalizeInteractionRegistryId(id: string): string {
  const key = id.trim().toLowerCase();
  if (!key) {
    throw new Error("Conversation interaction registry id is required.");
  }
  return key;
}

export const conversationInteractionRegistry = new ConversationInteractionRegistry();

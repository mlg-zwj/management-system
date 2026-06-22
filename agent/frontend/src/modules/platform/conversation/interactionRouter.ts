import type {
  InteractionRequest,
  InteractionState,
  InteractionSubmission,
} from "@/components/AiRichMessage";

type InteractionRouterDeps = {
  sessionId: string;
  getInteractionState: (interaction?: InteractionRequest) => InteractionState | undefined;
  markSubmitted: (interactionKey: string) => void;
  appendAssistantMessage: (content: string, title: string) => void;
  touchSession: (sessionId: string) => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
  setSubmittingInteractionKey: (interactionKey: string | null) => void;
  prepareValues?: (context: ConversationInteractionContext) => Record<string, unknown>;
  resolveLocalAction?: (context: ConversationInteractionContext) => boolean;
  resolveStandardRequest: (
    actionType: string,
    values: Record<string, unknown>,
    context: ConversationInteractionContext,
  ) => Promise<unknown> | null;
  handleRequestSuccess?: (context: ConversationInteractionContext) => boolean | Promise<boolean>;
};

export type ConversationInteractionContext = {
  actionType: string;
  interactionKey: string;
  submission: InteractionSubmission;
  values: Record<string, unknown>;
};

export function interactionValuePayload(value: unknown): Record<string, unknown> {
  if (value === null || value === undefined || value === "") {
    return {};
  }
  if (typeof value === "string") {
    try {
      const parsed = JSON.parse(value) as unknown;
      return getRecord(parsed) ?? { requestId: value };
    } catch {
      return { requestId: value };
    }
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return { requestId: value };
  }
  return getRecord(value) ?? {};
}

export function interactionIdentity(interaction: InteractionRequest) {
  const values = getRecord(interaction.values) ?? {};
  const idempotencyKey = getString(values.idempotencyKey) ?? getString(values.idempotency_key);
  const actionType = String(interaction.actionType ?? "unknown").trim();
  const taskId =
    actionType === "procurement.approval.action"
      ? getString(values.taskId) ?? getString(values.task_id) ?? ""
      : "";
  return [actionType, interaction.id ?? "", taskId, idempotencyKey ?? ""].join(":");
}

export function submitConversationInteraction(
  submission: InteractionSubmission,
  deps: InteractionRouterDeps,
) {
  const actionType = String(submission.interaction.actionType ?? submission.interaction.id ?? "unknown").trim();
  const interactionKey = interactionIdentity(submission.interaction);
  const currentState = deps.getInteractionState(submission.interaction);
  if (currentState?.submitted || currentState?.submitting) {
    return;
  }

  const rawSubmitValue = String(submission.value ?? "").trim();
  if (rawSubmitValue === "__cancel" || rawSubmitValue === "cancel") {
    deps.markSubmitted(interactionKey);
    deps.appendAssistantMessage("已取消，本次不会提交操作。", "操作取消");
    deps.touchSession(deps.sessionId);
    return;
  }

  let values = {
    ...(submission.interaction.values ?? {}),
    ...(submission.values ?? {}),
    ...interactionValuePayload(submission.value),
  };
  let context: ConversationInteractionContext = {
    actionType,
    interactionKey,
    submission,
    values,
  };
  values = deps.prepareValues?.(context) ?? values;
  context = { ...context, values };
  if (deps.resolveLocalAction?.(context)) {
    return;
  }

  const request = deps.resolveStandardRequest(actionType, values, context);
  if (!request) {
    deps.appendAssistantMessage(`暂不支持的交互动作：${actionType}`, "交互卡");
    deps.setSubmittingInteractionKey(null);
    deps.setWorkflowSubmitting(false);
    return;
  }
  runTrackedInteractionRequest(interactionKey, deps, () => request, async () => {
    const handled = await deps.handleRequestSuccess?.(context);
    if (!handled) {
      deps.markSubmitted(interactionKey);
    }
  });
}

function runTrackedInteractionRequest(
  interactionKey: string,
  deps: InteractionRouterDeps,
  request: () => Promise<unknown>,
  onSuccess: () => Promise<void> | void,
) {
  deps.setWorkflowSubmitting(true);
  deps.setSubmittingInteractionKey(interactionKey);
  void request()
    .then(() => onSuccess())
    .catch((error: unknown) => {
      deps.appendAssistantMessage(
        error instanceof Error ? error.message : "交互提交失败",
        "交互卡",
      );
    })
    .finally(() => {
      deps.setSubmittingInteractionKey(null);
      deps.setWorkflowSubmitting(false);
    });
}

function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

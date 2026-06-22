import type {
  InteractionRequest,
  MessageMetrics,
  MessageWidget,
  UIAction,
} from "@/components/AiRichMessage";
import type { StandardEvent } from "@/lib/api";
import type { LocalSettings } from "@/lib/localSettings";
import { localizeGeneratedMessage } from "@/lib/localization";

export type ConversationEventMessage = {
  id: string;
  seq?: number;
  role: "user" | "assistant";
  content: string;
  meta?: string;
  reasoningContent?: string;
  metrics?: MessageMetrics;
  uiActions?: UIAction[];
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
  streaming?: boolean;
};

type BuildEventMessagesOptions = {
  normalizeAssistantContent?: (content: string) => string;
};

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

export function normalizeMetrics(payload: Record<string, unknown>): MessageMetrics | undefined {
  const source = getRecord(payload.metrics) ?? payload;
  const hasMetrics =
    source === payload
      ? Boolean(
          source.model ||
            source.modelVersion ||
            source.model_version ||
            source.latencyMs ||
            source.latency_ms ||
            source.totalTokens ||
            source.total_tokens ||
            source.errorClass ||
            source.error_class,
        )
      : true;
  if (!hasMetrics) {
    return undefined;
  }
  return {
    model: getString(source.model),
    modelVersion: getString(source.modelVersion) ?? getString(source.model_version),
    latencyMs: getNumberLike(source.latencyMs ?? source.latency_ms),
    promptTokens: getNumberLike(source.promptTokens ?? source.prompt_tokens),
    completionTokens: getNumberLike(source.completionTokens ?? source.completion_tokens),
    totalTokens: getNumberLike(source.totalTokens ?? source.total_tokens),
    finishReason: getString(source.finishReason) ?? getString(source.finish_reason),
    errorClass: getString(source.errorClass) ?? getString(source.error_class),
  };
}

export function normalizeUiActions(payload: Record<string, unknown>): UIAction[] {
  return getRecordArray(payload.uiActions ?? payload.ui_actions ?? payload.actions).map((action) => ({
    id: getString(action.id),
    label: getString(action.label),
    title: getString(action.title),
    description: getString(action.description),
    actionType: getString(action.actionType) ?? getString(action.action_type),
    riskLevel: getString(action.riskLevel) ?? getString(action.risk_level),
    prompt: getString(action.prompt ?? action.question ?? action.message ?? action.content),
    routePath: getString(action.routePath) ?? getString(action.route_path),
    routeQuery:
      action.routeQuery && typeof action.routeQuery === "object"
        ? (action.routeQuery as Record<string, unknown>)
        : action.route_query && typeof action.route_query === "object"
          ? (action.route_query as Record<string, unknown>)
          : undefined,
    messageId: getString(action.messageId) ?? getString(action.message_id),
    notificationId:
      typeof action.notificationId === "number"
        ? action.notificationId
        : typeof action.notification_id === "number"
          ? action.notification_id
          : undefined,
  }));
}

export function normalizeMessageWidgets(payload: Record<string, unknown>): MessageWidget[] {
  return getRecordArray(payload.widgets ?? payload.messageWidgets ?? payload.message_widgets)
    .filter((widget) => {
      const type = getString(widget.type) ?? "";
      return (
        type !== "procurement.design_import.parse" &&
        type !== "procurement.design_manager_approval.list" &&
        type !== "procurement.purchase_manager_approval.list" &&
        type !== "procurement.design_manager_approval.result" &&
        type !== "procurement.purchase_manager_approval.result"
      );
    })
    .map((widget) => widget as MessageWidget);
}

export function normalizeInteraction(payload: Record<string, unknown>): InteractionRequest | undefined {
  const source = getRecord(payload.interaction) ?? payload;
  if (!source.type && !source.title && !source.actionType && !source.action_type) {
    return undefined;
  }
  const actionType = getString(source.actionType) ?? getString(source.action_type);
  const interaction = {
    ...(source as InteractionRequest),
    actionType,
  };
  if (actionType === "procurement.design_import.confirm") {
    return {
      ...interaction,
      title: interaction.title ?? "提交设计审批",
      message: interaction.message ?? "确认后会发起设计上传审批。",
      schema: interaction.schema ?? [],
      submitLabel: interaction.submitLabel ?? "提交设计审批",
    };
  }
  if (actionType === "procurement.approval.detail.open") {
    return {
      ...interaction,
      title: "待审批订单",
      message: "",
      submitLabel: "查看详情",
    };
  }
  return interaction;
}

function assistantContent(
  payload: Record<string, unknown>,
  normalizeAssistantContent: (content: string) => string,
) {
  return normalizeAssistantContent(getString(payload.content) ?? "");
}

export function buildEventMessages(
  events: StandardEvent[],
  settings: LocalSettings,
  options: BuildEventMessagesOptions = {},
): ConversationEventMessage[] {
  const normalizeAssistantContent = options.normalizeAssistantContent ?? ((content: string) => content);
  const messages: ConversationEventMessage[] = [
    {
      id: "assistant:welcome",
      seq: -20_000,
      role: "assistant",
      content: localizeGeneratedMessage(
        settings,
        "已进入当前会话。直接输入问题或想聊的内容即可。",
        "You are in the current session. Type a message to start chatting.",
      ),
      meta: settings.language === "en-US" ? "AI" : "AI助手",
    },
  ];
  const streamIndexes = new Map<string, number>();
  const assistantMeta = settings.language === "en-US" ? "AI" : "AI助手";
  const userMeta = settings.language === "en-US" ? "You" : "你";

  function upsertAssistantStream(id: string, patch: Partial<ConversationEventMessage>, seq: number) {
    const index = streamIndexes.get(id);
    if (index === undefined) {
      streamIndexes.set(id, messages.length);
      messages.push({
        id: `assistant:stream:${id}:${seq}`,
        seq,
        role: "assistant",
        content: patch.content ?? "",
        meta: assistantMeta,
        streaming: patch.streaming,
        reasoningContent: patch.reasoningContent,
        metrics: patch.metrics,
        uiActions: patch.uiActions,
        widgets: patch.widgets,
        interaction: patch.interaction,
      });
      return;
    }
    const current = messages[index];
    messages[index] = {
      ...current,
      seq: current.seq ?? seq,
      content: patch.content ?? current.content,
      meta: patch.meta ?? current.meta,
      streaming: patch.streaming ?? current.streaming,
      reasoningContent: patch.reasoningContent ?? current.reasoningContent,
      metrics: patch.metrics ? { ...current.metrics, ...patch.metrics } : current.metrics,
      uiActions: patch.uiActions && patch.uiActions.length > 0 ? patch.uiActions : current.uiActions,
      widgets: patch.widgets && patch.widgets.length > 0 ? patch.widgets : current.widgets,
      interaction: patch.interaction ?? current.interaction,
    };
  }

  for (const event of events) {
    if (event.type === "message.assistant.started") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(
        id,
        { content: assistantContent(event.payload, normalizeAssistantContent), streaming: true },
        event.seq,
      );
    }

    if (event.type === "message.assistant.delta") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      const content = getString(event.payload.content);
      const delta = getString(event.payload.delta) ?? "";
      const index = streamIndexes.get(id);
      const previous = index === undefined ? "" : messages[index].content;
      const nextContent = content ?? `${previous}${delta}`;
      upsertAssistantStream(
        id,
        { content: normalizeAssistantContent(nextContent), streaming: true },
        event.seq,
      );
    }

    if (event.type === "message.assistant.reasoning_delta") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      const content = getString(event.payload.content);
      const delta = getString(event.payload.delta) ?? "";
      const index = streamIndexes.get(id);
      const previous = index === undefined ? "" : messages[index].reasoningContent ?? "";
      upsertAssistantStream(
        id,
        { reasoningContent: content ?? `${previous}${delta}`, streaming: true },
        event.seq,
      );
    }

    if (event.type === "message.assistant.metrics") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { metrics: normalizeMetrics(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.ui_actions") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { uiActions: normalizeUiActions(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.interaction_requested") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { interaction: normalizeInteraction(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.completed") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(
        id,
        {
          content: assistantContent(event.payload, normalizeAssistantContent),
          reasoningContent:
            getString(event.payload.reasoningContent) ??
            getString(event.payload.reasoning_content) ??
            undefined,
          metrics: normalizeMetrics(event.payload),
          widgets: normalizeMessageWidgets(event.payload),
          streaming: false,
        },
        event.seq,
      );
    }

    if (event.type === "message.user.created" || event.type === "message.assistant.created") {
      const role = event.type === "message.user.created" ? "user" : "assistant";
      const id = getString(event.payload.id);
      if (role === "assistant" && id && streamIndexes.has(id)) {
        upsertAssistantStream(
          id,
          {
            content: assistantContent(event.payload, normalizeAssistantContent),
            reasoningContent:
              getString(event.payload.reasoningContent) ??
              getString(event.payload.reasoning_content) ??
              undefined,
            metrics: normalizeMetrics(event.payload),
            uiActions: normalizeUiActions(event.payload),
            widgets: normalizeMessageWidgets(event.payload),
            interaction: normalizeInteraction(event.payload),
            streaming: false,
          },
          event.seq,
        );
      } else {
        const payloadId = getString(event.payload.id);
        messages.push({
          id: payloadId || `${role}:event:${event.seq}`,
          seq: event.seq,
          role,
          content:
            role === "assistant"
              ? assistantContent(event.payload, normalizeAssistantContent)
              : getString(event.payload.content) ?? "",
          meta: getString(event.payload.meta) ?? (role === "user" ? userMeta : assistantMeta),
          reasoningContent:
            role === "assistant"
              ? getString(event.payload.reasoningContent) ??
                getString(event.payload.reasoning_content) ??
                undefined
              : undefined,
          metrics: role === "assistant" ? normalizeMetrics(event.payload) : undefined,
          uiActions: role === "assistant" ? normalizeUiActions(event.payload) : undefined,
          widgets: role === "assistant" ? normalizeMessageWidgets(event.payload) : undefined,
          interaction: role === "assistant" ? normalizeInteraction(event.payload) : undefined,
        });
      }
    }
  }

  return messages;
}

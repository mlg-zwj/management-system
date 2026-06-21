import type {
  InteractionRequest,
  MessageWidget,
  UIAction,
} from "@/components/AiRichMessage";
import { localMessageId } from "@/components/sessionConversationModel";
import type { ChatMessage } from "@/components/sessionConversationTypes";

type PersistedLocalMessageEvent = {
  seq: number;
};

export type AppendSessionConversationLocalMessageOptions = {
  role: ChatMessage["role"];
  content: string;
  meta?: string;
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
  uiActions?: UIAction[];
  latestEventSeq: number;
  localMessageSeq: number;
  setLocalMessageSeq: (seq: number) => void;
  appendMessage: (message: ChatMessage) => void;
  updateMessageSeq: (messageId: string, seq: number) => void;
  persistLocalMessage: (
    sessionId: string,
    message: ChatMessage,
  ) => Promise<PersistedLocalMessageEvent>;
  sessionId: string;
  touchSession: (sessionId: string) => void;
};

export function buildSessionConversationLocalMessage({
  content,
  interaction,
  meta,
  role,
  seq,
  uiActions,
  widgets,
}: {
  role: ChatMessage["role"];
  content: string;
  meta?: string;
  seq: number;
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
  uiActions?: UIAction[];
}): ChatMessage {
  return {
    id: localMessageId(role),
    seq,
    role,
    content,
    meta,
    widgets: role === "assistant" && widgets && widgets.length > 0 ? widgets : undefined,
    interaction: role === "assistant" ? interaction : undefined,
    uiActions: role === "assistant" && uiActions && uiActions.length > 0 ? uiActions : undefined,
  };
}

export function appendSessionConversationLocalMessage({
  appendMessage,
  content,
  interaction,
  latestEventSeq,
  localMessageSeq,
  meta,
  persistLocalMessage,
  role,
  sessionId,
  setLocalMessageSeq,
  touchSession,
  uiActions,
  updateMessageSeq,
  widgets,
}: AppendSessionConversationLocalMessageOptions) {
  const optimisticSeq = Math.max(localMessageSeq, latestEventSeq) + 1;
  setLocalMessageSeq(optimisticSeq);
  const message = buildSessionConversationLocalMessage({
    role,
    content,
    meta,
    seq: optimisticSeq,
    widgets,
    interaction,
    uiActions,
  });
  appendMessage(message);
  void persistLocalMessage(sessionId, message)
    .then((event) => {
      setLocalMessageSeq(Math.max(optimisticSeq, event.seq));
      updateMessageSeq(message.id, event.seq);
      touchSession(sessionId);
    })
    .catch(() => undefined);
  return message.id;
}

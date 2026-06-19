import type { UIAction } from "@/components/AiRichMessage";
import { CONVERSATION_FOCUS_ACTION } from "@/components/sessionConversationModel";
import { SUGGESTED_QUESTION_ACTION } from "@/modules/scheduling/conversationActions";
import { ERP_PAGE_OPEN_ACTION } from "@/modules/platform/conversation/erpBridge";
import type { AgentNotification } from "@/lib/useAgentNotifications";

export type AgentNotificationLocalMessage = {
  id: string;
  seq?: number;
  role: "assistant";
  content: string;
  meta: string;
  uiActions?: UIAction[];
};

type PersistedLocalMessageEvent = {
  seq: number;
};

type PersistAgentNotificationMessageOptions = {
  notification: AgentNotification;
  uiActions: UIAction[];
  sessionId: string;
  existingMessages: readonly { id: string }[];
  latestEventSeq: number;
  localMessageSeq: number;
  setLocalMessageSeq: (seq: number) => void;
  appendOptimisticMessage: (message: AgentNotificationLocalMessage) => void;
  updateMessageSeq: (messageId: string, seq: number) => void;
  persistLocalMessage: (
    sessionId: string,
    message: AgentNotificationLocalMessage,
  ) => Promise<PersistedLocalMessageEvent>;
  touchSession: (sessionId: string) => void;
  warn?: (message: string, error: unknown) => void;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value && typeof value === "object" && !Array.isArray(value));
}

function getPayloadString(payload: Record<string, unknown> | null | undefined, key: string) {
  const value = payload?.[key];
  return typeof value === "string" ? value : undefined;
}

export function agentNotificationMessageId(notificationId: number) {
  return `assistant:agent-notify:${notificationId}`;
}

export function notificationToUiActions(notification: AgentNotification): UIAction[] {
  const rawActions = notification.payload?.uiActions;
  if (Array.isArray(rawActions) && rawActions.length > 0) {
    return rawActions.filter((action): action is UIAction => {
      if (!isRecord(action)) {
        return false;
      }
      if (action.actionType === ERP_PAGE_OPEN_ACTION) {
        return typeof action.routePath === "string" && typeof action.title === "string";
      }
      if (action.actionType === CONVERSATION_FOCUS_ACTION) {
        return typeof action.title === "string";
      }
      return typeof action.actionType === "string" && typeof action.title === "string";
    });
  }

  const orderNo =
    getPayloadString(notification.payload, "orderNo") ??
    getPayloadString(notification.payload, "projectNo") ??
    "";
  const orderId = notification.payload?.orderId;
  if (orderNo || orderId) {
    const routeQuery: Record<string, string> = { from: "agent", autoOpen: "1" };
    if (orderNo) {
      routeQuery.orderNo = orderNo;
    }
    if (orderId) {
      routeQuery.order_id = String(orderId);
    }
    return [
      {
        id: `notify-${notification.id}`,
        title: orderNo ? `查看 ${orderNo}` : "查看工单",
        description: notification.title,
        actionType: ERP_PAGE_OPEN_ACTION,
        routePath: "/outsource/order",
        routeQuery,
        prompt: orderNo ? `${orderNo} 进度怎么样` : undefined,
        riskLevel: "low",
      },
    ];
  }

  const projectNo =
    getPayloadString(notification.payload, "projectNo") ??
    getPayloadString(notification.payload, "projectId") ??
    "";
  const prompt = projectNo ? `${projectNo} 查看报价` : "查看报价";
  return [
    {
      id: `notify-${notification.id}`,
      title: "查看报价",
      description: notification.title,
      actionType: SUGGESTED_QUESTION_ACTION,
      prompt,
      riskLevel: "low",
    },
  ];
}

export function agentNotificationLocalMessage(
  notification: AgentNotification,
  seq: number,
  uiActions: UIAction[],
): AgentNotificationLocalMessage {
  return {
    id: agentNotificationMessageId(notification.id),
    seq,
    role: "assistant",
    content: notification.message || notification.title || "收到一条新通知",
    meta: "系统通知",
    uiActions: uiActions.length > 0 ? uiActions : undefined,
  };
}

export async function persistAgentNotificationMessage({
  notification,
  uiActions,
  sessionId,
  existingMessages,
  latestEventSeq,
  localMessageSeq,
  setLocalMessageSeq,
  appendOptimisticMessage,
  updateMessageSeq,
  persistLocalMessage,
  touchSession,
  warn,
}: PersistAgentNotificationMessageOptions): Promise<boolean> {
  const messageId = agentNotificationMessageId(notification.id);
  if (existingMessages.some((message) => message.id === messageId)) {
    return true;
  }
  const optimisticSeq = Math.max(localMessageSeq, latestEventSeq) + 1;
  setLocalMessageSeq(optimisticSeq);
  const message = agentNotificationLocalMessage(notification, optimisticSeq, uiActions);
  appendOptimisticMessage(message);
  try {
    const event = await persistLocalMessage(sessionId, message);
    setLocalMessageSeq(Math.max(optimisticSeq, event.seq));
    updateMessageSeq(messageId, event.seq);
    touchSession(sessionId);
    return true;
  } catch (error) {
    warn?.("[SessionConversation] persist agent notification failed:", error);
    return false;
  }
}

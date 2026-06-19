import type { UIAction } from "@/components/AiRichMessage";
import { agentNotificationMessageId } from "@/components/sessionConversationNotifications";
import {
  CONVERSATION_FOCUS_ACTION,
  getString,
} from "@/components/sessionConversationModel";
import {
  SUGGESTED_QUESTION_ACTION,
  uiActionPrompt,
} from "@/modules/scheduling/conversationActions";
import {
  ERP_PAGE_OPEN_ACTION,
  deriveErpNavigateFromSuggestedAction,
  requestErpNavigation,
} from "@/modules/platform/conversation/erpBridge";

type SessionConversationUiActionHandlers = {
  disabled: boolean;
  applyConversationFocus: (messageId: string, prompt: string) => void;
  appendAssistantMessage: (content: string, meta: string) => void;
  queuePreparedMessage: (messageContent: string) => void;
};

function conversationFocusMessageId(action: UIAction): string {
  return (
    getString(action.messageId) ??
    (typeof action.notificationId === "number" ? agentNotificationMessageId(action.notificationId) : "")
  );
}

export function handleSessionConversationUiActionClick(
  action: UIAction,
  {
    disabled,
    applyConversationFocus,
    appendAssistantMessage,
    queuePreparedMessage,
  }: SessionConversationUiActionHandlers,
) {
  if (disabled) {
    return;
  }
  if (action.actionType === CONVERSATION_FOCUS_ACTION) {
    const messageId = conversationFocusMessageId(action);
    const prompt = uiActionPrompt(action);
    if (messageId) {
      applyConversationFocus(messageId, prompt);
      return;
    }
    if (prompt) {
      queuePreparedMessage(prompt);
    }
    return;
  }
  if (action.actionType === ERP_PAGE_OPEN_ACTION) {
    if (!requestErpNavigation(action)) {
      appendAssistantMessage("当前不在 ERP 内嵌会话中，无法打开业务页面。", "系统通知");
    }
    return;
  }
  const derivedNavigate = deriveErpNavigateFromSuggestedAction(action, {
    suggestedQuestionActionType: SUGGESTED_QUESTION_ACTION,
    actionPrompt: uiActionPrompt,
  });
  if (derivedNavigate) {
    if (!requestErpNavigation(derivedNavigate)) {
      const prompt = uiActionPrompt(action);
      if (prompt) {
        queuePreparedMessage(prompt);
      }
    }
    return;
  }
  if (action.actionType !== SUGGESTED_QUESTION_ACTION) {
    return;
  }
  const prompt = uiActionPrompt(action);
  if (!prompt) {
    return;
  }
  queuePreparedMessage(action.prompt || prompt);
}

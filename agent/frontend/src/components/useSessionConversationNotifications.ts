import { useCallback, type Dispatch, type MutableRefObject, type SetStateAction } from "react";

import {
  notificationToUiActions,
  persistAgentNotificationMessage,
} from "@/components/sessionConversationNotifications";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import { persistLocalSessionMessage } from "@/lib/api";
import {
  useAgentNotifications,
  type AgentNotification,
} from "@/lib/useAgentNotifications";

type UseSessionConversationNotificationsOptions = {
  latestEventSeq: number;
  localMessageSeqRef: MutableRefObject<number>;
  messagesRef: MutableRefObject<ChatMessage[]>;
  sessionId: string;
  setLocalMessages: Dispatch<SetStateAction<ChatMessage[]>>;
  touchSession: (sessionId: string) => void;
};

export function useSessionConversationNotifications({
  latestEventSeq,
  localMessageSeqRef,
  messagesRef,
  sessionId,
  setLocalMessages,
  touchSession,
}: UseSessionConversationNotificationsOptions) {
  const handleAgentNotifications = useCallback(
    async (notifications: AgentNotification[]) => {
      let allOk = true;
      for (const notification of notifications) {
        const ok = await persistAgentNotificationMessage({
          notification,
          uiActions: notificationToUiActions(notification),
          sessionId,
          existingMessages: messagesRef.current,
          latestEventSeq,
          localMessageSeq: localMessageSeqRef.current,
          setLocalMessageSeq: (seq) => {
            localMessageSeqRef.current = seq;
          },
          appendOptimisticMessage: (message) => {
            setLocalMessages((current) => {
              if (current.some((item) => item.id === message.id)) {
                return current;
              }
              return [...current, message];
            });
          },
          updateMessageSeq: (messageId, seq) => {
            setLocalMessages((current) =>
              current.map((item) => (item.id === messageId ? { ...item, seq } : item)),
            );
          },
          persistLocalMessage: persistLocalSessionMessage,
          touchSession,
          warn:
            typeof window !== "undefined"
              ? (message, error) => {
                  console.warn(message, error);
                }
              : undefined,
        });
        if (!ok) {
          allOk = false;
        }
      }
      return allOk;
    },
    [latestEventSeq, localMessageSeqRef, messagesRef, sessionId, setLocalMessages, touchSession],
  );

  useAgentNotifications({
    enabled: true,
    pollIntervalMs: 10_000,
    onNewNotifications: handleAgentNotifications,
  });
}

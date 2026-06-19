"use client";

import { useCallback, useEffect, useRef, type RefObject } from "react";

import type { PendingConversationFocus } from "@/stores/session";

export function scrollToSessionConversationMessage(stream: HTMLElement | null, messageId: string) {
  if (!stream || !messageId) {
    return false;
  }
  const target = stream.querySelector(`[data-message-id="${messageId}"]`);
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  target.scrollIntoView({ behavior: "smooth", block: "center" });
  target.classList.add("is-conversation-focus");
  window.setTimeout(() => {
    target.classList.remove("is-conversation-focus");
  }, 2200);
  return true;
}

export function useSessionConversationFocus({
  messageStreamRef,
  messagesScrollKey,
  queuePreparedMessage,
  sessionId,
  takePendingConversationFocus,
}: {
  messageStreamRef: RefObject<HTMLDivElement | null>;
  messagesScrollKey: string;
  queuePreparedMessage: (messageContent: string) => void;
  sessionId: string;
  takePendingConversationFocus: () => PendingConversationFocus | null;
}) {
  const queuePreparedMessageRef = useRef(queuePreparedMessage);

  useEffect(() => {
    queuePreparedMessageRef.current = queuePreparedMessage;
  }, [queuePreparedMessage]);

  const applyConversationFocus = useCallback(
    (messageId: string, prompt?: string) => {
      const focused = scrollToSessionConversationMessage(messageStreamRef.current, messageId);
      if (prompt && prompt.trim()) {
        queuePreparedMessageRef.current(prompt.trim());
      }
      return focused;
    },
    [messageStreamRef],
  );

  useEffect(() => {
    const pendingFocus = takePendingConversationFocus();
    if (!pendingFocus?.messageId) {
      return;
    }
    let attempts = 0;
    let timer = 0;
    const tryFocus = () => {
      if (applyConversationFocus(pendingFocus.messageId, pendingFocus.prompt)) {
        return;
      }
      attempts += 1;
      if (attempts < 10) {
        timer = window.setTimeout(tryFocus, 300);
      }
    };
    timer = window.setTimeout(tryFocus, 150);
    return () => {
      if (timer) {
        window.clearTimeout(timer);
      }
    };
  }, [applyConversationFocus, messagesScrollKey, sessionId, takePendingConversationFocus]);

  useEffect(() => {
    const stream = messageStreamRef.current;
    if (!stream) {
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      stream.scrollTop = stream.scrollHeight;
    });
    return () => window.cancelAnimationFrame(frame);
  }, [messageStreamRef, messagesScrollKey, sessionId]);

  return { applyConversationFocus };
}

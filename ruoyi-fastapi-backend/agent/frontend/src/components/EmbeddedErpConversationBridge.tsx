"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { ensureRoleResidentSession } from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { useSessionStore } from "@/stores/session";

function readRoleKeyFromSearch(params: URLSearchParams) {
  return (
    params.get("roleResident") ||
    params.get("aiRole") ||
    params.get("roleKey") ||
    ""
  ).trim();
}

function roleResidentSessionPath(sessionId: string, roleKey: string, roleLabel: string, roleTitle: string) {
  const path = withEmbeddedErpParams(`/session/${sessionId}`);
  if (typeof window === "undefined") {
    return path;
  }
  const url = new URL(path, window.location.origin);
  if (roleKey) {
    url.searchParams.set("roleResident", roleKey);
  }
  if (roleLabel) {
    url.searchParams.set("roleLabel", roleLabel);
  }
  if (roleTitle) {
    url.searchParams.set("roleTitle", roleTitle);
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export function EmbeddedErpConversationBridge() {
  const router = useRouter();
  const setSessionId = useSessionStore((state) => state.setSessionId);
  const addSession = useSessionStore((state) => state.addSession);
  const setPendingConversationFocus = useSessionStore((state) => state.setPendingConversationFocus);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);

  useEffect(() => {
    async function handleFocusConversation(payload: {
      messageId?: unknown;
      notificationId?: unknown;
      prompt?: unknown;
      roleKey?: unknown;
      roleLabel?: unknown;
      roleTitle?: unknown;
    }) {
      const messageId = typeof payload.messageId === "string" ? payload.messageId.trim() : "";
      if (!messageId) {
        return;
      }
      const notificationId =
        typeof payload.notificationId === "number"
          ? payload.notificationId
          : typeof payload.notificationId === "string" && payload.notificationId.trim()
            ? Number(payload.notificationId)
            : undefined;
      const prompt = typeof payload.prompt === "string" ? payload.prompt.trim() : "";
      const roleKey =
        (typeof payload.roleKey === "string" ? payload.roleKey.trim() : "") ||
        readRoleKeyFromSearch(new URLSearchParams(window.location.search));
      const roleLabel = typeof payload.roleLabel === "string" ? payload.roleLabel.trim() : "";
      const roleTitle = typeof payload.roleTitle === "string" ? payload.roleTitle.trim() : "";

      setPendingConversationFocus({
        messageId,
        notificationId: Number.isFinite(notificationId) ? notificationId : undefined,
        prompt: prompt || undefined,
        roleKey: roleKey || undefined,
      });

      if (!roleKey) {
        return;
      }

      try {
        const resident = await ensureRoleResidentSession(roleKey);
        setSessionId(resident.session_id);
        addSession({
          sessionId: resident.session_id,
          title: resident.title ?? roleTitle ?? `${roleLabel || roleKey}常驻会话`,
          roleResidentKey: roleKey,
          conversationKind: "todo",
        });
        if (prompt) {
          setPendingLaunch(resident.session_id, { content: prompt });
        }
        router.push(
          roleResidentSessionPath(
            resident.session_id,
            roleKey,
            roleLabel,
            roleTitle || resident.title || `${roleLabel || roleKey}常驻会话`,
          ),
        );
      } catch (error) {
        if (typeof window !== "undefined") {
          console.warn("[EmbeddedErpConversationBridge] open resident session failed:", error);
        }
      }
    }

    function onWindowMessage(event: MessageEvent) {
      if (event.origin !== window.location.origin) {
        return;
      }
      const data = event.data;
      if (!data || typeof data !== "object") {
        return;
      }
      if ((data as { type?: unknown }).type === "agent.focusConversation") {
        void handleFocusConversation(data as Record<string, unknown>);
      }
    }

    window.addEventListener("message", onWindowMessage);
    return () => window.removeEventListener("message", onWindowMessage);
  }, [addSession, router, setPendingConversationFocus, setPendingLaunch, setSessionId]);

  return null;
}

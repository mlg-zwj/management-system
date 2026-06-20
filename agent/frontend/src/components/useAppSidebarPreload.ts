"use client";

import { useEffect, useMemo } from "react";
import { listSidebarSessionSummaries } from "@/lib/api";
import {
  isSidebarSessionVisibleForRole,
  type SidebarSessionVisibilityExtension,
} from "@/platform/sessions/sidebarVisibility";
import type { SessionSummary } from "@/stores/session";

import { useAppSidebarRoleAttention } from "./useAppSidebarRoleAttention";

type AppSidebarAddSession = (session: {
  sessionId: string;
  title: string;
  roleResidentKey?: string | null;
  conversationKind?: "chat" | "todo" | "supplier_order" | null;
  hasUnread?: boolean | null;
  updatedAt?: string | null;
  activate?: boolean;
}) => void;

export function useAppSidebarPreload({
  activeSessionId,
  addSession,
  hydrated,
  roleResidentKey,
  sessions,
  visibilityExtensions,
}: {
  activeSessionId: string | null;
  addSession: AppSidebarAddSession;
  hydrated: boolean;
  roleResidentKey: string;
  sessions: SessionSummary[];
  visibilityExtensions: readonly SidebarSessionVisibilityExtension[];
}) {
  const queueRefreshKey = useMemo(
    () =>
      sessions
        .filter((session) =>
          isSidebarSessionVisibleForRole(
            session,
            roleResidentKey,
            activeSessionId,
            visibilityExtensions,
          ),
        )
        .map(
          (session) =>
            `${session.sessionId}:${session.updatedAt}:${session.status ?? ""}:${
              session.hasUnread ? "1" : "0"
            }`,
        )
        .join("|"),
    [activeSessionId, roleResidentKey, sessions, visibilityExtensions],
  );

  useEffect(() => {
    if (!hydrated || !roleResidentKey) {
      return;
    }

    let cancelled = false;
    listSidebarSessionSummaries(roleResidentKey)
      .then((summaries) => {
        if (cancelled) {
          return;
        }
        for (const summary of summaries) {
          const conversationKind =
            summary.conversationKind === "todo" || summary.conversationKind === "supplier_order"
              ? summary.conversationKind
              : "chat";
          addSession({
            sessionId: summary.sessionId,
            title: summary.title || "会话",
            roleResidentKey: summary.roleResidentKey ?? null,
            conversationKind,
            hasUnread: summary.sessionId === activeSessionId ? false : summary.hasUnread === true,
            updatedAt: summary.updatedAt ?? null,
            activate: false,
          });
        }
      })
      .catch(() => {
        // 预加载失败不阻断侧边栏；进入会话后仍会通过事件回放同步。
      });

    return () => {
      cancelled = true;
    };
  }, [activeSessionId, addSession, hydrated, roleResidentKey]);

  return useAppSidebarRoleAttention({ hydrated, queueRefreshKey, roleResidentKey });
}

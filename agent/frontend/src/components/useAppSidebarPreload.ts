"use client";

import { useEffect, useMemo, useState } from "react";
import { listSidebarSessionSummaries } from "@/lib/api";
import {
  ROLE_ATTENTION_REFRESH_EVENT,
  loadRoleAttentionSummary,
  roleAttentionTitle,
  type RoleAttentionRefreshDetail,
} from "@/platform/roleAttention";
import {
  isSidebarSessionVisibleForRole,
  type SidebarSessionVisibilityExtension,
} from "@/platform/sessions/sidebarVisibility";
import type { SessionSummary } from "@/stores/session";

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
  const [roleAttentionCount, setRoleAttentionCount] = useState(0);
  const [roleAttentionTooltip, setRoleAttentionTooltip] = useState<string | undefined>();
  const [roleAttentionRefreshVersion, setRoleAttentionRefreshVersion] = useState(0);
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

  useEffect(() => {
    if (!hydrated || !roleResidentKey) {
      setRoleAttentionCount(0);
      setRoleAttentionTooltip(undefined);
      return;
    }

    let cancelled = false;
    loadRoleAttentionSummary({ roleKey: roleResidentKey })
      .then((summary) => {
        if (!cancelled) {
          setRoleAttentionCount(summary.hasPending ? summary.pendingCount : 0);
          setRoleAttentionTooltip(roleAttentionTitle(summary));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setRoleAttentionCount(0);
          setRoleAttentionTooltip(undefined);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [hydrated, queueRefreshKey, roleAttentionRefreshVersion, roleResidentKey]);

  useEffect(() => {
    if (!hydrated) {
      return;
    }

    function refreshRoleAttention(event: Event) {
      const detail = (event as CustomEvent<RoleAttentionRefreshDetail>).detail;
      const targetRole = String(detail?.roleKey || "").trim().toLowerCase();
      if (targetRole && targetRole !== roleResidentKey) {
        return;
      }
      setRoleAttentionRefreshVersion((version) => version + 1);
    }

    window.addEventListener(ROLE_ATTENTION_REFRESH_EVENT, refreshRoleAttention);
    return () => {
      window.removeEventListener(ROLE_ATTENTION_REFRESH_EVENT, refreshRoleAttention);
    };
  }, [hydrated, roleResidentKey]);

  return { roleAttentionCount, roleAttentionTooltip };
}

"use client";

/**
 * 会话摘要、待启动会话请求和侧边栏会话元数据的 Zustand 状态存储。
 */

import { create } from "zustand";
import { createJSONStorage, persist, type StateStorage } from "zustand/middleware";
import type { AttachmentRef, ProcurementOrderAssignment } from "@/lib/api";
import { isSessionWithinRetention, shouldPersistSessionSnapshot } from "@/lib/settingsBehavior";
import { readLocalSettings, type LocalSettings } from "@/lib/localSettings";

export type SessionSummary = {
  sessionId: string;
  title: string;
  updatedAt: string;
  pinnedAt?: string | null;
  status?: string | null;
  roleResidentKey?: string | null;
  conversationKind?: "chat" | "todo" | "supplier_order" | null;
  hasUnread?: boolean | null;
};

export type PendingSessionLaunch = {
  content: string;
  displayContent?: string;
  attachments?: AttachmentRef[];
  openExceptionForm?: boolean;
  supplierOrder?: ProcurementOrderAssignment;
};

export type PendingConversationFocus = {
  messageId: string;
  notificationId?: number;
  prompt?: string;
  roleKey?: string;
};

export type SessionStatusPatch = {
  status?: string | null;
  hasUnread?: boolean | null;
};

type SessionState = {
  sessionId: string | null;
  sessions: SessionSummary[];
  pendingLaunches: Record<string, PendingSessionLaunch>;
  pendingConversationFocus: PendingConversationFocus | null;
  setSessionId: (sessionId: string | null) => void;
  addSession: (session: {
    sessionId: string;
    title: string;
    roleResidentKey?: string | null;
    conversationKind?: "chat" | "todo" | "supplier_order" | null;
    hasUnread?: boolean | null;
    updatedAt?: string | null;
    activate?: boolean;
  }) => void;
  touchSession: (sessionId: string) => void;
  syncSessionStatus: (sessionId: string, patch: SessionStatusPatch) => void;
  removeSession: (sessionId: string) => void;
  toggleSessionPinned: (sessionId: string) => void;
  setPendingLaunch: (sessionId: string, launch: PendingSessionLaunch) => void;
  takePendingLaunch: (sessionId: string) => PendingSessionLaunch | null;
  setPendingConversationFocus: (focus: PendingConversationFocus | null) => void;
  takePendingConversationFocus: () => PendingConversationFocus | null;
  clearSessions: () => void;
  applyLocalSettings: (settings: LocalSettings) => void;
};

const safeSessionStorage: StateStorage = {
  getItem: (name) => {
    if (typeof window === "undefined") {
      return null;
    }
    try {
      return window.localStorage.getItem(name);
    } catch {
      return null;
    }
  },
  setItem: (name, value) => {
    if (typeof window === "undefined") {
      return;
    }
    try {
      window.localStorage.setItem(name, value);
    } catch {
      return;
    }
  },
  removeItem: (name) => {
    if (typeof window === "undefined") {
      return;
    }
    try {
      window.localStorage.removeItem(name);
    } catch {
      return;
    }
  },
};

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      // 权威会话内容保存在后端；这里仅保存导航状态和壳层界面需要的
      // 精简会话摘要。
      sessionId: null,
      sessions: [],
      pendingLaunches: {},
      pendingConversationFocus: null,
      setSessionId: (sessionId) => set({ sessionId }),
      clearSessions: () =>
        set({ sessionId: null, sessions: [], pendingLaunches: {}, pendingConversationFocus: null }),
      applyLocalSettings: (settings) =>
        set((state) => ({
          sessionId: settings.restoreSession || settings.defaultTarget === "last" ? state.sessionId : null,
          sessions: settings.autoSaveSession
            ? state.sessions.filter((session) => isSessionWithinRetention(session.updatedAt, settings))
            : [],
        })),
      addSession: (session) =>
        set((state) => {
          const settings = readLocalSettings();
          const existing = state.sessions.find((item) => item.sessionId === session.sessionId);
          const nextSession: SessionSummary = {
            ...session,
            pinnedAt: existing?.pinnedAt ?? null,
            status: existing?.status ?? null,
            roleResidentKey: session.roleResidentKey ?? existing?.roleResidentKey ?? null,
            conversationKind: session.conversationKind ?? existing?.conversationKind ?? null,
            hasUnread: session.hasUnread ?? existing?.hasUnread ?? false,
            updatedAt: session.updatedAt ?? existing?.updatedAt ?? new Date().toISOString(),
          };
          const retainedSessions = state.sessions.filter((item) => isSessionWithinRetention(item.updatedAt, settings));
          return {
            sessionId: session.activate === false ? state.sessionId : session.sessionId,
            sessions: settings.autoSaveSession
              ? [
                  nextSession,
                  ...retainedSessions.filter((item) => item.sessionId !== session.sessionId),
                ].slice(0, 50)
              : [],
          };
        }),
      touchSession: (sessionId) =>
        set((state) => {
          const now = new Date().toISOString();
          let changed = false;
          const sessions = state.sessions.map((session) => {
            if (session.sessionId !== sessionId) {
              return session;
            }
            changed = true;
            return { ...session, updatedAt: now };
          });
          return changed ? { sessions } : state;
        }),
      syncSessionStatus: (sessionId, patch) =>
        set((state) => {
          let changed = false;
          const sessions = state.sessions.map((session) => {
            if (session.sessionId !== sessionId) {
              return session;
            }
            const nextStatus = patch.status === undefined ? (session.status ?? null) : patch.status ?? null;
            const nextHasUnread =
              patch.hasUnread === undefined ? (session.hasUnread ?? false) : patch.hasUnread;
            if ((session.status ?? null) === nextStatus && (session.hasUnread ?? false) === nextHasUnread) {
              return session;
            }
            changed = true;
            return { ...session, status: nextStatus, hasUnread: nextHasUnread };
          });
          return changed ? { sessions } : state;
        }),
      removeSession: (sessionId) =>
        set((state) => ({
          sessionId: state.sessionId === sessionId ? null : state.sessionId,
          sessions: state.sessions.filter((session) => session.sessionId !== sessionId),
        })),
      toggleSessionPinned: (sessionId) =>
        set((state) => ({
          sessions: state.sessions.map((session) =>
            session.sessionId === sessionId
              ? { ...session, pinnedAt: session.pinnedAt ? null : new Date().toISOString() }
              : session,
          ),
        })),
      setPendingLaunch: (sessionId, launch) =>
        set((state) => ({
          pendingLaunches: {
            ...state.pendingLaunches,
            [sessionId]: launch,
          },
        })),
      takePendingLaunch: (sessionId) => {
        let pendingLaunch: PendingSessionLaunch | null = null;
        set((state) => {
          pendingLaunch = state.pendingLaunches[sessionId] ?? null;
          if (!pendingLaunch) {
            return state;
          }
          const pendingLaunches = { ...state.pendingLaunches };
          delete pendingLaunches[sessionId];
          return { pendingLaunches };
        });
        return pendingLaunch;
      },
      setPendingConversationFocus: (focus) => set({ pendingConversationFocus: focus }),
      takePendingConversationFocus: () => {
        let pendingFocus: PendingConversationFocus | null = null;
        set((state) => {
          pendingFocus = state.pendingConversationFocus;
          return pendingFocus ? { pendingConversationFocus: null } : state;
        });
        return pendingFocus;
      },
    }),
    {
      name: "agent-session",
      storage: createJSONStorage(() => safeSessionStorage),
      partialize: (state) => {
        const settings = readLocalSettings();
        const { persistCurrent, persistHistory } = shouldPersistSessionSnapshot();
        return {
          sessionId: persistCurrent ? state.sessionId : null,
          sessions: persistHistory
            ? state.sessions.filter((session) => isSessionWithinRetention(session.updatedAt, settings))
            : [],
        };
      },
    },
  ),
);

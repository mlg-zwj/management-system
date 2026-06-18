"use client";

/**
 * 首页路由，决定打开最近会话还是创建新对话。
 */

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuthSession, withEmbeddedErpParams } from "@/lib/auth";
import { readLocalSettings, type LocalSettings } from "@/lib/localSettings";
import { isSessionWithinRetention } from "@/lib/settingsBehavior";
import { useSessionStore, type SessionSummary } from "@/stores/session";

function latestSession(sessions: SessionSummary[], settings: LocalSettings) {
  // 置顶会话优先于最近更新时间，避免自动排序覆盖用户意图。
  return [...sessions]
    .filter((session) => isSessionWithinRetention(session.updatedAt, settings))
    .sort((left, right) => new Date(right.updatedAt).getTime() - new Date(left.updatedAt).getTime())[0];
}

export default function HomePage() {
  const router = useRouter();
  const sessionId = useSessionStore((state) => state.sessionId);
  const sessions = useSessionStore((state) => state.sessions);
  const setSessionId = useSessionStore((state) => state.setSessionId);
  const { ready, user } = useAuthSession();
  const [hydrated, setHydrated] = useState(() => useSessionStore.persist.hasHydrated());

  useEffect(() => {
    if (useSessionStore.persist.hasHydrated()) {
      setHydrated(true);
      return;
    }
    const fallbackTimer = window.setTimeout(() => setHydrated(true), 600);
    const unsubscribe = useSessionStore.persist.onFinishHydration(() => setHydrated(true));
    return () => {
      window.clearTimeout(fallbackTimer);
      unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (!hydrated || !ready) {
      return;
    }
    if (user?.role === "supplier") {
      setSessionId(null);
      router.replace(withEmbeddedErpParams("/chat"));
      return;
    }
    const settings = readLocalSettings();
    if (settings.defaultTarget === "last") {
      const currentSession =
        sessionId && sessions.find((session) => session.sessionId === sessionId);
      const targetSession =
        currentSession && isSessionWithinRetention(currentSession.updatedAt, settings)
          ? currentSession
          : latestSession(sessions, settings);
      const targetSessionId = targetSession?.sessionId ?? sessionId;
      if (targetSessionId) {
        setSessionId(targetSessionId);
        router.replace(withEmbeddedErpParams(`/session/${targetSessionId}`));
        return;
      }
    }
    setSessionId(null);
    router.replace(withEmbeddedErpParams("/chat"));
  }, [hydrated, ready, router, sessionId, sessions, setSessionId, user?.role]);

  return <div className="route-loading">正在进入工作台...</div>;
}

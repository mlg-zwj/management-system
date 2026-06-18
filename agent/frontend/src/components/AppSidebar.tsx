"use client";

/**
 * 主导航侧边栏，负责会话历史、置顶、删除和按保留策略分组。
 */

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  ClipboardList,
  ChevronLeft,
  ChevronRight,
  ListChecks,
  MessageCircle,
  MessageSquarePlus,
  MoreHorizontal,
  Pin,
  PinOff,
  Settings,
  Trash2,
} from "lucide-react";
import {
  defaultLocalSettings,
  LOCAL_SETTINGS_EVENT,
  readLocalSettings,
  type LocalSettings,
} from "@/lib/localSettings";
import {
  ApiError,
  deleteSession as deleteBackendSession,
  getRoleQueueSummary,
  listSidebarSessionSummaries,
} from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { t, term } from "@/lib/localization";
import { isSessionWithinRetention } from "@/lib/settingsBehavior";
import { useSessionStore } from "@/stores/session";

type ChatEntry = "new";

const roleParamKeys = ["roleResident", "aiRole", "roleKey", "roleLabel", "roleTitle"];
const embeddedParamKeys = ["embedded", "handoff", "erpHandoff"];
const purchaseConversationRoleKeys = new Set([
  "buyer",
  "purchase_user",
  "purchase_staff",
  "purchase_manager",
  "purchase_approver",
  "purchase_supervisor",
  "procurement_manager",
  "entrust_purchaser",
  "entrust_purchase_user",
  "entrust_purchase_manager",
]);

function formatDeleteSessionError(error: unknown, settings: LocalSettings) {
  if (!(error instanceof Error)) {
    return t(settings, "删除会话失败，请稍后重试。");
  }

  const message = error.message.trim();
  const normalizedMessage = message.toLowerCase();
  if (
    error.name === "AbortError" ||
    normalizedMessage.includes("timed out") ||
    normalizedMessage.includes("failed to fetch") ||
    normalizedMessage.includes("networkerror") ||
    normalizedMessage.includes("load failed")
  ) {
    return t(settings, "无法连接后端服务，请确认服务已启动后重试。");
  }

  return message || t(settings, "删除会话失败，请稍后重试。");
}

function activeSessionIdFromPath(pathname: string | null) {
  const match = pathname?.match(/^\/session\/([^/]+)/);
  return match?.[1] ? decodeURIComponent(match[1]) : null;
}

const DISPLAY_TIME_ZONE = "Asia/Shanghai";

function shanghaiDateParts(date: Date) {
  const parts = new Intl.DateTimeFormat("zh-CN", {
    timeZone: DISPLAY_TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(date);
  const value = (type: string) => Number(parts.find((part) => part.type === type)?.value);
  return {
    year: value("year"),
    month: value("month"),
    day: value("day"),
  };
}

function shanghaiDayNumber(date: Date) {
  const { year, month, day } = shanghaiDateParts(date);
  return Math.floor(Date.UTC(year, month - 1, day) / 86400000);
}

function formatShanghaiDate(date: Date) {
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: DISPLAY_TIME_ZONE,
    month: "numeric",
    day: "numeric",
  }).format(date);
}

function formatShanghaiDateTime(date: Date) {
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: DISPLAY_TIME_ZONE,
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

function getDateGroup(value: string) {
  // 按本地自然日分组，让“今天”和“昨天”符合用户界面时区。
  const date = new Date(value);
  const now = new Date();
  if (Number.isNaN(date.getTime())) {
    return "更早";
  }

  const dayDiff = shanghaiDayNumber(now) - shanghaiDayNumber(date);

  if (dayDiff <= 0) {
    return "今天";
  }
  if (dayDiff === 1) {
    return "昨天";
  }
  if (dayDiff < 7) {
    return "近七天";
  }
  return "更早";
}

function formatRelativeTime(value: string, settings: LocalSettings) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "";
  }

  if (settings.dateTimeFormat === "date") {
    return formatShanghaiDate(date);
  }

  if (settings.dateTimeFormat === "datetime") {
    return formatShanghaiDateTime(date);
  }

  const diffMinutes = Math.max(0, Math.floor((Date.now() - date.getTime()) / 60000));
  if (diffMinutes < 1) {
    return settings.language === "en-US" ? "now" : "刚刚";
  }
  if (diffMinutes < 60) {
    return settings.language === "en-US" ? `${diffMinutes} min` : `${diffMinutes} 分钟`;
  }
  if (diffMinutes < 1440) {
    return settings.language === "en-US" ? `${Math.floor(diffMinutes / 60)} h` : `${Math.floor(diffMinutes / 60)} 小时`;
  }
  if (diffMinutes < 10080) {
    return settings.language === "en-US" ? `${Math.floor(diffMinutes / 1440)} d` : `${Math.floor(diffMinutes / 1440)} 天`;
  }
  return formatShanghaiDate(date);
}

function getSessionDisplayLimit(settings: LocalSettings) {
  const limit = Number.parseInt(settings.recentLimit, 10);
  if (!Number.isFinite(limit) || limit < 1) {
    return 10;
  }
  return limit;
}

function normalizeRoleResidentKey(params: { get: (name: string) => string | null }) {
  return (params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey") ?? "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "");
}

function decoratePathWithSearchParams(
  path: string,
  searchParams: { get: (name: string) => string | null },
) {
  const url = new URL(path, "http://localhost");
  for (const key of [...embeddedParamKeys, ...roleParamKeys]) {
    const value = searchParams.get(key);
    if (value && !url.searchParams.has(key)) {
      url.searchParams.set(key, value);
    }
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

function sessionHref(
  session: { sessionId: string; roleResidentKey?: string | null },
  decoratePath: (path: string) => string,
) {
  const path = decoratePath(`/session/${session.sessionId}`);
  const roleKey = (session.roleResidentKey ?? "").trim();
  if (!roleKey) {
    return path;
  }
  const url = new URL(path, "http://localhost");
  url.searchParams.set("roleResident", roleKey);
  return `${url.pathname}${url.search}${url.hash}`;
}

function isTodoSession(session: {
  title: string;
  roleResidentKey?: string | null;
  conversationKind?: string | null;
}) {
  if (session.conversationKind === "todo") {
    return true;
  }
  const title = session.title.trim();
  return Boolean(
    session.roleResidentKey &&
      (title.endsWith("常驻会话") || title.endsWith("待办工作台")),
  );
}

function isSessionVisibleForRole(
  session: {
    sessionId: string;
    roleResidentKey?: string | null;
    conversationKind?: string | null;
  },
  roleResidentKey: string,
  activeSessionId: string | null,
) {
  if (!roleResidentKey) {
    return true;
  }
  if (session.sessionId === activeSessionId) {
    return true;
  }
  const sessionRole = (session.roleResidentKey ?? "").trim().toLowerCase();
  if (sessionRole === roleResidentKey) {
    return true;
  }
  return (
    session.conversationKind === "supplier_order" &&
    purchaseConversationRoleKeys.has(roleResidentKey) &&
    purchaseConversationRoleKeys.has(sessionRole)
  );
}

export function AppSidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const sessions = useSessionStore((state) => state.sessions);
  const addSession = useSessionStore((state) => state.addSession);
  const removeSession = useSessionStore((state) => state.removeSession);
  const syncSessionStatus = useSessionStore((state) => state.syncSessionStatus);
  const toggleSessionPinned = useSessionStore((state) => state.toggleSessionPinned);
  const sessionActionsRef = useRef<HTMLDivElement | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [historyExpanded, setHistoryExpanded] = useState(false);
  const [localSettings, setLocalSettings] = useState<LocalSettings>(defaultLocalSettings);
  const [sessionDisplayLimit, setSessionDisplayLimit] = useState(10);
  const [openSessionMenuId, setOpenSessionMenuId] = useState<string | null>(null);
  const [confirmDeleteSessionId, setConfirmDeleteSessionId] = useState<string | null>(null);
  const [deletingSessionId, setDeletingSessionId] = useState<string | null>(null);
  const [deleteSessionError, setDeleteSessionError] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);
  const [todoPendingCount, setTodoPendingCount] = useState(0);
  const roleResidentKey = useMemo(
    () => normalizeRoleResidentKey(searchParams),
    [searchParams],
  );
  const currentChatEntry = (searchParams.get("entry") ?? "").trim().toLowerCase();
  const activeSessionId = activeSessionIdFromPath(pathname);
  const activeSession = activeSessionId
    ? sessions.find((session) => session.sessionId === activeSessionId)
    : null;
  const activeSessionIsTodo = activeSession ? isTodoSession(activeSession) : false;
  const queueRefreshKey = useMemo(
    () =>
      sessions
        .filter((session) => isSessionVisibleForRole(session, roleResidentKey, activeSessionId))
        .map((session) => `${session.sessionId}:${session.updatedAt}:${session.status ?? ""}:${session.hasUnread ? "1" : "0"}`)
        .join("|"),
    [activeSessionId, roleResidentKey, sessions],
  );
  const visibleMenuItems = [
    { entry: "todo" as const, href: todoHref(), label: "待办事项", icon: ClipboardList },
    { entry: "tasks" as const, href: tasksHref(), label: "任务中心", icon: ListChecks },
    { entry: "new" as const, href: chatEntryHref("new"), label: "新对话", icon: MessageSquarePlus },
  ];

  function embeddedHref(path: string) {
    const stablePath = decoratePathWithSearchParams(path, searchParams);
    return hydrated ? withEmbeddedErpParams(stablePath) : stablePath;
  }

  function chatEntryHref(entry: ChatEntry) {
    const url = new URL("/chat", "http://localhost");
    url.searchParams.set("entry", entry);
    return embeddedHref(`${url.pathname}${url.search}`);
  }

  function todoHref() {
    return embeddedHref("/todo");
  }

  function tasksHref() {
    return embeddedHref("/tasks");
  }

  function closeSessionActions() {
    setOpenSessionMenuId(null);
    setConfirmDeleteSessionId(null);
    setDeleteSessionError(null);
  }

  async function deleteSessionAndCleanup(sessionId: string) {
    setDeletingSessionId(sessionId);
    setDeleteSessionError(null);
    try {
      await deleteBackendSession(sessionId);
      removeSession(sessionId);
      closeSessionActions();
      if (pathname === `/session/${sessionId}`) {
        router.replace(chatEntryHref("new"));
      }
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        removeSession(sessionId);
        closeSessionActions();
        return;
      }
      setDeleteSessionError(formatDeleteSessionError(error, localSettings));
    } finally {
      setDeletingSessionId(null);
    }
  }

  useEffect(() => {
    setHydrated(true);
  }, []);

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
      setTodoPendingCount(0);
      return;
    }

    let cancelled = false;
    getRoleQueueSummary(roleResidentKey)
      .then((summary) => {
        if (!cancelled) {
          setTodoPendingCount(summary.hasPending ? summary.pendingCount : 0);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setTodoPendingCount(0);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [hydrated, queueRefreshKey, roleResidentKey]);

  useEffect(() => {
    function syncRecentLimit() {
      const nextSettings = readLocalSettings();
      setLocalSettings(nextSettings);
      setSessionDisplayLimit(getSessionDisplayLimit(nextSettings));
      setHistoryExpanded(false);
    }

    syncRecentLimit();
    window.addEventListener("storage", syncRecentLimit);
    window.addEventListener(LOCAL_SETTINGS_EVENT, syncRecentLimit);
    return () => {
      window.removeEventListener("storage", syncRecentLimit);
      window.removeEventListener(LOCAL_SETTINGS_EVENT, syncRecentLimit);
    };
  }, []);

  useEffect(() => {
    if (!openSessionMenuId) {
      return;
    }

    function handleOutsidePointerDown(event: MouseEvent | TouchEvent) {
      const target = event.target;
      if (target instanceof Node && sessionActionsRef.current?.contains(target)) {
        return;
      }
      closeSessionActions();
    }

    document.addEventListener("mousedown", handleOutsidePointerDown);
    document.addEventListener("touchstart", handleOutsidePointerDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsidePointerDown);
      document.removeEventListener("touchstart", handleOutsidePointerDown);
    };
  }, [openSessionMenuId]);

  const sortedSessions = sessions
    .filter((session) => isSessionWithinRetention(session.updatedAt, localSettings))
    .filter((session) => !isTodoSession(session))
    .filter((session) => {
      return isSessionVisibleForRole(session, roleResidentKey, activeSessionId);
    })
    .sort((left, right) => {
      if (Boolean(left.pinnedAt) !== Boolean(right.pinnedAt)) {
        return left.pinnedAt ? -1 : 1;
      }
      if (left.pinnedAt && right.pinnedAt) {
        return new Date(right.pinnedAt).getTime() - new Date(left.pinnedAt).getTime();
      }
      return new Date(right.updatedAt).getTime() - new Date(left.updatedAt).getTime();
    });
  const visibleSessions = historyExpanded ? sortedSessions : sortedSessions.slice(0, sessionDisplayLimit);
  const pinnedSessions = visibleSessions.filter((session) => session.pinnedAt);
  const regularSessions = visibleSessions.filter((session) => !session.pinnedAt);
  const hiddenCount = Math.max(sortedSessions.length - visibleSessions.length, 0);
  const groups = useMemo(
    () =>
      localSettings.sessionGroupMode === "flat"
        ? [
            { label: "置顶", sessions: pinnedSessions },
            { label: "最近", sessions: regularSessions },
          ].filter((group) => group.sessions.length > 0)
        : [
            { label: "置顶", sessions: pinnedSessions },
            { label: "今天", sessions: regularSessions.filter((session) => getDateGroup(session.updatedAt) === "今天") },
            { label: "昨天", sessions: regularSessions.filter((session) => getDateGroup(session.updatedAt) === "昨天") },
            { label: "近七天", sessions: regularSessions.filter((session) => getDateGroup(session.updatedAt) === "近七天") },
            { label: "更早", sessions: regularSessions.filter((session) => getDateGroup(session.updatedAt) === "更早") },
          ].filter((group) => group.sessions.length > 0),
    [localSettings.sessionGroupMode, pinnedSessions, regularSessions],
  );

  return (
    <aside className={collapsed ? "app-sidebar collapsed" : "app-sidebar"}>
      <div className="sidebar-top">
        <button
          className="sidebar-collapse-button"
          onClick={() => setCollapsed((value) => !value)}
          type="button"
          aria-label={collapsed ? "展开侧边栏" : "折叠侧边栏"}
          title={collapsed ? "展开侧边栏" : "折叠侧边栏"}
        >
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </button>
      </div>

      <nav className="sidebar-nav" aria-label="页面模块">
        {visibleMenuItems.map((item) => {
          const Icon = item.icon;
          const active =
            item.entry === "todo"
              ? pathname === "/todo" || (pathname === "/chat" && currentChatEntry === item.entry) || activeSessionIsTodo
              : item.entry === "tasks"
                ? pathname === "/tasks"
              : pathname === "/chat" &&
                (currentChatEntry === item.entry || (!currentChatEntry && item.entry === "new"));
          return (
            <Link
              className="sidebar-link"
              data-active={active}
              href={item.href}
              key={item.href}
              title={item.entry === "todo" && todoPendingCount > 0 ? `有 ${todoPendingCount} 项待办` : undefined}
            >
              <Icon size={18} />
              <span>{t(localSettings, item.label)}</span>
              {item.entry === "todo" && todoPendingCount > 0 ? (
                <i className="sidebar-link-attention-dot" aria-hidden="true" />
              ) : null}
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-section">
        <div className="sidebar-section-title">
          <MessageCircle size={17} />
          <span>{term(localSettings, "session")}</span>
        </div>
        {groups.length > 0 ? (
          <div className="sidebar-history">
            {groups.map((group) => (
              <div className="sidebar-history-group" key={group.label}>
                <div className="sidebar-group-label">{t(localSettings, group.label)}</div>
                <div className="sidebar-history-list">
                  {group.sessions.map((session) => {
                    const isActive = pathname === `/session/${session.sessionId}`;
                    const isMenuOpen = openSessionMenuId === session.sessionId;
                    const isConfirmingDelete = confirmDeleteSessionId === session.sessionId;
                    const isDeleting = deletingSessionId === session.sessionId;
                    const displayTitle = session.title || t(localSettings, "新对话");
                    const hasUnread = Boolean(session.hasUnread && !isActive);
                    return (
                      <div
                        className="sidebar-session-item"
                        data-active={isActive}
                        data-attention={hasUnread ? "true" : "false"}
                        data-menu-open={isMenuOpen}
                        data-pinned={session.pinnedAt ? "true" : "false"}
                        key={session.sessionId}
                      >
                        <Link
                          className="sidebar-session"
                          href={sessionHref(session, embeddedHref)}
                          title={displayTitle}
                          onClick={() => {
                            syncSessionStatus(session.sessionId, { hasUnread: false });
                            closeSessionActions();
                          }}
                        >
                          <span className="sidebar-session-title">
                            {session.pinnedAt ? <Pin size={14} /> : null}
                            <span>{displayTitle}</span>
                          </span>
                          <span className="sidebar-session-meta">
                            {hasUnread ? (
                              <span className="sidebar-session-indicator" data-kind="unread" aria-hidden="true">
                                <i className="sidebar-session-indicator-dot" />
                              </span>
                            ) : null}
                            <span className="sidebar-session-time">
                              {formatRelativeTime(session.updatedAt, localSettings)}
                            </span>
                          </span>
                        </Link>
                        <div className="sidebar-session-actions" ref={isMenuOpen ? sessionActionsRef : null}>
                          <button
                            className="sidebar-session-more"
                            type="button"
                            aria-label={t(localSettings, "会话操作")}
                            title={t(localSettings, "会话操作")}
                            onClick={(event) => {
                              event.preventDefault();
                              event.stopPropagation();
                              setOpenSessionMenuId((current) =>
                                current === session.sessionId ? null : session.sessionId,
                              );
                              setConfirmDeleteSessionId(null);
                              setDeleteSessionError(null);
                            }}
                          >
                            <MoreHorizontal size={16} />
                          </button>
                          {isMenuOpen ? (
                            <div className="sidebar-session-menu">
                              {isConfirmingDelete ? (
                                <>
                                  <div className="sidebar-session-confirm">
                                    {t(localSettings, "确认删除会话？会清理本机会话和本地文件。")}
                                  </div>
                                  {deleteSessionError ? (
                                    <div className="sidebar-session-error">{deleteSessionError}</div>
                                  ) : null}
                                  <div className="sidebar-session-confirm-actions">
                                    <button
                                      type="button"
                                      disabled={isDeleting}
                                      onClick={() => {
                                        setConfirmDeleteSessionId(null);
                                        setDeleteSessionError(null);
                                      }}
                                    >
                                      {t(localSettings, "取消")}
                                    </button>
                                    <button
                                      className="danger"
                                      type="button"
                                      disabled={isDeleting}
                                      onClick={() => void deleteSessionAndCleanup(session.sessionId)}
                                    >
                                      {t(localSettings, isDeleting ? "清理中..." : "删除")}
                                    </button>
                                  </div>
                                </>
                              ) : (
                                <>
                                  <button
                                    type="button"
                                    onClick={() => {
                                      toggleSessionPinned(session.sessionId);
                                      closeSessionActions();
                                    }}
                                  >
                                    {session.pinnedAt ? <PinOff size={15} /> : <Pin size={15} />}
                                    <span>{t(localSettings, session.pinnedAt ? "取消置顶" : "置顶")}</span>
                                  </button>
                                  <button
                                    className="danger"
                                    type="button"
                                    onClick={() => {
                                      setConfirmDeleteSessionId(session.sessionId);
                                      setDeleteSessionError(null);
                                    }}
                                  >
                                    <Trash2 size={15} />
                                    <span>{t(localSettings, "删除")}</span>
                                  </button>
                                </>
                              )}
                            </div>
                          ) : null}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="sidebar-empty">
            <MessageCircle size={16} />
            <span>{t(localSettings, "暂无历史会话")}</span>
          </div>
        )}
        {hiddenCount > 0 || historyExpanded ? (
          <button
            className="sidebar-history-toggle"
            onClick={() => setHistoryExpanded((value) => !value)}
            type="button"
          >
            {historyExpanded
              ? localSettings.language === "en-US"
                ? `Collapse to ${sessionDisplayLimit}`
                : `收起到 ${sessionDisplayLimit} 条`
              : localSettings.language === "en-US"
                ? `Show all ${sortedSessions.length}`
                : `展开全部 ${sortedSessions.length} 条`}
          </button>
        ) : null}
      </div>

      <div className="sidebar-settings-area">
        <button
          className="sidebar-settings"
          onClick={() => {
            closeSessionActions();
            router.push(withEmbeddedErpParams("/settings"));
          }}
          type="button"
        >
          <Settings size={18} />
          <span>{t(localSettings, "设置")}</span>
        </button>
      </div>
    </aside>
  );
}

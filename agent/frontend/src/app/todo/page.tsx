"use client";

/**
 * 独立待办页。这里只展示角色待办、任务卡和处理面板，不提供对话输入区。
 */

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Bell, ClipboardList, Loader2, Trash2 } from "lucide-react";
import { RoleTaskQueuePanel } from "@/components/RoleTaskQueuePanel";
import { SessionConversation } from "@/components/SessionConversation";
import {
  clearRoleNotifications,
  ensureBuyerResidentSession,
  ensureRoleResidentSession,
  ensureSupplierResidentSession,
  getErpContext,
  getEventSnapshot,
  getRoleQueueSummary,
  streamSessionEvents,
  type ErpContext,
  type ErpRoleResident,
  type RoleQueueSummary,
  type SessionResponse,
  type StandardEvent,
} from "@/lib/api";
import {
  EMBEDDED_HOST_EVENT,
  ERP_EMBEDDED_HOST,
  ERP_TOKEN_EVENT,
  readEmbeddedHost,
  useAuthSession,
} from "@/lib/auth";
import { t } from "@/lib/localization";
import {
  residentCapabilities,
  roleCapabilities,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";
import {
  isRoleResidentKeyPaused,
  readRoleResidentKeyFromSearchParams,
  roleResidentLabel,
  roleResidentTodoPath,
} from "@/lib/roleResidentNavigation";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { useLocalSettings } from "@/lib/useLocalSettings";
import {
  buildSnapshotEvents,
  getRecord,
  getRecordList,
  getString,
  mergePersistedAndSnapshotEvents,
  mergeSessionStateFromEvent,
  supplierOrderSessionFromEvent,
  supplierOrderSessionsFromState,
} from "@/modules/procurement/session/procurementSessionEvents";
import { useSessionStore } from "@/stores/session";

type EntryRoleResident = ErpRoleResident;
type RoleNotification = {
  id: string;
  topic: string;
  content: string;
  createdAt: string | null;
  payload: Record<string, unknown>;
};

const TODO_NOTIFICATION_ANCHORS = {
  summary: "todo-task-queue",
  purchaseWorkbench: "todo-purchase-workbench",
  approvalInbox: "todo-approval-inbox",
  timeline: "todo-session-timeline",
} as const;

type RoleNotificationTarget = {
  anchorId: string;
  label: string;
};

const PURCHASE_WORKBENCH_NOTIFICATION_TOPICS = new Set([
  "buyer_task_created",
  "supplier_quote_received",
  "quote_deadline_reached",
  "delivery_exception",
  "buyer_assignment_needed",
  "supplier_decision_needed",
]);

const APPROVAL_NOTIFICATION_TOPICS = new Set([
  "purchase_approval_todo",
  "design_approval_todo",
  "design_approval_overdue",
  "design_reject_followup",
]);

const ROLE_TASK_CARD_NOTIFICATION_TOPICS = new Set([
  "arrival_notice",
  "inbound_exception",
  "inventory_check_needed",
  "delivery_risk",
  "capacity_conflict",
  "schedule_followup",
  "outsource_project_decision_needed",
  "processor_inquiry_needed",
  "outsource_delivery_risk",
  "processor_task_received",
  "processor_delivery_risk",
  "quality_inspection_todo",
  "quality_exception",
]);

const SUPPLIER_ORDER_NOTIFICATION_TOPICS = new Set([
  "supplier_inquiry_received",
  "award_received",
  "delivery_followup",
  "exception_reply_needed",
]);

const PAUSED_ROLE_RESIDENT_KEYS = new Set<string>();

function localRoleResident(
  key: string,
  label: string,
  title: string,
  isPrimary = false,
): ErpRoleResident {
  return {
    key,
    label,
    title,
    matchedRoleKeys: [],
    matchedPermissions: [],
    source: "local_auth_role",
    isPrimary,
    capabilities: roleCapabilities(key),
    allowedSkills: [],
    proactiveTopics: [],
  };
}

const DEFAULT_BUYER_ROLE_RESIDENT = localRoleResident("purchase_user", "采购人员", "采购人员常驻会话", true);
const SUPPLIER_ROLE_RESIDENT = localRoleResident("supplier", "供应商", "供应商待办事项", true);

const LOCAL_ADMIN_ROLE_RESIDENTS: ErpRoleResident[] = [
  localRoleResident("purchase_user", "采购人员", "采购人员常驻会话", true),
  localRoleResident("purchase_manager", "采购主管", "采购主管常驻会话"),
  localRoleResident("outsource_manager", "委外主管", "委外主管常驻会话"),
  localRoleResident("production_planner", "排产人员", "排产人员常驻会话"),
  localRoleResident("design_user", "设计人员", "设计人员常驻会话"),
  localRoleResident("design_manager", "设计主管", "设计主管常驻会话"),
  localRoleResident("warehouse_user", "仓库人员", "仓库人员常驻会话"),
  localRoleResident("supplier", "供应商", "供应商常驻会话"),
  localRoleResident("processor", "加工方", "加工方常驻会话"),
  localRoleResident("quality_user", "品质人员", "品质人员常驻会话"),
].map((role) => ({
  ...role,
  source: "local_auth_admin",
  isPrimary: role.key === "purchase_user",
}));

function isBuyerResidentKey(roleKey: string) {
  return roleKey === "buyer" || roleKey === "purchase_user";
}

function isErpEmbeddedFromSearch(searchParams: { get: (name: string) => string | null }) {
  return (
    searchParams.get("embedded") === ERP_EMBEDDED_HOST ||
    Boolean(
      searchParams.get("erpToken") ||
        searchParams.get("procurementToken") ||
        searchParams.get("token") ||
        searchParams.get("handoff") ||
        searchParams.get("erpHandoff"),
    )
  );
}

function erpRoleEntryLabel(
  context: ErpContext | null,
  role: Pick<EntryRoleResident, "key" | "label"> | null,
) {
  const deptName = typeof context?.dept?.deptName === "string" ? context.dept.deptName : "";
  const actorSuffix = `${context?.nickName ? ` · ${context.nickName}` : ""}${deptName ? ` · ${deptName}` : ""}`;
  if (context?.displayRole === "supplier") {
    return `供应商入口${context.partnerName ? ` · ${context.partnerName}` : ""}`;
  }
  if (role) {
    return `${role.label || roleResidentLabel(role.key)}入口${actorSuffix}`;
  }
  if (context?.displayRole === "admin") {
    return `管理入口${actorSuffix}`;
  }
  return `采购入口${actorSuffix}`;
}

function roleNotificationsFromState(state: Record<string, unknown>): RoleNotification[] {
  return getRecordList(state.role_notifications)
    .map((notification, index) => ({
      id: getString(notification.id) ?? `notification-${index}`,
      topic: getString(notification.topic) ?? "system",
      content: getString(notification.content) ?? "",
      createdAt: getString(notification.created_at ?? notification.createdAt),
      payload: getRecord(notification.payload) ?? {},
    }))
    .filter((notification) => notification.content)
    .sort((left, right) => (right.createdAt ?? "").localeCompare(left.createdAt ?? ""));
}

function roleNotificationTarget(notification: RoleNotification): RoleNotificationTarget {
  if (PURCHASE_WORKBENCH_NOTIFICATION_TOPICS.has(notification.topic)) {
    return {
      anchorId: TODO_NOTIFICATION_ANCHORS.purchaseWorkbench,
      label: "订单中心",
    };
  }
  if (APPROVAL_NOTIFICATION_TOPICS.has(notification.topic)) {
    return {
      anchorId: TODO_NOTIFICATION_ANCHORS.approvalInbox,
      label: "审批待办",
    };
  }
  if (SUPPLIER_ORDER_NOTIFICATION_TOPICS.has(notification.topic)) {
    return {
      anchorId: TODO_NOTIFICATION_ANCHORS.timeline,
      label: "供应商订单",
    };
  }
  if (ROLE_TASK_CARD_NOTIFICATION_TOPICS.has(notification.topic)) {
    return {
      anchorId: TODO_NOTIFICATION_ANCHORS.summary,
      label: "待办汇总",
    };
  }
  return {
    anchorId: TODO_NOTIFICATION_ANCHORS.summary,
    label: "待办汇总",
  };
}

function roleNotificationTopicLabel(topic: string) {
  return (
    {
      buyer_task_created: "采购任务",
      supplier_quote_received: "供应商报价",
      quote_deadline_reached: "报价截止",
      delivery_exception: "交付异常",
      purchase_approval_todo: "采购审批",
      buyer_assignment_needed: "采购分派",
      supplier_decision_needed: "供应商决策",
      design_approval_todo: "设计审批",
      design_approval_overdue: "设计审批逾期",
      design_reject_followup: "设计驳回跟进",
      outsource_project_decision_needed: "委外项目决策",
      processor_inquiry_needed: "加工询价",
      outsource_delivery_risk: "委外交付风险",
      arrival_notice: "到货提醒",
      inbound_exception: "入库异常",
      inventory_check_needed: "库存核查",
      delivery_risk: "交期风险",
      capacity_conflict: "产能冲突",
      schedule_followup: "排产跟进",
      supplier_inquiry_received: "供应商询价",
      award_received: "接单确认",
      delivery_followup: "交付跟进",
      exception_reply_needed: "异常回复",
      processor_task_received: "加工任务",
      processor_delivery_risk: "加工交付风险",
      quality_inspection_todo: "质检待办",
      quality_exception: "质量异常",
    } as Record<string, string>
  )[topic] ?? topic;
}

function roleNotificationTimeLabel(value: string | null) {
  if (!value) {
    return "";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return date.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function eventCacheKey(event: StandardEvent) {
  if (event.seq > 0) {
    return `seq:${event.seq}`;
  }
  return `fallback:${event.seq}:${event.type}`;
}

function normalizeSessionEvents(sessionId: string, events: StandardEvent[]) {
  const byKey = new Map<string, StandardEvent>();
  for (const event of events) {
    if (event.session_id === sessionId) {
      byKey.set(eventCacheKey(event), event);
    }
  }
  return [...byKey.values()].sort((left, right) => left.seq - right.seq).slice(-500);
}

function lastPositiveSeq(events: StandardEvent[]) {
  return events.reduce((max, event) => Math.max(max, event.seq > 0 ? event.seq : 0), 0);
}

async function ensureResidentSession(roleKey: string): Promise<SessionResponse> {
  if (roleKey === "supplier") {
    return ensureSupplierResidentSession();
  }
  if (isBuyerResidentKey(roleKey)) {
    return ensureBuyerResidentSession();
  }
  return ensureRoleResidentSession(roleKey);
}

function RoleTodoCard({
  role,
  active,
  disabled,
  onOpen,
}: {
  role: EntryRoleResident;
  active: boolean;
  disabled: boolean;
  onOpen: () => void;
}) {
  const [summary, setSummary] = useState<RoleQueueSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const workbench = roleWorkbenchForRole(role.key, residentCapabilities(role), role.label);

  useEffect(() => {
    if (disabled) {
      setSummary(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError("");
    getRoleQueueSummary(role.key)
      .then((nextSummary) => {
        if (!cancelled) {
          setSummary(nextSummary);
        }
      })
      .catch((nextError: unknown) => {
        if (!cancelled) {
          setError(nextError instanceof Error ? nextError.message : "待办读取失败。");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [disabled, role.key]);

  return (
    <article className="todo-role-card" data-active={active}>
      <button disabled={disabled} type="button" onClick={onOpen}>
        <div className="todo-role-card-icon">
          <ClipboardList size={18} />
        </div>
        <div className="todo-role-card-main">
          <strong>{workbench.primaryTaskLabel}</strong>
          <span>{workbench.summary}</span>
        </div>
        <em>
          {loading
            ? "读取中"
            : error
              ? "异常"
              : summary?.hasPending
                ? `${summary.pendingCount} 项`
                : "暂无"}
        </em>
      </button>
      {summary?.items.length ? (
        <div className="todo-role-card-items">
          {summary.items.map((item, index) => (
            <span key={`${item.kind}:${item.id ?? index}`}>{item.title}</span>
          ))}
        </div>
      ) : null}
      {error ? <div className="todo-role-card-error">{error}</div> : null}
    </article>
  );
}

function TodoNotificationBell({
  clearing,
  notifications,
  onClear,
  onOpenNotification,
}: {
  clearing: boolean;
  notifications: RoleNotification[];
  onClear: () => void;
  onOpenNotification: (notification: RoleNotification) => void;
}) {
  const [open, setOpen] = useState(false);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }

    function handleOutsidePointerDown(event: MouseEvent | TouchEvent) {
      const target = event.target;
      if (target instanceof Node && popoverRef.current?.contains(target)) {
        return;
      }
      setOpen(false);
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handleOutsidePointerDown);
    document.addEventListener("touchstart", handleOutsidePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsidePointerDown);
      document.removeEventListener("touchstart", handleOutsidePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  const countLabel = notifications.length > 99 ? "99+" : `${notifications.length}`;

  return (
    <div className="todo-notification-bell" ref={popoverRef}>
      <button
        className="todo-notification-bell-button"
        data-active={open}
        type="button"
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-label={notifications.length ? `提醒中心，${notifications.length} 条提醒` : "提醒中心，暂无提醒"}
        title={notifications.length ? `${notifications.length} 条提醒` : "暂无提醒"}
        onClick={() => setOpen((value) => !value)}
      >
        <Bell size={18} />
        {notifications.length ? <span className="todo-notification-count">{countLabel}</span> : null}
      </button>

      {open ? (
        <div className="todo-notification-popover" role="dialog" aria-label="提醒中心">
          <div className="todo-notification-popover-header">
            <div className="todo-notification-popover-title">
              <strong>提醒中心</strong>
              <span>{notifications.length ? `${notifications.length} 条提醒` : "暂无提醒"}</span>
            </div>
            <button
              className="workflow-secondary-button compact todo-notification-clear-button"
              disabled={!notifications.length || clearing}
              type="button"
              aria-label={clearing ? "正在清空提醒" : "清空提醒"}
              title={clearing ? "正在清空提醒" : "清空提醒"}
              onClick={onClear}
            >
              {clearing ? <Loader2 className="spin" size={15} /> : <Trash2 size={15} />}
            </button>
          </div>

          {notifications.length ? (
            <div className="todo-notification-list">
              {notifications.slice(0, 8).map((notification) => {
                const target = roleNotificationTarget(notification);
                return (
                  <button
                    className="todo-notification-item"
                    key={notification.id}
                    type="button"
                    onClick={() => {
                      setOpen(false);
                      onOpenNotification(notification);
                    }}
                  >
                    <div>
                      <strong>{roleNotificationTopicLabel(notification.topic)}</strong>
                      <span>{roleNotificationTimeLabel(notification.createdAt)}</span>
                    </div>
                    <p>{notification.content}</p>
                    <span className="todo-notification-target">{target.label}</span>
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="todo-notification-empty">暂无提醒</div>
          )}
        </div>
      ) : null}
    </div>
  );
}

export default function TodoPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const settings = useLocalSettings();
  const { erpHandoff, erpToken, ready, user } = useAuthSession();
  const [embeddedHost, setEmbeddedHost] = useState("");
  const [erpContext, setErpContext] = useState<ErpContext | null>(null);
  const [sessionId, setTodoSessionId] = useState("");
  const [sessionState, setSessionState] = useState<Record<string, unknown>>({});
  const [events, setEvents] = useState<StandardEvent[]>([]);
  const [connectionStatus, setConnectionStatus] = useState("idle");
  const [loading, setLoading] = useState(false);
  const [clearingNotifications, setClearingNotifications] = useState(false);
  const [status, setStatus] = useState("");
  const lastSeqRef = useRef(0);
  const addSession = useSessionStore((state) => state.addSession);

  const isErpEmbeddedFromUrl = useMemo(() => isErpEmbeddedFromSearch(searchParams), [searchParams]);
  const requestedRoleKey = useMemo(
    () => readRoleResidentKeyFromSearchParams(searchParams),
    [searchParams],
  );
  const requestedRoleLabel = searchParams.get("roleLabel") ?? searchParams.get("label") ?? "";
  const requestedRoleTitle = searchParams.get("roleTitle") ?? searchParams.get("title") ?? "";
  const isErpEmbedded = embeddedHost === ERP_EMBEDDED_HOST || isErpEmbeddedFromUrl;
  const isErpSupplier = isErpEmbedded && erpContext?.displayRole === "supplier";
  const requestedIsSupplier = requestedRoleKey === "supplier";
  const authReady = ready || isErpEmbedded;
  const isSupplier = authReady && (user?.role === "supplier" || isErpSupplier || requestedIsSupplier);
  const isAdminActor = user?.role === "admin" || erpContext?.displayRole === "admin";
  const hasActionCredential = isErpEmbedded ? Boolean(erpToken || erpHandoff) : Boolean(user);

  useEffect(() => {
    function syncEmbeddedHost() {
      setEmbeddedHost(readEmbeddedHost());
    }

    syncEmbeddedHost();
    window.addEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
    window.addEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
    window.addEventListener("storage", syncEmbeddedHost);
    return () => {
      window.removeEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
      window.removeEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
      window.removeEventListener("storage", syncEmbeddedHost);
    };
  }, []);

  useEffect(() => {
    if (!isErpEmbedded) {
      setErpContext(null);
      return;
    }
    if (!erpToken && !erpHandoff) {
      setErpContext(null);
      setStatus("等待登录身份；如果长时间停留，请从系统菜单重新进入。");
      return;
    }
    let cancelled = false;
    getErpContext()
      .then((context) => {
        if (!cancelled) {
          setErpContext(context);
          setStatus("");
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setStatus(error instanceof Error ? error.message : "ERP 登录身份验证失败。");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [erpHandoff, erpToken, isErpEmbedded]);

  const roleResidents = useMemo(() => {
    if (isSupplier) {
      return [SUPPLIER_ROLE_RESIDENT];
    }
    const residents = isErpEmbedded
      ? erpContext?.availableRoleResidents ?? []
      : user?.role === "admin"
        ? LOCAL_ADMIN_ROLE_RESIDENTS
        : user?.role === "buyer"
          ? [DEFAULT_BUYER_ROLE_RESIDENT]
          : [];
    return residents.filter((role) => !isRoleResidentKeyPaused(role.key, PAUSED_ROLE_RESIDENT_KEYS));
  }, [erpContext?.availableRoleResidents, isErpEmbedded, isSupplier, user?.role]);

  const primaryRoleResident = useMemo(
    () => roleResidents.find((role) => role.isPrimary) ?? roleResidents[0] ?? null,
    [roleResidents],
  );

  const requestedRoleResident = useMemo(() => {
    if (!requestedRoleKey || isRoleResidentKeyPaused(requestedRoleKey, PAUSED_ROLE_RESIDENT_KEYS)) {
      return null;
    }
    const matchedRole = roleResidents.find((role) => role.key === requestedRoleKey);
    if (matchedRole) {
      return matchedRole;
    }
    const label = requestedRoleLabel || roleResidentLabel(requestedRoleKey);
    return localRoleResident(
      requestedRoleKey,
      label,
      requestedRoleTitle || `${label}待办事项`,
      true,
    );
  }, [requestedRoleKey, requestedRoleLabel, requestedRoleTitle, roleResidents]);

  const activeRoleResident = isSupplier
    ? SUPPLIER_ROLE_RESIDENT
    : requestedRoleResident ?? (!isAdminActor ? primaryRoleResident : null);
  const activeRoleCapabilities = useMemo(
    () =>
      activeRoleResident
        ? residentCapabilities(activeRoleResident)
        : roleCapabilities(""),
    [activeRoleResident],
  );
  const activeWorkbench = useMemo(
    () =>
      activeRoleResident
        ? roleWorkbenchForRole(activeRoleResident.key, activeRoleCapabilities, activeRoleResident.label)
        : null,
    [activeRoleCapabilities, activeRoleResident],
  );
  const roleNotifications = useMemo(
    () => roleNotificationsFromState(sessionState),
    [sessionState],
  );
  const displayRoleLabel = isErpEmbedded
    ? erpRoleEntryLabel(erpContext, activeRoleResident)
    : user?.role === "supplier"
      ? "供应商入口"
      : user?.role === "admin"
        ? "管理入口"
        : "采购入口";
  const displayTitle = activeRoleResident ? `${activeRoleResident.label}待办事项` : "待办事项";
  const heroDescription = activeWorkbench
    ? activeWorkbench.summary
    : "选择一个角色后查看对应待办，页面会动态读取当前待处理事项。";

  function openRoleNotificationTarget(notification: RoleNotification) {
    const target = roleNotificationTarget(notification);
    window.requestAnimationFrame(() => {
      const targetElement =
        document.getElementById(target.anchorId) ??
        document.getElementById(TODO_NOTIFICATION_ANCHORS.summary);
      targetElement?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  async function clearActiveRoleNotifications() {
    if (!activeRoleResident || clearingNotifications) {
      return;
    }
    setClearingNotifications(true);
    setStatus("");
    try {
      await clearRoleNotifications(activeRoleResident.key);
      setSessionState((current) => ({
        ...current,
        role_notifications: [],
      }));
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "提醒清空失败。");
    } finally {
      setClearingNotifications(false);
    }
  }

  useEffect(() => {
    if (!authReady || (isErpEmbedded && !erpContext && Boolean(erpToken || erpHandoff))) {
      return;
    }
    if (!activeRoleResident) {
      setTodoSessionId("");
      setSessionState({});
      setEvents([]);
      setConnectionStatus("idle");
      return;
    }
    if (!hasActionCredential) {
      setStatus("等待登录身份；当前不能读取待办。请从系统菜单重新进入。");
      return;
    }

    const role = activeRoleResident;
    let cancelled = false;
    setLoading(true);
    setStatus("");
    setConnectionStatus("loading");
    async function loadTodoSession() {
      const resident = await ensureResidentSession(role.key);
      const persistedEvents = await getEventSnapshot(resident.session_id);
      const snapshotEvents = buildSnapshotEvents(resident.session_id, resident.state);
      const nextEvents = normalizeSessionEvents(
        resident.session_id,
        mergePersistedAndSnapshotEvents(persistedEvents, snapshotEvents),
      );
      return { resident, nextEvents };
    }

    loadTodoSession()
      .then(({ resident, nextEvents }) => {
        if (cancelled) {
          return;
        }
        setTodoSessionId(resident.session_id);
        setSessionState(resident.state);
        setEvents(nextEvents);
        lastSeqRef.current = lastPositiveSeq(nextEvents);
        addSession({
          sessionId: resident.session_id,
          title: resident.title ?? `${role.label}待办事项`,
          roleResidentKey: role.key,
          conversationKind: "todo",
          activate: false,
          updatedAt: sessionSummaryUpdatedAt(resident),
        });
        for (const linkedSession of supplierOrderSessionsFromState(resident.state)) {
          addSession({
            ...linkedSession,
            activate: false,
          });
        }
        for (const event of nextEvents) {
          const linkedSession = supplierOrderSessionFromEvent(event);
          if (!linkedSession) {
            continue;
          }
          addSession({
            ...linkedSession,
            activate: false,
          });
        }
        setConnectionStatus("connecting");
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setStatus(error instanceof Error ? error.message : "待办读取失败。");
          setConnectionStatus("error");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [
    activeRoleResident,
    addSession,
    authReady,
    erpContext,
    erpHandoff,
    erpToken,
    hasActionCredential,
    isErpEmbedded,
  ]);

  useEffect(() => {
    if (!sessionId) {
      return;
    }
    let closed = false;
    let abortController: AbortController | null = null;
    let retryTimer: number | null = null;

    function connect(currentLastSeq: number) {
      setConnectionStatus("connecting");
      abortController = new AbortController();
      void streamSessionEvents(sessionId, {
        lastSeq: currentLastSeq,
        signal: abortController.signal,
        onOpen: () => setConnectionStatus("connected"),
        onEvent: (event) => {
          const linkedSession = supplierOrderSessionFromEvent(event);
          if (linkedSession) {
            addSession({
              ...linkedSession,
              activate: false,
            });
          }
          setEvents((current) => {
            const nextEvents = normalizeSessionEvents(sessionId, [...current, event]);
            lastSeqRef.current = lastPositiveSeq(nextEvents);
            return nextEvents;
          });
          setSessionState((current) =>
            mergeSessionStateFromEvent(current, event, { proactiveMode: "patch" }),
          );
        },
      }).catch((error: unknown) => {
        if (closed || abortController?.signal.aborted) {
          return;
        }
        setConnectionStatus(error instanceof Error ? error.message : "disconnected");
        retryTimer = window.setTimeout(() => connect(lastSeqRef.current), 3000);
      });
    }

    connect(lastSeqRef.current);

    return () => {
      closed = true;
      if (retryTimer !== null) {
        window.clearTimeout(retryTimer);
      }
      abortController?.abort();
    };
  }, [sessionId]);

  const refreshTodoSessionEvents = useCallback(async () => {
    if (!sessionId) {
      return;
    }
    const snapshotEvents = await getEventSnapshot(sessionId);
    for (const event of snapshotEvents) {
      const linkedSession = supplierOrderSessionFromEvent(event);
      if (!linkedSession) {
        continue;
      }
      addSession({
        ...linkedSession,
        activate: false,
      });
    }
    setEvents((current) => {
      const nextEvents = normalizeSessionEvents(sessionId, [...current, ...snapshotEvents]);
      lastSeqRef.current = lastPositiveSeq(nextEvents);
      return nextEvents;
    });
    setSessionState((current) =>
      snapshotEvents.reduce(
        (nextState, event) =>
          event.session_id === sessionId
            ? mergeSessionStateFromEvent(nextState, event, { proactiveMode: "patch" })
            : nextState,
        current,
      ),
    );
  }, [addSession, sessionId]);

  function openRole(role: EntryRoleResident) {
    router.push(roleResidentTodoPath(role));
  }

  return (
    <section className="todo-page role-entry-home">
      <div className="todo-page-center">
        <div className="todo-page-header">
          <div className="new-chat-greeting todo-page-heading">
            <div className="new-chat-role-badge" data-role={isSupplier ? "supplier" : "erp-buyer"}>
              {displayRoleLabel}
            </div>
            <h1>{t(settings, displayTitle)}</h1>
            <p>{heroDescription}</p>
          </div>
          {activeRoleResident ? (
            <TodoNotificationBell
              clearing={clearingNotifications}
              notifications={roleNotifications}
              onClear={clearActiveRoleNotifications}
              onOpenNotification={openRoleNotificationTarget}
            />
          ) : null}
        </div>

        {roleResidents.length > 1 ? (
          <div className="todo-role-switcher" aria-label="待办角色">
            {roleResidents.map((role) => (
              <button
                data-active={activeRoleResident?.key === role.key}
                key={role.key}
                type="button"
                onClick={() => openRole(role)}
              >
                {role.label}
              </button>
            ))}
          </div>
        ) : null}

        {!activeRoleResident ? (
          <div className="todo-role-grid">
            {roleResidents.map((role) => (
              <RoleTodoCard
                active={false}
                disabled={!hasActionCredential}
                key={role.key}
                role={role}
                onOpen={() => openRole(role)}
              />
            ))}
          </div>
        ) : (
          <>
            <div className="todo-workbench-stack">
              {status ? <div className="new-chat-status todo-page-status">{status}</div> : null}
              <RoleTaskQueuePanel
                id={TODO_NOTIFICATION_ANCHORS.summary}
                onLoadSuccess={() => setStatus("")}
                roleKey={activeRoleResident.key}
              />
              {sessionId ? (
                <SessionConversation
                  connectionStatus={connectionStatus}
                  defaultOpenPurchaseWorkbench
                  events={events}
                  onSessionEventsRefresh={refreshTodoSessionEvents}
                  sessionId={sessionId}
                  sessionState={sessionState}
                  todoOnly
                />
              ) : loading ? (
                <div className="route-loading todo-route-loading">正在读取待办...</div>
              ) : null}
            </div>
          </>
        )}
      </div>
    </section>
  );
}

"use client";

/**
 * 独立待办页。这里只展示角色待办、任务卡和处理面板，不提供对话输入区。
 */

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ClipboardList, Loader2, RefreshCw } from "lucide-react";
import { SessionConversation } from "@/components/SessionConversation";
import {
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
  withEmbeddedErpParams,
} from "@/lib/auth";
import { t } from "@/lib/localization";
import {
  normalizeRoleResidentKey,
  residentCapabilities,
  roleCapabilities,
  type ApprovalProfile,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { useLocalSettings } from "@/lib/useLocalSettings";
import { useSessionStore } from "@/stores/session";

type EntryRoleResident = ErpRoleResident;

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
const SUPPLIER_ROLE_RESIDENT = localRoleResident("supplier", "供应商", "供应商待办工作台", true);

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

const ROLE_LABELS: Record<string, string> = {
  buyer: "采购人员",
  purchase_user: "采购人员",
  purchase_manager: "采购主管",
  outsource_manager: "委外主管",
  "outsource-manager": "委外主管",
  outsource_supervisor: "委外主管",
  production_outsource_manager: "委外主管",
  production_planner: "排产人员",
  design_user: "设计人员",
  design_approver: "设计主管",
  design_manager: "设计主管",
  warehouse: "仓库人员",
  warehouse_user: "仓库人员",
  "warehouse-user": "仓库人员",
  supplier: "供应商",
  processor: "加工方",
  quality: "品质人员",
  quality_user: "品质人员",
  production_user: "排产人员",
};

function roleResidentLabel(roleKey: string) {
  return ROLE_LABELS[roleKey] ?? roleKey;
}

function isPausedRoleResidentKey(roleKey: string) {
  return PAUSED_ROLE_RESIDENT_KEYS.has(roleKey.trim().toLowerCase());
}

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
    return `ERP 供应商入口${context.partnerName ? ` · ${context.partnerName}` : ""}`;
  }
  if (role) {
    return `ERP ${role.label || roleResidentLabel(role.key)}入口${actorSuffix}`;
  }
  if (context?.displayRole === "admin") {
    return `ERP 管理入口${actorSuffix}`;
  }
  return `ERP 采购入口${actorSuffix}`;
}

function roleTodoPath(role: Pick<EntryRoleResident, "key" | "label" | "title">) {
  const url = new URL("/todo", "http://localhost");
  url.searchParams.set("roleResident", role.key);
  url.searchParams.set("roleLabel", role.label);
  url.searchParams.set("roleTitle", role.title);
  return withEmbeddedErpParams(`${url.pathname}${url.search}`);
}

function getRecordList(value: unknown): Record<string, unknown>[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function supplierOrderSessionFromEvent(event: StandardEvent) {
  if (
    event.type !== "workflow.buyer.supplier_order_session.updated" &&
    event.type !== "workflow.supplier.order_followup_session.updated"
  ) {
    return null;
  }
  const payload = getRecord(event.payload);
  const session = getRecord(payload?.session);
  if (!session || typeof session.sessionId !== "string") {
    return null;
  }
  return {
    sessionId: session.sessionId,
    title: getString(session.title) ?? "供应商订单跟单",
    roleResidentKey:
      getString(session.roleResidentKey) ??
      (event.type === "workflow.supplier.order_followup_session.updated" ? "supplier" : "purchase_user"),
    conversationKind: "supplier_order" as const,
    hasUnread: session.hasUnread !== false,
    updatedAt: getString(session.updatedAt),
  };
}

function supplierOrderSessionsFromState(state: Record<string, unknown>) {
  return getRecordList(state.supplier_order_sessions).flatMap((session) => {
    if (typeof session.sessionId !== "string") {
      return [];
    }
    return [
      {
        sessionId: session.sessionId,
        title: getString(session.title) ?? "采购跟单",
        roleResidentKey: getString(session.roleResidentKey) ?? "supplier",
        conversationKind: "supplier_order" as const,
        hasUnread: session.hasUnread !== false,
        updatedAt: getString(session.updatedAt),
      },
    ];
  });
}

function getBooleanLike(value: unknown): boolean | null {
  if (typeof value === "boolean") {
    return value;
  }
  const normalized = typeof value === "string" ? value.trim().toLowerCase() : "";
  if (["true", "1", "yes", "y"].includes(normalized)) {
    return true;
  }
  if (["false", "0", "no", "n"].includes(normalized)) {
    return false;
  }
  return null;
}

function plainText(value: unknown, fallback = "") {
  return getString(value) ?? fallback;
}

function queueRecordFingerprint(records: Record<string, unknown>[], keys: string[]) {
  return records
    .map((record) =>
      keys
        .map((key) => {
          const value = record[key];
          return value === null || value === undefined ? "" : String(value);
        })
        .join(":"),
    )
    .join("|");
}

function isDesignApprovalQueueRow(row: Record<string, unknown>) {
  const canApprove = getBooleanLike(row.canDesignApprove ?? row.can_design_approve);
  if (canApprove !== null) {
    return canApprove;
  }
  const approvalStatus = plainText(row.approvalStatus ?? row.approval_status).toLowerCase();
  return ["design_pending", "pending_design"].includes(approvalStatus);
}

function approvalStateKey(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "purchase_manager_approval" : "design_order_transfer";
}

function approvalQueueSummaryFromState(
  profile: ApprovalProfile | null,
  label: string,
  state: Record<string, unknown>,
): RoleQueueSummary | null {
  if (!profile) {
    return null;
  }
  const approvalState = getRecord(state[approvalStateKey(profile)]);
  if (!approvalState) {
    return null;
  }
  const rows = getRecordList(approvalState.rows).filter((row) =>
    profile === "design_manager" ? isDesignApprovalQueueRow(row) : true,
  );
  const items = rows.map((row) => {
    const id = getString(row.requestId ?? row.id ?? row.businessId);
    const requestNo =
      plainText(row.requestNo ?? row.businessNo ?? row.orderNo) ||
      (id ? `审批 ${id}` : "当前审批");
    const subtitle = plainText(row.title ?? row.moldCode ?? row.moldNo ?? row.applyUserName, "");
    return {
      id,
      kind: "approval_todo",
      title: requestNo,
      subtitle: subtitle || null,
    };
  });
  const pendingCount = items.length;
  return {
    roleKey: profile,
    label,
    pendingCount,
    hasPending: pendingCount > 0,
    items: items.slice(0, 3),
  };
}

function eventFromState(
  type: string,
  seq: number,
  sessionId: string,
  payload: Record<string, unknown>,
): StandardEvent {
  return {
    type,
    seq,
    layer: "agent",
    trace_id: null,
    session_id: sessionId,
    error_code: null,
    payload,
  };
}

function buildSnapshotEvents(sessionId: string, state: Record<string, unknown>): StandardEvent[] {
  let seq = -10_000;
  const events: StandardEvent[] = [];
  for (const message of getRecordList(state.messages)) {
    const role = message.role === "user" ? "user" : "assistant";
    events.push(eventFromState(`message.${role}.created`, seq++, sessionId, message));
  }
  const workflow = getRecord(state.procurement_workflow);
  if (workflow) {
    if (
      state.status === "procurement_waiting_receive_site" &&
      getRecord(workflow.receiveSiteSelection)
    ) {
      events.push(
        eventFromState(
          "workflow.procurement.receive_site_required",
          seq++,
          sessionId,
          getRecord(workflow.receiveSiteSelection) ?? {},
        ),
      );
    }
    if (
      state.status === "procurement_waiting_supplier" &&
      getRecord(workflow.supplierInquiry)
    ) {
      events.push(
        eventFromState(
          "workflow.procurement.supplier_inquiry_sent",
          seq++,
          sessionId,
          getRecord(workflow.supplierInquiry) ?? {},
        ),
      );
    }
  }
  return events;
}

function approvalStateKeyFromEventType(type: string) {
  if (type.startsWith("workflow.procurement.purchase_approval.")) {
    return "purchase_manager_approval";
  }
  if (type.startsWith("workflow.procurement.design_order_transfer.")) {
    return "design_order_transfer";
  }
  return "";
}

function mergeSessionStateFromEvent(current: Record<string, unknown>, event: StandardEvent) {
  const approvalStateKey = approvalStateKeyFromEventType(event.type);
  const payload = getRecord(event.payload);
  if (!payload) {
    return current;
  }
  if (approvalStateKey) {
    const nextState = getRecord(payload.approvalState) ?? payload;
    return {
      ...current,
      status: typeof nextState.status === "string" ? nextState.status : current.status,
      [approvalStateKey]: nextState,
    };
  }
  if (
    event.type === "workflow.buyer.procurement_intake_received" ||
    event.type === "workflow.buyer.procurement_task_updated" ||
    event.type === "workflow.buyer.inquiry_publish_confirmed"
  ) {
    const task = getRecord(payload.task);
    if (!task || typeof task.id !== "string") {
      return current;
    }
    const currentTasks = getRecordList(current.buyer_procurement_tasks);
    const nextTasks =
      task.status === "pending_split"
        ? [task, ...currentTasks.filter((item) => item.id !== task.id)]
        : currentTasks.filter((item) => item.id !== task.id);
    return {
      ...current,
      status: typeof payload.status === "string" ? payload.status : current.status,
      buyer_procurement_tasks: nextTasks,
    };
  }
  if (event.type === "workflow.buyer.quote_received") {
    const notification = getRecord(payload.notification);
    if (!notification || typeof notification.id !== "string") {
      return current;
    }
    const currentNotifications = getRecordList(current.buyer_quote_notifications);
    return {
      ...current,
      buyer_quote_notifications: [
        notification,
        ...currentNotifications.filter((item) => item.id !== notification.id),
      ],
    };
  }
  if (event.type === "workflow.buyer.supplier_reply_received") {
    const notification = getRecord(payload.notification);
    if (!notification || typeof notification.id !== "string") {
      return current;
    }
    const currentNotifications = getRecordList(current.buyer_supplier_reply_notifications);
    return {
      ...current,
      buyer_supplier_reply_notifications: [
        notification,
        ...currentNotifications.filter((item) => item.id !== notification.id),
      ],
    };
  }
  const linkedSupplierSession = supplierOrderSessionFromEvent(event);
  if (linkedSupplierSession) {
    const currentSessions = getRecordList(current.supplier_order_sessions);
    return {
      ...current,
      supplier_order_sessions: [
        linkedSupplierSession,
        ...currentSessions.filter((item) => item.sessionId !== linkedSupplierSession.sessionId),
      ],
    };
  }
  if (event.type === "session.active_role.updated" || event.type === "workflow.role.proactive_message_created") {
    return {
      ...current,
      ...payload,
    };
  }
  return current;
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
  const [status, setStatus] = useState("");
  const [activeSummary, setActiveSummary] = useState<RoleQueueSummary | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const lastSeqRef = useRef(0);
  const addSession = useSessionStore((state) => state.addSession);

  const isErpEmbeddedFromUrl = useMemo(() => isErpEmbeddedFromSearch(searchParams), [searchParams]);
  const requestedRoleKey = useMemo(
    () => normalizeRoleResidentKey(searchParams.get("roleResident") ?? searchParams.get("aiRole") ?? searchParams.get("roleKey")),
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
      setStatus("等待 ERP 登录身份；如果长时间停留，请从 ERP 菜单重新进入。");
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
    return residents.filter((role) => !isPausedRoleResidentKey(role.key));
  }, [erpContext?.availableRoleResidents, isErpEmbedded, isSupplier, user?.role]);

  const primaryRoleResident = useMemo(
    () => roleResidents.find((role) => role.isPrimary) ?? roleResidents[0] ?? null,
    [roleResidents],
  );

  const requestedRoleResident = useMemo(() => {
    if (!requestedRoleKey || isPausedRoleResidentKey(requestedRoleKey)) {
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
      requestedRoleTitle || `${label}待办工作台`,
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
  const approvalSummary = useMemo(
    () =>
      approvalQueueSummaryFromState(
        activeRoleCapabilities.approvalProfile,
        activeRoleResident?.label ?? "审批待办",
        sessionState,
    ),
    [activeRoleCapabilities.approvalProfile, activeRoleResident?.label, sessionState],
  );
  const queueRefreshFingerprint = useMemo(() => {
    if (!activeRoleResident) {
      return "";
    }
    const parts: string[] = [activeRoleResident.key];
    const approvalProfile = activeRoleCapabilities.approvalProfile;
    if (approvalProfile) {
      const approvalState = getRecord(sessionState[approvalStateKey(approvalProfile)]);
      parts.push(
        `approval:${plainText(approvalState?.status)}:${queueRecordFingerprint(
          getRecordList(approvalState?.rows),
          ["requestId", "id", "taskId", "approvalStatus", "approval_status", "canDesignApprove", "can_design_approve"],
        )}`,
      );
    }
    if (activeRoleCapabilities.buyerTasks) {
      parts.push(
        `buyer:${queueRecordFingerprint(getRecordList(sessionState.buyer_procurement_tasks), [
          "id",
          "status",
          "requestNo",
          "orderNo",
          "updatedAt",
        ])}`,
      );
      parts.push(
        `quotes:${queueRecordFingerprint(getRecordList(sessionState.buyer_quote_notifications), [
          "id",
          "status",
          "orderNo",
          "requestNo",
          "quotedAt",
        ])}`,
      );
      parts.push(
        `supplierReplies:${queueRecordFingerprint(
          getRecordList(sessionState.buyer_supplier_reply_notifications),
          ["id", "status", "orderNo", "requestNo", "repliedAt"],
        )}`,
      );
    }
    return parts.join("||");
  }, [
    activeRoleCapabilities.approvalProfile,
    activeRoleCapabilities.buyerTasks,
    activeRoleResident,
    sessionState,
  ]);
  const displaySummary = activeSummary ?? approvalSummary;
  const approvalClearedHint =
    activeRoleCapabilities.approvalProfile === "purchase_manager" &&
    approvalSummary &&
    approvalSummary.pendingCount === 0 &&
    activeSummary?.hasPending
      ? "审批已处理完，仍有采购执行待办"
      : "";
  const displaySummaryLabel =
    approvalClearedHint || displaySummary?.label || activeRoleResident?.label || "当前角色";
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

  useEffect(() => {
    if (!authReady || (isErpEmbedded && !erpContext && Boolean(erpToken || erpHandoff))) {
      return;
    }
    if (!activeRoleResident) {
      setTodoSessionId("");
      setSessionState({});
      setEvents([]);
      setActiveSummary(null);
      setConnectionStatus("idle");
      return;
    }
    if (!hasActionCredential) {
      setStatus("等待 ERP 登录身份；当前不能读取待办。请从 ERP 菜单重新进入。");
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
        persistedEvents.length > 0 ? persistedEvents : snapshotEvents,
      );
      const summary = await getRoleQueueSummary(role.key);
      return { resident, nextEvents, summary };
    }

    loadTodoSession()
      .then(({ resident, nextEvents, summary }) => {
        if (cancelled) {
          return;
        }
        setTodoSessionId(resident.session_id);
        setSessionState(resident.state);
        setEvents(nextEvents);
        setActiveSummary(summary);
        lastSeqRef.current = lastPositiveSeq(nextEvents);
        addSession({
          sessionId: resident.session_id,
          title: resident.title ?? `${role.label}待办工作台`,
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
    refreshKey,
  ]);

  useEffect(() => {
    const roleKey = activeRoleResident?.key;
    if (!roleKey || !hasActionCredential || !sessionId) {
      return;
    }
    let cancelled = false;
    getRoleQueueSummary(roleKey)
      .then((summary) => {
        if (!cancelled) {
          setActiveSummary(summary);
        }
      })
      .catch(() => {
        // 待办卡片仍可使用当前会话状态渲染，聚合汇总失败时不打断页面。
      });
    return () => {
      cancelled = true;
    };
  }, [activeRoleResident?.key, hasActionCredential, queueRefreshFingerprint, sessionId]);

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
          setSessionState((current) => mergeSessionStateFromEvent(current, event));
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
          event.session_id === sessionId ? mergeSessionStateFromEvent(nextState, event) : nextState,
        current,
      ),
    );
  }, [addSession, sessionId]);

  function openRole(role: EntryRoleResident) {
    router.push(roleTodoPath(role));
  }

  return (
    <section className="todo-page role-entry-home">
      <div className="todo-page-center">
        <div className="new-chat-greeting todo-page-heading">
          <div className="new-chat-role-badge" data-role={isSupplier ? "supplier" : "erp-buyer"}>
            {displayRoleLabel}
          </div>
          <h1>{t(settings, displayTitle)}</h1>
          <p>{heroDescription}</p>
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
              <section className="todo-summary-panel">
                <div>
                  <strong>
                    {loading
                      ? "正在读取待办"
                      : displaySummary?.hasPending
                        ? `${displaySummary.pendingCount} 项待办`
                        : "当前没有待处理事项"}
                  </strong>
                  <span>{displaySummaryLabel}</span>
                </div>
                <button
                  className="workflow-secondary-button compact"
                  disabled={loading}
                  type="button"
                  onClick={() => setRefreshKey((value) => value + 1)}
                >
                  {loading ? <Loader2 className="spin" size={15} /> : <RefreshCw size={15} />}
                  <span>刷新</span>
                </button>
                {displaySummary?.items.length ? (
                  <div className="todo-summary-items">
                    {displaySummary.items.map((item, index) => (
                      <span key={`${item.kind}:${item.id ?? index}`}>
                        {item.title}
                        {item.subtitle ? ` · ${item.subtitle}` : ""}
                      </span>
                    ))}
                  </div>
                ) : null}
              </section>

              {status ? <div className="new-chat-status todo-page-status">{status}</div> : null}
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

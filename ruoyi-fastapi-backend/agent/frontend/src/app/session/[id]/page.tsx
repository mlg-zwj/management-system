"use client";

/**
 * 会话聊天页，负责水合会话状态、打开服务端事件流，并将实时事件传入对话组件。
 */

import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { SessionConversation } from "@/components/SessionConversation";
import {
  getEventSnapshot,
  getSession,
  streamSessionEvents,
  updateSessionActiveRole,
} from "@/lib/api";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { useEventStore, type StandardEvent } from "@/stores/events";
import { useSessionStore, type SessionStatusPatch } from "@/stores/session";

function getRecordList(value: unknown): Record<string, unknown>[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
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
  // 将旧版状态字段转换为合成事件，让历史会话在真实事件行到达前
  // 也能渲染连贯时间线。
  let seq = -10_000;
  const events: StandardEvent[] = [];
  for (const message of getRecordList(state.messages)) {
    const role = message.role === "user" ? "user" : "assistant";
    events.push(eventFromState(`message.${role}.created`, seq++, sessionId, message));
  }
  const workflow = state.procurement_workflow;
  if (workflow && typeof workflow === "object" && !Array.isArray(workflow)) {
    const record = workflow as Record<string, unknown>;
    if (
      state.status === "procurement_waiting_receive_site" &&
      record.receiveSiteSelection &&
      typeof record.receiveSiteSelection === "object"
    ) {
      events.push(
        eventFromState(
          "workflow.procurement.receive_site_required",
          seq++,
          sessionId,
          record.receiveSiteSelection as Record<string, unknown>,
        ),
      );
    }
    if (
      state.status === "procurement_waiting_supplier" &&
      record.supplierInquiry &&
      typeof record.supplierInquiry === "object"
    ) {
      events.push(
        eventFromState(
          "workflow.procurement.supplier_inquiry_sent",
          seq++,
          sessionId,
          record.supplierInquiry as Record<string, unknown>,
        ),
      );
    }
  }
  return events;
}

function mergePersistedAndSnapshotEvents(
  persistedEvents: StandardEvent[],
  snapshotEvents: StandardEvent[],
): StandardEvent[] {
  if (snapshotEvents.length === 0) {
    return persistedEvents;
  }
  const persistedKeys = new Set(
    persistedEvents.map((event) => {
      const id = typeof event.payload.id === "string" ? event.payload.id : "";
      return id ? `${event.type}:${id}` : `${event.type}:${event.seq}`;
    }),
  );
  const missingSnapshotEvents = snapshotEvents.filter((event) => {
    const id = typeof event.payload.id === "string" ? event.payload.id : "";
    const key = id ? `${event.type}:${id}` : `${event.type}:${event.seq}`;
    return !persistedKeys.has(key);
  });
  return [...missingSnapshotEvents, ...persistedEvents].sort((left, right) => left.seq - right.seq);
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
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
  if (event.type === "session.state.patched") {
    return {
      ...current,
      ...payload,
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
  if (event.type === "session.active_role.updated") {
    return {
      ...current,
      ...payload,
    };
  }
  if (event.type === "workflow.role.proactive_message_created") {
    const roleProfile = getRecord(payload.roleProfile);
    if (!roleProfile || typeof roleProfile.key !== "string") {
      return current;
    }
    const capabilities = getRecord(roleProfile.capabilities);
    const allowedSkills = Array.isArray(roleProfile.allowedSkills)
      ? roleProfile.allowedSkills
      : current.allowedSkills;
    const proactiveTopics = Array.isArray(roleProfile.proactiveTopics)
      ? roleProfile.proactiveTopics
      : current.proactiveTopics;
    return {
      ...current,
      activeRole: {
        key: roleProfile.key,
        label: typeof roleProfile.label === "string" ? roleProfile.label : roleProfile.key,
        source: "system_proactive",
        templateVersion:
          typeof roleProfile.templateVersion === "string"
            ? roleProfile.templateVersion
            : undefined,
      },
      roleProfile,
      roleCapabilities: capabilities ?? current.roleCapabilities,
      allowedSkills,
      proactiveTopics,
    };
  }
  return current;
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
    title: typeof session.title === "string" && session.title.trim() ? session.title : "供应商订单跟单",
    roleResidentKey:
      typeof session.roleResidentKey === "string" && session.roleResidentKey.trim()
        ? session.roleResidentKey
        : event.type === "workflow.supplier.order_followup_session.updated"
          ? "supplier"
          : "purchase_user",
    conversationKind: "supplier_order" as const,
    hasUnread: session.hasUnread !== false,
    updatedAt: typeof session.updatedAt === "string" ? session.updatedAt : null,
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
        title:
          typeof session.title === "string" && session.title.trim()
            ? session.title
            : "采购跟单",
        roleResidentKey:
          typeof session.roleResidentKey === "string" && session.roleResidentKey.trim()
            ? session.roleResidentKey
            : "supplier",
        conversationKind: "supplier_order" as const,
        hasUnread: session.hasUnread !== false,
        updatedAt: typeof session.updatedAt === "string" ? session.updatedAt : null,
      },
    ];
  });
}

function deriveSessionStatusPatch(): SessionStatusPatch {
  return {
    status: null,
    hasUnread: false,
  };
}

function readRoleResidentKey() {
  if (typeof window === "undefined") {
    return "";
  }
  const params = new URLSearchParams(window.location.search);
  return (params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey") ?? "")
    .trim()
    .toLowerCase();
}

function normalizedRoleKey(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase().replace(/[^a-z0-9_-]/g, "") : "";
}

function sessionBoundRoleKey(state: Record<string, unknown>) {
  const activeRole = getRecord(state.activeRole);
  return (
    normalizedRoleKey(state.roleResidentKey) ||
    normalizedRoleKey(state.roleContextKey) ||
    normalizedRoleKey(state.agent_profile) ||
    normalizedRoleKey(activeRole?.key)
  );
}

const BUYER_WORKBENCH_ROLE_KEYS = new Set([
  "purchase_user",
  "buyer",
  "purchaser",
  "purchase_staff",
  "entrust_purchaser",
  "entrust_purchase_user",
  "purchase_manager",
  "purchase_approver",
  "purchase_supervisor",
  "procurement_manager",
  "entrust_purchase_manager",
]);

export default function SessionPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params.id;
  const events = useEventStore((state) => state.events);
  const lastSeq = useEventStore((state) => state.lastSeq);
  const addEvent = useEventStore((state) => state.addEvent);
  const getCachedEvents = useEventStore((state) => state.getCachedEvents);
  const setSessionEvents = useEventStore((state) => state.setSessionEvents);
  const [status, setStatus] = useState("connecting");
  const [hydrated, setHydrated] = useState(false);
  const [sessionState, setSessionState] = useState<Record<string, unknown>>({});
  const [visibleEventStartSeq, setVisibleEventStartSeq] = useState<number | null>(null);
  const attempts = useRef(0);
  const lastSeqRef = useRef(0);
  const syncSessionStatus = useSessionStore((state) => state.syncSessionStatus);
  const addSession = useSessionStore((state) => state.addSession);

  useEffect(() => {
    lastSeqRef.current = lastSeq;
  }, [lastSeq]);

  useEffect(() => {
    syncSessionStatus(sessionId, deriveSessionStatusPatch());
  }, [sessionId, syncSessionStatus]);

  useEffect(() => {
    // 水合过程合并三类来源：本地缓存用于即时显示，持久化事件保证准确性，
    // 旧版状态派生事件用于兼容历史会话。
    let cancelled = false;
    const cachedEvents = getCachedEvents(sessionId);
    const routeRoleResidentKey = readRoleResidentKey();
    setVisibleEventStartSeq(null);
    lastSeqRef.current = cachedEvents.reduce(
      (max, event) => Math.max(max, event.seq > 0 ? event.seq : 0),
      0,
    );
    setHydrated(false);
    setSessionState({});
    setStatus(cachedEvents.length > 0 ? "connecting" : "loading");
    setSessionEvents(sessionId, cachedEvents);
    async function hydrateSession() {
      let session = await getSession(sessionId);
      if (routeRoleResidentKey) {
        const state = session.state;
        const currentRole = sessionBoundRoleKey(state);
        if (currentRole && currentRole !== routeRoleResidentKey) {
          throw new Error("当前会话已绑定到其他角色，不能用新的角色入口继续复用。");
        }
        if (!currentRole) {
          session = await updateSessionActiveRole(session.session_id, {
            activeRoleKey: routeRoleResidentKey,
          });
        }
      }
      const persistedEvents = await getEventSnapshot(session.session_id);
      return { session, persistedEvents };
    }
    hydrateSession()
      .then((result) => {
        if (cancelled) {
          return;
        }
        if (result === null) {
          return;
        }
        const { session, persistedEvents } = result;
        setSessionState(session.state);
        const snapshotEvents = buildSnapshotEvents(session.session_id, session.state);
        setVisibleEventStartSeq(null);
        const sessionKind = typeof session.state.sessionKind === "string" ? session.state.sessionKind : "";
        const hasRoleContext = typeof session.state.roleContextKey === "string" && session.state.roleContextKey.trim();
        const isTodoConversation =
          sessionKind.endsWith("_resident") ||
          (typeof session.state.roleResidentKey === "string" && session.state.roleResidentKey.trim() && !hasRoleContext);
        const isSupplierOrderConversation =
          sessionKind === "buyer_supplier_order" ||
          sessionKind === "supplier_order_followup";
        addSession({
          sessionId: session.session_id,
          title: session.title ?? "会话",
          roleResidentKey:
            typeof session.state.roleResidentKey === "string"
              ? session.state.roleResidentKey
              : typeof session.state.roleContextKey === "string"
                ? session.state.roleContextKey
              : null,
          conversationKind: isTodoConversation ? "todo" : isSupplierOrderConversation ? "supplier_order" : "chat",
          hasUnread: false,
          updatedAt: sessionSummaryUpdatedAt(session),
        });
        for (const linkedSession of supplierOrderSessionsFromState(session.state)) {
          addSession({
            ...linkedSession,
            hasUnread: linkedSession.sessionId === session.session_id ? false : linkedSession.hasUnread,
            activate: false,
          });
        }
        for (const event of persistedEvents) {
          const linkedSession = supplierOrderSessionFromEvent(event);
          if (!linkedSession) {
            continue;
          }
          addSession({
            ...linkedSession,
            hasUnread: linkedSession.sessionId === session.session_id ? false : linkedSession.hasUnread,
            activate: false,
          });
        }
        setSessionEvents(session.session_id, persistedEvents.length > 0 ? persistedEvents : snapshotEvents);
        setStatus("connecting");
        setHydrated(true);
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setStatus(
            routeRoleResidentKey
              ? error instanceof Error
                ? `${error.message}。请从角色工作台重新选择待办或新建长期会话。`
                : "会话加载失败，请从角色工作台重新选择待办或新建长期会话。"
              : error instanceof Error
                ? error.message
                : "snapshot load failed",
          );
          setHydrated(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [addSession, getCachedEvents, sessionId, setSessionEvents]);

  useEffect(() => {
    let closed = false;
    let abortController: AbortController | null = null;
    let retryTimer: number | null = null;

    if (!hydrated) {
      return;
    }

    function connect(currentLastSeq: number) {
      setStatus("connecting");
      abortController = new AbortController();
      void streamSessionEvents(sessionId, {
        lastSeq: currentLastSeq,
        signal: abortController.signal,
        onOpen: () => setStatus("connected"),
        onEvent: (event) => {
          attempts.current = 0;
          const linkedSession = supplierOrderSessionFromEvent(event);
          if (linkedSession) {
            addSession({
              ...linkedSession,
              hasUnread: linkedSession.sessionId === sessionId ? false : linkedSession.hasUnread,
              activate: false,
            });
          }
          addEvent(event);
          setSessionState((current) => mergeSessionStateFromEvent(current, event));
        },
      }).catch((error: unknown) => {
        if (closed || abortController?.signal.aborted) {
          return;
        }
        if (attempts.current >= 3) {
          setStatus(error instanceof Error ? error.message : "disconnected");
          return;
        }
        attempts.current += 1;
        const delay = Math.min(1000 * 2 ** attempts.current, 8000);
        retryTimer = window.setTimeout(() => connect(lastSeqRef.current), delay);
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
  }, [addEvent, addSession, hydrated, sessionId]);

  const visibleEvents = useMemo(() => {
    if (visibleEventStartSeq === null) {
      return events;
    }
    return events.filter((event) => event.seq > visibleEventStartSeq);
  }, [events, visibleEventStartSeq]);
  const shouldOpenPurchaseWorkbench = useMemo(() => {
    const sessionKind = typeof sessionState.sessionKind === "string" ? sessionState.sessionKind : "";
    const roleResidentKey =
      typeof sessionState.roleResidentKey === "string"
        ? sessionState.roleResidentKey
        : typeof sessionState.roleContextKey === "string"
          ? sessionState.roleContextKey
          : "";
    return (
      sessionKind.endsWith("_resident") &&
      BUYER_WORKBENCH_ROLE_KEYS.has(roleResidentKey)
    );
  }, [sessionState]);

  return (
    <div className="codex-workbench session-workbench chat-only">
      <SessionConversation
        sessionId={sessionId}
        events={visibleEvents}
        connectionStatus={status}
        sessionState={sessionState}
        defaultOpenPurchaseWorkbench={shouldOpenPurchaseWorkbench}
      />
    </div>
  );
}

import type { StandardEvent } from "@/lib/api";

export type LinkedSupplierOrderSession = {
  sessionId: string;
  title: string;
  roleResidentKey: string;
  conversationKind: "supplier_order";
  hasUnread: boolean;
  updatedAt: string | null;
};

type MergeSessionStateOptions = {
  proactiveMode?: "roleProfile" | "patch";
};

export function getRecordList(value: unknown): Record<string, unknown>[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
}

export function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

export function eventFromState(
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

export function buildSnapshotEvents(sessionId: string, state: Record<string, unknown>): StandardEvent[] {
  let seq = -10_000;
  const events: StandardEvent[] = [];
  for (const message of getRecordList(state.messages)) {
    const role = message.role === "user" ? "user" : "assistant";
    events.push(eventFromState(`message.${role}.created`, seq++, sessionId, message));
  }
  const workflow = getRecord(state.procurement_workflow);
  if (!workflow) {
    return events;
  }
  if (state.status === "procurement_waiting_receive_site" && getRecord(workflow.receiveSiteSelection)) {
    events.push(
      eventFromState(
        "workflow.procurement.receive_site_required",
        seq++,
        sessionId,
        getRecord(workflow.receiveSiteSelection) ?? {},
      ),
    );
  }
  if (state.status === "procurement_waiting_supplier" && getRecord(workflow.supplierInquiry)) {
    events.push(
      eventFromState(
        "workflow.procurement.supplier_inquiry_sent",
        seq++,
        sessionId,
        getRecord(workflow.supplierInquiry) ?? {},
      ),
    );
  }
  return events;
}

function snapshotMergeKey(event: StandardEvent) {
  const id = getString(event.payload.id);
  return id ? `${event.type}:${id}` : `${event.type}:${event.seq}`;
}

export function mergePersistedAndSnapshotEvents(
  persistedEvents: StandardEvent[],
  snapshotEvents: StandardEvent[],
): StandardEvent[] {
  if (snapshotEvents.length === 0) {
    return persistedEvents;
  }
  const persistedKeys = new Set(persistedEvents.map(snapshotMergeKey));
  const missingSnapshotEvents = snapshotEvents.filter((event) => !persistedKeys.has(snapshotMergeKey(event)));
  return [...missingSnapshotEvents, ...persistedEvents].sort((left, right) => left.seq - right.seq);
}

export function mergeSessionStateFromEvent(
  current: Record<string, unknown>,
  event: StandardEvent,
  _options: MergeSessionStateOptions = {},
) {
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
  if (event.type === "session.active_role.updated") {
    return {
      ...current,
      ...payload,
    };
  }
  if (event.type === "workflow.role.proactive_message_created") {
    const notification = getRecord(payload.notification);
    const currentNotifications = getRecordList(current.role_notifications);
    const nextNotifications =
      notification && typeof notification.id === "string"
        ? [
            notification,
            ...currentNotifications.filter((item) => item.id !== notification.id),
          ]
        : currentNotifications;
    const roleProfile = getRecord(payload.roleProfile);
    if (!roleProfile || typeof roleProfile.key !== "string") {
      return notification ? { ...current, role_notifications: nextNotifications } : current;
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
      role_notifications: nextNotifications,
    };
  }
  return current;
}

export function supplierOrderSessionFromEvent(event: StandardEvent): LinkedSupplierOrderSession | null {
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
    conversationKind: "supplier_order",
    hasUnread: session.hasUnread !== false,
    updatedAt: getString(session.updatedAt),
  };
}

export function supplierOrderSessionsFromState(state: Record<string, unknown>): LinkedSupplierOrderSession[] {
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

export function queueRecordFingerprint(records: Record<string, unknown>[], keys: string[]) {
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

function approvalStateKeyFromEventType(type: string) {
  if (type.startsWith("workflow.procurement.purchase_approval.")) {
    return "purchase_manager_approval";
  }
  if (type.startsWith("workflow.procurement.design_order_transfer.")) {
    return "design_order_transfer";
  }
  return "";
}

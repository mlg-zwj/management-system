"use client";

import { ChevronDown, RefreshCw, Search, X } from "lucide-react";
import type { FormEvent } from "react";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  listProcurementTraces,
  markProcurementTracesRead,
} from "@/modules/procurement/trace/api";
import type { ProcurementTrace, ProcurementTraceEvent } from "@/lib/api";
import { notifyRoleAttentionChangedSafely } from "@/platform/roleAttention";

import { normalizeProcurementTraceRoleKey } from "./access";
import { PROCUREMENT_TRACE_ATTENTION_SOURCE_ID } from "./sourceIds";

const TRACE_KEY_SEPARATOR = "\u001f";

type TraceMoldGroup = {
  key: string;
  moldNo: string;
  orderCount: number;
  unreadCount: number;
  latestStatus: string;
  hasBlocker: boolean;
  traces: ProcurementTrace[];
};

export function ProcurementTraceCard({
  enabled,
  query,
  roleKey,
  showSearch = true,
}: {
  enabled: boolean;
  query?: string;
  roleKey: string | null | undefined;
  showSearch?: boolean;
}) {
  const normalizedRoleKey = useMemo(() => normalizeProcurementTraceRoleKey(roleKey), [roleKey]);
  const usesExternalQuery = query !== undefined;
  const [traces, setTraces] = useState<ProcurementTrace[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [queryDraft, setQueryDraft] = useState("");
  const [internalTraceQuery, setInternalTraceQuery] = useState("");
  const traceQuery = usesExternalQuery ? (query ?? "").trim() : internalTraceQuery;
  const traceGroups = useMemo(() => groupTracesByMold(traces), [traces]);
  const groupKeySignature = useMemo(
    () => traceGroups.map((group) => group.key).join(TRACE_KEY_SEPARATOR),
    [traceGroups],
  );
  const traceKeySignature = useMemo(
    () => traces.map((trace) => trace.trace_key).join(TRACE_KEY_SEPARATOR),
    [traces],
  );
  const firstGroupKey = traceGroups[0]?.key || "";
  const firstTraceKey = traceGroups[0]?.traces[0]?.trace_key || "";
  const [openMoldKeys, setOpenMoldKeys] = useState<Set<string>>(() => new Set());
  const [openTraceKeys, setOpenTraceKeys] = useState<Set<string>>(() => new Set());

  const markLoadedTracesRead = useCallback(
    async (rows: ProcurementTrace[]) => {
      if (!normalizedRoleKey || traceQuery || !hasUnreadTrace(rows)) {
        return;
      }
      try {
        const receipt = await markProcurementTracesRead({ role_key: normalizedRoleKey });
        if (receipt.cleared_count <= 0) {
          return;
        }
        setTraces((current) => clearTraceUnreadForRole(current, normalizedRoleKey));
        notifyRoleAttentionChangedSafely({
          roleKey: normalizedRoleKey,
          sourceId: PROCUREMENT_TRACE_ATTENTION_SOURCE_ID,
        });
      } catch {
        // 已读同步失败不影响流程追踪查看，下一次刷新会重试。
      }
    },
    [normalizedRoleKey, traceQuery],
  );

  const refresh = useCallback(async () => {
    if (!enabled) {
      return;
    }
    setLoading(true);
    setError("");
    try {
      const rows = await listProcurementTraces({
        q: traceQuery || null,
        role_key: normalizedRoleKey || null,
        limit: traceQuery ? 20 : 6,
      });
      setTraces(rows);
      void markLoadedTracesRead(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "流程追踪加载失败");
      setTraces([]);
    } finally {
      setLoading(false);
    }
  }, [enabled, markLoadedTracesRead, normalizedRoleKey, traceQuery]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const availableMoldKeys = splitTraceSignature(groupKeySignature);
    const availableTraceKeys = splitTraceSignature(traceKeySignature);

    if (availableMoldKeys.length === 0) {
      setOpenMoldKeys(new Set());
      setOpenTraceKeys(new Set());
      return;
    }

    setOpenMoldKeys((current) =>
      retainOpenKeys(current, availableMoldKeys, firstGroupKey ? [firstGroupKey] : []),
    );
    setOpenTraceKeys((current) =>
      retainOpenKeys(current, availableTraceKeys, firstTraceKey ? [firstTraceKey] : []),
    );
  }, [firstGroupKey, firstTraceKey, groupKeySignature, traceKeySignature]);

  const submitSearch = useCallback(
    (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      setInternalTraceQuery(queryDraft.trim());
    },
    [queryDraft],
  );

  const clearSearch = useCallback(() => {
    setQueryDraft("");
    setInternalTraceQuery("");
  }, []);

  const toggleMold = useCallback((key: string) => {
    setOpenMoldKeys((current) => toggleOpenKey(current, key));
  }, []);

  const toggleTrace = useCallback((key: string) => {
    setOpenTraceKeys((current) => toggleOpenKey(current, key));
  }, []);

  if (!enabled) {
    return null;
  }

  return (
    <section className="procurement-trace-card" aria-label="采购流程追踪">
      <div className="procurement-trace-card-head">
        <div>
          <strong>订单流程追踪</strong>
          <span>{traceSummary(traces, loading, error)}</span>
        </div>
        <button
          className="procurement-trace-refresh"
          disabled={loading}
          title="刷新流程追踪"
          type="button"
          onClick={refresh}
        >
          <RefreshCw size={15} />
        </button>
      </div>

      {showSearch ? (
        <form className="procurement-trace-search" role="search" onSubmit={submitSearch}>
          <input
            aria-label="搜索流程追踪"
            placeholder="设计单 / 模号 / 采购申请 / 订单 / 零件"
            value={queryDraft}
            onChange={(event) => setQueryDraft(event.target.value)}
          />
          {traceQuery ? (
            <button
              aria-label="清除流程追踪搜索"
              title="清除搜索"
              type="button"
              onClick={clearSearch}
            >
              <X size={15} />
            </button>
          ) : null}
          <button
            aria-label="搜索流程追踪"
            disabled={loading}
            title="搜索流程追踪"
            type="submit"
          >
            <Search size={15} />
          </button>
        </form>
      ) : null}

      {error ? <p className="procurement-trace-error">{error}</p> : null}
      {!error && traces.length === 0 ? (
        <p className="procurement-trace-empty">
          {loading ? "正在加载流程追踪" : traceQuery ? "未找到匹配流程" : "暂无流程追踪"}
        </p>
      ) : null}

      {traceGroups.length > 0 ? (
        <div className="procurement-trace-groups">
          {traceGroups.map((group) => (
            <TraceMoldGroupSection
              key={group.key}
              group={group}
              openMoldKeys={openMoldKeys}
              openTraceKeys={openTraceKeys}
              onToggleMold={toggleMold}
              onToggleTrace={toggleTrace}
            />
          ))}
        </div>
      ) : null}
    </section>
  );
}

function TraceMoldGroupSection({
  group,
  openMoldKeys,
  openTraceKeys,
  onToggleMold,
  onToggleTrace,
}: {
  group: TraceMoldGroup;
  openMoldKeys: Set<string>;
  openTraceKeys: Set<string>;
  onToggleMold: (key: string) => void;
  onToggleTrace: (key: string) => void;
}) {
  const isOpen = openMoldKeys.has(group.key);
  const groupDetailId = traceDomId("mold", group.key);

  return (
    <article className="procurement-trace-mold" data-open={isOpen}>
      <button
        aria-controls={groupDetailId}
        aria-expanded={isOpen}
        className="procurement-trace-mold-head"
        type="button"
        onClick={() => onToggleMold(group.key)}
      >
        <ChevronDown className="procurement-trace-chevron" size={17} />
        <div className="procurement-trace-mold-title">
          <span>模号</span>
          <strong>{group.moldNo}</strong>
        </div>
        <div className="procurement-trace-mold-meta">
          <span>{group.orderCount} 个订单</span>
          <span>{group.unreadCount > 0 ? `${group.unreadCount} 条新进度` : group.latestStatus}</span>
        </div>
        {group.hasBlocker ? <span className="procurement-trace-blocked">有阻塞</span> : null}
      </button>
      {isOpen ? (
        <div className="procurement-trace-orders" id={groupDetailId}>
          {group.traces.map((trace) => (
            <TraceOrderRow
              key={trace.trace_key}
              isOpen={openTraceKeys.has(trace.trace_key)}
              trace={trace}
              onToggle={() => onToggleTrace(trace.trace_key)}
            />
          ))}
        </div>
      ) : null}
    </article>
  );
}

function TraceOrderRow({
  isOpen,
  onToggle,
  trace,
}: {
  isOpen: boolean;
  onToggle: () => void;
  trace: ProcurementTrace;
}) {
  const displayState = traceDisplayState(trace);
  const orderTitle = traceOrderTitle(trace);
  const orderType = traceOrderType(trace);
  const secondaryText = traceOrderSecondaryText(trace);
  const detailId = traceDomId("order", trace.trace_key);

  return (
    <article className="procurement-trace-order" data-open={isOpen} data-unread={trace.unread_count > 0}>
      <button
        aria-controls={detailId}
        aria-expanded={isOpen}
        className="procurement-trace-order-head"
        type="button"
        onClick={onToggle}
      >
        <ChevronDown className="procurement-trace-chevron" size={16} />
        <div className="procurement-trace-order-title">
          <span>{orderType}</span>
          <strong>{orderTitle}</strong>
          {secondaryText ? <small>{secondaryText}</small> : null}
        </div>
        <div className="procurement-trace-order-status" data-kind={displayState.actionKind}>
          <span>{displayState.statusLabel}</span>
          <strong>{displayState.actionText}</strong>
        </div>
        {trace.unread_count > 0 ? (
          <span className="procurement-trace-unread">{trace.unread_count} 条新进度</span>
        ) : null}
      </button>
      {isOpen ? (
        <div className="procurement-trace-order-detail" id={detailId}>
          <TraceOrderDetail trace={trace} />
        </div>
      ) : null}
    </article>
  );
}

function TraceOrderDetail({ trace }: { trace: ProcurementTrace }) {
  const displayState = traceDisplayState(trace);
  const identifiers = traceIdentifierItems(trace);
  const timelineItems = traceDetailTimelineItems(trace.events);

  return (
    <>
      <div className="procurement-trace-detail-head">
        <span>订单明细</span>
        <div className="procurement-trace-next-action" data-kind={displayState.actionKind}>
          <span>{displayState.actionLabel}</span>
          <strong>{displayState.actionText}</strong>
        </div>
      </div>
      {identifiers.length > 0 ? (
        <dl className="procurement-trace-detail-grid">
          {identifiers.map((item) => (
            <div key={item.key}>
              <dt>{item.label}</dt>
              <dd>{item.value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="procurement-trace-detail-empty">暂无订单明细</p>
      )}
      <div className="procurement-trace-history">
        <span>最近记录</span>
        {timelineItems.length > 0 ? (
          <ol className="procurement-trace-steps">
            {timelineItems.map((event) => (
              <li key={event.id} data-system={event.isSystemRecord}>
                <span>{event.label}</span>
                <div>
                  {event.actionText ? <small>{event.actionText}</small> : null}
                  <time dateTime={event.occurredAt}>{formatTraceTime(event.occurredAt)}</time>
                </div>
              </li>
            ))}
          </ol>
        ) : (
          <p className="procurement-trace-detail-empty">暂无进度记录</p>
        )}
      </div>
    </>
  );
}

function groupTracesByMold(traces: ProcurementTrace[]): TraceMoldGroup[] {
  const groups = new Map<string, TraceMoldGroup>();

  for (const trace of traces) {
    const moldValue = textValue(trace.identifiers.moldNo) || traceEventMoldNo(trace);
    const groupKey = moldValue ? `mold:${moldValue}` : "mold:__unassigned__";
    const group = groups.get(groupKey) || {
      key: groupKey,
      moldNo: moldValue || "未关联模号",
      orderCount: 0,
      unreadCount: 0,
      latestStatus: "",
      hasBlocker: false,
      traces: [],
    };
    const displayState = traceDisplayState(trace);
    group.traces.push(trace);
    group.orderCount = uniqueOrderCount(group.traces);
    group.unreadCount += Math.max(trace.unread_count || 0, 0);
    group.latestStatus ||= displayState.statusLabel;
    group.hasBlocker ||= displayState.actionKind === "blocker";
    groups.set(groupKey, group);
  }

  return Array.from(groups.values());
}

function traceEventMoldNo(trace: ProcurementTrace) {
  for (const event of [...trace.events].reverse()) {
    const moldNo = textValue(event.mold_no);
    if (moldNo) {
      return moldNo;
    }
  }
  return null;
}

function uniqueOrderCount(traces: ProcurementTrace[]) {
  const keys = new Set<string>();
  for (const trace of traces) {
    keys.add(traceOrderKey(trace));
  }
  return keys.size;
}

function traceOrderKey(trace: ProcurementTrace) {
  return (
    textValue(trace.identifiers.orderNo) ||
    textValue(trace.identifiers.requestNo) ||
    trace.trace_key
  );
}

function traceOrderType(trace: ProcurementTrace) {
  if (textValue(trace.identifiers.orderNo)) return "订单";
  if (textValue(trace.identifiers.requestNo)) return "采购申请";
  return "流程单据";
}

function traceOrderTitle(trace: ProcurementTrace) {
  return traceOrderKey(trace);
}

function traceOrderSecondaryText(trace: ProcurementTrace) {
  const items = [
    textValue(trace.identifiers.partNo) ? `零件 ${textValue(trace.identifiers.partNo)}` : null,
    textValue(trace.identifiers.requestNo) && textValue(trace.identifiers.orderNo)
      ? `申请 ${textValue(trace.identifiers.requestNo)}`
      : null,
    textValue(trace.identifiers.designOrderId)
      ? `设计 ${textValue(trace.identifiers.designOrderId)}`
      : null,
  ].filter(Boolean);
  return items.join(" / ");
}

function splitTraceSignature(value: string) {
  return value ? value.split(TRACE_KEY_SEPARATOR).filter(Boolean) : [];
}

function retainOpenKeys(current: Set<string>, availableKeys: string[], fallbackKeys: string[]) {
  const available = new Set(availableKeys);
  const retained = Array.from(current).filter((key) => available.has(key));
  return new Set(retained.length > 0 ? retained : fallbackKeys);
}

function toggleOpenKey(current: Set<string>, key: string) {
  const next = new Set(current);
  if (next.has(key)) {
    next.delete(key);
  } else {
    next.add(key);
  }
  return next;
}

function traceDomId(prefix: string, key: string) {
  return `procurement-trace-${prefix}-${key.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
}

function traceDetailTimelineItems(events: ProcurementTraceEvent[]) {
  const seen = new Set<string>();
  const rows: Array<{
    id: string;
    label: string;
    actionText: string | null;
    occurredAt: string;
    isSystemRecord: boolean;
  }> = [];

  for (const event of [...events].reverse()) {
    const label = textValue(event.status_label);
    if (!label) {
      continue;
    }
    const key = `${event.stage}:${label}:${event.occurred_at}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    rows.push({
      id: event.id,
      label,
      actionText: textValue(event.blocker) || textValue(event.next_action),
      occurredAt: event.occurred_at,
      isSystemRecord: isSystemSyncEvent(event),
    });
    if (rows.length >= 5) {
      break;
    }
  }

  return rows;
}

function traceDisplayState(trace: ProcurementTrace) {
  const currentEvent = currentTraceEvent(trace.events);
  const statusLabel =
    textValue(currentEvent?.status_label) || textValue(trace.current_status_label) || "状态已更新";
  const blocker = textValue(currentEvent?.blocker) || textValue(trace.blocker);
  const nextAction =
    blocker ||
    textValue(currentEvent?.next_action) ||
    textValue(trace.next_action) ||
    roleLabel(currentEvent?.responsible_role || trace.responsible_role);
  return {
    statusLabel,
    actionKind: blocker ? "blocker" : "next",
    actionLabel: blocker ? "阻塞原因" : "下一步",
    actionText: nextAction,
  };
}

function currentTraceEvent(events: ProcurementTraceEvent[]) {
  for (const event of [...events].reverse()) {
    if (!isSystemSyncEvent(event)) {
      return event;
    }
  }
  return events.at(-1) || null;
}

function traceIdentifierItems(trace: ProcurementTrace) {
  return [
    { key: "design", label: "设计", value: textValue(trace.identifiers.designOrderId) },
    { key: "mold", label: "模号", value: textValue(trace.identifiers.moldNo) },
    { key: "part", label: "零件", value: textValue(trace.identifiers.partNo) },
    { key: "request", label: "申请", value: textValue(trace.identifiers.requestNo) },
    { key: "order", label: "订单", value: textValue(trace.identifiers.orderNo) },
  ].filter((item): item is { key: string; label: string; value: string } => Boolean(item.value));
}

function isSystemSyncEvent(event: ProcurementTraceEvent) {
  return (
    event.stage === "erp_callback_pending" ||
    event.stage === "erp_callback_retry" ||
    event.stage === "erp_callback_sent"
  );
}

function textValue(value: string | null | undefined) {
  const text = String(value || "").trim();
  return text || null;
}

function traceSummary(traces: ProcurementTrace[], loading: boolean, error: string) {
  if (loading) return "正在同步";
  if (error) return "同步失败";
  const unread = traces.reduce((sum, item) => sum + Math.max(item.unread_count || 0, 0), 0);
  if (unread > 0) return `${unread} 条相关新事件`;
  return traces.length > 0 ? `${traces.length} 条流程` : "按模号、申请号、订单号关联";
}

function hasUnreadTrace(traces: ProcurementTrace[]) {
  return traces.some((trace) => Math.max(trace.unread_count || 0, 0) > 0);
}

function clearTraceUnreadForRole(traces: ProcurementTrace[], roleKey: string) {
  return traces.map((trace) => ({
    ...trace,
    unread_count: 0,
    events: trace.events.map((event) => ({
      ...event,
      unread_roles: event.unread_roles.filter(
        (item) => normalizeProcurementTraceRoleKey(item) !== roleKey,
      ),
    })),
  }));
}

function formatTraceTime(value: string) {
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

function roleLabel(roleKey: string | null | undefined) {
  const normalized = normalizeProcurementTraceRoleKey(roleKey);
  if (normalized === "purchase_user") return "采购人员处理";
  if (normalized === "supplier") return "供应商处理";
  if (normalized === "warehouse_user") return "仓库处理";
  if (normalized === "design_user") return "设计人员处理";
  return "等待下一步";
}

"use client";

import { Activity, RefreshCw, Search, X } from "lucide-react";
import type { FormEvent } from "react";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  listProcurementTraces,
  markProcurementTracesRead,
} from "@/modules/procurement/trace/api";
import type { ProcurementTrace } from "@/lib/api";
import { notifyRoleAttentionChangedSafely } from "@/platform/roleAttention";

import { normalizeProcurementTraceRoleKey } from "./access";
import { PROCUREMENT_TRACE_ATTENTION_SOURCE_ID } from "./sourceIds";

export function ProcurementTraceCard({
  enabled,
  roleKey,
}: {
  enabled: boolean;
  roleKey: string | null | undefined;
}) {
  const normalizedRoleKey = useMemo(() => normalizeProcurementTraceRoleKey(roleKey), [roleKey]);
  const [traces, setTraces] = useState<ProcurementTrace[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [queryDraft, setQueryDraft] = useState("");
  const [traceQuery, setTraceQuery] = useState("");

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

  const submitSearch = useCallback(
    (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      setTraceQuery(queryDraft.trim());
    },
    [queryDraft],
  );

  const clearSearch = useCallback(() => {
    setQueryDraft("");
    setTraceQuery("");
  }, []);

  if (!enabled) {
    return null;
  }

  return (
    <section className="procurement-trace-card" aria-label="采购流程追踪">
      <div className="procurement-trace-card-head">
        <div>
          <strong>流程追踪</strong>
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

      {error ? <p className="procurement-trace-error">{error}</p> : null}
      {!error && traces.length === 0 ? (
        <p className="procurement-trace-empty">
          {loading ? "正在加载流程追踪" : traceQuery ? "未找到匹配流程" : "暂无流程追踪"}
        </p>
      ) : null}

      {traces.length > 0 ? (
        <div className="procurement-trace-list">
          {traces.map((trace) => (
            <TraceRow key={trace.trace_key} trace={trace} />
          ))}
        </div>
      ) : null}
    </section>
  );
}

function TraceRow({ trace }: { trace: ProcurementTrace }) {
  const latestEvents = trace.events.slice(-4);
  return (
    <article className="procurement-trace-row" data-unread={trace.unread_count > 0}>
      <div className="procurement-trace-row-main">
        <Activity size={16} />
        <div>
          <strong>{trace.current_status_label}</strong>
          <span>{trace.next_action || trace.blocker || roleLabel(trace.responsible_role)}</span>
        </div>
      </div>
      <div className="procurement-trace-identifiers">
        {identifierText("设计", trace.identifiers.designOrderId)}
        {identifierText("模号", trace.identifiers.moldNo)}
        {identifierText("零件", trace.identifiers.partNo)}
        {identifierText("申请", trace.identifiers.requestNo)}
        {identifierText("订单", trace.identifiers.orderNo)}
      </div>
      <ol className="procurement-trace-steps">
        {latestEvents.map((event) => (
          <li key={event.id}>
            <span>{event.status_label}</span>
            <time dateTime={event.occurred_at}>{formatTraceTime(event.occurred_at)}</time>
          </li>
        ))}
      </ol>
    </article>
  );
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

function identifierText(label: string, value: string | null | undefined) {
  if (!value) return null;
  return (
    <span key={`${label}:${value}`}>
      {label} {value}
    </span>
  );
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

"use client";

import { Activity, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { listProcurementTraces, type ProcurementTrace } from "@/lib/api";
import { isProcurementTraceRole, normalizeProcurementTraceRoleKey } from "./access";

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

  const refresh = useCallback(async () => {
    if (!enabled) {
      return;
    }
    setLoading(true);
    setError("");
    try {
      const rows = await listProcurementTraces({
        role_key: normalizedRoleKey || null,
        limit: 6,
      });
      setTraces(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "流程追踪加载失败");
      setTraces([]);
    } finally {
      setLoading(false);
    }
  }, [enabled, normalizedRoleKey]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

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

      {error ? <p className="procurement-trace-error">{error}</p> : null}
      {!error && traces.length === 0 ? (
        <p className="procurement-trace-empty">{loading ? "正在加载流程追踪" : "暂无流程追踪"}</p>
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

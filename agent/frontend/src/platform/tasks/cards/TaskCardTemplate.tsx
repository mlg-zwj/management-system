"use client";

import { RefreshCw } from "lucide-react";
import type { ReactNode } from "react";

import type { AgentTask } from "@/lib/api";

import {
  TASK_STATUS_LABELS,
  formatTaskDateTime,
  taskAssigneeLabel,
  taskSourceLabel,
  taskStageLabel,
} from "./taskCardData";

export type TaskCardBadge = {
  label: string;
  tone?: "neutral" | "accent" | "success" | "warning" | "danger";
};

export type TaskCardMetaItem = {
  label: string;
  value: ReactNode;
};

export type TaskCardDetailColumn<Row extends Record<string, unknown>> = {
  key: string;
  label: string;
  render: (row: Row, index: number) => ReactNode;
};

export function TaskCardFrame({
  task,
  eyebrow,
  title,
  summary,
  badges,
  meta,
  children,
  footer,
  onRefresh,
}: {
  task: AgentTask;
  eyebrow?: ReactNode;
  title: ReactNode;
  summary?: ReactNode;
  badges?: TaskCardBadge[];
  meta?: TaskCardMetaItem[];
  children?: ReactNode;
  footer?: ReactNode;
  onRefresh?: () => void | Promise<void>;
}) {
  const updatedAt = formatTaskDateTime(task.updated_at);

  return (
    <article className="task-card-frame task-card-template" data-status={task.status}>
      <div className="task-card-template-main">
        <div className="task-card-template-title-row">
          <span className="order-center-status-pill" data-status={task.status}>
            {TASK_STATUS_LABELS[task.status]}
          </span>
          {badges?.map((badge) => (
            <span className="order-center-stage-pill" data-tone={badge.tone ?? "neutral"} key={badge.label}>
              {badge.label}
            </span>
          ))}
        </div>
        {eyebrow ? <div className="task-card-template-eyebrow">{eyebrow}</div> : null}
        <h2>{title}</h2>
        {summary ? <p>{summary}</p> : null}
        {meta && meta.length > 0 ? (
          <dl className="task-card-template-meta">
            {meta.map((item) => (
              <div key={item.label}>
                <dt>{item.label}</dt>
                <dd>{item.value || "-"}</dd>
              </div>
            ))}
          </dl>
        ) : null}
        {children ? <div className="task-card-template-body">{children}</div> : null}
        {footer ? <div className="task-card-template-footer">{footer}</div> : null}
      </div>
      <div className="task-card-template-side">
        <span>{updatedAt}</span>
        {onRefresh ? (
          <button
            type="button"
            className="order-center-icon-button"
            aria-label="刷新待办任务"
            title="刷新待办任务"
            onClick={() => {
              void onRefresh();
            }}
          >
            <RefreshCw size={16} />
          </button>
        ) : null}
      </div>
    </article>
  );
}

export function TaskCardSection({
  title,
  summary,
  children,
}: {
  title: ReactNode;
  summary?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="task-card-template-section">
      <div className="task-card-template-section-header">
        <strong>{title}</strong>
        {summary ? <span>{summary}</span> : null}
      </div>
      {children}
    </section>
  );
}

export function TaskCardMetricStrip({ items }: { items: TaskCardMetaItem[] }) {
  if (items.length === 0) {
    return null;
  }
  return (
    <div className="task-card-template-metrics">
      {items.map((item) => (
        <div key={item.label}>
          <span>{item.label}</span>
          <strong>{item.value || "-"}</strong>
        </div>
      ))}
    </div>
  );
}

export function TaskCardDetailTable<Row extends Record<string, unknown>>({
  columns,
  rows,
  emptyText = "当前待办没有返回明细。",
  maxRows = 5,
}: {
  columns: Array<TaskCardDetailColumn<Row>>;
  rows: Row[];
  emptyText?: string;
  maxRows?: number;
}) {
  const visibleRows = rows.slice(0, maxRows);
  const overflowCount = Math.max(0, rows.length - visibleRows.length);

  return (
    <div className="task-card-template-table-wrap">
      <table className="task-card-template-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key}>{column.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {visibleRows.length > 0 ? (
            visibleRows.map((row, index) => (
              <tr key={`${String(row.id ?? row.key ?? index)}:${index}`}>
                {columns.map((column) => (
                  <td key={column.key}>{column.render(row, index)}</td>
                ))}
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan={columns.length}>{emptyText}</td>
            </tr>
          )}
        </tbody>
      </table>
      {overflowCount > 0 ? <div className="task-card-template-overflow">另有 {overflowCount} 条明细</div> : null}
    </div>
  );
}

export function GenericAgentTaskCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh?: () => void | Promise<void>;
}) {
  const stageLabel = taskStageLabel(task);
  const statusLabel = TASK_STATUS_LABELS[task.status];
  const badges = stageLabel && stageLabel !== statusLabel
    ? [{ label: stageLabel, tone: "neutral" as const }]
    : [];

  return (
    <TaskCardFrame
      task={task}
      title={task.title}
      summary={task.summary ?? stageLabel}
      badges={badges}
      meta={[
        { label: "任务角色", value: task.role_key },
        { label: "责任人", value: taskAssigneeLabel(task) },
        { label: "来源", value: taskSourceLabel(task) },
        { label: "截止", value: formatTaskDateTime(task.due_at) || "-" },
      ]}
      onRefresh={onRefresh}
    />
  );
}

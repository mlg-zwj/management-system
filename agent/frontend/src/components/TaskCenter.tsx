"use client";

import { AlertCircle, CheckCircle2, Clock3, ListChecks, RefreshCw } from "lucide-react";
import { Component, useCallback, useMemo, useState, type ReactNode } from "react";

import type { AgentTask, AgentTaskStatus } from "@/lib/api";
import { ensureDefaultTaskCardsRegistered } from "@/modules/taskCards/registerDefaultTaskCards";
import { GenericAgentTaskCard } from "@/platform/tasks/cards/TaskCardTemplate";
import { taskCardRegistry } from "@/platform/tasks/registry";
import { useTaskQueue } from "@/platform/tasks/useTaskQueue";

ensureDefaultTaskCardsRegistered();

type StatusFilter = AgentTaskStatus | "all";

const STATUS_FILTERS: Array<{ key: StatusFilter; label: string }> = [
  { key: "all", label: "全部" },
  { key: "pending", label: "待处理" },
  { key: "in_progress", label: "进行中" },
  { key: "waiting_external", label: "外部等待" },
  { key: "approved", label: "已通过" },
  { key: "rejected", label: "已拒绝" },
  { key: "done", label: "已完成" },
  { key: "cancelled", label: "已取消" },
];

const ACTIVE_STATUSES = new Set<AgentTaskStatus>(["pending", "in_progress", "waiting_external"]);

type TaskCardErrorBoundaryProps = {
  task: AgentTask;
  onRefresh: () => void | Promise<void>;
  children: ReactNode;
};

type TaskCardErrorBoundaryState = {
  hasError: boolean;
  taskId: string;
};

class TaskCardErrorBoundary extends Component<
  TaskCardErrorBoundaryProps,
  TaskCardErrorBoundaryState
> {
  state: TaskCardErrorBoundaryState = { hasError: false, taskId: this.props.task.id };

  static getDerivedStateFromError(): Partial<TaskCardErrorBoundaryState> {
    return { hasError: true };
  }

  static getDerivedStateFromProps(
    props: TaskCardErrorBoundaryProps,
    state: TaskCardErrorBoundaryState,
  ): Partial<TaskCardErrorBoundaryState> | null {
    return props.task.id === state.taskId ? null : { hasError: false, taskId: props.task.id };
  }

  render() {
    if (this.state.hasError) {
      return <GenericAgentTaskCard task={this.props.task} onRefresh={this.props.onRefresh} />;
    }
    return this.props.children;
  }
}

function TaskCenterCard({
  task,
  onRefresh,
}: {
  task: AgentTask;
  onRefresh: () => void | Promise<void>;
}) {
  const RegisteredRenderer = taskCardRegistry.getRenderer(task);

  if (RegisteredRenderer) {
    return (
      <TaskCardErrorBoundary task={task} onRefresh={onRefresh}>
        <RegisteredRenderer task={task} onRefresh={onRefresh} />
      </TaskCardErrorBoundary>
    );
  }

  return <GenericAgentTaskCard task={task} onRefresh={onRefresh} />;
}

export function TaskCenter() {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const requestStatus = statusFilter === "all" ? null : statusFilter;
  const { tasks, status, loading, emptyState, errorState, refresh } = useTaskQueue({
    status: requestStatus,
    limit: 100,
  });
  const refreshForTaskCards = useCallback(async () => {
    await refresh();
  }, [refresh]);

  const stats = useMemo(() => {
    const total = tasks.length;
    const active = tasks.filter((task) => ACTIVE_STATUSES.has(task.status)).length;
    const blocked = tasks.filter((task) => task.status === "waiting_external").length;
    const completed = tasks.filter((task) => task.status === "done").length;

    return { total, active, blocked, completed };
  }, [tasks]);

  return (
    <main className="task-center">
      <header className="task-center-header">
        <div>
          <span className="task-center-kicker">
            <ListChecks size={16} />
            TaskCenter
          </span>
          <h1>任务中心</h1>
        </div>
        <button
          type="button"
          className="task-center-refresh"
          disabled={loading}
          onClick={() => {
            void refresh();
          }}
        >
          <RefreshCw size={16} />
          <span>{loading ? "刷新中" : "刷新"}</span>
        </button>
      </header>

      <section className="task-center-toolbar" aria-label="任务筛选">
        <div className="task-center-tabs">
          {STATUS_FILTERS.map((item) => (
            <button
              type="button"
              key={item.key}
              data-active={statusFilter === item.key}
              onClick={() => {
                setStatusFilter(item.key);
              }}
            >
              {item.label}
            </button>
          ))}
        </div>
      </section>

      <section className="task-center-stats" aria-label="任务统计">
        <div>
          <Clock3 size={18} />
          <span>{stats.active}</span>
          <small>活跃</small>
        </div>
        <div>
          <AlertCircle size={18} />
          <span>{stats.blocked}</span>
          <small>等待</small>
        </div>
        <div>
          <CheckCircle2 size={18} />
          <span>{stats.completed}</span>
          <small>完成</small>
        </div>
        <div>
          <ListChecks size={18} />
          <span>{stats.total}</span>
          <small>总数</small>
        </div>
      </section>

      <section className="task-center-list" aria-live="polite">
        {status === "error" && errorState ? (
          <div className="task-center-state" data-kind="error">
            <AlertCircle size={20} />
            <strong>{errorState.title}</strong>
            <span>{errorState.message}</span>
          </div>
        ) : null}
        {status === "empty" && emptyState ? (
          <div className="task-center-state" data-kind="empty">
            <ListChecks size={20} />
            <strong>{emptyState.title}</strong>
            {emptyState.description ? <span>{emptyState.description}</span> : null}
          </div>
        ) : null}
        {tasks.map((task) => (
          <TaskCenterCard key={task.id} task={task} onRefresh={refreshForTaskCards} />
        ))}
      </section>
    </main>
  );
}

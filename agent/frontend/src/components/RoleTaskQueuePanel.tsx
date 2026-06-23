"use client";

import { AlertCircle, ClipboardList, Loader2, RefreshCw } from "lucide-react";
import { Component, useCallback, useEffect, useMemo, type ReactNode } from "react";

import type { AgentTask, AgentTaskStatus } from "@/lib/api";
import { ensureDefaultTaskCardsRegistered } from "@/modules/taskCards/registerDefaultTaskCards";
import { GenericAgentTaskCard } from "@/platform/tasks/cards/TaskCardTemplate";
import { taskCardRegistry } from "@/platform/tasks/registry";
import { useTaskQueue } from "@/platform/tasks/useTaskQueue";

ensureDefaultTaskCardsRegistered();

const ACTIVE_TASK_STATUSES = new Set<AgentTaskStatus>([
  "pending",
  "in_progress",
  "waiting_external",
]);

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

function RoleTaskCard({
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

export function RoleTaskQueuePanel({
  id,
  onLoadSuccess,
  roleKey,
}: {
  id?: string;
  onLoadSuccess?: () => void;
  roleKey: string | null | undefined;
}) {
  const { tasks, status, loading, emptyState, errorState, refresh } = useTaskQueue({
    role_key: roleKey || null,
    limit: 100,
  });
  const refreshForTaskCards = useCallback(async () => {
    await refresh();
  }, [refresh]);
  const summary = useMemo(() => summarizeActiveTasks(tasks), [tasks]);
  const showEmpty =
    !loading && !errorState && (status === "empty" || (status === "ready" && summary.total === 0));
  const showStats = summary.total > 0;

  useEffect(() => {
    if (!loading && !errorState && (status === "ready" || status === "empty")) {
      onLoadSuccess?.();
    }
  }, [errorState, loading, onLoadSuccess, status]);

  return (
    <section className="role-task-queue-panel" id={id} aria-label="当前待办任务">
      <header className="role-task-queue-head">
        <div>
          <strong>当前待办任务</strong>
          <span>
            {loading
              ? "正在读取"
              : summary.total > 0
                ? `${summary.total} 项需要处理`
                : "没有需要处理的任务卡"}
          </span>
        </div>
        <button
          className="workflow-secondary-button compact"
          disabled={loading}
          type="button"
          onClick={() => {
            void refresh();
          }}
        >
          {loading ? <Loader2 className="spin" size={15} /> : <RefreshCw size={15} />}
          <span>刷新</span>
        </button>
      </header>

      {showStats ? (
        <div className="role-task-queue-stats" aria-label="待办任务统计">
          <div>
            <span>待处理</span>
            <strong>{summary.pending}</strong>
          </div>
          <div>
            <span>处理中</span>
            <strong>{summary.inProgress}</strong>
          </div>
          <div>
            <span>外部等待</span>
            <strong>{summary.waitingExternal}</strong>
          </div>
        </div>
      ) : null}

      <section className="role-task-queue-list" aria-live="polite">
        {status === "error" && errorState ? (
          <div className="role-task-queue-state" data-kind="error">
            <AlertCircle size={18} />
            <div>
              <strong>{errorState.title}</strong>
              <span>{errorState.message}</span>
            </div>
          </div>
        ) : null}
        {showEmpty ? (
          <div className="role-task-queue-state" data-kind="empty">
            <ClipboardList size={18} />
            <div>
              <strong>{emptyState?.title ?? "暂无待办任务"}</strong>
              <span>{emptyState?.description ?? "当前角色没有需要及时处理的任务。"}</span>
            </div>
          </div>
        ) : null}
        {summary.tasks.map((task) => (
          <RoleTaskCard key={task.id} task={task} onRefresh={refreshForTaskCards} />
        ))}
      </section>
    </section>
  );
}

function summarizeActiveTasks(tasks: AgentTask[]) {
  const activeTasks: AgentTask[] = [];
  let pending = 0;
  let inProgress = 0;
  let waitingExternal = 0;

  for (const task of tasks) {
    if (!ACTIVE_TASK_STATUSES.has(task.status)) {
      continue;
    }
    activeTasks.push(task);
    if (task.status === "pending") {
      pending += 1;
    } else if (task.status === "in_progress") {
      inProgress += 1;
    } else if (task.status === "waiting_external") {
      waitingExternal += 1;
    }
  }

  return {
    tasks: activeTasks,
    total: activeTasks.length,
    pending,
    inProgress,
    waitingExternal,
  };
}

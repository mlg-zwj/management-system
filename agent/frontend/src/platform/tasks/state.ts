import type { AgentTaskListOptions } from "@/lib/api";

import type { TaskQueueEmptyState, TaskQueueErrorState } from "./types";

function activeFilterText(options: AgentTaskListOptions): string {
  const filters = [
    options.domain ? `domain=${options.domain}` : "",
    options.task_type ? `task_type=${options.task_type}` : "",
    options.status ? `status=${options.status}` : "",
    options.role_key ? `role_key=${options.role_key}` : "",
    options.source_biz_type ? `source_biz_type=${options.source_biz_type}` : "",
    options.source_biz_id ? `source_biz_id=${options.source_biz_id}` : "",
  ].filter(Boolean);

  return filters.join(", ");
}

export function createTaskQueueEmptyState(options: AgentTaskListOptions = {}): TaskQueueEmptyState {
  const filterText = activeFilterText(options);

  return {
    kind: "empty",
    title: "暂无任务",
    description: filterText ? `当前筛选条件下没有任务：${filterText}` : "当前没有待处理任务。",
  };
}

export function normalizeTaskQueueError(error: unknown): TaskQueueErrorState {
  const message =
    error instanceof Error ? error.message : typeof error === "string" ? error : "任务列表加载失败";

  return {
    kind: "error",
    title: "任务加载失败",
    message,
    error,
  };
}

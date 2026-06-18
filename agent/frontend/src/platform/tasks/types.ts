import type { ComponentType } from "react";

import type { AgentTask, AgentTaskEvent, AgentTaskListOptions } from "@/lib/api";

export type TaskCardKey = {
  domain: string;
  taskType: string;
};

export type TaskCardLookup = {
  domain?: string | null;
  taskType?: string | null;
};

export type TaskCardRendererProps = {
  task: AgentTask;
  events?: AgentTaskEvent[];
  onRefresh?: () => void | Promise<void>;
};

export type TaskCardRenderer = ComponentType<TaskCardRendererProps>;

export type TaskCardRegistration = TaskCardKey & {
  renderer: TaskCardRenderer;
  label?: string;
};

export type TaskCardRegistryEntry = TaskCardRegistration & {
  key: string;
};

export type TaskQueueStatus = "idle" | "loading" | "ready" | "empty" | "error";

export type TaskQueueEmptyState = {
  kind: "empty";
  title: string;
  description?: string;
};

export type TaskQueueErrorState = {
  kind: "error";
  title: string;
  message: string;
  error?: unknown;
};

export type TaskQueueLoadResult =
  | {
      status: "ready";
      tasks: AgentTask[];
    }
  | {
      status: "empty";
      tasks: AgentTask[];
      emptyState: TaskQueueEmptyState;
    }
  | {
      status: "error";
      tasks: AgentTask[];
      error: unknown;
      errorState: TaskQueueErrorState;
    };

export type TaskQueueListOptions = AgentTaskListOptions;

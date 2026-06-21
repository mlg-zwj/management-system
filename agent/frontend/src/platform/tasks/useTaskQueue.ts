"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { listAgentTasks } from "@/platform/tasks/api";
import type { AgentTask, AgentTaskListOptions } from "@/lib/api";
import {
  ROLE_QUEUE_ATTENTION_SOURCE_ID,
  notifyRoleAttentionChangedSafely,
} from "@/platform/roleAttention";

import { createTaskQueueEmptyState, normalizeTaskQueueError } from "./state";
import type { TaskQueueEmptyState, TaskQueueErrorState, TaskQueueLoadResult, TaskQueueStatus } from "./types";

export type UseTaskQueueOptions = AgentTaskListOptions & {
  enabled?: boolean;
  initialTasks?: AgentTask[];
};

export type UseTaskQueueResult = {
  tasks: AgentTask[];
  status: TaskQueueStatus;
  loading: boolean;
  error: unknown | null;
  emptyState: TaskQueueEmptyState | null;
  errorState: TaskQueueErrorState | null;
  refresh: () => Promise<AgentTask[]>;
};

function taskListOptionsFromHookOptions(options: UseTaskQueueOptions): AgentTaskListOptions {
  return {
    domain: options.domain ?? null,
    task_type: options.task_type ?? null,
    status: options.status ?? null,
    role_key: options.role_key ?? null,
    source_biz_type: options.source_biz_type ?? null,
    source_biz_id: options.source_biz_id ?? null,
    limit: options.limit ?? null,
    offset: options.offset ?? null,
  };
}

function taskQueueStatus(loading: boolean, hasLoaded: boolean, tasks: AgentTask[], error: unknown | null): TaskQueueStatus {
  if (loading) {
    return "loading";
  }
  if (error) {
    return "error";
  }
  if (!hasLoaded) {
    return "idle";
  }
  return tasks.length > 0 ? "ready" : "empty";
}

export async function loadTaskQueue(options: AgentTaskListOptions = {}): Promise<TaskQueueLoadResult> {
  try {
    const tasks = await listAgentTasks(options);
    if (tasks.length === 0) {
      return {
        status: "empty",
        tasks,
        emptyState: createTaskQueueEmptyState(options),
      };
    }

    return {
      status: "ready",
      tasks,
    };
  } catch (error) {
    return {
      status: "error",
      tasks: [],
      error,
      errorState: normalizeTaskQueueError(error),
    };
  }
}

export function useTaskQueue(options: UseTaskQueueOptions = {}): UseTaskQueueResult {
  const enabled = options.enabled ?? true;
  const [tasks, setTasks] = useState<AgentTask[]>(() => options.initialTasks ?? []);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown | null>(null);
  const [hasLoaded, setHasLoaded] = useState(() => options.initialTasks !== undefined);
  const requestSeqRef = useRef(0);
  const mountedRef = useRef(false);

  const requestOptions = useMemo(
    () => taskListOptionsFromHookOptions(options),
    [
      options.domain,
      options.task_type,
      options.status,
      options.role_key,
      options.source_biz_type,
      options.source_biz_id,
      options.limit,
      options.offset,
    ],
  );

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const refresh = useCallback(async (): Promise<AgentTask[]> => {
    const requestSeq = requestSeqRef.current + 1;
    requestSeqRef.current = requestSeq;
    setLoading(true);
    setError(null);

    try {
      const nextTasks = await listAgentTasks(requestOptions);
      if (mountedRef.current && requestSeqRef.current === requestSeq) {
        setTasks(nextTasks);
        setHasLoaded(true);
        notifyRoleAttentionChangedSafely({ sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID });
      }
      return nextTasks;
    } catch (nextError) {
      if (mountedRef.current && requestSeqRef.current === requestSeq) {
        setError(nextError);
        setTasks([]);
        setHasLoaded(true);
      }
      return [];
    } finally {
      if (mountedRef.current && requestSeqRef.current === requestSeq) {
        setLoading(false);
      }
    }
  }, [requestOptions]);

  useEffect(() => {
    if (!enabled) {
      return;
    }

    void refresh();
  }, [enabled, refresh]);

  const status = useMemo(() => taskQueueStatus(loading, hasLoaded, tasks, error), [error, hasLoaded, loading, tasks]);
  const emptyState = useMemo(
    () => (status === "empty" ? createTaskQueueEmptyState(requestOptions) : null),
    [requestOptions, status],
  );
  const errorState = useMemo(() => (status === "error" ? normalizeTaskQueueError(error) : null), [error, status]);

  return {
    tasks,
    status,
    loading,
    error,
    emptyState,
    errorState,
    refresh,
  };
}

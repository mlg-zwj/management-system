"use client";

import {
  appendAgentTaskEvent,
  appendWorkflowEvent,
  transitionAgentTask,
  transitionWorkflowStep,
  type AgentTask,
  type AgentTaskEvent,
  type AgentTaskEventInput,
  type AgentTaskTransitionInput,
  type WorkflowEvent,
  type WorkflowEventInput,
  type WorkflowStepTransitionInput,
} from "@/lib/api";
import {
  ROLE_QUEUE_ATTENTION_SOURCE_ID,
  notifyRoleAttentionChanged,
} from "@/platform/roleAttention";

export type TaskActionRefresh = () => void | Promise<void>;

export async function transitionTaskFromCard(
  taskId: string,
  input: AgentTaskTransitionInput,
  options: { onRefresh?: TaskActionRefresh } = {},
): Promise<AgentTask> {
  const result = await transitionAgentTask(taskId, input);
  await refreshTaskAction(options.onRefresh);
  return result;
}

export async function appendTaskEventFromCard(
  taskId: string,
  input: AgentTaskEventInput,
  options: { onRefresh?: TaskActionRefresh } = {},
): Promise<AgentTaskEvent> {
  const result = await appendAgentTaskEvent(taskId, input);
  await refreshTaskAction(options.onRefresh);
  return result;
}

export async function transitionWorkflowStepFromCard(
  workflowId: string,
  stepId: string,
  input: WorkflowStepTransitionInput,
  options: { onRefresh?: TaskActionRefresh } = {},
): Promise<Record<string, unknown>> {
  const result = await transitionWorkflowStep(workflowId, stepId, input);
  await refreshTaskAction(options.onRefresh);
  return result;
}

export async function appendWorkflowEventFromCard(
  workflowId: string,
  input: WorkflowEventInput,
  options: { onRefresh?: TaskActionRefresh } = {},
): Promise<WorkflowEvent> {
  const result = await appendWorkflowEvent(workflowId, input);
  await refreshTaskAction(options.onRefresh);
  return result;
}

async function refreshTaskAction(onRefresh?: TaskActionRefresh): Promise<void> {
  if (onRefresh) {
    await onRefresh();
    return;
  }
  notifyRoleAttentionChanged({ sourceId: ROLE_QUEUE_ATTENTION_SOURCE_ID });
}

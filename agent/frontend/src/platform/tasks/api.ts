import { requestJson } from "@/lib/apiTransport";
import type {
  AgentTask,
  AgentTaskEvent,
  AgentTaskEventInput,
  AgentTaskListOptions,
  AgentTaskTransitionInput,
  WorkflowEvent,
  WorkflowEventInput,
  WorkflowStepTransitionInput,
} from "@/lib/api";

function queryString(options: Record<string, unknown> = {}): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(options)) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    params.set(key, String(value));
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export async function listAgentTasks(options: AgentTaskListOptions = {}): Promise<AgentTask[]> {
  return requestJson<AgentTask[]>(`/api/tasks${queryString(options)}`, {
    method: "GET",
  });
}

export async function getAgentTask(taskId: string): Promise<AgentTask> {
  return requestJson<AgentTask>(`/api/tasks/${encodeURIComponent(taskId)}`, {
    method: "GET",
  });
}

export async function appendAgentTaskEvent(
  taskId: string,
  input: AgentTaskEventInput,
): Promise<AgentTaskEvent> {
  return requestJson<AgentTaskEvent>(`/api/tasks/${encodeURIComponent(taskId)}/events`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function transitionAgentTask(
  taskId: string,
  input: AgentTaskTransitionInput,
): Promise<AgentTask> {
  return requestJson<AgentTask>(`/api/tasks/${encodeURIComponent(taskId)}/transition`, {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function transitionWorkflowStep(
  workflowId: string,
  stepId: string,
  input: WorkflowStepTransitionInput,
): Promise<Record<string, unknown>> {
  return requestJson<Record<string, unknown>>(
    `/api/workflows/${encodeURIComponent(workflowId)}/steps/${encodeURIComponent(stepId)}/transition`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
  );
}

export async function appendWorkflowEvent(
  workflowId: string,
  input: WorkflowEventInput,
): Promise<WorkflowEvent> {
  return requestJson<WorkflowEvent>(
    `/api/workflows/${encodeURIComponent(workflowId)}/events`,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
  );
}

export async function listWorkflowEvents(workflowId: string): Promise<WorkflowEvent[]> {
  return requestJson<WorkflowEvent[]>(
    `/api/workflows/${encodeURIComponent(workflowId)}/events`,
    {
      method: "GET",
    },
  );
}

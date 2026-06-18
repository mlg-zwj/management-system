import type { AgentTask } from "@/lib/api";

import type {
  TaskCardLookup,
  TaskCardRegistration,
  TaskCardRegistryEntry,
  TaskCardRenderer,
} from "./types";

export const TASK_CARD_RENDERER_WILDCARD = "*";

export type TaskCardRegistryOptions = {
  replace?: boolean;
};

function normalizeRegistryPart(value: string | null | undefined): string {
  const trimmed = value?.trim();
  return trimmed ? trimmed : TASK_CARD_RENDERER_WILDCARD;
}

function registryKey(domain: string | null | undefined, taskType: string | null | undefined): string {
  return `${normalizeRegistryPart(domain)}:${normalizeRegistryPart(taskType)}`;
}

function lookupFromTaskOrKey(taskOrLookup: AgentTask | TaskCardLookup): Required<TaskCardLookup> {
  if ("task_type" in taskOrLookup) {
    return {
      domain: taskOrLookup.domain,
      taskType: taskOrLookup.task_type,
    };
  }

  return {
    domain: normalizeRegistryPart(taskOrLookup.domain),
    taskType: normalizeRegistryPart(taskOrLookup.taskType),
  };
}

function lookupCandidates(lookup: Required<TaskCardLookup>): string[] {
  const domain = normalizeRegistryPart(lookup.domain);
  const taskType = normalizeRegistryPart(lookup.taskType);

  return [
    registryKey(domain, taskType),
    registryKey(domain, TASK_CARD_RENDERER_WILDCARD),
    registryKey(TASK_CARD_RENDERER_WILDCARD, taskType),
    registryKey(TASK_CARD_RENDERER_WILDCARD, TASK_CARD_RENDERER_WILDCARD),
  ];
}

export function createTaskCardRegistryKey(lookup: TaskCardLookup): string {
  return registryKey(lookup.domain, lookup.taskType);
}

export class TaskCardRegistry {
  private readonly entries = new Map<string, TaskCardRegistryEntry>();

  register(registration: TaskCardRegistration, options: TaskCardRegistryOptions = {}): () => boolean {
    const key = registryKey(registration.domain, registration.taskType);

    if (this.entries.has(key) && options.replace !== true) {
      throw new Error(`Task card renderer already registered: ${key}`);
    }

    this.entries.set(key, {
      ...registration,
      domain: normalizeRegistryPart(registration.domain),
      taskType: normalizeRegistryPart(registration.taskType),
      key,
    });

    return () => this.unregister(registration);
  }

  unregister(lookup: TaskCardLookup): boolean {
    return this.entries.delete(registryKey(lookup.domain, lookup.taskType));
  }

  getEntry(taskOrLookup: AgentTask | TaskCardLookup): TaskCardRegistryEntry | null {
    const lookup = lookupFromTaskOrKey(taskOrLookup);

    for (const key of lookupCandidates(lookup)) {
      const entry = this.entries.get(key);
      if (entry) {
        return entry;
      }
    }

    return null;
  }

  getRenderer(taskOrLookup: AgentTask | TaskCardLookup): TaskCardRenderer | null {
    return this.getEntry(taskOrLookup)?.renderer ?? null;
  }

  list(): TaskCardRegistryEntry[] {
    return Array.from(this.entries.values()).sort((left, right) => left.key.localeCompare(right.key));
  }

  clear(): void {
    this.entries.clear();
  }
}

export const taskCardRegistry = new TaskCardRegistry();

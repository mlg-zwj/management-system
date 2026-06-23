import type { ComponentType, ReactNode } from "react";

import { normalizeRoleResidentKey, type NormalizedRoleCapabilities } from "@/lib/roleProfiles";

export type ConversationToolbarSurface = "new-chat" | "session";

export type ConversationToolbarContext = {
  roleKey: string;
  roleLabel?: string | null;
  capabilities: NormalizedRoleCapabilities;
  surface: ConversationToolbarSurface;
  onPreparedMessage?: (prompt: string) => void;
};

export type ConversationToolbarIcon = ComponentType<{
  className?: string;
  size?: number;
}>;

export type ConversationToolbarTool = {
  id: string;
  label: string;
  title?: string;
  icon?: ConversationToolbarIcon;
  order?: number;
  roleKeys?: readonly string[];
  requiredCapabilities?: readonly string[];
  surfaces?: readonly ConversationToolbarSurface[];
  disabled?: boolean | ((context: ConversationToolbarContext) => boolean);
  hidden?: boolean | ((context: ConversationToolbarContext) => boolean);
  onClick?: (context: ConversationToolbarContext) => void | Promise<void>;
  render?: (context: ConversationToolbarContext) => ReactNode;
};

export type ConversationToolbarRegistryOptions = {
  replace?: boolean;
};

export class ConversationToolbarRegistry {
  private readonly tools = new Map<string, ConversationToolbarTool>();

  register(tool: ConversationToolbarTool, options: ConversationToolbarRegistryOptions = {}): () => boolean {
    const key = normalizeToolbarToolId(tool.id);
    if (this.tools.has(key) && options.replace !== true) {
      throw new Error(`Conversation toolbar tool already registered: ${key}`);
    }
    this.tools.set(key, {
      ...tool,
      id: key,
    });
    return () => this.unregister(key);
  }

  unregister(toolId: string): boolean {
    return this.tools.delete(normalizeToolbarToolId(toolId));
  }

  list(context: ConversationToolbarContext): ConversationToolbarTool[] {
    return Array.from(this.tools.values())
      .filter((tool) => toolbarToolVisible(tool, context))
      .sort((left, right) => (left.order ?? 100) - (right.order ?? 100) || left.id.localeCompare(right.id));
  }

  clear(): void {
    this.tools.clear();
  }
}

function normalizeToolbarToolId(id: string): string {
  const key = id.trim().toLowerCase();
  if (!key) {
    throw new Error("Conversation toolbar tool id is required.");
  }
  return key;
}

function toolbarToolVisible(tool: ConversationToolbarTool, context: ConversationToolbarContext): boolean {
  if (resolveBoolean(tool.hidden, context)) {
    return false;
  }
  if (tool.surfaces && !tool.surfaces.includes(context.surface)) {
    return false;
  }
  if (!toolbarToolSupportsRole(tool, context.roleKey)) {
    return false;
  }
  return toolbarToolSupportsCapabilities(tool, context.capabilities);
}

function toolbarToolSupportsRole(tool: ConversationToolbarTool, roleKey: string): boolean {
  if (!tool.roleKeys || tool.roleKeys.length === 0) {
    return true;
  }
  const normalizedRoleKey = normalizeRoleResidentKey(roleKey);
  return tool.roleKeys.some((candidate) => {
    const trimmed = candidate.trim();
    return trimmed === "*" || normalizeRoleResidentKey(trimmed) === normalizedRoleKey;
  });
}

function toolbarToolSupportsCapabilities(
  tool: ConversationToolbarTool,
  capabilities: NormalizedRoleCapabilities,
): boolean {
  if (!tool.requiredCapabilities || tool.requiredCapabilities.length === 0) {
    return true;
  }
  const capabilityRecord = capabilities as unknown as Record<string, unknown>;
  return tool.requiredCapabilities.every((key) => Boolean(capabilityRecord[key]));
}

export function resolveToolbarToolDisabled(
  tool: ConversationToolbarTool,
  context: ConversationToolbarContext,
): boolean {
  return resolveBoolean(tool.disabled, context) || !tool.onClick;
}

function resolveBoolean(
  value: boolean | ((context: ConversationToolbarContext) => boolean) | undefined,
  context: ConversationToolbarContext,
): boolean {
  if (typeof value === "function") {
    try {
      return value(context);
    } catch {
      return true;
    }
  }
  return value === true;
}

export const conversationToolbarRegistry = new ConversationToolbarRegistry();

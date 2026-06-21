"use client";

import type { StandardEvent } from "@/lib/api";
import type { PendingSessionLaunch, SessionSummary } from "@/stores/session";
import { usePurchaseWorkbenchController } from "./usePurchaseWorkbenchController";
import { usePurchaseWorkbenchLaunch } from "./usePurchaseWorkbenchLaunch";

type PurchaseWorkbenchRoleContext = {
  roleResidentKey?: string | null;
  roleLabel?: string | null;
};

type UsePurchaseWorkbenchConversationBridgeOptions = {
  sessionId: string;
  enabled: boolean;
  defaultOpen: boolean;
  sessionState?: Record<string, unknown>;
  events: StandardEvent[];
  workflowSubmitting: boolean;
  appendAssistantMessage: (content: string, meta: string) => string;
  showWorkflowToast: (title: string, step: string, content: string) => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
  touchSession: (sessionId: string) => void;
  addSession: (session: Omit<SessionSummary, "updatedAt"> & { updatedAt?: string | null }) => void;
  setPendingLaunch: (sessionId: string, launch: PendingSessionLaunch) => void;
  pushSessionPath: (sessionId: string) => void;
  roleContext: PurchaseWorkbenchRoleContext;
};

export function usePurchaseWorkbenchConversationBridge({
  sessionId,
  enabled,
  defaultOpen,
  sessionState,
  events,
  workflowSubmitting,
  appendAssistantMessage,
  showWorkflowToast,
  setWorkflowSubmitting,
  touchSession,
  addSession,
  setPendingLaunch,
  pushSessionPath,
  roleContext,
}: UsePurchaseWorkbenchConversationBridgeOptions) {
  const workbench = usePurchaseWorkbenchController({
    sessionId,
    enabled,
    defaultOpen,
    sessionState,
    events,
    appendAssistantMessage,
    showWorkflowToast,
    setWorkflowSubmitting,
    touchSession,
  });
  const openChat = usePurchaseWorkbenchLaunch({
    workflowSubmitting,
    setWorkflowSubmitting,
    addSession,
    setPendingLaunch,
    pushSessionPath,
    appendError: appendAssistantMessage,
    roleContext,
  });
  return { workbench, openChat };
}

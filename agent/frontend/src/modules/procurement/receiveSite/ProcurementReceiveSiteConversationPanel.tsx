"use client";

import { useCallback, useMemo } from "react";

import {
  submitProcurementReceiveSites,
  type ReceiveSiteAssignment,
  type StandardEvent,
} from "@/lib/api";
import { ReceiveSiteActionPanel } from "@/modules/procurement/receiveSite/ReceiveSiteActionPanel";
import { latestReceiveSitePrompt } from "@/modules/procurement/receiveSite/receiveSitePromptModel";

export function ProcurementReceiveSiteConversationPanel({
  appendAssistantMessage,
  busy,
  events,
  sessionId,
  setWorkflowSubmitting,
}: {
  appendAssistantMessage: (content: string, meta: string) => void;
  busy: boolean;
  events: StandardEvent[];
  sessionId: string;
  setWorkflowSubmitting: (value: boolean) => void;
}) {
  const receiveSiteGroups = useMemo(() => latestReceiveSitePrompt(events), [events]);
  const submitReceiveSiteAssignments = useCallback(
    (assignments: ReceiveSiteAssignment[]) => {
      setWorkflowSubmitting(true);
      void submitProcurementReceiveSites(sessionId, assignments)
        .catch((error: unknown) => {
          appendAssistantMessage(
            error instanceof Error ? error.message : "收货点提交失败",
            "收货点提交失败",
          );
        })
        .finally(() => setWorkflowSubmitting(false));
    },
    [appendAssistantMessage, sessionId, setWorkflowSubmitting],
  );

  return (
    <ReceiveSiteActionPanel
      busy={busy}
      groups={receiveSiteGroups}
      onSubmit={submitReceiveSiteAssignments}
      onValidationError={(message) => appendAssistantMessage(message, "收货点选择")}
    />
  );
}

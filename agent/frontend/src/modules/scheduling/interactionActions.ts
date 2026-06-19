import type { InteractionSubmission } from "@/components/AiRichMessage";
import {
  runSchedulingPreplan,
  submitSchedulingInteraction,
} from "@/lib/api";

export function schedulingInteractionValues(
  actionType: string,
  submission: InteractionSubmission,
  values: Record<string, unknown>,
) {
  if (!actionType.startsWith("scheduling.")) {
    return null;
  }
  return {
    ...values,
    ...(submission.value !== undefined ? { selectedValue: submission.value } : {}),
    actionType,
  };
}

export function unsupportedSchedulingPreplanSelection(
  actionType: string,
  values: Record<string, unknown>,
  submitValue: unknown,
) {
  if (actionType !== "scheduling.preplan.select") {
    return false;
  }
  const selectedValue = String(values.selectedValue ?? submitValue ?? "").trim();
  return !["view_outsource", "recalculate"].includes(selectedValue);
}

export function schedulingConversationInteractionRequest(
  actionType: string,
  sessionId: string,
  values: Record<string, unknown>,
) {
  if (actionType === "scheduling.preplan.preview") {
    return runSchedulingPreplan(sessionId, values);
  }
  if (actionType.startsWith("scheduling.")) {
    return submitSchedulingInteraction(sessionId, values);
  }
  return null;
}

export function submitSchedulingConversationInteraction(
  sessionId: string,
  values: Record<string, unknown>,
) {
  return submitSchedulingInteraction(sessionId, values);
}

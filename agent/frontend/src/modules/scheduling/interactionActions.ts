import type { InteractionSubmission } from "@/components/AiRichMessage";
import {
  runSchedulingPreplan,
  submitSchedulingInteraction,
} from "@/lib/api";
import { conversationInteractionRegistry } from "@/modules/platform/conversation/interactionRegistry";

let registered = false;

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

export function registerSchedulingConversationInteraction() {
  if (registered) {
    return;
  }
  conversationInteractionRegistry.registerValueProvider("scheduling", ({ actionType, submission, values }) =>
    schedulingInteractionValues(actionType, submission, values),
  );
  conversationInteractionRegistry.registerRequestResolver(
    "scheduling",
    ({ actionType, sessionId, values }) =>
      schedulingConversationInteractionRequest(actionType, sessionId, values),
  );
  conversationInteractionRegistry.registerLocalActionHandler(
    "scheduling_unsupported_preplan_selection",
    ({ actionType, interactionKey, submission, values }, deps) => {
      if (!unsupportedSchedulingPreplanSelection(actionType, values, submission.value)) {
        return false;
      }
      deps.appendAssistantMessage(
        "这个预排产选择暂不支持直接提交。正式排产需要通过确认卡二次确认。",
        "排产确认",
      );
      deps.markInteractionSubmitted(interactionKey);
      deps.touchSession(deps.sessionId);
      return true;
    },
  );
  registered = true;
}

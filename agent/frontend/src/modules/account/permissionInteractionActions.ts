import type { InteractionSubmission } from "@/components/AiRichMessage";
import { submitAccountPermissionApply } from "@/lib/api";
import { conversationInteractionRegistry } from "@/modules/platform/conversation/interactionRegistry";

let registered = false;

export function accountPermissionInteractionValues(
  actionType: string,
  submission: InteractionSubmission,
) {
  if (actionType !== "account.permission.apply") {
    return null;
  }
  const values = {
    ...(submission.interaction.values ?? {}),
    ...(submission.values ?? {}),
  };
  if (submission.value === "confirm") {
    values.accepted = true;
  } else if (submission.value === "cancel") {
    values.accepted = false;
    values.action = "cancel";
  }
  return values;
}

export function accountPermissionInteractionRequest(
  actionType: string,
  sessionId: string,
  values: Record<string, unknown>,
) {
  if (actionType === "account.permission.apply") {
    return submitAccountPermissionApply(sessionId, values);
  }
  return null;
}

export function registerAccountConversationInteraction() {
  if (registered) {
    return;
  }
  conversationInteractionRegistry.registerValueProvider("account_permission", ({ actionType, submission }) =>
    accountPermissionInteractionValues(actionType, submission),
  );
  conversationInteractionRegistry.registerRequestResolver(
    "account_permission",
    ({ actionType, sessionId, values }) =>
      accountPermissionInteractionRequest(actionType, sessionId, values),
  );
  registered = true;
}

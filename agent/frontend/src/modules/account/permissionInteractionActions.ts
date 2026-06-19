import type { InteractionSubmission } from "@/components/AiRichMessage";
import { submitAccountPermissionApply } from "@/lib/api";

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

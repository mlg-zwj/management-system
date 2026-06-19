import type { SchedulingWriteConfirmationActionType } from "@/modules/scheduling/writeConfirmationInteraction";

export type SchedulingPreplanSelectionConfirmation = {
  actionType: SchedulingWriteConfirmationActionType;
  values: Record<string, unknown>;
};

export function schedulingPreplanSelectionConfirmation(
  values: Record<string, unknown>,
  submissionValue: unknown,
): SchedulingPreplanSelectionConfirmation | null {
  const selectedValue = String(values.selectedValue ?? submissionValue ?? "").trim();
  if (selectedValue === "formal_schedule") {
    return {
      actionType: "scheduling.formal_schedule.confirm",
      values: {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      },
    };
  }
  if (selectedValue === "batch_schedule") {
    return {
      actionType: "scheduling.batch_schedule.confirm",
      values: {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      },
    };
  }
  return null;
}

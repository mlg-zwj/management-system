import type { InteractionSubmission } from "@/components/AiRichMessage";
import { conversationInteractionRegistry } from "@/modules/platform/conversation/interactionRegistry";

let registered = false;

export function warehouseSelectionPrompt(submission: InteractionSubmission) {
  const values = getRecord(submission.interaction.values) ?? {};
  const moldNo = getString(values.moldNo) ?? getString(values.mold_no);
  const selectedWarehouse =
    getString(submission.value) ??
    getString(submission.option?.value) ??
    getString(submission.option?.label);
  if (!selectedWarehouse || !moldNo) {
    return null;
  }
  return `查看 ${selectedWarehouse} ${moldNo} 零件明细`;
}

function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function registerWarehouseConversationInteraction() {
  if (registered) {
    return;
  }
  conversationInteractionRegistry.registerLocalActionHandler(
    "warehouse_selection_prompt",
    ({ actionType, submission, interactionKey }, deps) => {
      if (actionType !== "warehouse.query.select_warehouse") {
        return false;
      }
      const prompt = warehouseSelectionPrompt(submission);
      if (!prompt) {
        deps.appendAssistantMessage("请选择一个仓库后再查看零件明细。", "仓库查询");
        return true;
      }
      deps.markInteractionSubmitted(interactionKey);
      deps.queuePreparedMessage(prompt);
      return true;
    },
  );
  registered = true;
}

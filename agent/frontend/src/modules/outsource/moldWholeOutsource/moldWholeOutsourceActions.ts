import type { MessageWidget } from "@/components/AiRichMessage";
import {
  launchManagementMoldOutsource,
  listManagementMolds,
} from "@/lib/api";
import {
  moldWholeOutsourceResult,
  pickMoldOutsourceTarget,
} from "./moldWholeOutsourceModel";

type AppendAssistantMessage = (
  content: string,
  meta: string,
  widgets?: MessageWidget[],
) => void;

type ExecuteMoldWholeOutsourceOptions = {
  values: Record<string, unknown>;
  appendAssistantMessage: AppendAssistantMessage;
};

export async function executeMoldWholeOutsourceAction({
  values,
  appendAssistantMessage,
}: ExecuteMoldWholeOutsourceOptions) {
  const moldNo = getString(values.moldNo);
  if (!moldNo) {
    appendAssistantMessage("缺少模具号，未发起模具委外。", "模具委外");
    return false;
  }
  try {
    const rows = await listManagementMolds({ moldNo });
    const target = pickMoldOutsourceTarget(rows, moldNo);
    if (!target) {
      appendAssistantMessage(`没有在模具管理里找到模具 ${moldNo}，请核对模具号后再试。`, "模具委外");
      return false;
    }
    const result = await launchManagementMoldOutsource(target.id);
    const view = moldWholeOutsourceResult(target, result);
    appendAssistantMessage(view.content, "模具委外", [view.widget]);
    return true;
  } catch (error) {
    appendAssistantMessage(error instanceof Error ? error.message : "发起模具委外失败。", "模具委外");
    return false;
  }
}

function getString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

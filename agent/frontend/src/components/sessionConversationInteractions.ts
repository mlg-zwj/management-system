import type { ConversationInteractionContext } from "@/modules/platform/conversation/interactionRouter";
import {
  accountPermissionInteractionValues,
} from "@/modules/account/permissionInteractionActions";
import {
  schedulingInteractionValues,
  unsupportedSchedulingPreplanSelection,
} from "@/modules/scheduling/interactionActions";
import { warehouseSelectionPrompt } from "@/modules/warehouse/conversationInteractionActions";

type SessionConversationInteractionDeps = {
  sessionId: string;
  markInteractionSubmitted: (interactionKey: string) => void;
  appendAssistantMessage: (content: string, title: string) => void;
  touchSession: (sessionId: string) => void;
  queuePreparedMessage: (prompt: string) => void;
  openEmbeddedPreplanModal: (
    submission: ConversationInteractionContext["submission"],
    values: Record<string, unknown>,
  ) => void;
  handleEmbeddedOutsourceChoice: (values: Record<string, unknown>, interactionKey: string) => void;
  openSchedulingViewDialog: (values: Record<string, unknown>) => void;
  executeProductionExceptionReport: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  executeSupplierOrderExceptionReport: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  executeMoldWholeOutsource: (
    values: Record<string, unknown>,
    interactionKey: string,
  ) => void | Promise<void>;
  maybeOpenSchedulingSelectionConfirmation: (
    submission: ConversationInteractionContext["submission"],
    values: Record<string, unknown>,
  ) => boolean;
};

export function prepareSessionConversationInteractionValues(context: ConversationInteractionContext) {
  const { actionType, submission, values } = context;
  return (
    accountPermissionInteractionValues(actionType, submission) ??
    schedulingInteractionValues(actionType, submission, values) ??
    values
  );
}

export function resolveSessionConversationLocalAction(
  context: ConversationInteractionContext,
  deps: SessionConversationInteractionDeps,
) {
  const { actionType, interactionKey, submission, values } = context;
  if (actionType === "warehouse.query.select_warehouse") {
    const prompt = warehouseSelectionPrompt(submission);
    if (!prompt) {
      deps.appendAssistantMessage("请选择一个仓库后再查看零件明细。", "仓库查询");
      return true;
    }
    deps.markInteractionSubmitted(interactionKey);
    deps.queuePreparedMessage(prompt);
    return true;
  }
  if (actionType === "embedded.preplan.open") {
    deps.openEmbeddedPreplanModal(submission, values);
    return true;
  }
  if (actionType === "embedded.outsource.choose") {
    deps.handleEmbeddedOutsourceChoice(values, interactionKey);
    return true;
  }
  if (
    actionType === "scheduling.view.open" ||
    actionType === "scheduling.outsource_modal.open" ||
    actionType === "scheduling.route_adjustment_modal.open"
  ) {
    deps.openSchedulingViewDialog(values);
    return true;
  }
  if (actionType === "management.exception_report.submit" || actionType === "management.exception_report.open") {
    void deps.executeProductionExceptionReport(values, interactionKey);
    return true;
  }
  if (actionType === "procurement.supplier_exception.submit") {
    void deps.executeSupplierOrderExceptionReport(values, interactionKey);
    return true;
  }
  if (actionType === "management.mold_outsource.confirm") {
    void deps.executeMoldWholeOutsource(values, interactionKey);
    return true;
  }
  if (actionType === "scheduling.preplan.select" && deps.maybeOpenSchedulingSelectionConfirmation(submission, values)) {
    deps.markInteractionSubmitted(interactionKey);
    deps.touchSession(deps.sessionId);
    return true;
  }
  if (unsupportedSchedulingPreplanSelection(actionType, values, submission.value)) {
    deps.appendAssistantMessage(
      "这个预排产选择暂不支持直接提交。正式排产需要通过确认卡二次确认。",
      "排产确认",
    );
    deps.markInteractionSubmitted(interactionKey);
    deps.touchSession(deps.sessionId);
    return true;
  }
  return false;
}

export async function handleSessionConversationInteractionRequestSuccess(
  context: ConversationInteractionContext,
  deps: Pick<SessionConversationInteractionDeps, "sessionId" | "touchSession"> & {
    refreshSessionEventsAfterAction: (title: string) => Promise<void> | void;
  },
) {
  if (context.actionType === "procurement.approval.detail.open") {
    deps.touchSession(deps.sessionId);
    await deps.refreshSessionEventsAfterAction("审批待办");
    return true;
  }
  if (context.actionType === "procurement.approval.action") {
    deps.touchSession(deps.sessionId);
  }
  return false;
}

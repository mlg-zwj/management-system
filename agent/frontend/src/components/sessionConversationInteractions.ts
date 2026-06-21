import type { ConversationInteractionContext } from "@/modules/platform/conversation/interactionRouter";
import { ensureDefaultConversationInteractionsRegistered } from "@/modules/conversationInteractions/registerDefaultConversationInteractions";
import {
  conversationInteractionRegistry,
  type ConversationLocalActionDeps,
} from "@/modules/platform/conversation/interactionRegistry";

ensureDefaultConversationInteractionsRegistered();

export function prepareSessionConversationInteractionValues(context: ConversationInteractionContext) {
  return conversationInteractionRegistry.prepareValues(context);
}

export function resolveSessionConversationLocalAction(
  context: ConversationInteractionContext,
  deps: ConversationLocalActionDeps,
) {
  const { actionType, interactionKey, submission, values } = context;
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
  if (conversationInteractionRegistry.resolveLocalAction(context, deps)) {
    return true;
  }
  return false;
}

export function resolveSessionConversationStandardRequest(
  context: ConversationInteractionContext,
  sessionId: string,
) {
  return conversationInteractionRegistry.resolveRequest({
    ...context,
    sessionId,
  });
}

export async function handleSessionConversationInteractionRequestSuccess(
  context: ConversationInteractionContext,
  deps: Pick<ConversationLocalActionDeps, "sessionId" | "touchSession"> & {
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

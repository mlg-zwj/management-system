import {
  confirmProcurementDesignImport,
  openProcurementApprovalDetail,
  submitProcurementApprovalAction,
} from "@/lib/api";

export function procurementConversationInteractionRequest(
  actionType: string,
  sessionId: string,
  values: Record<string, unknown>,
) {
  if (actionType === "procurement.design_import.confirm") {
    return confirmProcurementDesignImport(sessionId, values);
  }
  if (actionType === "procurement.approval.detail.open") {
    return openProcurementApprovalDetail(sessionId, values);
  }
  if (actionType === "procurement.approval.action") {
    return submitProcurementApprovalAction(sessionId, values);
  }
  return null;
}

export const PURCHASE_REQUEST_STATUS = Object.freeze({
  PENDING: 0,
  APPROVED: 1,
  PURCHASING: 2,
  FINISHED: 3,
  CANCELLED: 4,
});

export const PURCHASE_STAGE_CODE = Object.freeze({
  UPLOAD_IMPORT: "upload_import",
  APPROVAL_CONFIRM: "approval_confirm",
  SPLIT_GROUP: "split_group",
  SUPPLIER_DECISION: "supplier_decision",
  PLACE_ORDER: "place_order",
  FOLLOW_UP: "follow_up",
  SHIPPING_LOGISTICS: "shipping_logistics",
  RECEIVING_INSPECTION: "receiving_inspection",
  FINISH_INBOUND: "finish_inbound",
});

export const PURCHASE_GROUP_STATUS = Object.freeze({
  PENDING_SUPPLIER_CONFIRM: "pending_supplier_confirm",
  PENDING_DELIVERY_CONFIRM: "pending_delivery_confirm",
  PENDING_PRICING_CONFIRM: "pending_pricing_confirm",
  DECISION_CONFIRMED: "decision_confirmed",
  ORDERED: "ordered",
  RECONFIRM_REQUIRED: "reconfirm_required",
});

export function requestStageTagType(row = {}) {
  const requestStatus = Number(row?.status ?? -1);
  const currentStageCode = String(row?.currentStageCode || row?.current_stage_code || "").trim();
  if (requestStatus === PURCHASE_REQUEST_STATUS.CANCELLED) {
    return "danger";
  }
  if (currentStageCode === PURCHASE_STAGE_CODE.FINISH_INBOUND) {
    return "success";
  }
  if (currentStageCode === PURCHASE_STAGE_CODE.FOLLOW_UP) {
    return "warning";
  }
  if (
    [
      PURCHASE_STAGE_CODE.SUPPLIER_DECISION,
      PURCHASE_STAGE_CODE.PLACE_ORDER,
      PURCHASE_STAGE_CODE.SHIPPING_LOGISTICS,
      PURCHASE_STAGE_CODE.RECEIVING_INSPECTION,
    ].includes(currentStageCode)
  ) {
    return "primary";
  }
  if (requestStatus === PURCHASE_REQUEST_STATUS.PENDING) {
    return "warning";
  }
  if (
    [
      PURCHASE_REQUEST_STATUS.APPROVED,
      PURCHASE_REQUEST_STATUS.PURCHASING,
    ].includes(requestStatus)
  ) {
    return "primary";
  }
  return "info";
}

export function decisionGroupTagType(status) {
  const map = {
    [PURCHASE_GROUP_STATUS.PENDING_SUPPLIER_CONFIRM]: "warning",
    [PURCHASE_GROUP_STATUS.PENDING_DELIVERY_CONFIRM]: "warning",
    [PURCHASE_GROUP_STATUS.PENDING_PRICING_CONFIRM]: "warning",
    [PURCHASE_GROUP_STATUS.DECISION_CONFIRMED]: "success",
    [PURCHASE_GROUP_STATUS.ORDERED]: "info",
    [PURCHASE_GROUP_STATUS.RECONFIRM_REQUIRED]: "danger",
  };
  return map[status] || "info";
}

export function isDecisionConfirmed(status) {
  return String(status || "").trim() === PURCHASE_GROUP_STATUS.DECISION_CONFIRMED;
}

export function isDecisionFinalized(status) {
  return [
    PURCHASE_GROUP_STATUS.DECISION_CONFIRMED,
    PURCHASE_GROUP_STATUS.ORDERED,
  ].includes(String(status || "").trim());
}

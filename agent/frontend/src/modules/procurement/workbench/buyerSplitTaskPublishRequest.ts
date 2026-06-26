import {
  publishBuyerProcurementRequestInquiry,
  publishBuyerProcurementTaskInquiry,
  type BuyerProcurementTask,
  type PublishBuyerInquiryInput,
  type PublishBuyerInquiryResult,
} from "@/lib/api";

export function publishBuyerSplitTaskInquiry(
  task: BuyerProcurementTask,
  input: PublishBuyerInquiryInput,
): Promise<PublishBuyerInquiryResult> {
  const requestId = authoritativeRequestId(task);
  return requestId
    ? publishBuyerProcurementRequestInquiry(requestId, input)
    : publishBuyerProcurementTaskInquiry(task.id, input);
}

function authoritativeRequestId(task: BuyerProcurementTask) {
  if (task.source !== "erp_authoritative_split") {
    return "";
  }
  const erpPayload = task.erpPayload;
  const value =
    task.externalRequestId ??
    erpPayload?.requestId ??
    erpPayload?.request_id ??
    erpPayload?.id;
  return value === null || value === undefined ? "" : String(value).trim();
}

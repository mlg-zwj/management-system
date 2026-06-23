"use client";

import { useCallback } from "react";

import { sendPurchaseDecisionInquiry } from "@/lib/api";
import type { PurchaseWorkbenchGroup, PurchaseWorkbenchSupplierTask } from "./types";

type UsePurchaseDecisionInquiryOptions = {
  appendAssistantMessage: (content: string, meta: string) => string;
  refresh: () => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
};

function numericId(value: string | number | null | undefined) {
  const text = String(value ?? "").trim();
  return /^\d+$/.test(text) ? text : null;
}

export function usePurchaseDecisionInquiry({
  appendAssistantMessage,
  refresh,
  setWorkflowSubmitting,
}: UsePurchaseDecisionInquiryOptions) {
  return useCallback(
    (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => {
      const groupId = numericId(group.erpGroupId ?? group.externalOrderId);
      const supplierId = numericId(task.supplierId);
      if (!groupId || !supplierId) {
        appendAssistantMessage("缺少 ERP 拆单组或供应商 ID，不能发送询价。", "采购询价");
        return;
      }
      setWorkflowSubmitting(true);
      void sendPurchaseDecisionInquiry(groupId, supplierId)
        .then(() => {
          appendAssistantMessage(`已向 ${task.supplierName} 发送询价。`, "采购询价");
          refresh();
        })
        .catch((error: unknown) => {
          appendAssistantMessage(error instanceof Error ? error.message : "发送询价失败", "采购询价");
        })
        .finally(() => setWorkflowSubmitting(false));
    },
    [appendAssistantMessage, refresh, setWorkflowSubmitting],
  );
}

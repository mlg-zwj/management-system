"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  submitProcurementQuotesToErp,
  type BuyerQuoteNotification,
} from "@/lib/api";
import { buyerQuoteSubmissionPayload } from "./buyerTaskModel";

type UseBuyerQuoteSubmissionOptions = {
  sessionId: string;
  appendAssistantMessage: (content: string, meta: string) => string;
  setWorkflowSubmitting: (submitting: boolean) => void;
  touchSession: (sessionId: string) => void;
};

export function useBuyerQuoteSubmission({
  sessionId,
  appendAssistantMessage,
  setWorkflowSubmitting,
  touchSession,
}: UseBuyerQuoteSubmissionOptions) {
  const [selectedBuyerQuote, setSelectedBuyerQuote] = useState<BuyerQuoteNotification | null>(null);
  const [submittedQuoteIds, setSubmittedQuoteIds] = useState<Set<string>>(() => new Set());
  const appendAssistantMessageRef = useRef(appendAssistantMessage);
  const setWorkflowSubmittingRef = useRef(setWorkflowSubmitting);
  const touchSessionRef = useRef(touchSession);

  useEffect(() => {
    appendAssistantMessageRef.current = appendAssistantMessage;
    setWorkflowSubmittingRef.current = setWorkflowSubmitting;
    touchSessionRef.current = touchSession;
  }, [appendAssistantMessage, setWorkflowSubmitting, touchSession]);

  const submitBuyerQuotes = useCallback(
    (notification: BuyerQuoteNotification) => {
      setWorkflowSubmittingRef.current(true);
      const payload = buyerQuoteSubmissionPayload(notification);
      void submitProcurementQuotesToErp(notification.purchaseOrderId, payload)
        .then((updated) => {
          setSubmittedQuoteIds((current) => new Set(current).add(notification.id));
          setSelectedBuyerQuote(null);
          appendAssistantMessageRef.current(
            updated.status === "awaiting_supplier_acceptance" || updated.businessStage === "purchase"
              ? `已截单比价并生成采购订单，等待供应商接单：${
                  notification.orderNo ?? updated.orderNo ?? notification.purchaseOrderId
                }。`
              : `已截单并提交比价：${notification.orderNo ?? updated.orderNo ?? notification.purchaseOrderId}。`,
            "采购截单",
          );
          touchSessionRef.current(sessionId);
        })
        .catch((submitError: unknown) => {
          appendAssistantMessageRef.current(
            submitError instanceof Error ? submitError.message : "截单比价失败",
            "采购截单",
          );
        })
        .finally(() => setWorkflowSubmittingRef.current(false));
    },
    [sessionId],
  );

  return {
    selectedBuyerQuote,
    setSelectedBuyerQuote,
    submittedQuoteIds,
    submitBuyerQuotes,
  };
}

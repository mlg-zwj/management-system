"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  submitProcurementPriceApprovalToErp,
  submitProcurementQuotesToErp,
  type BuyerQuoteNotification,
} from "@/lib/api";
import { buyerQuoteSubmissionPayload } from "./buyerTaskModel";
import type { BuyerPriceApprovalDraft, BuyerPriceApprovalLine } from "./types";
import { getRecord, getRecordArray } from "./utils";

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
  const [priceApprovalDraft, setPriceApprovalDraft] = useState<BuyerPriceApprovalDraft | null>(null);
  const [submittedQuoteIds, setSubmittedQuoteIds] = useState<Set<string>>(() => new Set());
  const appendAssistantMessageRef = useRef(appendAssistantMessage);
  const setWorkflowSubmittingRef = useRef(setWorkflowSubmitting);
  const touchSessionRef = useRef(touchSession);

  useEffect(() => {
    appendAssistantMessageRef.current = appendAssistantMessage;
    setWorkflowSubmittingRef.current = setWorkflowSubmitting;
    touchSessionRef.current = touchSession;
  }, [appendAssistantMessage, setWorkflowSubmitting, touchSession]);

  const selectBuyerQuote = useCallback((notification: BuyerQuoteNotification | null) => {
    setSelectedBuyerQuote(notification);
    if (!notification) {
      setPriceApprovalDraft(null);
    }
  }, []);

  const submitBuyerQuotes = useCallback(
    (notification: BuyerQuoteNotification) => {
      setWorkflowSubmittingRef.current(true);
      const payload = buyerQuoteSubmissionPayload(notification);
      void submitProcurementQuotesToErp(notification.purchaseOrderId, payload)
        .then((updated) => {
          const updatedPayload =
            updated.payload && typeof updated.payload === "object"
              ? (updated.payload as Record<string, unknown>)
              : {};
          const priceApprovalRequired =
            updated.status === "price_approval_required" ||
            updated.businessStage === "price_approval" ||
            updatedPayload.priceApprovalRequired === true;
          if (priceApprovalRequired) {
            const draft = priceApprovalDraftFromOrder(updated, notification);
            if (draft) {
              setPriceApprovalDraft(draft);
            }
          } else {
            setSubmittedQuoteIds((current) => new Set(current).add(notification.id));
            setPriceApprovalDraft(null);
            setSelectedBuyerQuote(null);
          }
          appendAssistantMessageRef.current(
            priceApprovalRequired
              ? `需要先提交价格审批，请填写审批单价后报总经理审批：${
                  notification.orderNo ?? updated.orderNo ?? notification.purchaseOrderId
                }。`
              : updated.status === "awaiting_supplier_acceptance" || updated.businessStage === "purchase"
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

  const submitBuyerPriceApproval = useCallback(
    (draft: BuyerPriceApprovalDraft) => {
      if (!selectedBuyerQuote) {
        appendAssistantMessageRef.current("缺少当前报价上下文，不能提交价格审批。", "采购价格审批");
        return;
      }
      setWorkflowSubmittingRef.current(true);
      void submitProcurementPriceApprovalToErp(draft.purchaseOrderId, {
        groupId: draft.groupId,
        supplierId: draft.supplierId,
        remark: draft.remark,
        lines: draft.lines.map((line) => ({
          requestDetailId: line.requestDetailId,
          unitPrice: line.unitPrice,
        })),
      })
        .then((updated) => {
          setSubmittedQuoteIds((current) => new Set(current).add(selectedBuyerQuote.id));
          setPriceApprovalDraft(null);
          setSelectedBuyerQuote(null);
          appendAssistantMessageRef.current(
            `价格审批已提交给总经理，审批通过后再生成采购订单：${
              selectedBuyerQuote.orderNo ?? updated.orderNo ?? draft.purchaseOrderId
            }。`,
            "采购价格审批",
          );
          touchSessionRef.current(sessionId);
        })
        .catch((submitError: unknown) => {
          appendAssistantMessageRef.current(
            submitError instanceof Error ? submitError.message : "价格审批提交失败",
            "采购价格审批",
          );
        })
        .finally(() => setWorkflowSubmittingRef.current(false));
    },
    [selectedBuyerQuote, sessionId],
  );

  return {
    selectedBuyerQuote,
    setSelectedBuyerQuote: selectBuyerQuote,
    priceApprovalDraft,
    submittedQuoteIds,
    submitBuyerQuotes,
    submitBuyerPriceApproval,
  };
}

function priceApprovalDraftFromOrder(
  updated: { id: string; payload?: Record<string, unknown>; orderNo?: string | null },
  notification: BuyerQuoteNotification,
): BuyerPriceApprovalDraft | null {
  const payload = getRecord(updated.payload) ?? {};
  const approval = getRecord(payload.priceApproval) ?? {};
  const groupId = approval.groupId ?? approval.group_id ?? payload.groupId ?? payload.splitGroupId;
  const supplierId = approval.supplierId ?? approval.supplier_id;
  const lines = getRecordArray(approval.lines)
    .map((line): BuyerPriceApprovalLine | null => {
      const requestDetailId = scalarFormValue(
        line.requestDetailId ?? line.request_detail_id ?? line.detailId ?? line.detail_id,
      );
      if (requestDetailId === undefined || requestDetailId === null) {
        return null;
      }
      return {
        requestDetailId,
        materialName: String(line.materialName ?? line.material_name ?? ""),
        specification: String(line.specification ?? line.spec ?? ""),
        quantity: scalarFormValue(line.quantity ?? line.qty ?? line.groupQuantity ?? line.group_quantity),
        quotedUnitPrice: scalarFormValue(line.quotedUnitPrice ?? line.quoted_unit_price),
        unitPrice: "",
      };
    })
    .filter((line): line is BuyerPriceApprovalLine => line !== null);
  if (groupId === undefined || groupId === null || supplierId === undefined || supplierId === null || lines.length === 0) {
    return null;
  }
  return {
    purchaseOrderId: notification.purchaseOrderId || updated.id,
    groupId: groupId as string | number,
    supplierId: supplierId as string | number,
    supplierName: String(approval.supplierName ?? approval.supplier_name ?? notification.supplierName ?? ""),
    remark: String(approval.remark ?? ""),
    blockReason: String(approval.blockReason ?? approval.block_reason ?? payload.erpAwardError ?? ""),
    lines,
  };
}

function scalarFormValue(value: unknown): string | number | null | undefined {
  if (typeof value === "string" || typeof value === "number") {
    return value;
  }
  if (value === null || value === undefined) {
    return value;
  }
  return String(value);
}

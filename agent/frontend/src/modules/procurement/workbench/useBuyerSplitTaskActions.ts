"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { refreshBuyerProcurementTaskSplitDetail, type BuyerProcurementTask } from "@/lib/api";
import {
  isVisibleBuyerProcurementTask,
  shouldRefreshBuyerTaskSplitDetail,
} from "@/modules/procurement/workbench/buyerTaskModel";
import { buyerTaskPublishMessage, buyerTaskPublishStep } from "@/modules/procurement/workbench/buyerTaskPublishFeedbackModel";
import { publishBuyerSplitTaskInquiry as publishBuyerProcurementTaskInquiry } from "@/modules/procurement/workbench/buyerSplitTaskPublishRequest";

type UseBuyerSplitTaskActionsOptions = {
  sessionId: string;
  appendAssistantMessage: (content: string, meta: string) => string;
  showWorkflowToast: (title: string, step: string, content: string) => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
  touchSession: (sessionId: string) => void;
};

export function useBuyerSplitTaskActions({
  sessionId,
  appendAssistantMessage,
  showWorkflowToast,
  setWorkflowSubmitting,
  touchSession,
}: UseBuyerSplitTaskActionsOptions) {
  const [publishedTaskIds, setPublishedTaskIds] = useState<Set<string>>(() => new Set());
  const refreshingBuyerTaskIdsRef = useRef<Set<string>>(new Set());
  const appendAssistantMessageRef = useRef(appendAssistantMessage);
  const showWorkflowToastRef = useRef(showWorkflowToast);
  const setWorkflowSubmittingRef = useRef(setWorkflowSubmitting);
  const touchSessionRef = useRef(touchSession);

  useEffect(() => {
    appendAssistantMessageRef.current = appendAssistantMessage;
    showWorkflowToastRef.current = showWorkflowToast;
    setWorkflowSubmittingRef.current = setWorkflowSubmitting;
    touchSessionRef.current = touchSession;
  }, [appendAssistantMessage, showWorkflowToast, setWorkflowSubmitting, touchSession]);

  useEffect(() => {
    setPublishedTaskIds(new Set());
  }, [sessionId]);

  const refreshBuyerTaskSplitDetail = useCallback(
    (task: BuyerProcurementTask) => {
      if (!shouldRefreshBuyerTaskSplitDetail(task) || refreshingBuyerTaskIdsRef.current.has(task.id)) {
        return;
      }
      refreshingBuyerTaskIdsRef.current.add(task.id);
      void refreshBuyerProcurementTaskSplitDetail(task.id)
        .then(() => {
          touchSessionRef.current(sessionId);
        })
        .catch((refreshError: unknown) => {
          appendAssistantMessageRef.current(
            refreshError instanceof Error ? refreshError.message : "刷新拆单分组失败",
            "采购拆单",
          );
        })
        .finally(() => {
          refreshingBuyerTaskIdsRef.current.delete(task.id);
        });
    },
    [sessionId],
  );

  const publishBuyerTaskInquiry = useCallback(
    (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => {
      setWorkflowSubmittingRef.current(true);
      const input = {
        groups,
        quoteTtlHours: task.quoteTtlHours,
        replyTimeoutMinutes: task.replyTimeoutMinutes,
      };
      void publishBuyerProcurementTaskInquiry(task, input)
        .then((result) => {
          const feedback = buyerTaskPublishMessage(task, result);
          const nextStep = buyerTaskPublishStep(result);
          if (!isVisibleBuyerProcurementTask(result.task)) {
            setPublishedTaskIds((current) => new Set(current).add(task.id));
          }
          appendAssistantMessageRef.current(feedback, "采购分流");
          showWorkflowToastRef.current("拆单已提交", nextStep, feedback);
          touchSessionRef.current(sessionId);
        })
        .catch((publishError: unknown) => {
          appendAssistantMessageRef.current(
            publishError instanceof Error ? publishError.message : "发布询价失败",
            "采购询价",
          );
          touchSessionRef.current(sessionId);
        })
        .finally(() => setWorkflowSubmittingRef.current(false));
    },
    [sessionId],
  );

  return {
    publishedTaskIds,
    refreshBuyerTaskSplitDetail,
    publishBuyerTaskInquiry,
  };
}

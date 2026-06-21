"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type {
  InteractionRequest,
  MessageWidget,
  UIAction,
} from "@/components/AiRichMessage";
import {
  generateProductionWorkOrders,
  listProductionWorkOrderCandidates,
  type ProductionWorkOrderCandidateQuery,
  type ProductionWorkOrderGenerateResult,
} from "@/lib/api";
import {
  EMPTY_GENERATED_WORK_ORDER_CARD,
  EMPTY_WORK_ORDER_GENERATION_PANEL,
  blockedWorkOrderReasonMessage,
  buildGeneratedWorkOrdersWidget,
  buildWorkOrderGenerationWidget,
  extractWorkOrderCandidateQuery,
  formatGeneratedWorkOrderNumbers,
  generatedWorkOrderCardStateFromWidget,
  normalizeProductionWorkOrderCandidate,
  workOrderGenerationStateFromWidget,
  workOrderGenerateCount,
  workOrderGenerationIntent,
  workOrderPreplanSuggestionActions,
  type GeneratedWorkOrderCardState,
  type WorkOrderCandidateRow,
  type WorkOrderGenerationMode,
  type WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";

type AppendAssistantMessage = (
  content: string,
  meta: string,
  widgets?: MessageWidget[],
  interaction?: InteractionRequest,
  uiActions?: UIAction[],
) => string;

type UseProductionWorkOrderGenerationOptions = {
  sessionId: string;
  enabled: boolean;
  stateGeneration: Record<string, unknown> | null;
  fallbackMoldNo?: string | null;
  messages?: Array<{ id: string; role: "assistant" | "user"; widgets?: MessageWidget[] }>;
  appendUserMessage: (content: string) => void;
  appendAssistantMessage: AppendAssistantMessage;
  setBusy: (busy: boolean) => void;
  touchSession: (sessionId: string) => void;
};

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

export function useProductionWorkOrderGeneration({
  sessionId,
  enabled,
  stateGeneration,
  fallbackMoldNo,
  messages = [],
  appendUserMessage,
  appendAssistantMessage,
  setBusy,
  touchSession,
}: UseProductionWorkOrderGenerationOptions) {
  const [workOrderGenerationPanel, setWorkOrderGenerationPanel] = useState<WorkOrderGenerationPanelState>(
    EMPTY_WORK_ORDER_GENERATION_PANEL,
  );
  const [generatedWorkOrderCard, setGeneratedWorkOrderCard] = useState<GeneratedWorkOrderCardState>(
    EMPTY_GENERATED_WORK_ORDER_CARD,
  );
  const restoredFromMessagesRef = useRef(false);

  useEffect(() => {
    restoredFromMessagesRef.current = false;
    setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
    setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
  }, [enabled, sessionId]);

  useEffect(() => {
    if (!enabled || restoredFromMessagesRef.current || messages.length === 0) {
      return;
    }
    restoredFromMessagesRef.current = true;
    let restoredPanel: WorkOrderGenerationPanelState | null = null;
    let restoredResult: GeneratedWorkOrderCardState | null = null;
    for (const message of messages) {
      if (message.role !== "assistant") {
        continue;
      }
      for (const widget of message.widgets ?? []) {
        restoredPanel = workOrderGenerationStateFromWidget(widget, message.id) ?? restoredPanel;
        restoredResult = generatedWorkOrderCardStateFromWidget(widget, message.id) ?? restoredResult;
      }
    }
    if (restoredPanel) {
      setWorkOrderGenerationPanel((current) => (current.visible ? current : restoredPanel));
    }
    if (restoredResult) {
      setGeneratedWorkOrderCard((current) => (current.visible ? current : restoredResult));
    }
  }, [enabled, messages]);

  useEffect(() => {
    if (!enabled || !stateGeneration) {
      return;
    }
    const result = getRecord(stateGeneration.result);
    if (!result) {
      return;
    }
    const query = (getRecord(stateGeneration.query) ?? {}) as ProductionWorkOrderCandidateQuery;
    setWorkOrderGenerationPanel((current) => current.visible ? current : {
      visible: true,
      mode: "inline",
      loading: false,
      submitting: false,
      query,
      candidates: [],
      selectedPartIds: [],
      error: null,
      result: result as ProductionWorkOrderGenerateResult,
      anchorMessageId: null,
    });
    setGeneratedWorkOrderCard((current) => (current.visible ? current : EMPTY_GENERATED_WORK_ORDER_CARD));
  }, [enabled, stateGeneration]);

  const setWorkOrderGenerationLoading = useCallback(
    (query: ProductionWorkOrderCandidateQuery, mode: WorkOrderGenerationMode) => {
      setWorkOrderGenerationPanel({
        visible: true,
        mode,
        loading: true,
        submitting: false,
        query,
        candidates: [],
        selectedPartIds: [],
        error: null,
        result: null,
        anchorMessageId: null,
      });
    },
    [],
  );

  const fetchCandidates = useCallback(
    async (query: ProductionWorkOrderCandidateQuery) => {
      const rows = (await listProductionWorkOrderCandidates(sessionId, query))
        .map((item) => normalizeProductionWorkOrderCandidate(item))
        .filter((item): item is WorkOrderCandidateRow => Boolean(item));
      touchSession(sessionId);
      return rows;
    },
    [sessionId, touchSession],
  );

  const loadCandidates = useCallback(
    async (
      query: ProductionWorkOrderCandidateQuery,
      mode: WorkOrderGenerationMode,
      options: { showLoading?: boolean } = {},
    ) => {
      const showLoading = options.showLoading !== false;
      if (showLoading) {
        setWorkOrderGenerationLoading(query, mode);
      }
      try {
        const rows = await fetchCandidates(query);
        const selectableIds = rows.filter((item) => item.selectable).map((item) => item.partId);
        if (selectableIds.length === 0) {
          setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
          appendAssistantMessage(blockedWorkOrderReasonMessage(rows), "生产工单");
          return;
        }
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          mode,
          visible: true,
          loading: false,
          candidates: rows,
          selectedPartIds: selectableIds,
          error: null,
        }));
        const anchorMessageId = appendAssistantMessage(
          `找到 ${selectableIds.length} 个可下工单零件，已在下方卡片展示，可全选或调整后批量下达。`,
          "生产工单",
          [
            buildWorkOrderGenerationWidget({
              candidates: rows,
              query,
              selectedPartIds: selectableIds,
            }),
          ],
        );
        setWorkOrderGenerationPanel((current) => ({ ...current, anchorMessageId }));
      } catch (error) {
        if (!showLoading) {
          setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
          appendAssistantMessage(
            error instanceof Error ? error.message : "生产工单候选读取失败。",
            "生产工单",
          );
          return;
        }
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          mode,
          loading: false,
          candidates: [],
          selectedPartIds: [],
          error: error instanceof Error ? error.message : "生产工单候选读取失败。",
        }));
      }
    },
    [appendAssistantMessage, fetchCandidates, setWorkOrderGenerationLoading],
  );

  const openPanel = useCallback(
    (content: string, mode: WorkOrderGenerationMode = "inline") => {
      appendUserMessage(content);
      const query = extractWorkOrderCandidateQuery(content, fallbackMoldNo);
      setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
      setBusy(true);
      void loadCandidates(query, mode, { showLoading: false }).finally(() => setBusy(false));
    },
    [appendUserMessage, fallbackMoldNo, loadCandidates, setBusy],
  );

  const directGenerate = useCallback(
    async (content: string) => {
      appendUserMessage(content);
      const query = extractWorkOrderCandidateQuery(content, fallbackMoldNo);
      setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
      setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
      setBusy(true);
      try {
        const rows = await fetchCandidates(query);
        const selectableIds = rows.filter((item) => item.selectable).map((item) => item.partId);
        if (selectableIds.length === 0) {
          appendAssistantMessage(blockedWorkOrderReasonMessage(rows), "生产工单");
          return;
        }
        const result = await generateProductionWorkOrders(sessionId, {
          partIds: selectableIds,
          targets: selectableIds.map((partId) => ({ targetType: "part", partId })),
          candidateQuery: query,
        });
        const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
        const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
        const anchorMessageId = appendAssistantMessage(
          `已下达生产工单 ${generatedCount} 张，${formatGeneratedWorkOrderNumbers(result)}${
            skippedCount > 0 ? `；未下达 ${skippedCount} 个零件` : ""
          }。下方卡片可查看本次工单。`,
          "生产工单",
          [buildGeneratedWorkOrdersWidget({ query, result })],
          undefined,
          workOrderPreplanSuggestionActions(query, result),
        );
        setGeneratedWorkOrderCard({
          visible: true,
          result,
          query,
          anchorMessageId,
        });
        touchSession(sessionId);
      } catch (error) {
        appendAssistantMessage(
          error instanceof Error ? error.message : "生产工单直接下达失败。",
          "生产工单",
        );
      } finally {
        setBusy(false);
      }
    },
    [appendAssistantMessage, appendUserMessage, fallbackMoldNo, fetchCandidates, sessionId, setBusy, touchSession],
  );

  const refreshPanel = useCallback(() => {
    if (
      !workOrderGenerationPanel.visible ||
      workOrderGenerationPanel.loading ||
      workOrderGenerationPanel.submitting
    ) {
      return;
    }
    void loadCandidates(workOrderGenerationPanel.query, workOrderGenerationPanel.mode);
  }, [loadCandidates, workOrderGenerationPanel]);

  const toggleCandidate = useCallback((partId: number) => {
    setWorkOrderGenerationPanel((current) => {
      if (current.submitting) {
        return current;
      }
      const selected = new Set(current.selectedPartIds);
      if (selected.has(partId)) {
        selected.delete(partId);
      } else if (current.candidates.some((item) => item.partId === partId && item.selectable)) {
        selected.add(partId);
      }
      return { ...current, selectedPartIds: Array.from(selected) };
    });
  }, []);

  const toggleAllCandidates = useCallback(() => {
    setWorkOrderGenerationPanel((current) => {
      if (current.submitting) {
        return current;
      }
      const selectableIds = current.candidates.filter((item) => item.selectable).map((item) => item.partId);
      const selected = new Set(current.selectedPartIds);
      const allSelected = selectableIds.length > 0 && selectableIds.every((partId) => selected.has(partId));
      return { ...current, selectedPartIds: allSelected ? [] : selectableIds };
    });
  }, []);

  const submit = useCallback(() => {
    const partIds = workOrderGenerationPanel.selectedPartIds;
    if (!partIds.length) {
      appendAssistantMessage("请先勾选要生成工单的零件，或点击“全选可生成”。", "生产工单");
      return;
    }
    setWorkOrderGenerationPanel((current) => ({ ...current, submitting: true, error: null, result: null }));
    const candidateQuery = workOrderGenerationPanel.query;
    void generateProductionWorkOrders(sessionId, {
      partIds,
      targets: partIds.map((partId) => ({ targetType: "part", partId })),
      candidateQuery,
    })
      .then((result) => {
        const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
        const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
        const anchorMessageId = appendAssistantMessage(
          `已生成 ${generatedCount} 张工单，${formatGeneratedWorkOrderNumbers(result)}${
            skippedCount > 0 ? `；未生成 ${skippedCount} 个零件` : ""
          }。`,
          "生产工单",
          [buildGeneratedWorkOrdersWidget({ query: candidateQuery, result })],
          undefined,
          workOrderPreplanSuggestionActions(candidateQuery, result),
        );
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          submitting: false,
          selectedPartIds: [],
          result: null,
        }));
        setGeneratedWorkOrderCard({
          visible: true,
          result,
          query: candidateQuery,
          anchorMessageId,
        });
        touchSession(sessionId);
        void listProductionWorkOrderCandidates(sessionId, candidateQuery)
          .then((rows) => {
            const normalizedRows = rows
              .map((item) => normalizeProductionWorkOrderCandidate(item))
              .filter((item): item is WorkOrderCandidateRow => Boolean(item));
            setWorkOrderGenerationPanel((current) => ({
              ...current,
              candidates: normalizedRows,
            }));
          })
          .catch(() => {
            // 生成成功后的刷新失败不覆盖提交结果。
          });
      })
      .catch((error: unknown) => {
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          submitting: false,
          error: error instanceof Error ? error.message : "生产工单生成失败。",
        }));
      });
  }, [appendAssistantMessage, sessionId, touchSession, workOrderGenerationPanel]);

  const dismissForMessage = useCallback((content: string) => {
    setWorkOrderGenerationPanel((current) => {
      if (!current.visible || current.submitting || workOrderGenerationIntent(content)) {
        return current;
      }
      return EMPTY_WORK_ORDER_GENERATION_PANEL;
    });
  }, []);

  return {
    workOrderGenerationPanel,
    generatedWorkOrderCard,
    openPanel,
    directGenerate,
    refreshPanel,
    toggleCandidate,
    toggleAllCandidates,
    submit,
    dismissForMessage,
  };
}

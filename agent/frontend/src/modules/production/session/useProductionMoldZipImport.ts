"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  getProductionMoldZipImportTask,
  importProductionMoldZip,
} from "@/lib/api";
import {
  isMoldZipImportFinished,
  moldZipPollInterval,
  moldZipProgressPercent,
  normalizeMoldZipProgress,
  type MoldZipProgress,
} from "@/modules/production/moldZip/MoldZipImportProgress";
import { productionUploadValidationMessage } from "@/modules/production/upload/productionUploadTypes";

type UseProductionMoldZipImportOptions = {
  sessionId: string;
  enabled: boolean;
  stateImport: Record<string, unknown> | null;
  appendAssistantMessage: (content: string, meta: string) => void;
  touchSession: (sessionId: string) => void;
};

function stateText(source: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = source[key];
    if (value !== null && value !== undefined && value !== "") {
      return String(value);
    }
  }
  return null;
}

export function useProductionMoldZipImport({
  sessionId,
  enabled,
  stateImport,
  appendAssistantMessage,
  touchSession,
}: UseProductionMoldZipImportOptions) {
  const [progress, setProgress] = useState<MoldZipProgress | null>(null);
  const [displayPercent, setDisplayPercent] = useState(0);
  const pollTimerRef = useRef<number | null>(null);
  const progressAnimationTimerRef = useRef<number | null>(null);
  const displayPercentRef = useRef(0);
  const completionNotifiedRef = useRef("");
  const appendAssistantMessageRef = useRef(appendAssistantMessage);
  const touchSessionRef = useRef(touchSession);
  const pollTaskRef = useRef<(taskId: string, fallback: MoldZipProgress) => void>(() => undefined);
  const schedulePollRef = useRef<(nextProgress: MoldZipProgress) => void>(() => undefined);

  useEffect(() => {
    appendAssistantMessageRef.current = appendAssistantMessage;
    touchSessionRef.current = touchSession;
  }, [appendAssistantMessage, touchSession]);

  const setDisplayPercentValue = useCallback((value: number) => {
    const normalized = Math.min(100, Math.max(0, Number(value) || 0));
    displayPercentRef.current = normalized;
    setDisplayPercent(normalized);
  }, []);

  const clearProgressAnimationTimer = useCallback(() => {
    if (progressAnimationTimerRef.current !== null) {
      window.clearInterval(progressAnimationTimerRef.current);
      progressAnimationTimerRef.current = null;
    }
  }, []);

  const syncProgressPercent = useCallback(
    (target: number, options: { immediate?: boolean } = {}) => {
      const { immediate = false } = options;
      const normalizedTarget = Math.min(100, Math.max(0, Number(target) || 0));
      clearProgressAnimationTimer();

      if (immediate || normalizedTarget <= displayPercentRef.current) {
        setDisplayPercentValue(normalizedTarget);
        return;
      }

      progressAnimationTimerRef.current = window.setInterval(() => {
        const current = displayPercentRef.current;
        const delta = normalizedTarget - current;
        if (delta <= 0.03) {
          setDisplayPercentValue(normalizedTarget);
          clearProgressAnimationTimer();
          return;
        }

        const step = Math.max(0.05, Math.min(0.35, delta / 60));
        setDisplayPercentValue(Math.min(normalizedTarget, Math.round((current + step) * 10) / 10));
      }, 50);
    },
    [clearProgressAnimationTimer, setDisplayPercentValue],
  );

  const clearPollTimer = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const notifyCompletion = useCallback((nextProgress: MoldZipProgress) => {
    if (!isMoldZipImportFinished(nextProgress.status)) {
      return;
    }
    const notifyKey = `${nextProgress.taskId ?? nextProgress.moldNo ?? nextProgress.zipFileName ?? "mold-zip"}:${
      nextProgress.status
    }`;
    if (completionNotifiedRef.current === notifyKey) {
      return;
    }
    completionNotifiedRef.current = notifyKey;

    const moldName = nextProgress.moldNo || nextProgress.zipFileName || "模具 ZIP";
    if (nextProgress.status === "completed") {
      appendAssistantMessageRef.current(
        `${moldName} 导入成功，ERP 的模具管理和零件管理已生成结果；已补齐 ${nextProgress.successPartCount}/${nextProgress.totalJsonFiles} 个零件。`,
        "模具ZIP导入",
      );
      return;
    }
    if (nextProgress.status === "partial_failed") {
      appendAssistantMessageRef.current(
        `${moldName} 已部分导入，ERP 已写入成功的模具和零件结果；失败 ${nextProgress.failedPartCount} 个，需查看失败摘要后处理。`,
        "模具ZIP导入",
      );
      return;
    }
    appendAssistantMessageRef.current(
      `${moldName} 导入失败：${nextProgress.errorSummary || "后台任务未完成，请查看导入进度卡片。"}`,
      "模具ZIP导入",
    );
  }, []);

  const schedulePoll = useCallback(
    (nextProgress: MoldZipProgress) => {
      const taskId = nextProgress.taskId;
      if (!taskId) {
        return;
      }
      const interval = moldZipPollInterval(nextProgress);
      if (interval <= 0) {
        notifyCompletion(nextProgress);
        return;
      }
      clearPollTimer();
      pollTimerRef.current = window.setTimeout(() => {
        pollTaskRef.current(taskId, nextProgress);
      }, interval);
    },
    [clearPollTimer, notifyCompletion],
  );

  const pollTask = useCallback(
    async (taskId: string, fallback: MoldZipProgress) => {
      try {
        const task = await getProductionMoldZipImportTask(sessionId, taskId);
        const nextProgress = normalizeMoldZipProgress(task, fallback);
        setProgress(nextProgress);
        touchSessionRef.current(sessionId);
        if (isMoldZipImportFinished(nextProgress.status)) {
          clearPollTimer();
          notifyCompletion(nextProgress);
          return;
        }
        schedulePollRef.current(nextProgress);
      } catch (error) {
        clearPollTimer();
        const failed = normalizeMoldZipProgress(null, {
          ...fallback,
          status: "failed",
          currentStage: "failed",
          errorSummary: error instanceof Error ? error.message : "模具 ZIP 导入进度读取失败。",
        });
        setProgress(failed);
        notifyCompletion(failed);
      }
    },
    [clearPollTimer, notifyCompletion, sessionId],
  );

  useEffect(() => {
    pollTaskRef.current = (taskId: string, fallback: MoldZipProgress) => {
      void pollTask(taskId, fallback);
    };
    schedulePollRef.current = schedulePoll;
  }, [pollTask, schedulePoll]);

  useEffect(() => {
    clearPollTimer();
    clearProgressAnimationTimer();
    setProgress(null);
    setDisplayPercentValue(0);
    completionNotifiedRef.current = "";
    return () => {
      clearPollTimer();
      clearProgressAnimationTimer();
    };
  }, [clearPollTimer, clearProgressAnimationTimer, enabled, sessionId, setDisplayPercentValue]);

  useEffect(() => {
    if (!enabled || !stateImport) {
      return;
    }
    const restored = normalizeMoldZipProgress(stateImport, {
      zipFileName: stateText(stateImport, "zipFileName", "zip_file_name"),
    });
    if (!restored.taskId && !restored.moldNo && !restored.zipFileName) {
      return;
    }
    if (isMoldZipImportFinished(restored.status)) {
      return;
    }
    setProgress((current) => {
      if (
        current?.taskId === restored.taskId &&
        current?.status === restored.status &&
        current?.processedPartCount === restored.processedPartCount &&
        current?.successPartCount === restored.successPartCount &&
        current?.failedPartCount === restored.failedPartCount
      ) {
        return current;
      }
      return restored;
    });
    syncProgressPercent(moldZipProgressPercent(restored), {
      immediate: isMoldZipImportFinished(restored.status),
    });
    if (restored.taskId && !isMoldZipImportFinished(restored.status)) {
      schedulePoll(restored);
    }
  }, [enabled, schedulePoll, sessionId, stateImport, syncProgressPercent]);

  useEffect(() => {
    const target = progress ? moldZipProgressPercent(progress) : 0;
    syncProgressPercent(target);
  }, [progress, syncProgressPercent]);

  const uploadMoldZip = useCallback(
    async (file: File) => {
      const validationMessage = productionUploadValidationMessage("mold_zip", file.name);
      if (validationMessage) {
        appendAssistantMessageRef.current(validationMessage, "模具ZIP导入");
        return;
      }

      clearPollTimer();
      const uploadingProgress = normalizeMoldZipProgress(null, {
        status: "uploading",
        currentStage: "uploading",
        zipFileName: file.name,
      });
      setProgress(uploadingProgress);
      const task = await importProductionMoldZip(sessionId, file);
      const nextProgress = normalizeMoldZipProgress(task, {
        ...uploadingProgress,
        status: "pending",
        currentStage: "pending",
      });
      if (!nextProgress.taskId) {
        throw new Error("模具 ZIP 导入接口没有返回任务 ID。");
      }
      setProgress(nextProgress);
      touchSessionRef.current(sessionId);
      schedulePoll(nextProgress);
    },
    [clearPollTimer, schedulePoll, sessionId],
  );

  const markFailed = useCallback((fileName: string, message: string) => {
    setProgress(
      normalizeMoldZipProgress(null, {
        status: "failed",
        currentStage: "failed",
        zipFileName: fileName,
        errorSummary: message,
      }),
    );
  }, []);

  return {
    moldZipProgress: progress,
    moldZipDisplayPercent: displayPercent,
    moldZipImportRunning: Boolean(progress?.taskId && !isMoldZipImportFinished(progress.status)),
    uploadMoldZip,
    markFailed,
  };
}

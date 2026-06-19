"use client";

import { Check, Loader2, XCircle } from "lucide-react";
import type { MoldZipImportTask } from "@/lib/api";

export type MoldZipProgress = {
  taskId: string | null;
  moldId: number | string | null;
  moldNo: string | null;
  status: string;
  currentStage: string | null;
  currentPartNo: string | null;
  totalJsonFiles: number;
  skeletonCreatedCount: number;
  processedPartCount: number;
  successPartCount: number;
  failedPartCount: number;
  errorSummary: string | null;
  zipFileName: string | null;
};

const MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT: Record<string, number> = {
  pending: 1,
  uploading: 1,
  preparing_workspace: 3,
  resolving_json_root: 5,
  collecting_json_files: 7,
  building_sheet_index: 8,
  building_nc_index: 9,
  awaiting_first_part: 10,
};

const MOLD_ZIP_PART_ENRICHING_START_PERCENT = 10;
const MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT = 95;
const MOLD_ZIP_REQUIREMENT_SYNCING_PERCENT = 99;

const MOLD_ZIP_STAGE_LABELS: Record<string, string> = {
  uploading: "上传 ZIP",
  pending: "等待后台任务启动",
  preparing_workspace: "准备导入工作区",
  resolving_json_root: "识别零件 JSON 目录",
  collecting_json_files: "收集零件 JSON 文件",
  building_sheet_index: "建立工程表索引",
  building_nc_index: "建立 NC 程序索引",
  awaiting_first_part: "等待进入第一条零件补齐",
  part_enriching: "逐零件补齐工艺与工时",
  requirement_syncing: "共享物料同步",
  completed: "全部完成",
  partial_failed: "部分失败",
  failed: "任务失败",
};

const MOLD_ZIP_STATUS_LABELS: Record<string, string> = {
  uploading: "上传中",
  pending: "导入中",
  preparing_workspace: "导入中",
  resolving_json_root: "导入中",
  collecting_json_files: "导入中",
  building_sheet_index: "导入中",
  awaiting_first_part: "导入中",
  part_enriching: "导入中",
  requirement_syncing: "同步物料",
  completed: "导入成功",
  partial_failed: "部分失败",
  failed: "导入失败",
};

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function moldZipTaskString(source: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getString(source[key])?.trim();
    if (value) {
      return value;
    }
  }
  return null;
}

function moldZipTaskNumber(source: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getNumberLike(source[key]);
    if (value !== null) {
      return value;
    }
  }
  return null;
}

export function normalizeMoldZipProgress(
  task: MoldZipImportTask | null | undefined,
  fallback: Partial<MoldZipProgress> = {},
): MoldZipProgress {
  const source = (task ?? {}) as Record<string, unknown>;
  const rawStatus = moldZipTaskString(source, "status") ?? fallback.status ?? "pending";
  const currentStage =
    moldZipTaskString(source, "currentStage", "current_stage") ?? fallback.currentStage ?? rawStatus;
  const totalJsonFiles = moldZipTaskNumber(source, "totalJsonFiles", "total_json_files") ?? fallback.totalJsonFiles ?? 0;
  const successPartCount =
    moldZipTaskNumber(source, "successPartCount", "success_part_count") ?? fallback.successPartCount ?? 0;
  const failedPartCount =
    moldZipTaskNumber(source, "failedPartCount", "failed_part_count") ?? fallback.failedPartCount ?? 0;
  const processedPartCount =
    moldZipTaskNumber(source, "processedPartCount", "processed_part_count") ??
    fallback.processedPartCount ??
    successPartCount + failedPartCount;
  const currentPartNo =
    moldZipTaskString(source, "currentPartNo", "current_part_no") ?? fallback.currentPartNo ?? null;
  const errorSummary = moldZipTaskString(source, "errorSummary", "error_summary") ?? fallback.errorSummary ?? null;
  const status = resolveMoldZipImportStatus({
    status: rawStatus,
    currentStage,
    currentPartNo,
    totalJsonFiles,
    processedPartCount,
    successPartCount,
    failedPartCount,
    errorSummary,
  });
  const rawMoldId = source.moldId ?? source.mold_id ?? fallback.moldId ?? null;
  const moldId = typeof rawMoldId === "string" || typeof rawMoldId === "number" ? rawMoldId : null;

  return {
    taskId: moldZipTaskString(source, "taskId", "task_id") ?? fallback.taskId ?? null,
    moldId,
    moldNo: moldZipTaskString(source, "moldNo", "mold_no") ?? fallback.moldNo ?? null,
    status,
    currentStage: resolveMoldZipImportStage({
      status,
      currentStage,
      processedPartCount,
      currentPartNo: currentPartNo ?? "",
    }),
    currentPartNo,
    totalJsonFiles,
    skeletonCreatedCount:
      moldZipTaskNumber(source, "skeletonCreatedCount", "skeleton_created_count") ??
      fallback.skeletonCreatedCount ??
      0,
    processedPartCount,
    successPartCount,
    failedPartCount,
    errorSummary,
    zipFileName:
      moldZipTaskString(source, "zipFileName", "zip_file_name") ??
      fallback.zipFileName ??
      null,
  };
}

export function resolveMoldZipImportStatus(progress: Partial<MoldZipProgress>) {
  const status = String(progress.status || "").trim();
  const currentStage = String(progress.currentStage || "").trim();
  const totalJsonFiles = getNumberLike(progress.totalJsonFiles) ?? 0;
  const processedPartCount = getNumberLike(progress.processedPartCount) ?? 0;
  const successPartCount = getNumberLike(progress.successPartCount) ?? 0;
  const failedPartCount = getNumberLike(progress.failedPartCount) ?? 0;
  const errorSummary = String(progress.errorSummary || "").trim();
  const completedPartCount = successPartCount + failedPartCount;
  const stillEnriching =
    currentStage === "part_enriching" ||
    currentStage === "awaiting_first_part" ||
    Boolean(progress.currentPartNo);
  const hasKnownUnfinishedParts = totalJsonFiles > 0 && completedPartCount < totalJsonFiles;

  if (status === "completed" && hasKnownUnfinishedParts) {
    return "part_enriching";
  }

  if (status === "partial_failed" && hasKnownUnfinishedParts && !errorSummary) {
    return "part_enriching";
  }

  if (
    status === "failed" &&
    totalJsonFiles > 0 &&
    processedPartCount < totalJsonFiles &&
    failedPartCount <= 0 &&
    !errorSummary
  ) {
    return "part_enriching";
  }

  if ((status === "completed" || status === "partial_failed") && stillEnriching && hasKnownUnfinishedParts) {
    return "part_enriching";
  }

  return status;
}

export function resolveMoldZipImportStage(progress: Partial<MoldZipProgress>) {
  const currentStage = String(progress.currentStage || "").trim();
  const status = resolveMoldZipImportStatus(progress);
  if (
    status === "part_enriching" &&
    (currentStage === "completed" || currentStage === "partial_failed" || currentStage === "failed")
  ) {
    return "part_enriching";
  }
  if (currentStage) {
    return currentStage;
  }

  if (status === "part_enriching") {
    const processedPartCount = getNumberLike(progress.processedPartCount) ?? 0;
    if (processedPartCount > 0 || progress.currentPartNo) {
      return "part_enriching";
    }
    return "pending";
  }

  return status;
}

export function moldZipProgressPercent(progress: MoldZipProgress) {
  const status = resolveMoldZipImportStatus(progress);
  const stage = resolveMoldZipImportStage(progress);
  const totalJsonFiles = progress.totalJsonFiles;

  if (status === "completed" || status === "partial_failed" || status === "failed") {
    return 100;
  }
  if (stage === "requirement_syncing" || status === "requirement_syncing") {
    return MOLD_ZIP_REQUIREMENT_SYNCING_PERCENT;
  }
  if (Object.prototype.hasOwnProperty.call(MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT, stage)) {
    return MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT[stage];
  }
  if (stage === "part_enriching" || status === "part_enriching") {
    if (totalJsonFiles <= 0) {
      return MOLD_ZIP_PART_ENRICHING_START_PERCENT;
    }
    const completedPartCount = Math.max(
      progress.processedPartCount,
      progress.successPartCount + progress.failedPartCount,
    );
    const ratio = Math.min(1, Math.max(0, completedPartCount / totalJsonFiles));
    const raw =
      MOLD_ZIP_PART_ENRICHING_START_PERCENT +
      ratio * (MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT - MOLD_ZIP_PART_ENRICHING_START_PERCENT);
    return Math.round(Math.min(MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT, Math.max(10, raw)) * 10) / 10;
  }
  if (totalJsonFiles <= 0) {
    return 0;
  }
  return Math.round(Math.min(99, Math.max(0, (progress.processedPartCount / totalJsonFiles) * 100)) * 10) / 10;
}

function moldZipStageLabel(progress: MoldZipProgress) {
  return MOLD_ZIP_STAGE_LABELS[resolveMoldZipImportStage(progress)] ?? "-";
}

function moldZipStatusLabel(progress: MoldZipProgress) {
  return MOLD_ZIP_STATUS_LABELS[resolveMoldZipImportStatus(progress)] ?? "导入中";
}

function formatMoldZipProgressPercent(percentage: number) {
  if (percentage >= 100 || Number.isInteger(percentage)) {
    return `${Math.round(percentage)}%`;
  }
  return `${percentage.toFixed(1)}%`;
}

export function isMoldZipImportFinished(status: string | null | undefined) {
  const resolvedStatus = resolveMoldZipImportStatus({ status: status ?? "" });
  return resolvedStatus === "completed" || resolvedStatus === "partial_failed" || resolvedStatus === "failed";
}

export function moldZipPollInterval(progress: MoldZipProgress) {
  const status = resolveMoldZipImportStatus(progress);
  const stage = resolveMoldZipImportStage(progress);
  if (isMoldZipImportFinished(status)) {
    return 0;
  }
  if (stage === "part_enriching") {
    return 1500;
  }
  return 1500;
}

export function ProductionMoldZipImportCard({
  displayPercent,
  progress,
}: {
  displayPercent: number;
  progress: MoldZipProgress;
}) {
  const percentLabel = formatMoldZipProgressPercent(displayPercent);
  const status = resolveMoldZipImportStatus(progress);
  const isFinished = isMoldZipImportFinished(status);
  const hasFailure = status === "failed" || status === "partial_failed";

  return (
    <section className="mold-zip-progress-card" data-status={status}>
      <div className="mold-zip-progress-card__header">
        <div>
          <span>模具 ZIP 导入进度</span>
          <strong>{progress.moldNo || progress.zipFileName || "模具 ZIP"}</strong>
        </div>
        <span className="mold-zip-progress-card__badge" data-status={status}>
          {isFinished ? (
            hasFailure ? (
              <XCircle size={14} />
            ) : (
              <Check size={14} />
            )
          ) : (
            <Loader2 className="spin" size={14} />
          )}
          {moldZipStatusLabel(progress)}
        </span>
      </div>
      <div className="mold-zip-progress-card__progress" aria-label={`导入进度 ${percentLabel}`}>
        <div className="mold-zip-progress-card__track">
          <span style={{ width: `${displayPercent}%` }} />
        </div>
        <strong>{percentLabel}</strong>
      </div>
      <div className="mold-zip-progress-card__meta">
        <div>
          <span>当前阶段</span>
          <strong>{moldZipStageLabel(progress)}</strong>
        </div>
        <div>
          <span>当前零件</span>
          <strong>{progress.currentPartNo || "-"}</strong>
        </div>
        <div>
          <span>骨架落库</span>
          <strong>
            {progress.skeletonCreatedCount}/{progress.totalJsonFiles}
          </strong>
        </div>
        <div>
          <span>已补齐</span>
          <strong>
            {progress.successPartCount}/{progress.totalJsonFiles}
          </strong>
        </div>
        <div>
          <span>失败数</span>
          <strong data-danger={progress.failedPartCount > 0}>{progress.failedPartCount}</strong>
        </div>
      </div>
      {progress.errorSummary ? (
        <div className="mold-zip-progress-card__alert" title={progress.errorSummary}>
          {progress.errorSummary}
        </div>
      ) : null}
    </section>
  );
}

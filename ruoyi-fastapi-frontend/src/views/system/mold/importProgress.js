const PRE_FIRST_PART_STAGE_PERCENT = {
  pending: 1,
  preparing_workspace: 3,
  resolving_json_root: 5,
  collecting_json_files: 7,
  building_sheet_index: 8,
  building_nc_index: 9,
  awaiting_first_part: 10,
};

const PART_ENRICHING_START_PERCENT = 10;
const REQUIREMENT_SYNCING_START_PERCENT = 95;
const REQUIREMENT_SYNCING_PERCENT = 99;

const STAGE_LABELS = {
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

function toNumber(value, fallback = 0) {
  const next = Number(value);
  return Number.isFinite(next) ? next : fallback;
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function roundToOneDecimal(value) {
  return Math.round(value * 10) / 10;
}

function resolveImportProgressStatus(progress = {}) {
  const status = String(progress.status || "").trim();
  const totalJsonFiles = toNumber(progress.totalJsonFiles);
  const processedPartCount = toNumber(progress.processedPartCount);
  const failedPartCount = toNumber(progress.failedPartCount);
  const errorSummary = String(progress.errorSummary || "").trim();
  const looksLikeTransientFailedState = (
    (status === "failed" || status === "partial_failed")
    && totalJsonFiles > 0
    && processedPartCount < totalJsonFiles
    && failedPartCount <= 0
    && !errorSummary
  );

  if (looksLikeTransientFailedState) {
    return "part_enriching";
  }
  return status;
}

export function resolveImportProgressStage(progress = {}) {
  const currentStage = String(progress.currentStage || "").trim();
  if (currentStage) {
    return currentStage;
  }

  const status = resolveImportProgressStatus(progress);
  if (status === "part_enriching") {
    const processedPartCount = toNumber(progress.processedPartCount);
    if (processedPartCount > 0 || progress.currentPartNo) {
      return "part_enriching";
    }
    return "pending";
  }

  return status;
}

export function getImportProgressStageLabel(progressOrStage) {
  const stage = typeof progressOrStage === "string"
    ? progressOrStage
    : resolveImportProgressStage(progressOrStage);
  return STAGE_LABELS[String(stage || "")] || "-";
}

export function getImportProgressPollInterval(progress = {}) {
  const status = resolveImportProgressStatus(progress);
  const stage = resolveImportProgressStage(progress);

  if (status === "completed" || status === "partial_failed" || status === "failed") {
    return 0;
  }
  if (stage === "part_enriching") {
    return 500;
  }
  if (stage === "requirement_syncing") {
    return 1000;
  }
  return 1000;
}

export function getImportProgressPercent(progress = {}) {
  const status = resolveImportProgressStatus(progress);
  const stage = resolveImportProgressStage(progress);
  const totalJsonFiles = toNumber(progress.totalJsonFiles);

  if (status === "completed" || status === "partial_failed" || status === "failed") {
    return 100;
  }
  if (stage === "requirement_syncing" || status === "requirement_syncing") {
    return REQUIREMENT_SYNCING_PERCENT;
  }
  if (Object.hasOwn(PRE_FIRST_PART_STAGE_PERCENT, stage)) {
    return PRE_FIRST_PART_STAGE_PERCENT[stage];
  }
  if (stage === "part_enriching" || status === "part_enriching") {
    if (totalJsonFiles <= 0) {
      return PART_ENRICHING_START_PERCENT;
    }
    const processedPartCount = toNumber(progress.processedPartCount);
    const ratio = clamp(processedPartCount / totalJsonFiles, 0, 1);
    return roundToOneDecimal(
      clamp(
        PART_ENRICHING_START_PERCENT + ratio * (REQUIREMENT_SYNCING_START_PERCENT - PART_ENRICHING_START_PERCENT),
        PART_ENRICHING_START_PERCENT,
        REQUIREMENT_SYNCING_START_PERCENT,
      ),
    );
  }
  if (totalJsonFiles <= 0) {
    return 0;
  }

  const processedPartCount = toNumber(progress.processedPartCount);
  return roundToOneDecimal(clamp((processedPartCount / totalJsonFiles) * 100, 0, 99));
}

export function normalizeImportProgressTask(task = {}) {
  const status = resolveImportProgressStatus(task);
  return {
    taskId: task.taskId || "",
    moldId: task.moldId,
    moldNo: task.moldNo || "",
    status,
    currentStage: resolveImportProgressStage({ ...task, status }),
    currentPartNo: task.currentPartNo || "",
    totalJsonFiles: toNumber(task.totalJsonFiles),
    skeletonCreatedCount: toNumber(task.skeletonCreatedCount),
    processedPartCount: toNumber(task.processedPartCount),
    successPartCount: toNumber(task.successPartCount),
    failedPartCount: toNumber(task.failedPartCount),
    errorSummary: task.errorSummary || "",
  };
}

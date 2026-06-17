<template>
  <div class="app-container design-upload-page">
    <upload-drop-zone
      :sheet-type="sheetType"
      @change-type="handleSheetTypeChange"
      @files-selected="handleFilesSelected"
    />

    <mold-repair-result-card
      v-for="card in moldRepairCards"
      :key="card.id"
      :card="card"
      @remove="removeMoldRepairCard"
      @view-exceptions="goExceptionReport"
    />

    <upload-result-card
      v-for="card in cards"
      :key="card.sessionId"
      :card="card"
      @confirm-import="handleConfirmImport"
      @cancel="handleCancelCard"
    />
  </div>
</template>

<script setup name="DesignUpload">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElLoading, ElMessage } from "element-plus";

import { confirmDesignUploadImport, parseDesignUpload, uploadMoldRepairDrawing } from "@/api/design/upload";
import UploadDropZone from "./components/UploadDropZone.vue";
import UploadResultCard from "./components/UploadResultCard.vue";
import MoldRepairResultCard from "./components/MoldRepairResultCard.vue";

const route = useRoute();
const router = useRouter();
const allowedSheetTypes = new Set(["steel", "hardware", "mold_repair"]);
const sheetType = ref(normalizeSheetType(route.query.sheetType));
const cards = ref([]);
const moldRepairCards = ref([]);
const DESIGN_UPLOAD_FILENAME_PATTERN = /^M\d{6}-P/i;
const DESIGN_UPLOAD_FILENAME_HINT = "需以 M + 6 位数字 + -P 开头，例如 M250238-P5料单.xlsx";

function normalizeCard(source = {}) {
  return {
    sessionId: Number(source.sessionId ?? source.session_id ?? 0),
    fileName: source.fileName ?? source.file_name ?? "",
    sheetType: source.sheetType ?? source.sheet_type ?? "",
    moldCode: source.moldCode ?? source.mold_code ?? "",
    moldCodeMatched: Boolean(source.moldCodeMatched ?? source.mold_code_matched),
    warnings: Array.isArray(source.warnings) ? source.warnings : [],
    errors: Array.isArray(source.errors) ? source.errors : [],
    techRequirements: source.techRequirements ?? source.tech_requirements ?? null,
    previewRows: Array.isArray(source.previewRows) ? source.previewRows : [],
    canImport: Boolean(source.canImport ?? source.can_import),
    duplicateUpload: Boolean(source.duplicateUpload ?? source.duplicate_upload),
    duplicateRequestNo: source.duplicateRequestNo ?? source.duplicate_request_no ?? "",
    totalQuantity: Number(source.totalQuantity ?? source.total_quantity ?? 0),
    expectedDate: source.expectedDate ?? source.expected_date ?? "",
    designOrderType: source.designOrderType ?? source.design_order_type ?? "new_model",
    designOrderSubType: source.designOrderSubType ?? source.design_order_sub_type ?? "",
    urgencyLevel: source.urgencyLevel ?? source.urgency_level ?? "normal",
    requestNo: source.requestNo ?? source.request_no ?? "",
    statusText: source.statusText ?? source.status_text ?? "",
  };
}

function normalizeMoldRepairCard(source = {}, fileName = "") {
  return {
    id: `${Date.now()}-${fileName}`,
    fileName: source.fileName ?? source.file_name ?? fileName,
    factoryModel: source.factoryModel ?? source.factory_model ?? "",
    oldDxf: source.oldDxf ?? source.old_dxf ?? "",
    summaryModify: Number(source.summaryModify ?? source.summary_modify ?? 0),
    summaryAdd: Number(source.summaryAdd ?? source.summary_add ?? 0),
    summaryDelete: Number(source.summaryDelete ?? source.summary_delete ?? 0),
    totalExceptions: Number(source.totalExceptions ?? source.total_exceptions ?? 0),
    exceptions: Array.isArray(source.exceptions) ? source.exceptions : [],
    warnings: Array.isArray(source.warnings) ? source.warnings : [],
    statusText: source.message ?? "已上报异常",
  };
}

function updateCard(sessionId, patch) {
  cards.value = cards.value.map((item) => (item.sessionId === sessionId ? { ...item, ...patch } : item));
}

function handleCancelCard(card) {
  cards.value = cards.value.filter((item) => item.sessionId !== card.sessionId);
}

function removeMoldRepairCard(card) {
  moldRepairCards.value = moldRepairCards.value.filter((item) => item.id !== card.id);
}

function normalizeSheetType(value) {
  const raw = Array.isArray(value) ? value[0] : value;
  const normalized = String(raw || "").trim();
  return allowedSheetTypes.has(normalized) ? normalized : "hardware";
}

function goExceptionReport(card = {}, exceptionRow = null) {
  const firstException = exceptionRow || (Array.isArray(card.exceptions) ? card.exceptions[0] : null);
  router.push({
    path: "/scheduling/planning/exception-center",
    query: {
      sourceType: "design",
      type: "mold_repair_modify",
      moldNo: card.factoryModel || undefined,
      partNo: firstException?.partNo || firstException?.partKey || undefined,
      exceptionId: firstException?.exceptionId || undefined,
    },
  });
}

function isValidDesignUploadFileName(fileName) {
  return DESIGN_UPLOAD_FILENAME_PATTERN.test(String(fileName || "").trim());
}

function getInvalidDesignUploadFiles(files = []) {
  return files.filter((file) => !isValidDesignUploadFileName(file?.name));
}

function handleSheetTypeChange(value) {
  const nextType = normalizeSheetType(value);
  sheetType.value = nextType;
  if (normalizeSheetType(route.query.sheetType) === nextType) {
    return;
  }
  router.replace({
    query: {
      ...route.query,
      sheetType: nextType,
    },
  });
}

async function handleMoldRepairUpload(file) {
  const formData = new FormData();
  formData.append("file", file);
  const loading = ElLoading.service({
    lock: true,
    text: "正在解析改模图纸并创建异常，请稍候...",
    background: "rgba(0, 0, 0, 0.35)",
  });
  try {
    const response = await uploadMoldRepairDrawing(formData);
    const data = response.data || response;
    moldRepairCards.value.unshift(normalizeMoldRepairCard(data, file.name));
    ElMessage.success(data.message || `已创建 ${data.totalExceptions ?? 0} 条修模改模异常`);
  } catch (error) {
    ElMessage.error(error?.message || `修模改模处理失败：${file.name}`);
  } finally {
    loading.close();
  }
}

async function handleFilesSelected(files) {
  const invalidFiles = getInvalidDesignUploadFiles(files);
  if (invalidFiles.length) {
    invalidFiles.forEach((file) => {
      ElMessage.error(`文件名错误：${file.name}，${DESIGN_UPLOAD_FILENAME_HINT}`);
    });
  }

  const validFiles = files.filter((file) => isValidDesignUploadFileName(file?.name));
  if (!validFiles.length) {
    return;
  }

  if (sheetType.value === "mold_repair") {
    for (const file of validFiles) {
      await handleMoldRepairUpload(file);
    }
    return;
  }

  for (const file of validFiles) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("sheetType", sheetType.value);
    try {
      const response = await parseDesignUpload(formData);
      cards.value.unshift(normalizeCard(response.data || response));
      ElMessage.success(`已解析文件：${file.name}`);
    } catch (error) {
      ElMessage.error(error?.message || `解析失败：${file.name}`);
    }
  }
}

async function handleConfirmImport(card) {
  try {
    const response = await confirmDesignUploadImport({
      sessionId: card.sessionId,
      sheetType: card.sheetType,
      moldCode: card.moldCode,
      designOrderType: card.designOrderType || "new_model",
      designOrderSubType: card.designOrderSubType || "",
      urgencyLevel: card.urgencyLevel || "normal",
      expectedDate: card.expectedDate || "",
      previewRows: card.previewRows,
    });
    const data = response.data || response;
    updateCard(card.sessionId, {
      requestNo: data.draftNo ?? data.draft_no ?? data.requestNo ?? data.request_no ?? "",
      statusText: "已提交设计审批",
    });
    ElMessage.success(data.message || "已提交设计审批");
  } catch {
    // request interceptor shows the backend business error.
  }
}
</script>

<style scoped>
.design-upload-page {
  padding-bottom: 40px;
}
</style>

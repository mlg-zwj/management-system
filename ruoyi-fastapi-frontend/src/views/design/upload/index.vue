<template>
  <div class="app-container design-upload-page">
    <upload-drop-zone
      :sheet-type="sheetType"
      @change-type="handleSheetTypeChange"
      @files-selected="handleFilesSelected"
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
import { ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { confirmDesignUploadImport, parseDesignUpload } from "@/api/design/upload";
import UploadDropZone from "./components/UploadDropZone.vue";
import UploadResultCard from "./components/UploadResultCard.vue";

const route = useRoute();
const router = useRouter();
const allowedSheetTypes = new Set(["steel", "hardware"]);
const sheetType = ref(normalizeSheetType(route.query.sheetType));
const cards = ref([]);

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

function updateCard(sessionId, patch) {
  cards.value = cards.value.map((item) => (item.sessionId === sessionId ? { ...item, ...patch } : item));
}

function handleCancelCard(card) {
  cards.value = cards.value.filter((item) => item.sessionId !== card.sessionId);
}

function normalizeSheetType(value) {
  const raw = Array.isArray(value) ? value[0] : value;
  const normalized = String(raw || "").trim();
  return allowedSheetTypes.has(normalized) ? normalized : "hardware";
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

watch(
  () => route.query.sheetType,
  (value) => {
    sheetType.value = normalizeSheetType(value);
  },
);

async function handleFilesSelected(files) {
  for (const file of files) {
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
      requestNo: data.requestNo ?? data.request_no ?? "",
      statusText: "已导入请购",
    });
    ElMessage.success(data.message || "导入成功");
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

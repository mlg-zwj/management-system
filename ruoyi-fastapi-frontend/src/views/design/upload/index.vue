<template>
  <div class="app-container design-upload-page">
    <upload-drop-zone
      :sheet-type="sheetType"
      @change-type="sheetType = $event"
      @files-selected="handleFilesSelected"
    />

    <upload-result-card
      v-for="card in cards"
      :key="card.sessionId"
      :card="card"
      @confirm-import="handleConfirmImport"
      @change-submit="handleChangeSubmit"
      @cancel="handleCancelCard"
    />
  </div>
</template>

<script setup name="DesignUpload">
import { ref } from "vue";
import { ElMessage } from "element-plus";

import {
  confirmDesignUploadImport,
  parseDesignUpload,
  submitDesignUploadChange,
} from "@/api/design/upload";
import UploadDropZone from "./components/UploadDropZone.vue";
import UploadResultCard from "./components/UploadResultCard.vue";

const sheetType = ref("hardware");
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
    riskItems: Array.isArray(source.riskItems ?? source.risk_items) ? (source.riskItems ?? source.risk_items) : [],
    suggestions: Array.isArray(source.suggestions) ? source.suggestions : [],
    techRequirements: source.techRequirements ?? source.tech_requirements ?? null,
    technicalRequirements: Array.isArray(source.technicalRequirements ?? source.technical_requirements)
      ? (source.technicalRequirements ?? source.technical_requirements)
      : [],
    existingOrders: source.existingOrders ?? source.existing_orders ?? null,
    previewRows: Array.isArray(source.previewRows) ? source.previewRows : [],
    canImport: Boolean(source.canImport ?? source.can_import),
    hasExistingPurchaseContext: Boolean(source.hasExistingPurchaseContext ?? source.has_existing_purchase_context),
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
      hasExistingPurchaseContext: card.hasExistingPurchaseContext,
      importMode: "new_request",
      previewRows: card.previewRows,
    });
    const data = response.data || response;
    updateCard(card.sessionId, {
      requestNo: data.requestNo ?? data.request_no ?? "",
      statusText: "已导入请购",
    });
    ElMessage.success(data.message || "导入成功");
  } catch (error) {
    ElMessage.error(error?.message || "导入失败");
  }
}

async function handleChangeSubmit(card) {
  try {
    const response = await submitDesignUploadChange({
      sessionId: card.sessionId,
      sheetType: card.sheetType,
      moldCode: card.moldCode,
      previewRows: card.previewRows,
      changeType: card.changeType,
      changeSubType: card.changeSubType,
      reason: card.reason,
      urgency: card.urgency,
    });
    const data = response.data || response;
    updateCard(card.sessionId, {
      requestNo: data.requestNo ?? data.request_no ?? "",
      statusText: "已提交变更请购",
    });
    ElMessage.success(data.message || "变更提交成功");
  } catch (error) {
    ElMessage.error(error?.message || "变更提交失败");
  }
}
</script>

<style scoped>
.design-upload-page {
  padding-bottom: 40px;
}
</style>

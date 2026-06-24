<template>
  <el-card class="upload-result-card" shadow="never">
    <template #header>
      <div class="upload-result-card__header">
        <div>
          <div class="upload-result-card__title">{{ card.fileName }}</div>
          <div class="upload-result-card__meta">{{ typeLabel }} | 模具号：{{ localCard.moldCode || "-" }}</div>
        </div>
        <el-tag :type="cardStatusType">{{ cardStatusText }}</el-tag>
      </div>
    </template>

    <div class="upload-result-card__grid">
      <el-form-item label="模具号">
        <el-input v-model="localCard.moldCode" placeholder="请输入模具号" />
      </el-form-item>
      <el-form-item label="业务类型">
        <el-select v-model="localCard.designOrderType" @change="handleDesignOrderTypeChange">
          <el-option v-for="item in designOrderTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="加急状态">
        <el-select v-model="localCard.urgencyLevel">
          <el-option v-for="item in urgencyLevelOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="默认交期">
        <el-date-picker
          v-model="localCard.expectedDate"
          type="date"
          value-format="YYYY-MM-DD"
          format="YYYY-MM-DD"
          placeholder="请选择交期"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="总数量">
        <el-input :model-value="String(localCard.totalQuantity ?? 0)" readonly />
      </el-form-item>
    </div>

    <div v-if="card.errors?.length" class="upload-result-card__messages">
      <el-alert v-for="item in card.errors" :key="item" :title="item" type="error" :closable="false" show-icon />
    </div>

    <div v-if="card.warnings?.length" class="upload-result-card__messages">
      <el-alert v-for="item in card.warnings" :key="item" :title="item" type="warning" :closable="false" show-icon />
    </div>

    <upload-preview-table :rows="card.previewRows || []" :sheet-type="card.sheetType" />

    <div class="upload-result-card__actions">
      <el-button type="primary" :disabled="!localCard.canImport || !!card.errors?.length" @click="$emit('confirm-import', localCard)">
        确认导入
      </el-button>
      <el-button @click="$emit('cancel', localCard)">取消</el-button>
    </div>

    <div v-if="card.requestNo" class="upload-result-card__footer">
      当前结果：{{ card.requestNo }}{{ card.statusText ? ` | ${card.statusText}` : "" }}
    </div>
  </el-card>
</template>

<script setup name="UploadResultCard">
import { computed, ref, watch } from "vue";
import UploadPreviewTable from "./UploadPreviewTable.vue";

const props = defineProps({
  card: {
    type: Object,
    required: true,
  },
});

defineEmits(["confirm-import", "cancel"]);

function normalizeLocalCard(card) {
  const value = { ...card };
  const legacyRepairTypes = ["customer_change", "process_abnormal", "process_improve", "repair", "other"];
  if (legacyRepairTypes.includes(value.designOrderType)) {
    value.designOrderType = "repair_other";
  }
  if (!["new_model", "repair_other"].includes(value.designOrderType)) {
    value.designOrderType = "new_model";
  }
  if (value.designOrderType !== "repair_other") {
    value.designOrderSubType = "";
  }
  return value;
}

const localCard = ref(normalizeLocalCard(props.card));

watch(
  () => props.card,
  (value) => {
    localCard.value = normalizeLocalCard(value);
  },
  { deep: true },
);

const designOrderTypeOptions = [
  { label: "新模", value: "new_model" },
  { label: "修模及其他", value: "repair_other" },
];

const urgencyLevelOptions = [
  { label: "普通", value: "normal" },
  { label: "加急", value: "urgent" },
];

function handleDesignOrderTypeChange(value) {
  if (!["new_model", "repair_other"].includes(value)) {
    localCard.value.designOrderType = "repair_other";
  }
  localCard.value.designOrderSubType = "";
  localCard.value.expectedDate = buildDefaultExpectedDate(localCard.value);
}

function buildDefaultExpectedDate(card) {
  const days = calculateDefaultExpectedDays(card);
  if (days === null) return "";
  return dateAfterDays(days);
}

function calculateDefaultExpectedDays(card) {
  const sheetType = card.sheetType;
  const isNewModel = card.designOrderType === "new_model";
  const lineCount = getPreviewLineCount(card);

  if (sheetType === "hardware") {
    return isNewModel ? 15 : null;
  }

  if (sheetType === "steel") {
    if (isNewModel) return lineCount >= 10 ? 3 : 2;
    return lineCount >= 10 ? 3 : 1;
  }

  return null;
}

function getPreviewLineCount(card) {
  return Array.isArray(card.previewRows) ? card.previewRows.length : 0;
}

function dateAfterDays(days) {
  const date = new Date();
  date.setDate(date.getDate() + Number(days));
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

const typeLabel = computed(() => {
  const labelMap = { steel: "钢料清单", hardware: "五金清单" };
  return labelMap[props.card.sheetType] || props.card.sheetType;
});

const cardStatusType = computed(() => {
  if (props.card.requestNo) return "success";
  if (props.card.errors?.length) return "danger";
  if (props.card.warnings?.length) return "warning";
  return props.card.canImport ? "success" : "info";
});

const cardStatusText = computed(() => {
  if (props.card.statusText) return props.card.statusText;
  if (props.card.duplicateUpload) return `重复上传 ${props.card.duplicateRequestNo || ""}`.trim();
  if (props.card.errors?.length) return "校验未通过";
  if (props.card.warnings?.length) return "存在提示";
  return props.card.canImport ? "可导入" : "待处理";
});
</script>

<style scoped>
.upload-result-card {
  margin-top: 20px;
}

.upload-result-card__header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.upload-result-card__title {
  font-size: 16px;
  font-weight: 600;
}

.upload-result-card__meta {
  color: #667085;
  font-size: 13px;
  margin-top: 4px;
}

.upload-result-card__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px 16px;
  margin-bottom: 16px;
}

.upload-result-card__messages {
  display: grid;
  gap: 8px;
  margin-bottom: 16px;
}

.upload-result-card__actions {
  margin-top: 16px;
  display: flex;
  gap: 12px;
}

.upload-result-card__footer {
  margin-top: 12px;
  color: #2563eb;
  font-weight: 600;
}

</style>

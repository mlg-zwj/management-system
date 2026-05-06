<template>
  <el-card class="upload-result-card" shadow="never">
    <template #header>
      <div class="upload-result-card__header">
        <div>
          <div class="upload-result-card__title">{{ card.fileName }}</div>
          <div class="upload-result-card__meta">
            类型：{{ typeLabel }} | 模具号识别：{{ localCard.moldCodeMatched ? "成功" : "待确认" }}
          </div>
        </div>
        <el-tag :type="card.canImport ? 'success' : 'warning'">
          {{ card.canImport ? "可导入" : "待校验" }}
        </el-tag>
      </div>
    </template>

    <div class="upload-result-card__form">
      <label class="upload-result-card__label">模具号</label>
      <el-input v-model="localCard.moldCode" placeholder="请输入模具号" />
    </div>

    <div class="upload-result-card__summary">
      物料数：{{ materialCount }} 项
    </div>

    <div v-if="card.errors?.length" class="upload-result-card__messages">
      <el-alert
        v-for="item in card.errors"
        :key="item"
        :title="item"
        type="error"
        :closable="false"
        show-icon
      />
    </div>

    <div v-if="card.warnings?.length" class="upload-result-card__messages">
      <el-alert
        v-for="item in card.warnings"
        :key="item"
        :title="item"
        type="warning"
        :closable="false"
        show-icon
      />
    </div>

    <upload-preview-table :rows="card.previewRows || []" />

    <div class="upload-result-card__actions">
      <el-button @click="$emit('validate', localCard)">AI校验</el-button>
      <template v-if="!card.hasExistingPurchaseContext">
        <el-button type="primary" :disabled="!!card.errors?.length" @click="$emit('confirm-import', localCard)">
          提交给采购（{{ materialCount }}项）
        </el-button>
        <el-button @click="$emit('cancel', localCard)">取消</el-button>
      </template>
      <template v-else>
        <el-button type="primary" :disabled="!!card.errors?.length" @click="$emit('confirm-import', localCard)">确认导入</el-button>
        <el-button type="warning" @click="showChangePanel = !showChangePanel">变更提交</el-button>
      </template>
    </div>

    <div v-if="card.requestNo" class="upload-result-card__footer">
      当前结果：{{ card.requestNo }} {{ card.statusText ? `| ${card.statusText}` : "" }}
    </div>

    <change-reason-panel
      v-if="showChangePanel"
      @cancel="showChangePanel = false"
      @submit="handleChangeSubmit"
    />
  </el-card>
</template>

<script setup name="UploadResultCard">
import { computed, ref, watch } from "vue";

import ChangeReasonPanel from "./ChangeReasonPanel.vue";
import UploadPreviewTable from "./UploadPreviewTable.vue";

const props = defineProps({
  card: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(["validate", "confirm-import", "change-submit", "cancel"]);

const localCard = ref({ ...props.card });
const showChangePanel = ref(false);

watch(
  () => props.card,
  (value) => {
    localCard.value = { ...value };
  },
  { deep: true },
);

const typeLabel = computed(() => {
  const labelMap = {
    steel: "钢料清单",
    hardware: "五金清单",
    other: "其他文件",
  };
  return labelMap[props.card.sheetType] || props.card.sheetType;
});

const materialCount = computed(() => (Array.isArray(props.card.previewRows) ? props.card.previewRows.length : 0));

function handleChangeSubmit(form) {
  emit("change-submit", {
    ...localCard.value,
    ...form,
  });
  showChangePanel.value = false;
}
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

.upload-result-card__form {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 16px;
}

.upload-result-card__label {
  width: 60px;
  font-weight: 600;
}

.upload-result-card__messages {
  display: grid;
  gap: 8px;
  margin-bottom: 16px;
}

.upload-result-card__summary {
  margin-bottom: 16px;
  font-size: 14px;
  color: #334155;
  font-weight: 600;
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

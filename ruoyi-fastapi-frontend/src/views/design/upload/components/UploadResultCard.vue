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
        <el-tag :type="cardStatusType">
          {{ cardStatusText }}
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

    <div v-if="card.riskItems?.length" class="upload-result-card__risk-list">
      <el-tag
        v-for="item in card.riskItems"
        :key="`${item.rowIndex || 'all'}-${item.field}-${item.message}`"
        :type="item.severity === 'error' ? 'danger' : 'warning'"
        effect="plain"
      >
        {{ item.rowIndex ? `第${item.rowIndex}行 ` : "" }}{{ item.field }}
      </el-tag>
    </div>

    <div v-if="existingOrderItems.length" class="upload-result-card__existing">
      <div class="upload-result-card__section-title">该模号已有订单</div>
      <div
        v-for="order in existingOrderItems"
        :key="`${order.requestNo}-${order.createdAt}`"
        class="upload-result-card__existing-item"
      >
        <div class="upload-result-card__existing-line">
          <span class="upload-result-card__existing-no">{{ order.requestNo }}</span>
          <span>{{ order.status }}</span>
          <span>{{ order.itemCount }}项</span>
          <span>{{ order.createdAt }}</span>
        </div>
        <div v-if="order.hint" class="upload-result-card__existing-hint">
          {{ order.hint }}
        </div>
      </div>
    </div>

    <upload-preview-table :rows="card.previewRows || []" :sheet-type="card.sheetType" />

    <div v-if="techRequirements" class="upload-result-card__technical">
      <div class="upload-result-card__section-title">技术要求</div>
      <ol class="upload-result-card__technical-list">
        <li v-for="item in techRequirementLines" :key="item">{{ item }}</li>
      </ol>
      <el-table
        v-if="techToleranceRows.length"
        :data="techToleranceRows"
        size="small"
        border
        class="upload-result-card__tolerance-table"
      >
        <el-table-column prop="seq" label="序号" width="80" />
        <el-table-column prop="spec" label="规格" min-width="140" />
        <el-table-column prop="length_tol" label="长度公差" min-width="140" />
        <el-table-column prop="thick_tol" label="厚度公差" min-width="140" />
        <el-table-column prop="diag_tol" label="对角公差" min-width="140" />
      </el-table>
    </div>

    <div class="upload-result-card__actions">
      <template v-if="!card.hasExistingPurchaseContext">
        <el-button type="primary" :disabled="!localCard.canImport || !!card.errors?.length" @click="$emit('confirm-import', localCard)">
          确认导入
        </el-button>
        <el-button @click="$emit('cancel', localCard)">取消</el-button>
      </template>
      <template v-else>
        <el-button type="warning" @click="showChangePanel = !showChangePanel">变更提交</el-button>
        <el-button @click="$emit('cancel', localCard)">取消</el-button>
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

const emit = defineEmits(["confirm-import", "change-submit", "cancel"]);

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
const techRequirements = computed(() => props.card.techRequirements || null);
const techRequirementLines = computed(() => (
  Array.isArray(techRequirements.value?.requirements) ? techRequirements.value.requirements : []
));
const techToleranceRows = computed(() => (
  Array.isArray(techRequirements.value?.tolerance_table) ? techRequirements.value.tolerance_table : []
));
const existingOrderItems = computed(() => (
  Array.isArray(props.card.existingOrders?.orders) ? props.card.existingOrders.orders : []
));
const cardStatusType = computed(() => {
  if (props.card.requestNo) {
    return "success";
  }
  if (props.card.errors?.length) {
    return "danger";
  }
  if (props.card.warnings?.length || props.card.riskItems?.length) {
    return "warning";
  }
  return props.card.canImport ? "success" : "info";
});
const cardStatusText = computed(() => {
  if (props.card.statusText) {
    return props.card.statusText;
  }
  if (props.card.errors?.length) {
    return "校验未通过";
  }
  if (props.card.hasExistingPurchaseContext) {
    return "已有采购上下文";
  }
  if (props.card.warnings?.length || props.card.riskItems?.length) {
    return "校验告警";
  }
  return props.card.canImport ? "可导入" : "待校验";
});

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

.upload-result-card__risk-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.upload-result-card__existing {
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid #bfdbfe;
  background: #eff6ff;
}

.upload-result-card__existing-item + .upload-result-card__existing-item {
  margin-top: 10px;
}

.upload-result-card__existing-line {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: #1d4ed8;
  font-size: 13px;
}

.upload-result-card__existing-no {
  font-weight: 600;
}

.upload-result-card__existing-hint {
  margin-top: 4px;
  color: #b45309;
  font-size: 12px;
}

.upload-result-card__technical {
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid #e5e7eb;
  background: #f8fafc;
}

.upload-result-card__section-title {
  margin-bottom: 8px;
  font-weight: 600;
  color: #334155;
}

.upload-result-card__technical-list {
  margin: 0;
  padding-left: 18px;
  color: #475569;
  line-height: 1.7;
}

.upload-result-card__tolerance-table {
  margin-top: 10px;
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

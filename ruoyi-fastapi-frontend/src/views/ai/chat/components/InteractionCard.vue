<template>
  <div class="interaction-card" :class="[`is-${interactionType}`, riskClass]">
    <div class="interaction-header">
      <div class="interaction-title-wrap">
        <div class="interaction-title">{{ interaction.title || "交互请求" }}</div>
        <el-tag v-if="riskLabel" size="small" effect="plain" :type="riskTagType">
          {{ riskLabel }}
        </el-tag>
      </div>
      <div v-if="interaction.message" class="interaction-message">
        {{ interaction.message }}
      </div>
    </div>

    <div v-if="interactionType === 'approval'" class="interaction-body">
      <div v-if="summaryItems.length" class="summary-grid">
        <div
          v-for="(item, index) in summaryItems"
          :key="`approval-summary-${index}`"
          class="summary-item"
        >
          <span class="summary-label">{{ item.label }}</span>
          <span class="summary-value">{{ displayValue(item.value) }}</span>
        </div>
      </div>
      <div v-if="previewRows.length" class="preview-table-wrap">
        <el-table :data="previewRows" size="small" border max-height="240">
          <el-table-column
            v-for="column in previewColumns"
            :key="column.prop"
            :prop="column.prop"
            :label="column.label"
            :min-width="column.tableMinWidth || 120"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              {{ formatCellValue(column, row?.[column.prop]) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div class="interaction-actions">
        <el-button
          v-for="option in interactionOptions"
          :key="`approval-option-${option.value}`"
          size="small"
          :type="resolveOptionButtonType(option)"
          plain
          @click="emitTrigger({ option })"
        >
          {{ option.label }}
        </el-button>
      </div>
    </div>

    <div v-else-if="interactionType === 'select'" class="interaction-body">
      <el-radio-group
        v-model="selectedValue"
        class="interaction-select-list"
        :class="selectListClass"
      >
        <label
          v-for="option in interactionOptions"
          :key="`select-option-${option.value}`"
          class="interaction-select-item"
          :class="{ 'is-active': String(selectedValue) === String(option.value) }"
        >
          <el-radio :label="option.value">
            <span class="select-option-label">{{ option.label }}</span>
          </el-radio>
          <div v-if="option.description" class="select-option-desc">
            {{ option.description }}
          </div>
        </label>
      </el-radio-group>
      <div class="interaction-actions is-select-actions">
        <el-button
          class="interaction-select-confirm"
          size="small"
          type="primary"
          :disabled="selectedValue === undefined || selectedValue === null || selectedValue === ''"
          @click="handleSelectSubmit"
        >
          {{ selectConfirmLabel }}
        </el-button>
      </div>
    </div>

    <div v-else-if="interactionType === 'form'" class="interaction-body">
      <el-form
        ref="formRef"
        :model="formModel"
        :rules="formRules"
        label-width="92px"
        class="interaction-form"
      >
        <el-form-item
          v-for="field in formSchema"
          :key="field.prop || field.name"
          :label="field.label"
          :prop="field.prop"
        >
          <el-input
            v-if="!field.component || field.component === 'input'"
            v-model="formModel[field.prop]"
            :placeholder="field.placeholder || `请输入${field.label}`"
            clearable
          />
          <el-input-number
            v-else-if="field.component === 'number'"
            v-model="formModel[field.prop]"
            :min="field.min"
            :max="field.max"
            controls-position="right"
            class="interaction-number-input"
          />
          <el-select
            v-else-if="field.component === 'select'"
            v-model="formModel[field.prop]"
            :placeholder="field.placeholder || `请选择${field.label}`"
            clearable
            class="interaction-select-input"
          >
            <el-option
              v-for="option in field.options || []"
              :key="`${field.prop}-${option.value}`"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
          <el-date-picker
            v-else-if="field.component === 'date'"
            v-model="formModel[field.prop]"
            type="date"
            value-format="YYYY-MM-DD"
            format="YYYY-MM-DD"
            :placeholder="field.placeholder || `请选择${field.label}`"
            class="interaction-date-input"
          />
          <el-input
            v-else-if="field.component === 'textarea'"
            v-model="formModel[field.prop]"
            type="textarea"
            :rows="3"
            :placeholder="field.placeholder || `请输入${field.label}`"
          />
          <el-input
            v-else
            v-model="formModel[field.prop]"
            :placeholder="field.placeholder || `请输入${field.label}`"
            clearable
          />
        </el-form-item>
      </el-form>
      <div class="interaction-actions">
        <el-button size="small" type="primary" @click="handleFormSubmit">
          {{ interaction.submitLabel || "提交" }}
        </el-button>
        <el-button
          v-for="option in interactionOptions"
          :key="`form-option-${option.value}`"
          size="small"
          plain
          @click="emitTrigger({ option, values: cloneValue(formModel) })"
        >
          {{ option.label }}
        </el-button>
      </div>
    </div>

    <div v-else-if="interactionType === 'preview'" class="interaction-body">
      <div v-if="summaryItems.length" class="summary-grid">
        <div
          v-for="(item, index) in summaryItems"
          :key="`preview-summary-${index}`"
          class="summary-item"
        >
          <span class="summary-label">{{ item.label }}</span>
          <span class="summary-value">{{ displayValue(item.value) }}</span>
        </div>
      </div>
      <div v-if="previewFieldItems.length" class="preview-field-list">
        <div
          v-for="item in previewFieldItems"
          :key="`preview-field-${item.label}`"
          class="preview-field-item"
        >
          <span class="preview-field-label">{{ item.label }}</span>
          <span class="preview-field-value">{{ displayValue(item.value) }}</span>
        </div>
      </div>
      <div v-if="previewRows.length" class="preview-table-wrap">
        <el-table :data="previewRows" size="small" border max-height="260">
          <el-table-column
            v-for="column in previewColumns"
            :key="column.prop"
            :prop="column.prop"
            :label="column.label"
            :min-width="column.tableMinWidth || 120"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              {{ formatCellValue(column, row?.[column.prop]) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div class="interaction-actions">
        <el-button
          v-for="option in interactionOptions"
          :key="`preview-option-${option.value}`"
          size="small"
          :type="resolveOptionButtonType(option)"
          plain
          @click="emitTrigger({ option })"
        >
          {{ option.label }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";

const props = defineProps({
  interaction: {
    type: Object,
    default: () => ({}),
  },
});

const emit = defineEmits(["trigger"]);

const formRef = ref(null);
const formModel = reactive({});
const selectedValue = ref(undefined);

const interactionType = computed(() => props.interaction?.type || "approval");
const interactionOptions = computed(() =>
  Array.isArray(props.interaction?.options) ? props.interaction.options : [],
);
const summaryItems = computed(() =>
  Array.isArray(props.interaction?.summaryItems) ? props.interaction.summaryItems : [],
);
const previewRows = computed(() =>
  Array.isArray(props.interaction?.previewRows) ? props.interaction.previewRows.slice(0, 5) : [],
);
const materialPreviewColumnDefs = [
  {
    label: "编号",
    aliases: ["materialNo", "material_no", "itemCodeFull", "item_code_full", "code", "itemCode", "item_code", "编号", "编码", "料号"],
    tableMinWidth: 120,
  },
  {
    label: "名称",
    aliases: ["materialName", "material_name", "itemName", "item_name", "name", "partName", "part_name", "名称", "品名"],
    tableMinWidth: 120,
  },
  {
    label: "材质",
    aliases: ["materialMark", "material_mark", "mark", "steelMark", "steel_mark", "材质", "材料"],
    tableMinWidth: 100,
  },
  {
    label: "规格",
    aliases: ["specification", "specRaw", "spec_raw", "spec", "size", "规格", "尺寸"],
    tableMinWidth: 180,
  },
  {
    label: "数量",
    aliases: ["quantity", "qty", "count", "数量", "采购数量"],
    tableMinWidth: 80,
  },
];
const previewColumns = computed(() => {
  const columns = Array.isArray(props.interaction?.tableColumns)
    ? props.interaction.tableColumns
    : [];
  const materialColumns = buildMaterialPreviewColumns(previewRows.value[0] || {});
  if (materialColumns.length >= 4) {
    return materialColumns;
  }
  if (columns.length) {
    return columns.slice(0, 6);
  }
  const firstRow = previewRows.value[0] || {};
  return Object.keys(firstRow)
    .slice(0, 6)
    .map((key) => ({ prop: key, label: key }));
});
const formSchema = computed(() =>
  Array.isArray(props.interaction?.schema) ? props.interaction.schema : [],
);
const selectedOption = computed(() =>
  interactionOptions.value.find((item) => String(item.value) === String(selectedValue.value)) || null,
);
const selectConfirmLabel = computed(() => {
  if (props.interaction?.selectConfirmLabel) {
    return props.interaction.selectConfirmLabel;
  }
  if (selectedOption.value?.actionMode === "dismiss") {
    return "关闭";
  }
  if (String(selectedOption.value?.label || "").includes("导出")) {
    return "确认导出";
  }
  return "确认";
});
const selectListClass = computed(() => ({
  "is-two-columns": interactionOptions.value.length === 4,
}));
const formRules = computed(() =>
  Object.fromEntries(
    formSchema.value
      .filter((field) => field.required)
      .map((field) => [
        field.prop,
        [
          {
            required: true,
            message:
              field.component === "select" || field.component === "date"
                ? `请选择${field.label}`
                : `请输入${field.label}`,
            trigger:
              field.component === "select" || field.component === "date"
                ? "change"
                : "blur",
          },
        ],
      ]),
  ),
);
const previewFieldItems = computed(() => {
  const draftData = props.interaction?.draftData || props.interaction?.values || {};
  const summaryFields = Array.isArray(props.interaction?.summaryFields)
    ? props.interaction.summaryFields
    : [];
  const labelMap = new Map(
    formSchema.value.map((field) => [field.prop || field.name, field.label || field.prop]),
  );
  const fieldKeys = summaryFields.length
    ? summaryFields
    : Object.keys(draftData || {}).slice(0, 6);
  return fieldKeys
    .map((key) => ({
      label: labelMap.get(key) || key,
      value: draftData?.[key],
    }))
    .filter((item) => item.value !== undefined && item.value !== null && item.value !== "");
});
const riskLevel = computed(() => props.interaction?.riskLevel || "");
const riskClass = computed(() =>
  riskLevel.value ? `risk-${riskLevel.value}` : "",
);
const riskLabel = computed(() => {
  if (riskLevel.value === "high") return "高风险";
  if (riskLevel.value === "medium") return "需确认";
  if (riskLevel.value === "low") return "低风险";
  return "";
});
const riskTagType = computed(() => {
  if (riskLevel.value === "high") return "danger";
  if (riskLevel.value === "medium") return "warning";
  return "success";
});

watch(
  () => props.interaction,
  (interaction) => {
    const defaultValue =
      interaction?.defaultValue ??
      (Array.isArray(interaction?.options) && interaction.options.length
        ? interaction.options[0].value
        : undefined);
    selectedValue.value = defaultValue;

    Object.keys(formModel).forEach((key) => {
      delete formModel[key];
    });
    const values = interaction?.values || interaction?.draftData || {};
    formSchema.value.forEach((field) => {
      const key = field.prop || field.name;
      formModel[key] = values?.[key] ?? field.default ?? "";
    });
  },
  { immediate: true, deep: true },
);

function handleSelectSubmit() {
  const option = interactionOptions.value.find(
    (item) => String(item.value) === String(selectedValue.value),
  );
  emitTrigger({ option, value: selectedValue.value });
}

function handleFormSubmit() {
  formRef.value?.validate((valid) => {
    if (!valid) return;
    emitTrigger({
      option: {
        actionMode: props.interaction?.submitActionMode,
        sourceActionId: props.interaction?.submitSourceActionId,
        label: props.interaction?.submitLabel || "提交",
        value: "submit",
      },
      values: cloneValue(formModel),
    });
  });
}

function emitTrigger(payload) {
  emit("trigger", {
    interaction: cloneValue(props.interaction),
    ...payload,
  });
}

function cloneValue(value) {
  return JSON.parse(JSON.stringify(value ?? null));
}

function displayValue(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return String(value);
}

function formatCellValue(column, value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const option = (column?.options || []).find(
    (item) => String(item.value) === String(value),
  );
  if (option) {
    return option.label;
  }
  if (column?.component === "date" && typeof value === "string") {
    return value.slice(0, 10);
  }
  return value;
}

function resolveOptionButtonType(option) {
  if (option?.actionMode === "direct-submit") {
    return "danger";
  }
  if (option?.actionMode === "page") {
    return "primary";
  }
  return "default";
}

function buildMaterialPreviewColumns(row = {}) {
  if (!row || typeof row !== "object") {
    return [];
  }
  const resolved = materialPreviewColumnDefs
    .map((definition) => {
      const prop = definition.aliases.find((alias) => Object.prototype.hasOwnProperty.call(row, alias));
      return prop
        ? {
            prop,
            label: definition.label,
            tableMinWidth: definition.tableMinWidth,
          }
        : null;
    })
    .filter(Boolean);
  const labels = new Set(resolved.map((column) => column.label));
  if (!labels.has("名称") || !labels.has("规格") || !labels.has("数量")) {
    return [];
  }
  return resolved;
}
</script>

<style lang="scss" scoped>
.interaction-card {
  width: min(100%, 42vw);
  max-width: 560px;
  margin-top: 10px;
  border-radius: 16px;
  border: 1px solid var(--chat-header-border, rgba(15, 23, 42, 0.08));
  background: var(--chat-surface-strong, #ffffff);
  box-shadow: var(--chat-shadow-pop, 0 12px 28px rgba(15, 23, 42, 0.06));
  overflow: hidden;

  &.risk-high {
    border-color: rgba(220, 38, 38, 0.22);
  }

  &.risk-medium {
    border-color: rgba(245, 158, 11, 0.24);
  }
}

.interaction-header {
  padding: 12px 16px 10px;
  background: var(--chat-surface-strong, #ffffff);
  border-bottom: 1px solid var(--chat-header-border, rgba(15, 23, 42, 0.06));
}

.interaction-title-wrap {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.interaction-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--chat-title-color, #0f172a);
}

.interaction-message {
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--chat-desc-color, #475569);
  white-space: pre-wrap;
}

.interaction-body {
  padding: 12px 16px 14px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(136px, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
  border-radius: 14px;
  background: var(--chat-surface-soft, rgba(248, 250, 252, 0.9));
}

.summary-label {
  font-size: 12px;
  color: var(--chat-desc-color, #64748b);
}

.summary-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--chat-title-color, #0f172a);
  word-break: break-word;
}

.preview-field-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}

.preview-field-item {
  padding: 12px;
  border-radius: 14px;
  background: var(--chat-surface-soft, rgba(248, 250, 252, 0.9));
}

.preview-field-label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: var(--chat-desc-color, #64748b);
}

.preview-field-value {
  display: block;
  font-size: 14px;
  color: var(--chat-title-color, #0f172a);
  line-height: 1.6;
  word-break: break-word;
}

.preview-table-wrap {
  margin-bottom: 14px;
}

.interaction-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.interaction-actions.is-select-actions {
  justify-content: flex-end;
}

.interaction-select-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
  margin-bottom: 10px;
  align-items: stretch;
}

.interaction-select-list.is-two-columns {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.interaction-select-item {
  display: block;
  height: 100%;
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid var(--chat-header-border, rgba(148, 163, 184, 0.26));
  background: var(--chat-surface-soft, rgba(248, 250, 252, 0.92));
  cursor: pointer;
  box-sizing: border-box;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease,
    box-shadow 0.2s ease;

  &.is-active {
    border-color: rgba(59, 130, 246, 0.36);
    background: rgba(59, 130, 246, 0.12);
    box-shadow: inset 0 0 0 1px rgba(59, 130, 246, 0.08);
  }
}

.interaction-select-item :deep(.el-radio) {
  align-items: flex-start;
  height: auto;
}

.interaction-select-item :deep(.el-radio__label) {
  padding-left: 6px;
  line-height: 1.35;
}

.interaction-select-item :deep(.el-radio__inner) {
  width: 14px;
  height: 14px;
}

.select-option-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--chat-title-color, #0f172a);
}

.select-option-desc {
  margin-top: 4px;
  padding-left: 20px;
  font-size: 11px;
  line-height: 1.45;
  color: var(--chat-desc-color, #64748b);
}

.interaction-select-confirm {
  min-width: 92px;
  height: 30px;
  padding: 0 14px;
  border-radius: 999px;
  font-weight: 600;
  box-shadow: 0 8px 18px rgba(59, 130, 246, 0.16);
}

.interaction-form {
  margin-bottom: 14px;
}

.interaction-number-input,
.interaction-select-input,
.interaction-date-input {
  width: 100%;
}

@media (max-width: 960px) {
  .interaction-card {
    width: 100%;
    max-width: none;
  }

  .interaction-select-list {
    grid-template-columns: 1fr;
  }
}
</style>

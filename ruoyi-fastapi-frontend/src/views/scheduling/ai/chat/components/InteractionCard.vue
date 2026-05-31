<template>
  <div :class="['interaction-card', `is-${cardType}`, riskClass]">
    <div class="interaction-header">
      <div class="title-wrap">
        <div class="title">{{ payload.title || '交互卡片' }}</div>
        <a-tag v-if="riskLabel" :color="riskColor">{{ riskLabel }}</a-tag>
      </div>
      <div v-if="payload.message" class="message">{{ payload.message }}</div>
    </div>

    <div class="interaction-body">
      <div v-if="summaryItems.length" class="summary-grid">
        <div v-for="(item, idx) in summaryItems" :key="`summary-${idx}`" class="summary-item">
          <div class="summary-label">{{ item.label }}</div>
          <div class="summary-value">{{ formatPreviewValue(item.value) }}</div>
        </div>
      </div>

      <a-table
        v-if="previewRows.length"
        :columns="previewColumns"
        :data-source="previewRows"
        :pagination="false"
        size="small"
        row-key="__preview_key"
        class="preview-table"
      >
        <template #bodyCell="{ column, record }">
          {{ formatPreviewValue(record[column.dataIndex]) }}
        </template>
      </a-table>

      <div v-if="cardType === 'select' && options.length" class="select-options">
        <div
          v-for="option in options"
          :key="String(option.value)"
          :class="['select-option', { active: String(selectedValue) === String(option.value) }]"
          @click="selectedValue = option.value"
        >
          <div class="select-option-head">
            <a-radio :checked="String(selectedValue) === String(option.value)" />
            <span class="select-option-label">{{ option.label }}</span>
          </div>
          <div v-if="option.description" class="select-option-desc">{{ option.description }}</div>
        </div>
      </div>

      <a-form
        v-if="cardType === 'form' && formSchema.length"
        ref="formRef"
        :model="formModel"
        layout="vertical"
        class="interaction-form"
      >
        <a-form-item
          v-for="field in formSchema"
          :key="field.prop || field.name"
          :label="field.label"
          :required="Boolean(field.required)"
        >
          <a-input
            v-if="!field.component || field.component === 'input'"
            v-model:value="formModel[field.prop]"
            :placeholder="field.placeholder || `请输入${field.label}`"
          />
          <a-input-number
            v-else-if="field.component === 'number'"
            v-model:value="formModel[field.prop]"
            :min="field.min"
            :max="field.max"
            style="width: 100%"
          />
          <a-select
            v-else-if="field.component === 'select'"
            v-model:value="formModel[field.prop]"
            :placeholder="field.placeholder || `请选择${field.label}`"
            allow-clear
          >
            <a-select-option
              v-for="option in field.options || []"
              :key="`${field.prop}-${option.value}`"
              :value="option.value"
            >
              {{ option.label }}
            </a-select-option>
          </a-select>
          <a-date-picker
            v-else-if="field.component === 'date'"
            v-model:value="formModel[field.prop]"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
          <a-textarea
            v-else-if="field.component === 'textarea'"
            v-model:value="formModel[field.prop]"
            :rows="3"
            :placeholder="field.placeholder || `请输入${field.label}`"
          />
          <a-input
            v-else
            v-model:value="formModel[field.prop]"
            :placeholder="field.placeholder || `请输入${field.label}`"
          />
        </a-form-item>
      </a-form>
    </div>

    <div v-if="actionButtons.length" class="interaction-actions">
      <a-button
        v-for="button in actionButtons"
        :key="button.id"
        size="small"
        :type="button.type"
        :danger="button.danger"
        @click="triggerAction(button)"
      >
        {{ button.label }}
      </a-button>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { formatPreviewValue } from '../utils'

const props = defineProps({
  payload: {
    type: Object,
    default: () => ({}),
  },
})

const emit = defineEmits(['trigger'])

const formRef = ref(null)
const selectedValue = ref(undefined)
const formModel = reactive({})

const cardType = computed(() => String(props.payload?.type || 'preview').trim().toLowerCase())
const summaryItems = computed(() =>
  Array.isArray(props.payload?.summaryItems) ? props.payload.summaryItems : []
)
const options = computed(() => (Array.isArray(props.payload?.options) ? props.payload.options : []))
const formSchema = computed(() => (Array.isArray(props.payload?.schema) ? props.payload.schema : []))
const previewRows = computed(() =>
  (Array.isArray(props.payload?.previewRows) ? props.payload.previewRows : []).map((row, index) => ({
    __preview_key: `${index}-${Object.keys(row || {}).join('-')}`,
    ...(row || {}),
  }))
)
const previewColumns = computed(() => {
  const columns = Array.isArray(props.payload?.tableColumns) ? props.payload.tableColumns : []
  if (columns.length) {
    return columns.slice(0, 6).map((column) => ({
      title: column.label || column.title || column.prop || column.dataIndex,
      dataIndex: column.prop || column.dataIndex,
      key: column.prop || column.dataIndex,
      ellipsis: true,
    }))
  }

  const firstRow = previewRows.value[0] || {}
  return Object.keys(firstRow)
    .filter((key) => key !== '__preview_key')
    .slice(0, 6)
    .map((key) => ({ title: key, dataIndex: key, key, ellipsis: true }))
})

const riskLevel = computed(() => String(props.payload?.riskLevel || '').trim().toLowerCase())
const riskLabel = computed(() => {
  if (riskLevel.value === 'high') return '高风险'
  if (riskLevel.value === 'medium') return '需确认'
  if (riskLevel.value === 'low') return '低风险'
  return ''
})
const riskColor = computed(() => {
  if (riskLevel.value === 'high') return 'red'
  if (riskLevel.value === 'medium') return 'orange'
  return 'green'
})
const riskClass = computed(() => (riskLevel.value ? `risk-${riskLevel.value}` : ''))

const actionButtons = computed(() => {
  if (cardType.value === 'select') {
    return [
      {
        id: 'confirm',
        label: props.payload?.confirmText || '确认',
        type: 'primary',
        actionMode: 'select',
      },
    ]
  }
  if (cardType.value === 'form') {
    return [
      {
        id: 'submit',
        label: props.payload?.submitLabel || '提交',
        type: 'primary',
        actionMode: 'form',
      },
      ...normalizeButtons(props.payload?.actions || []),
    ]
  }
  return normalizeButtons(props.payload?.actions || [])
})

watch(
  () => props.payload,
  (payload) => {
    selectedValue.value =
      payload?.defaultValue ??
      (Array.isArray(payload?.options) && payload.options.length ? payload.options[0].value : undefined)
    Object.keys(formModel).forEach((key) => {
      delete formModel[key]
    })
    for (const field of formSchema.value) {
      const key = field.prop || field.name
      formModel[key] = payload?.values?.[key] ?? field.default ?? ''
    }
  },
  { immediate: true, deep: true }
)

function normalizeButtons(actions) {
  return (Array.isArray(actions) ? actions : [])
    .map((action, index) => ({
      id: String(action.id || `action-${index}`),
      label: String(action.label || action.title || '操作'),
      type: action.type || (action.actionMode === 'page' ? 'default' : 'primary'),
      danger: Boolean(action.danger || action.actionMode === 'direct-submit'),
      actionMode: action.actionMode || action.action_mode || 'submit',
      option: action,
    }))
}

function triggerAction(button) {
  if (button.actionMode === 'select') {
    const option = options.value.find((item) => String(item.value) === String(selectedValue.value))
    emit('trigger', {
      payload: props.payload,
      actionMode: button.actionMode,
      option,
      value: selectedValue.value,
    })
    return
  }

  if (button.actionMode === 'form') {
    emit('trigger', {
      payload: props.payload,
      actionMode: button.actionMode,
      values: { ...formModel },
      option: button.option,
    })
    return
  }

  emit('trigger', {
    payload: props.payload,
    actionMode: button.actionMode,
    option: button.option,
  })
}
</script>

<style lang="scss" scoped>
.interaction-card {
  width: min(100%, 860px);
  margin-top: 12px;
  border-radius: 18px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
  overflow: hidden;

  &.risk-high {
    border-color: rgba(220, 38, 38, 0.22);
  }

  &.risk-medium {
    border-color: rgba(245, 158, 11, 0.24);
  }
}

.interaction-header {
  padding: 14px 18px 12px;
  background: linear-gradient(180deg, #f8fafc, #ffffff);
  border-bottom: 1px solid #eef2f7;
}

.title-wrap {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.title {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
}

.message {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.65;
  color: #334155;
  white-space: pre-wrap;
}

.interaction-body {
  padding: 14px 18px 16px;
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
  background: #f8fafc;
}

.summary-label {
  font-size: 12px;
  color: #64748b;
}

.summary-value {
  font-size: 14px;
  font-weight: 600;
  color: #0f172a;
  word-break: break-word;
}

.preview-table {
  margin-bottom: 14px;
}

.select-options {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.select-option {
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid #dbe4f0;
  background: #f8fafc;
  cursor: pointer;
  transition: border-color 0.2s ease, background-color 0.2s ease, box-shadow 0.2s ease;

  &.active {
    border-color: #93c5fd;
    background: #eff6ff;
    box-shadow: inset 0 0 0 1px rgba(59, 130, 246, 0.08);
  }
}

.select-option-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.select-option-label {
  font-size: 13px;
  font-weight: 600;
  color: #0f172a;
}

.select-option-desc {
  margin-top: 6px;
  padding-left: 24px;
  font-size: 12px;
  line-height: 1.45;
  color: #64748b;
}

.interaction-form {
  margin-bottom: 14px;
}

.interaction-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 0 18px 16px;
}

@media (max-width: 960px) {
  .select-options {
    grid-template-columns: 1fr;
  }
}
</style>


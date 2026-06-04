<template>
  <div class="device-work-report-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">设备报工</h2>
          <a-tag color="blue">{{ selectedResourceLabel || '未选择设备' }}</a-tag>
          <a-tag color="geekblue">{{ queryDateText }}</a-tag>
        </div>

        <div class="toolbar-right">
          <a-button @click="refreshData" :loading="loadingData" :disabled="!selectedResource">
            <template #icon><ReloadOutlined /></template>
            刷新
          </a-button>
        </div>
      </div>
    </a-card>

    <a-card :bordered="false" class="query-card" style="margin-top: 12px">
      <a-space wrap :size="12">
        <a-select
          v-model:value="selectedResource"
          show-search
          placeholder="请选择设备"
          style="width: 280px"
          :options="resourceOptions"
          :loading="loadingResources"
          :filter-option="filterResourceOption"
          @change="handleResourceChange"
        />
        <a-date-picker
          v-model:value="selectedDate"
          format="YYYY-MM-DD"
          :allow-clear="false"
          @change="handleDateChange"
        />
        <a-button type="primary" :loading="loadingData" :disabled="!selectedResource" @click="fetchData()">
          <template #icon><SearchOutlined /></template>
          查询
        </a-button>
      </a-space>
    </a-card>

    <a-alert
      v-if="errorText"
      :message="errorText"
      type="error"
      show-icon
      style="margin-top: 12px"
    />

    <a-row :gutter="12" style="margin-top: 12px">
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="完成工序件数" :value="summary.completed_operation_quantity" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="完成工序数" :value="summary.completed_operation_count" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="完工零件数" :value="summary.completed_part_count" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <div class="summary-stat">
            <div class="summary-stat__title">开机时长</div>
            <div class="summary-stat__value">{{ formatSummaryHours(summary.runtime_hours) }}</div>
          </div>
        </a-card>
      </a-col>
    </a-row>

    <a-card :bordered="false" class="detail-card" style="margin-top: 12px">
      <template #title>
        <div class="detail-title">
          <span>班次负责人</span>
          <a-tag color="blue">{{ currentWorkers.length }} 人</a-tag>
          <a-tag v-if="workerWarningSummary.warning_count" color="red">
            {{ workerWarningSummary.warning_count }} 条预警
          </a-tag>
        </div>
      </template>

      <a-space v-if="currentWorkers.length" wrap>
        <a-tag v-for="worker in currentWorkers" :key="worker.assignment_id" color="geekblue">
          {{ worker.worker_name }} / {{ worker.worker_code }}
        </a-tag>
      </a-space>
      <a-empty v-else :image="false" description="当前时间窗暂无责任人分配" />
    </a-card>

    <a-card :bordered="false" class="detail-card" style="margin-top: 12px">
      <template #title>
        <div class="detail-title">
          <span>当日报工明细</span>
          <a-tag color="blue">{{ detailRows.length }} 条</a-tag>
        </div>
      </template>

      <a-table
        :columns="columns"
        :data-source="detailRows"
        :loading="loadingData"
        row-key="id"
        size="small"
        :scroll="{ x: 1450 }"
        :pagination="{ pageSize: 20, showTotal: (total) => `共 ${total} 条` }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'report_type'">
            <a-tag :color="reportTypeColor(record.report_type)">
              {{ reportTypeLabel(record.report_type) }}
            </a-tag>
          </template>

          <template v-else-if="column.key === 'order_ref'">
            <button type="button" class="order-link-button" @click="openDashboardOrder(record)">
              <span class="order-link-button__primary">{{ record.gongdan_id || record.order_ref || '-' }}</span>
              <span
                v-if="record.order_ref && record.gongdan_id && record.order_ref !== record.gongdan_id"
                class="order-link-button__secondary"
              >
                {{ record.order_ref }}
              </span>
            </button>
          </template>

          <template v-else-if="column.key === 'report_time'">
            {{ formatDateTime(record.report_time) }}
          </template>

          <template v-else-if="column.key === 'start_time'">
            {{ formatDateTime(record.start_time) }}
          </template>

          <template v-else-if="column.key === 'end_time'">
            {{ formatDateTime(record.end_time) }}
          </template>

          <template v-else-if="column.key === 'actual_hours'">
            {{ formatHours(record.actual_hours) }}
          </template>

          <template v-else-if="column.key === 'remark'">
            {{ record.remark || '-' }}
          </template>
        </template>

        <template #emptyText>
          <a-empty :image="false" description="当前日期暂无设备报工记录" />
        </template>
      </a-table>
    </a-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined, SearchOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchDeviceWorkReport, fetchDeviceWorkReportResources } from '@/api/scheduling/deviceWorkReport'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'

const route = useRoute()
const router = useRouter()

const DISPLAY_TIME_ZONE = 'Asia/Shanghai'
const fullDateTimeFormatter = new Intl.DateTimeFormat('sv-SE', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})
const fullTimeFormatter = new Intl.DateTimeFormat('sv-SE', {
  timeZone: DISPLAY_TIME_ZONE,
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})

const loadingResources = ref(false)
const loadingData = ref(false)
const errorText = ref('')
const selectedResource = ref(normalizeQueryValue(route.query.resource) || undefined)
const selectedDate = ref(dayjs())
const resourceOptions = ref([])
const detailRows = ref([])
const summary = ref(createEmptySummary())

const columns = [
  { title: '编号', dataIndex: 'id', key: 'id', width: 80 },
  { title: '类型', dataIndex: 'report_type', key: 'report_type', width: 100 },
  { title: '订单号', dataIndex: 'order_ref', key: 'order_ref', width: 180 },
  { title: '报工时间', dataIndex: 'report_time', key: 'report_time', width: 200 },
  { title: '开始时间', dataIndex: 'start_time', key: 'start_time', width: 200 },
  { title: '结束时间', dataIndex: 'end_time', key: 'end_time', width: 200 },
  { title: '实际工时(h)', dataIndex: 'actual_hours', key: 'actual_hours', width: 110 },
  { title: '操作人', dataIndex: 'operator', key: 'operator', width: 100 },
  { title: '备注', dataIndex: 'remark', key: 'remark', width: 220, ellipsis: true },
]

const queryDateText = computed(() => selectedDate.value?.format('YYYY-MM-DD') || dayjs().format('YYYY-MM-DD'))

const selectedResourceMeta = computed(
  () => resourceOptions.value.find((item) => item.value === selectedResource.value)?.raw || null
)

const selectedResourceLabel = computed(() => {
  const label = resourceOptions.value.find((item) => item.value === selectedResource.value)?.label
  return label || selectedResource.value || ''
})
const currentWorkers = computed(() => summary.value.current_workers || [])
const workerWarningSummary = computed(() => summary.value.worker_warning_summary || {
  resource_idle_violations: [],
  worker_conflicts: [],
  warning_count: 0,
})

function createEmptySummary() {
  return {
    date: '',
    resource_id: '',
    resource_name: '',
    machine_status: '',
    completed_operation_quantity: 0,
    completed_quantity: 0,
    completed_operation_count: 0,
    completed_part_count: 0,
    runtime_hours: 0,
    today_part_count: 0,
    start_time: null,
    end_time: null,
    rows: [],
    current_workers: [],
    worker_warning_summary: {
      resource_idle_violations: [],
      worker_conflicts: [],
      warning_count: 0,
    },
  }
}

function formatResourceOptionLabel(resource) {
  const base = String(resource.resource_name || resource.resource_id || '').trim()
  const description = String(resource.description || '').trim()
  const category = String(resource.category || '').trim()
  const suffixParts = [category, resource.machine_status].filter(Boolean)

  if (description && description !== base) {
    suffixParts.unshift(description)
  }
  return suffixParts.length ? `${base} (${suffixParts.join(' / ')})` : base
}

function normalizeResources(rows = []) {
  return rows.map((resource) => ({
    value: resource.resource_id,
    label: formatResourceOptionLabel(resource),
    raw: resource,
  }))
}

function reportTypeLabel(type) {
  return {
    complete: '完工',
    progress: '进度更新',
    start: '开工',
    pause: '暂停',
    sendback: '派回',
    cancel: '取消',
  }[type] || type || '-'
}

function reportTypeColor(type) {
  return {
    complete: 'green',
    progress: 'orange',
    start: 'blue',
    pause: 'gold',
    sendback: 'purple',
    cancel: 'red',
  }[type] || 'default'
}

function formatDateTimeInShanghai(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  const formatted = {}
  for (const part of fullDateTimeFormatter.formatToParts(date)) {
    if (part.type !== 'literal') {
      formatted[part.type] = part.value
    }
  }
  return `${formatted.year}-${formatted.month}-${formatted.day} ${formatted.hour}:${formatted.minute}:${formatted.second}`
}

function formatTimeInShanghai(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  const formatted = {}
  for (const part of fullTimeFormatter.formatToParts(date)) {
    if (part.type !== 'literal') {
      formatted[part.type] = part.value
    }
  }
  return `${formatted.hour}:${formatted.minute}:${formatted.second}`
}

function formatDateTime(value) {
  if (!value) return '-'
  return formatDateTimeInShanghai(value) || String(value)
}

function formatSummaryTime(value) {
  if (!value) return ''
  return formatTimeInShanghai(value) || String(value)
}

function formatSummaryHours(value) {
  const numberValue = Number(value)
  if (!Number.isFinite(numberValue) || numberValue <= 0) return '-'
  return `${numberValue.toFixed(1)}h`
}

function formatHours(value) {
  if (value == null || value === '') return '-'
  const numberValue = Number(value)
  return Number.isFinite(numberValue) ? numberValue.toFixed(1) : '-'
}

function filterResourceOption(input, option) {
  return String(option?.label || '')
    .toLowerCase()
    .includes(String(input || '').toLowerCase())
}

function resolveErrorMessage(error, fallback = '加载设备报工失败') {
  const status = Number(error?.response?.status || 0)
  const backendMessage = String(error?.response?.data?.error || '').trim()

  if (status === 401) {
    return backendMessage || '登录状态已失效，请刷新页面后重新登录。'
  }
  if (status === 404) {
    return backendMessage || '未找到对应设备，请确认设备主数据是否存在。'
  }
  if (status >= 500) {
    return backendMessage || '后端服务异常，请查看服务日志。'
  }
  return backendMessage || error?.message || fallback
}

async function loadResources() {
  loadingResources.value = true
  try {
    const { data } = await fetchDeviceWorkReportResources()
    resourceOptions.value = normalizeResources(data.rows || [])

    const hasSelectedResource = resourceOptions.value.some((item) => item.value === selectedResource.value)
    if (!hasSelectedResource) {
      selectedResource.value = resourceOptions.value[0]?.value
      await replaceRouteQuery(router, route, { resource: selectedResource.value || null })
    }
  } catch (error) {
    resourceOptions.value = []
    errorText.value = resolveErrorMessage(error, '加载设备列表失败')
    message.error(errorText.value)
  } finally {
    loadingResources.value = false
  }
}

async function fetchData({ silent = false } = {}) {
  if (!selectedResource.value) {
    summary.value = createEmptySummary()
    detailRows.value = []
    return
  }

  loadingData.value = true
  try {
    const { data } = await fetchDeviceWorkReport({
      resource_id: selectedResource.value,
      date: queryDateText.value,
    })
    summary.value = {
      ...createEmptySummary(),
      ...data,
    }
    detailRows.value = Array.isArray(data.rows) ? data.rows : []
    errorText.value = ''
  } catch (error) {
    summary.value = {
      ...createEmptySummary(),
      resource_id: selectedResource.value,
      resource_name: selectedResourceMeta.value?.resource_name || selectedResource.value || '',
      machine_status: selectedResourceMeta.value?.machine_status || '',
    }
    detailRows.value = []
    errorText.value = resolveErrorMessage(error)
    if (!silent) {
      message.error(errorText.value)
    }
  } finally {
    loadingData.value = false
  }
}

async function handleResourceChange(value) {
  await replaceRouteQuery(router, route, { resource: value || null })
  if (value) {
    await fetchData()
  }
}

async function handleDateChange() {
  if (selectedResource.value) {
    await fetchData()
  }
}

async function refreshData() {
  await fetchData()
}

async function openDashboardOrder(record) {
  const order = String(record?.gongdan_id || record?.order_ref || '').trim()
  if (!order) {
    return
  }

  await router.push({
    path: '/',
    query: {
      order,
      resource: record?.assigned_resource || selectedResource.value || undefined,
    },
  })
}

onMounted(async () => {
  await loadResources()
  if (selectedResource.value) {
    await fetchData({ silent: true })
  }
})
</script>

<style lang="scss" scoped>
.device-work-report-page {
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

.toolbar-card,
.query-card,
.stat-card,
.detail-card {
  border-radius: 10px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.toolbar-left,
.toolbar-right,
.detail-title {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.summary-stat {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.summary-stat__title {
  color: rgba(0, 0, 0, 0.45);
  font-size: 14px;
}

.summary-stat__value {
  color: rgba(0, 0, 0, 0.88);
  font-size: 24px;
  font-weight: 600;
  line-height: 1.4;
}

.order-link-button {
  display: inline-flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  border: 0;
  background: transparent;
  padding: 0;
  color: #1677ff;
  cursor: pointer;
  text-align: left;
}

.order-link-button__primary {
  font-weight: 600;
  line-height: 1.2;
}

.order-link-button__secondary {
  color: rgba(0, 0, 0, 0.45);
  font-size: 12px;
  line-height: 1.2;
}
</style>


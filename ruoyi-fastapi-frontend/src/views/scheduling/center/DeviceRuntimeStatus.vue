<template>
  <div class="device-runtime-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">设备实时状态</h2>
          <a-tag color="blue">{{ rows.length }} 台设备</a-tag>
          <a-tag :color="sourceTagColor">{{ sourceLabel }}</a-tag>
        </div>
        <div class="toolbar-right">
          <a-space :size="10" align="center">
            <span class="refresh-label">自动刷新</span>
            <a-switch v-model:checked="autoRefresh" />
            <span class="refresh-label">自动同步</span>
            <a-switch v-model:checked="autoSyncEnabled" />
            <a-select v-model:value="refreshInterval" size="small" class="refresh-interval-select">
              <a-select-option :value="3">3秒</a-select-option>
              <a-select-option :value="5">5秒</a-select-option>
              <a-select-option :value="10">10秒</a-select-option>
            </a-select>
            <a-button :loading="loading" @click="fetchData(false, 'database')">
              <template #icon><ReloadOutlined /></template>
            </a-button>
          </a-space>
        </div>
      </div>
    </a-card>

    <a-row :gutter="12" class="page-section">
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="设备总数" :value="summary.total" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="生产中" :value="summary.running" :value-style="{ color: '#1677ff' }" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="已暂停" :value="summary.paused" :value-style="{ color: '#fa8c16' }" />
        </a-card>
      </a-col>
      <a-col :xs="24" :sm="12" :lg="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="最后更新时间" :value="updatedAt || '-'" />
        </a-card>
      </a-col>
    </a-row>

    <a-card :bordered="false" class="auto-report-card page-section">
      <template #title>
        <div class="section-title-row">
          <span>自动报工</span>
          <a-tag :color="syncRunning ? 'cyan' : autoReportStatusColor">{{ autoReportStatusText }}</a-tag>
        </div>
      </template>

      <a-alert
        v-if="syncErrorText"
        :message="syncErrorText"
        type="warning"
        show-icon
        class="section-alert"
      />

      <div class="auto-report-toolbar">
        <a-space wrap :size="12">
          <a-select v-model:value="requestSource" class="request-source-select">
            <a-select-option value="database">数据库直读</a-select-option>
            <a-select-option value="device_event">立即同步CSV</a-select-option>
            <a-select-option value="snapshot">读取快照</a-select-option>
          </a-select>
          <a-input
            v-model:value="inputPath"
            allow-clear
            placeholder="CSV 路径，不填则使用默认路径"
            class="input-path-field"
          />
          <a-button type="primary" :loading="loading" @click="fetchData(false, requestSource)">
            <template #icon><ReloadOutlined /></template>
            {{ requestSource === 'device_event' ? '执行同步并自动报工' : '刷新自动报工' }}
          </a-button>
        </a-space>
      </div>

      <a-row :gutter="12" class="auto-report-stats">
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="CSV 状态" :value="csvStatusText" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="上次启动" :value="syncStatus.last_started_at || '-'" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="上次完成" :value="syncStatus.last_finished_at || '-'" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="本次导入事件" :value="autoReportMeta.importedRawEvents" />
          </a-card>
        </a-col>
      </a-row>

      <a-descriptions :column="2" size="small" bordered class="auto-report-meta">
        <a-descriptions-item label="当前来源">{{ sourceLabel }}</a-descriptions-item>
        <a-descriptions-item label="CSV 路径">{{ displayCsvPath }}</a-descriptions-item>
        <a-descriptions-item label="文件名">{{ autoReportMeta.sourceFile || '-' }}</a-descriptions-item>
        <a-descriptions-item label="触发原因">{{ displayTriggerReason }}</a-descriptions-item>
      </a-descriptions>

      <a-row :gutter="12" class="auto-report-stats auto-report-summary-stats">
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="动作总数" :value="autoReportSummary.total" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="执行成功" :value="autoReportSummary.executed" :value-style="{ color: '#52c41a' }" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="跳过/重复" :value="autoReportSummary.skipped + autoReportSummary.duplicate" :value-style="{ color: '#fa8c16' }" />
          </a-card>
        </a-col>
        <a-col :xs="24" :sm="12" :lg="6">
          <a-card size="small" class="compact-card">
            <a-statistic title="失败" :value="autoReportSummary.failed" :value-style="{ color: '#ff4d4f' }" />
          </a-card>
        </a-col>
      </a-row>

      <a-table
        :columns="autoReportColumns"
        :data-source="autoReportRows"
        size="small"
        row-key="event_hash"
        :pagination="{ pageSize: 8, showTotal: total => `共 ${total} 条` }"
        class="auto-report-table"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'action'">
            <a-tag :color="autoReportActionColor(record.action)">{{ autoReportActionText(record.action) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'result'">
            <a-tag :color="autoReportResultColor(record.result)">{{ autoReportResultText(record.result) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'event_hash'">
            <span class="mono-text">{{ shortHash(record.event_hash) }}</span>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-card :bordered="false" class="status-card page-section">
      <a-alert
        v-if="errorText"
        :message="errorText"
        type="error"
        show-icon
        class="section-alert"
      />
      <a-table
        :columns="columns"
        :data-source="rows"
        :loading="loading"
        :pagination="{
          pageSize: 20,
          showSizeChanger: true,
          pageSizeOptions: ['10', '20', '50', '100'],
          showTotal: total => `共 ${total} 台设备`,
        }"
        size="small"
        row-key="resource_id"
        :scroll="{ x: 1950, y: 560 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'runtime_status'">
            <a-tooltip>
              <template #title>
                <div>原始状态码: {{ record.raw_status_code || '-' }}</div>
                <div>设备时间: {{ record.device_time || '-' }}</div>
                <div>服务时间: {{ record.server_time || '-' }}</div>
              </template>
              <div class="status-cell">
                <span :class="['status-dot', `dot-${record.result_code || 'unknown'}`]"></span>
                <a-tag :color="statusColor(record.result_code)">{{ record.runtime_status || '未上报' }}</a-tag>
              </div>
            </a-tooltip>
          </template>

          <template v-else-if="column.key === 'machine_status'">
            <a-tag :color="machineStatusColor(record.machine_status)">{{ record.machine_status || '-' }}</a-tag>
          </template>

          <template v-else-if="column.key === 'current_processed_hours'">
            {{ formatHours(record.current_processed_hours) }}
          </template>

          <template v-else-if="column.key === 'updated_at'">
            <div class="time-cell">
              <div>{{ record.updated_at || '-' }}</div>
              <div class="time-sub">设备 {{ record.device_time || '-' }}</div>
              <div class="time-sub">服务 {{ record.server_time || '-' }}</div>
            </div>
          </template>

          <template v-else-if="column.key === 'actions'">
            <a-button type="link" size="small" @click="openHistoryModal(record)">
              <template #icon><HistoryOutlined /></template>
              历史件数
            </a-button>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:open="historyVisible"
      :title="historyTitle"
      :footer="null"
      width="980px"
      @cancel="closeHistoryModal"
    >
      <div class="history-modal">
        <div class="history-header">
          <div class="history-context">
            <div class="history-resource">{{ historyRecord?.resource_id || '-' }}</div>
            <div class="history-part">程序/零件：{{ historyRecord?.part_name || '-' }}</div>
          </div>
          <a-space wrap>
            <a-range-picker
              v-model:value="historyRange"
              show-time
              value-format="YYYY-MM-DD HH:mm:ss"
              format="YYYY-MM-DD HH:mm:ss"
            />
            <a-button type="primary" :loading="historyLoading" @click="fetchHistoryData">刷新历史</a-button>
          </a-space>
        </div>

        <a-row :gutter="12" class="history-stats">
          <a-col :xs="24" :sm="12" :lg="6">
            <a-card size="small" class="history-stat-card">
              <a-statistic title="今日件数" :value="historySummary.todayQuantity" />
            </a-card>
          </a-col>
          <a-col :xs="24" :sm="12" :lg="6">
            <a-card size="small" class="history-stat-card">
              <a-statistic title="指定时间范围件数" :value="historySummary.rangeQuantity" />
            </a-card>
          </a-col>
          <a-col :xs="24" :sm="12" :lg="6">
            <a-card size="small" class="history-stat-card">
              <a-statistic title="近7天件数" :value="historySummary.sevenDayQuantity" />
            </a-card>
          </a-col>
          <a-col :xs="24" :sm="12" :lg="6">
            <a-card size="small" class="history-stat-card">
              <a-statistic title="最近一次采样时间" :value="historySummary.lastSampleTime || '-'" />
            </a-card>
          </a-col>
        </a-row>

        <a-card size="small" class="history-chart-card" title="近7天趋势" :loading="historyLoading">
          <div ref="historyChartRef" class="history-chart"></div>
        </a-card>

        <a-card size="small" class="history-table-card" title="当前筛选范围明细" :loading="historyLoading">
          <a-table
            :columns="historyColumns"
            :data-source="historyTrendRows"
            :pagination="false"
            size="small"
            row-key="time"
          />
        </a-card>
      </div>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { message } from 'ant-design-vue'
import { HistoryOutlined, ReloadOutlined } from '@ant-design/icons-vue'
import dayjs from 'dayjs'
import * as echarts from 'echarts'
import { fetchDeviceOutputHistory, fetchDeviceRuntimeStatus } from '@/api/scheduling/deviceRuntimeStatus'

const loading = ref(false)
const autoRefresh = ref(true)
const autoSyncEnabled = ref(true)
const refreshInterval = ref(3)
const updatedAt = ref('')
const errorText = ref('')
const source = ref('device_event')
const requestSource = ref('database')
const inputPath = ref('')
const syncStatus = ref({
  running: false,
  last_started_at: '',
  last_finished_at: '',
  last_error: '',
  last_trigger_reason: '',
  csv_path: '',
  csv_exists: false,
  csv_changed: false,
})
const autoReportSummary = ref({
  total: 0,
  executed: 0,
  skipped: 0,
  duplicate: 0,
  failed: 0,
})
const autoReportRows = ref([])
const autoReportMeta = ref({
  csvPath: '',
  sourceFile: '',
  importedRawEvents: 0,
})
const rows = ref([])
const summary = ref({
  total: 0,
  running: 0,
  paused: 0,
  scheduled: 0,
  success: 0,
  failed: 0,
  unknown: 0,
})

const historyVisible = ref(false)
const historyLoading = ref(false)
const historyRecord = ref(null)
const historyRange = ref([])
const historySummary = ref({
  todayQuantity: 0,
  rangeQuantity: 0,
  sevenDayQuantity: 0,
  lastSampleTime: '',
})
const historyTrendRows = ref([])
const historySevenDayTrend = ref([])
const historyChartRef = ref(null)

let refreshTimer = null
let historyChart = null

const columns = [
  { title: '设备编号', dataIndex: 'resource_id', key: 'resource_id', width: 120, fixed: 'left' },
  { title: '设备类别', dataIndex: 'category', key: 'category', width: 140 },
  { title: '基础状态', dataIndex: 'machine_status', key: 'machine_status', width: 120 },
  { title: '实时状态', key: 'runtime_status', width: 160 },
  { title: '程序/零件', dataIndex: 'part_name', key: 'part_name', width: 220, ellipsis: true },
  { title: '累计加工件数', dataIndex: 'easy_part_count', key: 'easy_part_count', width: 140 },
  { title: '加工开始时间', dataIndex: 'process_start_time', key: 'process_start_time', width: 180 },
  { title: '结束时间', dataIndex: 'estimated_end_time', key: 'estimated_end_time', width: 180 },
  { title: '当前已加工时间', dataIndex: 'current_processed_hours', key: 'current_processed_hours', width: 140 },
  { title: '轮次', dataIndex: 'cycle_no', key: 'cycle_no', width: 90 },
  { title: '更新时间', dataIndex: 'updated_at', key: 'updated_at', width: 200 },
  { title: '操作', key: 'actions', width: 120, fixed: 'right' },
]

const historyColumns = [
  { title: '时间桶', dataIndex: 'time', key: 'time', width: 220 },
  { title: '件数', dataIndex: 'quantity', key: 'quantity', width: 100 },
]
const autoReportColumns = [
  { title: '设备', dataIndex: 'resource_id', key: 'resource_id', width: 120 },
  { title: '工单', dataIndex: 'order_ref', key: 'order_ref', width: 180, ellipsis: true },
  { title: '动作', dataIndex: 'action', key: 'action', width: 110 },
  { title: '结果', dataIndex: 'result', key: 'result', width: 120 },
  { title: '事件哈希', dataIndex: 'event_hash', key: 'event_hash', width: 140 },
]

const sourceLabel = computed(() => {
  if (syncStatus.value?.running) return '后台采样中'
  if (source.value === 'snapshot') return '快照模式'
  if (source.value === 'device_event') return '设备采样'
  return '数据库直读'
})
const sourceTagColor = computed(() => {
  if (syncStatus.value?.running) return 'cyan'
  if (source.value === 'snapshot') return 'green'
  if (source.value === 'device_event') return 'blue'
  return 'orange'
})
const syncRunning = computed(() => Boolean(syncStatus.value?.running))
const syncErrorText = computed(() => String(syncStatus.value?.last_error || '').trim())
const csvStatusText = computed(() => {
  if (syncRunning.value) return '同步中'
  if (!syncStatus.value?.csv_exists) return '未找到文件'
  if (syncStatus.value?.csv_changed) return '有新文件'
  return '无新变更'
})
const autoReportStatusText = computed(() => {
  if (syncRunning.value) return '后台执行中'
  if (autoReportSummary.value.failed > 0) return '有失败'
  if (autoReportSummary.value.executed > 0) return '有新报工'
  return '无新动作'
})
const autoReportStatusColor = computed(() => {
  if (autoReportSummary.value.failed > 0) return 'red'
  if (autoReportSummary.value.executed > 0) return 'green'
  return 'default'
})
const displayCsvPath = computed(() => {
  const rawPath = String(autoReportMeta.value.csvPath || '').trim()
  if (!rawPath) return '-'
  const normalized = rawPath.replace(/\\/g, '/')
  const fileName = normalized.split('/').filter(Boolean).pop()
  return fileName || rawPath
})
const displayTriggerReason = computed(() => {
  const rawReason = String(syncStatus.value?.last_trigger_reason || '').trim().toLowerCase()
  return {
    poll: '页面轮询自动检查',
    auto: '后台自动同步',
    manual_switch: '手动切换数据源',
    manual: '手动触发同步',
  }[rawReason] || (rawReason ? rawReason : '-')
})
const historyTitle = computed(() => `设备历史件数${historyRecord.value?.resource_id ? ` - ${historyRecord.value.resource_id}` : ''}`)

function statusColor(resultCode) {
  return {
    running: 'blue',
    paused: 'orange',
    scheduled: 'gold',
    success: 'green',
    failed: 'red',
    unknown: 'default',
  }[resultCode] || 'default'
}

function machineStatusColor(status) {
  return {
    '\u5f85\u7ef4\u4fee': 'gold',
    '\u7ef4\u4fee\u4e2d': 'orange',
    '\u6545\u969c\u505c\u673a': 'red',
    '\u5728\u7528': 'blue',
    '\u7ef4\u4fee': 'orange',
    '\u505c\u7528': 'default',
  }[status] || 'default'
}

function formatHours(value) {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? `${numeric.toFixed(1)}h` : '-'
}

function shortHash(value) {
  const text = String(value || '').trim()
  return text ? text.slice(0, 10) : '-'
}

function autoReportActionText(action) {
  return {
    start: '开工',
    progress: '进度',
    pause: '暂停',
    complete: '完工',
  }[action] || action || '-'
}

function autoReportActionColor(action) {
  return {
    start: 'blue',
    progress: 'orange',
    pause: 'gold',
    complete: 'green',
  }[action] || 'default'
}

function autoReportResultText(result) {
  return {
    executed: '执行成功',
    skipped: '已跳过',
    duplicate: '重复',
    failed: '失败',
  }[result] || result || '-'
}

function autoReportResultColor(result) {
  return {
    executed: 'green',
    skipped: 'orange',
    duplicate: 'default',
    failed: 'red',
  }[result] || 'default'
}

function resolveErrorMessage(error) {
  const statusCode = Number(error?.response?.status || 0)
  const backendMessage = String(error?.response?.data?.error || '').trim()

  if (statusCode === 401) {
    return backendMessage || '登录状态已失效，请刷新页面后重新登录。'
  }
  if (statusCode === 404) {
    return backendMessage || '后端未加载设备实时状态接口，请确认服务已重启并加载最新代码。'
  }
  if (statusCode >= 500) {
    return backendMessage || '后端服务异常，请查看服务日志。'
  }
  return backendMessage || error?.message || '加载设备实时状态失败。'
}

function resetAutoReportPayload(data = {}) {
  autoReportSummary.value = {
    total: Number(data.auto_report?.summary?.total || 0),
    executed: Number(data.auto_report?.summary?.executed || 0),
    skipped: Number(data.auto_report?.summary?.skipped || 0),
    duplicate: Number(data.auto_report?.summary?.duplicate || 0),
    failed: Number(data.auto_report?.summary?.failed || 0),
  }
  autoReportRows.value = Array.isArray(data.auto_report?.rows) ? data.auto_report.rows : []
  autoReportMeta.value = {
    csvPath: data.csv_path || data.sync_status?.csv_path || '',
    sourceFile: data.source_file || '',
    importedRawEvents: Number(data.imported_raw_events || 0),
  }
}

async function fetchData(silent = false, requestedSource = 'database') {
  loading.value = !silent
  try {
    const params = {
      auto_sync: autoSyncEnabled.value ? '1' : '0',
    }
    if (requestedSource && requestedSource !== 'database') {
      params.source = requestedSource
    }
    if (inputPath.value) {
      params.input = inputPath.value
    }
    const { data } = await fetchDeviceRuntimeStatus(params)
    rows.value = (data.rows || []).slice().sort((a, b) => String(a.resource_id || '').localeCompare(String(b.resource_id || '')))
    summary.value = {
      total: Number(data.summary?.total || rows.value.length || 0),
      running: Number(data.summary?.running || 0),
      paused: Number(data.summary?.paused || 0),
      scheduled: Number(data.summary?.scheduled || 0),
      success: Number(data.summary?.success || 0),
      failed: Number(data.summary?.failed || 0),
      unknown: Number(data.summary?.unknown || 0),
    }
    updatedAt.value = data.snapshot_generated_at || data.updated_at || ''
    source.value = data.source || 'device_event'
    syncStatus.value = data.sync_status || {
      running: false,
      last_started_at: '',
      last_finished_at: '',
      last_error: '',
      last_trigger_reason: '',
      csv_path: '',
      csv_exists: false,
      csv_changed: false,
    }
    resetAutoReportPayload(data)
    errorText.value = ''
  } catch (error) {
    errorText.value = resolveErrorMessage(error)
    if (!silent) {
      message.error(errorText.value)
    }
  } finally {
    loading.value = false
  }
}

function stopPolling() {
  if (refreshTimer) {
    window.clearInterval(refreshTimer)
    refreshTimer = null
  }
}

function startPolling() {
  stopPolling()
  if (!autoRefresh.value) return
  refreshTimer = window.setInterval(() => {
    fetchData(true)
  }, refreshInterval.value * 1000)
}

function defaultHistoryRange() {
  const end = dayjs()
  const start = end.subtract(6, 'day').startOf('day')
  return [
    start.format('YYYY-MM-DD HH:mm:ss'),
    end.format('YYYY-MM-DD HH:mm:ss'),
  ]
}

function toApiDateTime(value) {
  return dayjs(value).format('YYYY-MM-DDTHH:mm:ss')
}

function inferHistoryGroupBy(range) {
  if (!Array.isArray(range) || range.length !== 2) return 'day'
  const [start, end] = range
  return dayjs(end).diff(dayjs(start), 'hour') <= 48 ? 'hour' : 'day'
}

function disposeHistoryChart() {
  if (historyChart) {
    historyChart.dispose()
    historyChart = null
  }
}

function renderHistoryChart() {
  if (!historyVisible.value || !historyChartRef.value) return
  if (!historyChart) {
    historyChart = echarts.init(historyChartRef.value)
  }

  const labels = historySevenDayTrend.value.map(item => dayjs(item.time).format('MM/DD'))
  const values = historySevenDayTrend.value.map(item => Number(item.quantity || 0))

  historyChart.setOption({
    grid: { left: 36, right: 18, top: 26, bottom: 24 },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: { color: '#5b6475' },
      axisLine: { lineStyle: { color: '#d9d9d9' } },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLabel: { color: '#5b6475' },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
    },
    series: [
      {
        type: 'line',
        smooth: true,
        data: values,
        lineStyle: { color: '#1677ff', width: 3 },
        itemStyle: { color: '#1677ff' },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(22,119,255,0.28)' },
              { offset: 1, color: 'rgba(22,119,255,0.02)' },
            ],
          },
        },
      },
    ],
  })
}

async function fetchHistoryData() {
  if (!historyRecord.value?.resource_id) return
  historyLoading.value = true
  try {
    const resourceId = historyRecord.value.resource_id
    const now = dayjs()
    const todayStart = now.startOf('day')
    const sevenDayStart = now.subtract(6, 'day').startOf('day')
    const range = Array.isArray(historyRange.value) && historyRange.value.length === 2
      ? historyRange.value
      : defaultHistoryRange()
    historyRange.value = range

    const [todayResp, sevenResp, rangeResp] = await Promise.all([
      fetchDeviceOutputHistory({
        resource_id: resourceId,
        start: toApiDateTime(todayStart),
        end: toApiDateTime(now),
        group_by: 'hour',
      }),
      fetchDeviceOutputHistory({
        resource_id: resourceId,
        start: toApiDateTime(sevenDayStart),
        end: toApiDateTime(now),
        group_by: 'day',
      }),
      fetchDeviceOutputHistory({
        resource_id: resourceId,
        start: toApiDateTime(range[0]),
        end: toApiDateTime(range[1]),
        group_by: inferHistoryGroupBy(range),
      }),
    ])

    historySummary.value = {
      todayQuantity: Number(todayResp.data?.total_quantity || 0),
      rangeQuantity: Number(rangeResp.data?.total_quantity || 0),
      sevenDayQuantity: Number(sevenResp.data?.total_quantity || 0),
      lastSampleTime: rangeResp.data?.last_sample_time || sevenResp.data?.last_sample_time || todayResp.data?.last_sample_time || '',
    }
    historySevenDayTrend.value = (sevenResp.data?.trend || []).map(item => ({
      time: item.time,
      quantity: Number(item.quantity || 0),
    }))
    historyTrendRows.value = (rangeResp.data?.trend || []).map(item => ({
      time: item.time,
      quantity: Number(item.quantity || 0),
    }))

    await nextTick()
    renderHistoryChart()
  } catch (error) {
    const text = resolveErrorMessage(error)
    message.error(text)
  } finally {
    historyLoading.value = false
  }
}

function openHistoryModal(record) {
  historyRecord.value = record
  historyRange.value = defaultHistoryRange()
  historyTrendRows.value = []
  historySevenDayTrend.value = []
  historySummary.value = {
    todayQuantity: 0,
    rangeQuantity: 0,
    sevenDayQuantity: 0,
    lastSampleTime: '',
  }
  historyVisible.value = true
  fetchHistoryData()
}

function closeHistoryModal() {
  historyVisible.value = false
  disposeHistoryChart()
}

function handleResize() {
  if (historyChart) {
    historyChart.resize()
  }
}

watch([autoRefresh, refreshInterval], () => {
  startPolling()
})

watch(historyVisible, value => {
  if (!value) {
    disposeHistoryChart()
  }
})

onMounted(() => {
  fetchData(false, 'database')
  startPolling()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  stopPolling()
  disposeHistoryChart()
  window.removeEventListener('resize', handleResize)
})
</script>

<style lang="scss" scoped>
.device-runtime-page {
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.page-section {
  margin-top: 12px;
}

.toolbar-card,
.stat-card,
.status-card,
.auto-report-card,
.compact-card,
.history-stat-card,
.history-chart-card,
.history-table-card {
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
.toolbar-right {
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

.refresh-label {
  color: #595959;
  font-size: 13px;
}

.refresh-interval-select {
  width: 110px;
}

.section-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-alert {
  margin-bottom: 12px;
}

.auto-report-toolbar {
  margin-bottom: 12px;
}

.request-source-select {
  width: 160px;
}

.input-path-field {
  width: 360px;
}

.auto-report-stats {
  margin-top: 0;
  margin-bottom: 12px;
}

.auto-report-summary-stats {
  margin-top: 0;
}

.auto-report-meta {
  margin-bottom: 12px;
}

.auto-report-table {
  margin-top: 4px;
}

.status-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
}

.dot-success {
  background: #52c41a;
}

.dot-running {
  background: #1677ff;
}

.dot-paused {
  background: #fa8c16;
}

.dot-scheduled {
  background: #faad14;
}

.dot-failed {
  background: #ff4d4f;
}

.dot-unknown {
  background: #bfbfbf;
}

.time-cell {
  line-height: 1.4;
}

.time-sub {
  color: #8c8c8c;
  font-size: 12px;
}

.mono-text {
  font-family: Consolas, 'Courier New', monospace;
}

.history-modal {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.history-context {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.history-resource {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
}

.history-part {
  color: #595959;
}

.history-stats {
  margin-top: 0;
}

.history-chart {
  width: 100%;
  height: 280px;
}
</style>


<template>
  <div class="app-container procedure-work-report">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">工序报工</div>
          <div class="page-subtitle">面向排产工序节点，记录零件执行工序、当前状态、进度和现场执行信息。</div>
        </div>
        <div class="toolbar-actions">
          <el-button
            type="primary"
            icon="Plus"
            @click="openReportDialog"
            v-hasPermi="['production:procedureWorkReport:add']"
          >
            新增报工
          </el-button>
          <el-button icon="Refresh" @click="loadData">刷新</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">今日报工事件</div>
          <div class="stat-value primary">{{ todayCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">执行中工序</div>
          <div class="stat-value warning">{{ runningCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">暂停工序</div>
          <div class="stat-value danger">{{ pausedCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">已完成工序</div>
          <div class="stat-value success">{{ completedCount }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <el-form :model="filters" inline class="filter-form">
        <el-form-item label="关键词">
          <el-input
            v-model="filters.keyword"
            placeholder="工序节点 / 零件 / 工序 / 设备"
            clearable
            style="width: 280px"
          />
        </el-form-item>
        <el-form-item label="事件类型">
          <el-select v-model="filters.reportType" placeholder="全部" clearable style="width: 160px">
            <el-option
              v-for="item in reportTypeOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="当前状态">
          <el-select v-model="filters.operationStatus" placeholder="全部" clearable style="width: 160px">
            <el-option
              v-for="item in operationStatusOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="filteredReports" row-key="id" class="report-table">
        <el-table-column label="编号" prop="id" width="80" align="center" />
        <el-table-column label="事件类型" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="reportTypeTagType(row.reportType)">
              {{ reportTypeLabel(row.reportType) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="工序节点" prop="orderRef" min-width="180" show-overflow-tooltip />
        <el-table-column label="零件" prop="partCode" min-width="170" show-overflow-tooltip />
        <el-table-column label="工序" prop="processName" min-width="140" show-overflow-tooltip />
        <el-table-column label="当前状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="operationStatusTagType(row.operationStatus)">
              {{ operationStatusLabel(row.operationStatus) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="进度" width="100" align="center">
          <template #default="{ row }">{{ formatPercent(row.progress) }}</template>
        </el-table-column>
        <el-table-column label="设备资源" min-width="130" show-overflow-tooltip>
          <template #default="{ row }">{{ row.resource || row.scheduledResource || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作人员" prop="operator" width="120" show-overflow-tooltip />
        <el-table-column label="计划工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.planHours) }}</template>
        </el-table-column>
        <el-table-column label="实际工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.actualHours) }}</template>
        </el-table-column>
        <el-table-column label="报工时间" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.reportTime) }}</template>
        </el-table-column>
        <el-table-column label="备注" prop="remark" min-width="180" show-overflow-tooltip />
        <el-table-column label="操作" width="140" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" icon="View" @click="openDetailDialog(row)">
              详情
            </el-button>
            <el-button
              link
              type="danger"
              icon="Delete"
              @click="handleDelete(row)"
              v-hasPermi="['production:procedureWorkReport:remove']"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" title="工序报工" width="760px" append-to-body destroy-on-close>
      <el-form ref="reportFormRef" :model="reportForm" :rules="reportRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="事件类型" prop="reportType">
              <el-select v-model="reportForm.reportType" style="width: 100%" @change="syncReportTypeDefaults">
                <el-option
                  v-for="item in reportTypeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="工序节点" prop="orderRef">
              <el-select
                v-model="reportForm.orderRef"
                filterable
                remote
                reserve-keyword
                clearable
                style="width: 100%"
                placeholder="请输入工序节点搜索"
                :remote-method="loadOrderOptions"
                :loading="orderLoading"
                @change="handleOrderChange"
              >
                <el-option
                  v-for="item in orderOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <div class="info-panel">
          <div class="info-grid">
            <div class="info-item">
              <span class="info-label">零件</span>
              <span class="info-value">{{ reportForm.partCode || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">工序</span>
              <span class="info-value">{{ reportForm.processName || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">排产状态</span>
              <span class="info-value">{{ scheduleStatusLabel(reportForm.operationplanStatus) }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">当前状态</span>
              <span class="info-value">{{ operationStatusLabel(reportForm.operationStatus) }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">计划资源</span>
              <span class="info-value">{{ reportForm.scheduledResource || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">计划工时</span>
              <span class="info-value">{{ formatHours(reportForm.planHours) }}</span>
            </div>
          </div>
        </div>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="设备资源">
              <el-input v-model="reportForm.resource" placeholder="默认带出排产资源，可按现场情况调整" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="操作人员">
              <el-input v-model="reportForm.operator" placeholder="请输入操作人员" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="实际工时(h)">
              <el-input-number v-model="reportForm.actualHours" :min="0" :step="0.5" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="准备工时(h)">
              <el-input-number v-model="reportForm.setupHours" :min="0" :step="0.5" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="当前进度">
          <div class="progress-editor">
            <el-slider v-model="reportForm.progress" :min="0" :max="100" />
            <span class="progress-value">{{ reportForm.progress }}%</span>
          </div>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="开始时间">
              <el-date-picker
                v-model="reportForm.delayStartTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm:ss"
                style="width: 100%"
                placeholder="请选择开始时间"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="结束时间">
              <el-date-picker
                v-model="reportForm.delayEndTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm:ss"
                style="width: 100%"
                placeholder="请选择结束时间"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item v-if="reportForm.reportType === 'progress'" label="预计完成">
          <el-date-picker
            v-model="reportForm.estimatedCompletion"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
            placeholder="请选择预计完成时间"
          />
        </el-form-item>

        <el-form-item label="备注">
          <el-input v-model="reportForm.remark" type="textarea" :rows="3" placeholder="补充现场执行说明、异常描述等信息" />
        </el-form-item>

        <el-form-item label="现场图片">
          <ImageUpload v-model="reportForm.imageUrls" :limit="6" />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button
            type="primary"
            :loading="saving"
            @click="submitReport"
            v-hasPermi="['production:procedureWorkReport:add']"
          >
            提交报工
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="报工详情" width="920px" append-to-body destroy-on-close>
      <div v-loading="detailLoading">
        <el-descriptions :column="2" border class="detail-descriptions">
          <el-descriptions-item label="编号">{{ detailForm.id ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="事件类型">{{ reportTypeLabel(detailForm.reportType) }}</el-descriptions-item>
          <el-descriptions-item label="工序节点">{{ detailForm.orderRef || '-' }}</el-descriptions-item>
          <el-descriptions-item label="零件">{{ detailForm.partCode || '-' }}</el-descriptions-item>
          <el-descriptions-item label="工序">{{ detailForm.processName || '-' }}</el-descriptions-item>
          <el-descriptions-item label="排产状态">{{ scheduleStatusLabel(detailForm.operationplanStatus) }}</el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag :type="operationStatusTagType(detailForm.operationStatus)">
              {{ operationStatusLabel(detailForm.operationStatus) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="计划资源">{{ detailForm.scheduledResource || '-' }}</el-descriptions-item>
          <el-descriptions-item label="现场资源">{{ detailForm.resource || '-' }}</el-descriptions-item>
          <el-descriptions-item label="操作人员">{{ detailForm.operator || '-' }}</el-descriptions-item>
          <el-descriptions-item label="计划工时(h)">{{ formatHours(detailForm.planHours) }}</el-descriptions-item>
          <el-descriptions-item label="实际工时(h)">{{ formatHours(detailForm.actualHours) }}</el-descriptions-item>
          <el-descriptions-item label="准备工时(h)">{{ formatHours(detailForm.setupHours) }}</el-descriptions-item>
          <el-descriptions-item label="当前进度">{{ formatPercent(detailForm.progress) }}</el-descriptions-item>
          <el-descriptions-item label="计划开始">{{ formatDateTime(detailForm.startTime) }}</el-descriptions-item>
          <el-descriptions-item label="计划结束">{{ formatDateTime(detailForm.endTime) }}</el-descriptions-item>
          <el-descriptions-item label="开始时间">{{ formatDateTime(detailForm.delayStartTime) }}</el-descriptions-item>
          <el-descriptions-item label="结束时间">{{ formatDateTime(detailForm.delayEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="预计完成">{{ formatDateTime(detailForm.estimatedCompletion) }}</el-descriptions-item>
          <el-descriptions-item label="报工时间">{{ formatDateTime(detailForm.reportTime) }}</el-descriptions-item>
          <el-descriptions-item label="图片数量">{{ imageCountLabel(detailForm.imageUrls) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ detailForm.remark || '-' }}</el-descriptions-item>
          <el-descriptions-item label="现场图片" :span="2">
            <div v-if="detailImageUrls.length" class="detail-image-list">
              <el-image
                v-for="item in detailImageUrls"
                :key="item"
                :src="item"
                :preview-src-list="detailImageUrls"
                fit="cover"
                class="detail-image-item"
                preview-teleported
              />
            </div>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="detailVisible = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProcedureWorkReport">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import useUserStore from '@/store/modules/user'
import {
  addProcedureWorkReport,
  delProcedureWorkReport,
  getProcedureWorkReport,
  listProcedureWorkReport,
  listProcedureWorkReportOrders
} from '@/api/production/procedureWorkReport'

const userStore = useUserStore()

const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const detailVisible = ref(false)
const detailLoading = ref(false)
const orderLoading = ref(false)
const reportRows = ref([])
const orderOptions = ref([])
const reportFormRef = ref()
const detailForm = ref(createEmptyDetailForm())
const baseUrl = import.meta.env.VITE_APP_BASE_API

const filters = reactive({
  keyword: '',
  reportType: '',
  operationStatus: ''
})

const reportTypeOptions = [
  { label: '开工', value: 'start' },
  { label: '进度更新', value: 'progress' },
  { label: '完工', value: 'complete' },
  { label: '暂停', value: 'pause' }
]

const operationStatusOptions = [
  { label: '已排未开工', value: 'scheduled' },
  { label: '执行中', value: 'running' },
  { label: '暂停中', value: 'paused' },
  { label: '已完成', value: 'completed' },
  { label: '已关闭', value: 'closed' },
  { label: '待处理', value: 'pending' }
]

const reportForm = reactive(createEmptyReportForm())

const reportRules = {
  reportType: [{ required: true, message: '事件类型不能为空', trigger: 'change' }],
  orderRef: [{ required: true, message: '工序节点不能为空', trigger: 'change' }]
}

function createEmptyReportForm() {
  return {
    reportType: 'progress',
    orderRef: '',
    operationName: '',
    partCode: '',
    processName: '',
    operationplanStatus: '',
    operationStatus: '',
    scheduledResource: '',
    resource: '',
    operator: userStore.nickName || userStore.name || '',
    planHours: undefined,
    quantity: undefined,
    quantityCompleted: undefined,
    progress: 0,
    startTime: '',
    endTime: '',
    delayStartTime: '',
    delayEndTime: '',
    imageUrls: '',
    estimatedCompletion: '',
    actualHours: undefined,
    setupHours: undefined,
    remark: ''
  }
}

function createEmptyDetailForm() {
  return normalizeReport({})
}

function hasText(value) {
  return String(value ?? '').trim().length > 0
}

function trimText(value) {
  return String(value ?? '').trim()
}

function numberValue(value, fallback = 0) {
  const numericValue = Number(value)
  return Number.isFinite(numericValue) ? numericValue : fallback
}

function normalizeReport(row) {
  return {
    id: row.id,
    reportType: trimText(row.reportType ?? row.report_type).toLowerCase(),
    orderRef: row.orderRef ?? row.order_ref ?? '',
    operationName: row.operationName ?? row.operation_name ?? '',
    partCode: row.partCode ?? row.part_code ?? '',
    processName: row.processName ?? row.process_name ?? '',
    operationplanStatus: row.operationplanStatus ?? row.operationplan_status ?? '',
    operationStatus: row.operationStatus ?? row.operation_status ?? '',
    scheduledResource: row.scheduledResource ?? row.scheduled_resource ?? '',
    resource: row.resource ?? '',
    operator: row.operator ?? '',
    planHours: row.planHours ?? row.plan_hours,
    actualHours: row.actualHours ?? row.actual_hours,
    setupHours: row.setupHours ?? row.setup_hours,
    progress: numberValue(row.progress, 0),
    quantity: row.quantity,
    quantityCompleted: row.quantityCompleted ?? row.quantity_completed,
    startTime: row.startTime ?? row.start_time,
    endTime: row.endTime ?? row.end_time,
    delayStartTime: row.delayStartTime ?? row.delay_start_time,
    delayEndTime: row.delayEndTime ?? row.delay_end_time,
    estimatedCompletion: row.estimatedCompletion ?? row.estimated_completion,
    imageUrls: row.imageUrls ?? row.image_urls ?? '',
    remark: row.remark ?? '',
    reportTime: row.reportTime ?? row.report_time ?? row.createdAt ?? row.created_at
  }
}

function reportTypeLabel(type) {
  return reportTypeOptions.find((item) => item.value === trimText(type).toLowerCase())?.label || '报工'
}

function reportTypeTagType(type) {
  return {
    start: 'primary',
    progress: 'warning',
    complete: 'success',
    pause: 'info'
  }[trimText(type).toLowerCase()] || 'info'
}

function operationStatusLabel(value) {
  return (
    {
      scheduled: '已排未开工',
      approved: '已批准',
      running: '执行中',
      paused: '暂停中',
      completed: '已完成',
      closed: '已关闭',
      pending: '待处理'
    }[trimText(value).toLowerCase()] || '-'
  )
}

function operationStatusTagType(value) {
  return (
    {
      scheduled: 'primary',
      approved: 'warning',
      running: 'success',
      paused: 'info',
      completed: 'success',
      closed: 'danger',
      pending: ''
    }[trimText(value).toLowerCase()] || ''
  )
}

function scheduleStatusLabel(value) {
  return (
    {
      proposed: '待排',
      approved: '已批准',
      confirmed: '已确认',
      completed: '已完成',
      closed: '已关闭'
    }[trimText(value).toLowerCase()] || '-'
  )
}

function formatHours(value) {
  return value == null || value === '' ? '-' : numberValue(value).toFixed(1)
}

function formatPercent(value) {
  return value == null || value === '' ? '-' : `${numberValue(value)}%`
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-' : '-'
}

function imageCountLabel(value) {
  if (!hasText(value)) return '-'
  return `${String(value).split(',').filter((item) => item.trim()).length} 张`
}

function buildFileUrl(value) {
  const normalized = trimText(value)
  if (!normalized) return ''
  if (/^(https?:)?\/\//i.test(normalized)) return normalized
  if (normalized.startsWith(baseUrl)) return normalized
  return `${baseUrl}${normalized.startsWith('/') ? '' : '/'}${normalized}`
}

function splitImageUrls(value) {
  if (!hasText(value)) return []
  return String(value)
    .split(',')
    .map((item) => buildFileUrl(item))
    .filter((item) => hasText(item))
}

function isToday(value) {
  if (!value) return false
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return false
  const now = new Date()
  return (
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate()
  )
}

const latestOperationRows = computed(() => {
  const map = new Map()
  reportRows.value.forEach((item) => {
    if (!hasText(item.orderRef)) return
    if (!map.has(item.orderRef)) {
      map.set(item.orderRef, item)
    }
  })
  return Array.from(map.values())
})

const filteredReports = computed(() =>
  reportRows.value.filter((item) => {
    const keyword = trimText(filters.keyword).toLowerCase()
    const keywordMatched =
      !keyword ||
      [
        item.orderRef,
        item.partCode,
        item.processName,
        item.resource,
        item.scheduledResource
      ].some((value) => trimText(value).toLowerCase().includes(keyword))
    const typeMatched = !hasText(filters.reportType) || item.reportType === filters.reportType
    const statusMatched =
      !hasText(filters.operationStatus) || trimText(item.operationStatus).toLowerCase() === filters.operationStatus
    return keywordMatched && typeMatched && statusMatched
  })
)

const todayCount = computed(() => reportRows.value.filter((item) => isToday(item.reportTime)).length)
const runningCount = computed(() => latestOperationRows.value.filter((item) => item.operationStatus === 'running').length)
const pausedCount = computed(() => latestOperationRows.value.filter((item) => item.operationStatus === 'paused').length)
const completedCount = computed(() => latestOperationRows.value.filter((item) => item.operationStatus === 'completed').length)
const detailImageUrls = computed(() => splitImageUrls(detailForm.value.imageUrls))

async function loadReports() {
  loading.value = true
  try {
    const response = await listProcedureWorkReport({ limit: 200 })
    reportRows.value = (response.rows || []).map(normalizeReport)
  } finally {
    loading.value = false
  }
}

async function loadOrderOptions(query = '') {
  orderLoading.value = true
  try {
    const response = await listProcedureWorkReportOrders({ q: query || undefined, limit: 100 })
    const rows = response.rows || []
    orderOptions.value = rows.map((item) => ({
      value: item.reference,
      label: `${item.reference} / ${item.partCode || '-'} / ${item.processName || '-'}`,
      operationName: item.operationName || '',
      partCode: item.partCode || '',
      processName: item.processName || '',
      operationplanStatus: item.operationplanStatus || '',
      operationStatus: item.operationStatus || '',
      scheduledResource: item.scheduledResource || '',
      planHours: item.planHours,
      quantity: item.quantity,
      quantityCompleted: item.quantityCompleted,
      progress: numberValue(item.progress, 0),
      startTime: item.startTime || '',
      endTime: item.endTime || ''
    }))
  } finally {
    orderLoading.value = false
  }
}

async function loadData() {
  await Promise.all([loadReports(), loadOrderOptions('')])
}

function resetFilters() {
  filters.keyword = ''
  filters.reportType = ''
  filters.operationStatus = ''
}

function resetReportForm() {
  Object.assign(reportForm, createEmptyReportForm())
}

function handleOrderChange(value) {
  const matched = orderOptions.value.find((item) => item.value === value)
  if (!matched) {
    reportForm.operationName = ''
    reportForm.partCode = ''
    reportForm.processName = ''
    reportForm.operationplanStatus = ''
    reportForm.operationStatus = ''
    reportForm.scheduledResource = ''
    reportForm.planHours = undefined
    reportForm.quantity = undefined
    reportForm.quantityCompleted = undefined
    reportForm.startTime = ''
    reportForm.endTime = ''
    return
  }
  reportForm.operationName = matched?.operationName || ''
  reportForm.partCode = matched?.partCode || ''
  reportForm.processName = matched?.processName || ''
  reportForm.operationplanStatus = matched?.operationplanStatus || ''
  reportForm.operationStatus = matched?.operationStatus || ''
  reportForm.scheduledResource = matched?.scheduledResource || ''
  reportForm.planHours = matched?.planHours
  reportForm.quantity = matched?.quantity
  reportForm.quantityCompleted = matched?.quantityCompleted
  reportForm.startTime = matched?.startTime || ''
  reportForm.endTime = matched?.endTime || ''
  if (!hasText(reportForm.resource)) {
    reportForm.resource = matched?.scheduledResource || ''
  }
  if (reportForm.reportType === 'progress' && numberValue(reportForm.progress, 0) === 0) {
    reportForm.progress = numberValue(matched?.progress, 0)
  }
}

function syncReportTypeDefaults() {
  if (reportForm.reportType === 'complete') {
    reportForm.progress = 100
    reportForm.estimatedCompletion = ''
    return
  }
  if (reportForm.reportType === 'start') {
    reportForm.progress = 0
    reportForm.estimatedCompletion = ''
    return
  }
  if (reportForm.reportType === 'pause') {
    reportForm.progress = Math.min(numberValue(reportForm.progress, 0), 99)
  }
}

async function openReportDialog() {
  resetReportForm()
  reportForm.operator = userStore.nickName || userStore.name || ''
  await loadOrderOptions('')
  dialogVisible.value = true
}

async function openDetailDialog(row) {
  detailVisible.value = true
  detailLoading.value = true
  detailForm.value = normalizeReport(row)
  try {
    const response = await getProcedureWorkReport(row.id)
    detailForm.value = normalizeReport(response.data || {})
  } catch (error) {
    ElMessage.error('获取详情失败，已展示当前列表数据')
  } finally {
    detailLoading.value = false
  }
}

async function submitReport() {
  if (!reportFormRef.value) return
  try {
    await reportFormRef.value.validate()
  } catch (error) {
    return
  }

  saving.value = true
  try {
    await addProcedureWorkReport({
      reportType: reportForm.reportType,
      orderRef: trimText(reportForm.orderRef),
      resource: trimText(reportForm.resource) || null,
      operator: trimText(reportForm.operator) || null,
      actualHours: reportForm.actualHours ?? null,
      setupHours: reportForm.setupHours ?? null,
      progress: numberValue(reportForm.progress, reportForm.reportType === 'complete' ? 100 : 0),
      delayStartTime: trimText(reportForm.delayStartTime) || null,
      delayEndTime: trimText(reportForm.delayEndTime) || null,
      imageUrls: trimText(reportForm.imageUrls) || null,
      estimatedCompletion:
        reportForm.reportType === 'progress' ? trimText(reportForm.estimatedCompletion) || null : null,
      remark: trimText(reportForm.remark) || null
    })
    ElMessage.success('报工提交成功')
    dialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除报工记录 #${row.id} 吗？`, '提示', { type: 'warning' })
    await delProcedureWorkReport(row.id)
    ElMessage.success('删除成功')
    await loadData()
  } catch (error) {}
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.procedure-work-report {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar-card,
.content-card,
.stat-card {
  border-radius: 10px;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.page-subtitle {
  margin-top: 6px;
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.toolbar-actions {
  display: flex;
  gap: 8px;
}

.stat-row {
  margin: 0;
}

.stat-card {
  min-height: 104px;
}

.stat-label {
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.stat-value {
  margin-top: 14px;
  font-size: 28px;
  font-weight: 700;
}

.stat-value.primary {
  color: #1677ff;
}

.stat-value.success {
  color: #52c41a;
}

.stat-value.warning {
  color: #fa8c16;
}

.stat-value.danger {
  color: #f5222d;
}

.filter-form {
  margin-bottom: 12px;
}

.report-table {
  width: 100%;
}

.info-panel {
  margin-bottom: 18px;
  padding: 16px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid var(--el-border-color-lighter);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.info-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.info-value {
  font-size: 13px;
  color: var(--el-text-color-primary);
  word-break: break-all;
}

.progress-editor {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 16px;
}

.progress-editor :deep(.el-slider) {
  flex: 1;
}

.progress-value {
  width: 56px;
  text-align: right;
  color: var(--el-text-color-regular);
}

.detail-descriptions :deep(.el-descriptions__label) {
  width: 130px;
}

.detail-image-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.detail-image-item {
  width: 96px;
  height: 96px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--el-border-color-light);
}

@media (max-width: 768px) {
  .info-grid {
    grid-template-columns: 1fr;
  }

  .progress-editor {
    flex-direction: column;
    align-items: stretch;
  }

  .progress-value {
    width: auto;
    text-align: left;
  }

  .detail-image-item {
    width: 80px;
    height: 80px;
  }
}
</style>

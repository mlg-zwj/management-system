<template>
  <div class="app-container procedure-work-report">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">工序报工</div>
          <div class="page-subtitle">独立于工单报工的工序提报页面，支持开工、进度更新、完工记录。</div>
        </div>
        <div class="toolbar-actions">
          <el-button type="primary" icon="Plus" @click="openReportDialog" v-hasPermi="['production:procedureWorkReport:add']">
            工序报工
          </el-button>
          <el-button icon="Refresh" @click="loadData">刷新</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">今日报工</div>
          <div class="stat-value primary">{{ todayCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">今日完工</div>
          <div class="stat-value success">{{ todayCompleted }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">今日工时(h)</div>
          <div class="stat-value warning">{{ todayHours }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">平均工时偏差</div>
          <div class="stat-value" :class="Math.abs(deviationRateNumeric) > 20 ? 'danger' : 'success'">
            {{ deviationRate }}
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <el-form :model="filters" inline class="filter-form">
        <el-form-item label="生产订单">
          <el-input v-model="filters.orderRef" placeholder="订单号 / 工序 / 物料" clearable style="width: 220px" />
        </el-form-item>
        <el-form-item label="机台资源">
          <el-input v-model="filters.resource" placeholder="请输入资源名称" clearable style="width: 180px" />
        </el-form-item>
        <el-form-item label="报工类型">
          <el-select v-model="filters.reportType" placeholder="全部" clearable style="width: 160px">
            <el-option v-for="item in reportTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="filteredReports" row-key="id" class="report-table">
        <el-table-column label="编号" prop="id" width="80" align="center" />
        <el-table-column label="类型" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="reportTypeTagType(row.reportType)">
              {{ reportTypeLabel(row.reportType) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="生产订单" prop="orderRef" min-width="180" show-overflow-tooltip />
        <el-table-column label="机台/资源" prop="resource" min-width="140" show-overflow-tooltip />
        <el-table-column label="操作人员" prop="operator" width="120" show-overflow-tooltip />
        <el-table-column label="计划工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.planHours) }}</template>
        </el-table-column>
        <el-table-column label="实际工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.actualHours) }}</template>
        </el-table-column>
        <el-table-column label="准备工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.setupHours) }}</template>
        </el-table-column>
        <el-table-column label="进度" width="110" align="center">
          <template #default="{ row }">{{ formatPercent(row.progress) }}</template>
        </el-table-column>
        <el-table-column label="工时偏差" width="110" align="center">
          <template #default="{ row }">
            <span :class="Math.abs(numberValue(row.deviation)) > 20 ? 'danger-text' : 'success-text'">
              {{ formatDeviation(row.deviation) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="质量结果" width="110" align="center">
          <template #default="{ row }">
            <el-tag v-if="hasText(row.qualityResult)" :type="qualityTagType(row.qualityResult)">
              {{ qualityLabel(row.qualityResult) }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="误工开始" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.delayStartTime) }}</template>
        </el-table-column>
        <el-table-column label="误工结束" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.delayEndTime) }}</template>
        </el-table-column>
        <el-table-column label="预计完成" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.estimatedCompletion) }}</template>
        </el-table-column>
        <el-table-column label="图片" width="90" align="center">
          <template #default="{ row }">{{ imageCountLabel(row.imageUrls) }}</template>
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

    <el-dialog v-model="dialogVisible" title="工序报工" width="720px" append-to-body destroy-on-close>
      <el-form ref="reportFormRef" :model="reportForm" :rules="reportRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="报工类型" prop="reportType">
              <el-select v-model="reportForm.reportType" style="width: 100%" @change="syncReportTypeDefaults">
                <el-option v-for="item in editableReportTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生产订单" prop="orderRef">
              <el-select
                v-model="reportForm.orderRef"
                filterable
                remote
                reserve-keyword
                clearable
                style="width: 100%"
                placeholder="请输入订单号搜索"
                :remote-method="loadOrderOptions"
                :loading="orderLoading"
                @change="handleOrderChange"
              >
                <el-option v-for="item in orderOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="计划工时(h)">
              <el-input :model-value="formatHours(reportForm.planHours)" readonly placeholder="选择生产订单后自动带出" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="机台/资源">
              <el-input v-model="reportForm.resource" placeholder="请输入机台或资源名称" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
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

        <el-form-item label="完成进度">
          <div class="progress-editor">
            <el-slider v-model="reportForm.progress" :min="0" :max="100" />
            <span class="progress-value">{{ reportForm.progress }}%</span>
          </div>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="误工开始时间">
              <el-date-picker
                v-model="reportForm.delayStartTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm:ss"
                style="width: 100%"
                placeholder="请选择误工开始时间"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="误工结束时间">
              <el-date-picker
                v-model="reportForm.delayEndTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm:ss"
                style="width: 100%"
                placeholder="请选择误工结束时间"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <template v-if="reportForm.reportType === 'complete'">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="质量结果">
                <el-select v-model="reportForm.qualityResult" clearable style="width: 100%" placeholder="请选择质量结果">
                  <el-option label="合格" value="pass" />
                  <el-option label="不合格" value="fail" />
                  <el-option label="返工" value="rework" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="实际余量">
                <el-input-number v-model="reportForm.partMarginActual" :min="0" :step="0.01" style="width: 100%" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="实际硬度">
            <el-input-number v-model="reportForm.materialHardnessActual" :min="0" :step="0.01" style="width: 100%" />
          </el-form-item>
        </template>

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
          <el-input v-model="reportForm.remark" type="textarea" :rows="3" placeholder="补充加工参数、异常说明等信息" />
        </el-form-item>

        <el-form-item label="上传图片">
          <ImageUpload v-model="reportForm.imageUrls" :limit="6" />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="submitReport" v-hasPermi="['production:procedureWorkReport:add']">
            提交报工
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" title="报工详情" width="900px" append-to-body destroy-on-close>
      <div v-loading="detailLoading">
        <el-descriptions :column="2" border class="detail-descriptions">
          <el-descriptions-item label="编号">{{ detailForm.id ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="报工类型">{{ reportTypeLabel(detailForm.reportType) }}</el-descriptions-item>
          <el-descriptions-item label="生产订单">{{ detailForm.orderRef || '-' }}</el-descriptions-item>
          <el-descriptions-item label="机台/资源">{{ detailForm.resource || '-' }}</el-descriptions-item>
          <el-descriptions-item label="操作人员">{{ detailForm.operator || '-' }}</el-descriptions-item>
          <el-descriptions-item label="报工时间">{{ formatDateTime(detailForm.reportTime) }}</el-descriptions-item>
          <el-descriptions-item label="计划工时(h)">{{ formatHours(detailForm.planHours) }}</el-descriptions-item>
          <el-descriptions-item label="实际工时(h)">{{ formatHours(detailForm.actualHours) }}</el-descriptions-item>
          <el-descriptions-item label="准备工时(h)">{{ formatHours(detailForm.setupHours) }}</el-descriptions-item>
          <el-descriptions-item label="完成进度">{{ formatPercent(detailForm.progress) }}</el-descriptions-item>
          <el-descriptions-item label="工时偏差">{{ formatDeviation(detailForm.deviation) }}</el-descriptions-item>
          <el-descriptions-item label="质量结果">
            <template v-if="hasText(detailForm.qualityResult)">
              <el-tag :type="qualityTagType(detailForm.qualityResult)">
                {{ qualityLabel(detailForm.qualityResult) }}
              </el-tag>
            </template>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="误工开始">{{ formatDateTime(detailForm.delayStartTime) }}</el-descriptions-item>
          <el-descriptions-item label="误工结束">{{ formatDateTime(detailForm.delayEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="预计完成">{{ formatDateTime(detailForm.estimatedCompletion) }}</el-descriptions-item>
          <el-descriptions-item label="实际余量">{{ formatDetailNumber(detailForm.partMarginActual, 3) }}</el-descriptions-item>
          <el-descriptions-item label="实际硬度">{{ formatDetailNumber(detailForm.materialHardnessActual, 3) }}</el-descriptions-item>
          <el-descriptions-item label="图片数量">{{ imageCountLabel(detailForm.imageUrls) }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ detailForm.remark || '-' }}</el-descriptions-item>
          <el-descriptions-item label="上传图片" :span="2">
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
import { computed, getCurrentInstance, onMounted, reactive, ref } from 'vue'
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

const { proxy } = getCurrentInstance()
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
  orderRef: '',
  resource: '',
  reportType: ''
})

const reportTypeOptions = [
  { label: '开工', value: 'start' },
  { label: '进度更新', value: 'progress' },
  { label: '完工', value: 'complete' },
  { label: '暂停', value: 'pause' }
]

const editableReportTypeOptions = reportTypeOptions.filter((item) => item.value !== 'pause')

const reportForm = reactive(createEmptyReportForm())

const reportRules = {
  reportType: [{ required: true, message: '报工类型不能为空', trigger: 'change' }],
  orderRef: [{ required: true, message: '生产订单不能为空', trigger: 'change' }]
}

function createEmptyReportForm() {
  return {
    reportType: 'complete',
    orderRef: '',
    resource: '',
    operator: userStore.nickName || userStore.name || '',
    planHours: undefined,
    actualHours: undefined,
    setupHours: undefined,
    progress: 100,
    delayStartTime: '',
    delayEndTime: '',
    qualityResult: '',
    partMarginActual: undefined,
    materialHardnessActual: undefined,
    imageUrls: '',
    estimatedCompletion: '',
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

function normalizeReportType(value) {
  const normalized = String(value ?? '').trim().toLowerCase()
  if (normalized === 'start') return 'start'
  if (normalized === 'progress') return 'progress'
  if (normalized === 'complete') return 'complete'
  if (normalized === 'pause') return 'pause'
  return 'progress'
}

function normalizeReport(row) {
  return {
    id: row.id,
    reportType: normalizeReportType(row.reportType ?? row.report_type),
    orderRef: row.orderRef ?? row.order_ref ?? '',
    resource: row.resource ?? '',
    operator: row.operator ?? '',
    planHours: row.planHours ?? row.plan_hours,
    actualHours: row.actualHours ?? row.actual_hours,
    setupHours: row.setupHours ?? row.setup_hours,
    progress: numberValue(row.progress, 0),
    deviation: row.deviation,
    delayStartTime: row.delayStartTime ?? row.delay_start_time,
    delayEndTime: row.delayEndTime ?? row.delay_end_time,
    qualityResult: row.qualityResult ?? row.quality_result ?? '',
    partMarginActual: row.partMarginActual ?? row.part_margin_actual,
    materialHardnessActual: row.materialHardnessActual ?? row.material_hardness_actual,
    imageUrls: row.imageUrls ?? row.image_urls ?? '',
    estimatedCompletion: row.estimatedCompletion ?? row.estimated_completion,
    remark: row.remark ?? '',
    reportTime: row.reportTime ?? row.report_time ?? row.createdAt ?? row.created_at
  }
}

function reportTypeLabel(type) {
  return reportTypeOptions.find((item) => item.value === normalizeReportType(type))?.label || '报工'
}

function reportTypeTagType(type) {
  return {
    start: 'primary',
    progress: 'warning',
    complete: 'success',
    pause: 'info'
  }[normalizeReportType(type)] || 'info'
}

function qualityLabel(value) {
  return {
    pass: '合格',
    fail: '不合格',
    rework: '返工'
  }[trimText(value)] || trimText(value)
}

function qualityTagType(value) {
  return {
    pass: 'success',
    fail: 'danger',
    rework: 'warning'
  }[trimText(value)] || 'info'
}

function formatHours(value) {
  return value == null || value === '' ? '-' : numberValue(value).toFixed(1)
}

function formatPercent(value) {
  return value == null || value === '' ? '-' : `${numberValue(value)}%`
}

function formatDeviation(value) {
  if (value == null || value === '') return '-'
  const normalized = Math.round(numberValue(value) * 10) / 10
  return `${normalized > 0 ? '+' : ''}${normalized}%`
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-' : '-'
}

function formatDetailNumber(value, precision = 1) {
  return value == null || value === '' ? '-' : numberValue(value).toFixed(precision)
}

function imageCountLabel(value) {
  if (!hasText(value)) return '-'
  return `${String(value).split(',').filter((item) => item.trim()).length}张`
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

const filteredReports = computed(() =>
  reportRows.value.filter((item) => {
    const orderMatched =
      !hasText(filters.orderRef) ||
      trimText(item.orderRef).toLowerCase().includes(trimText(filters.orderRef).toLowerCase())
    const resourceMatched =
      !hasText(filters.resource) ||
      trimText(item.resource).toLowerCase().includes(trimText(filters.resource).toLowerCase())
    const typeMatched = !hasText(filters.reportType) || item.reportType === filters.reportType
    return orderMatched && resourceMatched && typeMatched
  })
)

const todayReports = computed(() => reportRows.value.filter((item) => isToday(item.reportTime)))
const todayCount = computed(() => todayReports.value.length)
const todayCompleted = computed(() => todayReports.value.filter((item) => item.reportType === 'complete').length)
const todayHours = computed(() =>
  todayReports.value.reduce((sum, item) => sum + numberValue(item.actualHours), 0).toFixed(1)
)
const deviationReports = computed(() =>
  reportRows.value.filter((item) => item.deviation !== null && item.deviation !== undefined && item.deviation !== '')
)
const deviationRateNumeric = computed(() => {
  if (!deviationReports.value.length) return 0
  const average =
    deviationReports.value.reduce((sum, item) => sum + numberValue(item.deviation), 0) /
    deviationReports.value.length
  return Math.round(average * 10) / 10
})
const deviationRate = computed(() => `${deviationRateNumeric.value > 0 ? '+' : ''}${deviationRateNumeric.value}%`)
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
      label: `${item.reference} - ${item.operation || item.item || item.status || ''}`,
      planHours: item.planHours ?? item.plan_hours
    }))
  } finally {
    orderLoading.value = false
  }
}

async function loadData() {
  await Promise.all([loadReports(), loadOrderOptions('')])
}

function resetFilters() {
  filters.orderRef = ''
  filters.resource = ''
  filters.reportType = ''
}

function resetReportForm() {
  Object.assign(reportForm, createEmptyReportForm())
}

function handleOrderChange(value) {
  const matched = orderOptions.value.find((item) => item.value === value)
  reportForm.planHours = matched?.planHours ?? undefined
}

function syncReportTypeDefaults() {
  if (reportForm.reportType === 'complete') {
    reportForm.progress = 100
    reportForm.estimatedCompletion = ''
    return
  }
  if (reportForm.reportType === 'start') {
    reportForm.progress = 0
  }
  reportForm.qualityResult = ''
  reportForm.partMarginActual = undefined
  reportForm.materialHardnessActual = undefined
}

function openReportDialog() {
  resetReportForm()
  reportForm.orderRef = trimText(filters.orderRef)
  reportForm.resource = trimText(filters.resource)
  reportForm.operator = userStore.nickName || userStore.name || ''
  handleOrderChange(reportForm.orderRef)
  syncReportTypeDefaults()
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
      qualityResult: reportForm.reportType === 'complete' ? trimText(reportForm.qualityResult) || null : null,
      partMarginActual: reportForm.reportType === 'complete' ? reportForm.partMarginActual ?? null : null,
      materialHardnessActual:
        reportForm.reportType === 'complete' ? reportForm.materialHardnessActual ?? null : null,
      imageUrls: trimText(reportForm.imageUrls) || null,
      estimatedCompletion:
        reportForm.reportType === 'progress' ? trimText(reportForm.estimatedCompletion) || null : null,
      remark: trimText(reportForm.remark) || null
    })
    ElMessage.success('报工提交成功')
    dialogVisible.value = false
    await loadReports()
  } finally {
    saving.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(`确认删除报工记录 #${row.id} 吗？`, '提示', { type: 'warning' })
    await delProcedureWorkReport(row.id)
    ElMessage.success('删除成功')
    await loadReports()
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

.danger-text {
  color: #f5222d;
}

.success-text {
  color: #52c41a;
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

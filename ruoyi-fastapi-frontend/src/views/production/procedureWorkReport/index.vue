<template>
  <div class="app-container procedure-work-progress">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">工单进度报表</div>
          <div class="page-subtitle">按状态筛选工单，支持开始/派回/完成/质检/取消/暂停。</div>
        </div>
        <div class="toolbar-actions">
          <el-button :loading="loading" @click="loadOrders">刷新</el-button>
        </div>
      </div>

      <div class="status-tabs">
        <span
          v-for="tab in filterTabs"
          :key="tab.value"
          :class="['status-tab', { active: activeFilter === tab.value }]"
          @click="changeFilter(tab.value)"
        >
          {{ tab.label }}
        </span>
      </div>

      <el-form :model="queryParams" inline class="filter-form">
        <el-form-item label="关键字">
          <el-input
            v-model="queryParams.keyword"
            placeholder="工单/项目/模具/零件/工序/设备/人员/面别"
            clearable
            style="width: 320px"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleSearch">搜索</el-button>
          <el-button :disabled="loading" @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="content-card">
      <el-table v-loading="loading" :data="pagedRows" row-key="reference" class="progress-table">
        <el-table-column label="序号" width="60" align="center">
          <template #default="{ $index }">
            {{ (pagination.pageNum - 1) * pagination.pageSize + $index + 1 }}
          </template>
        </el-table-column>

        <el-table-column label="工单编号" min-width="170">
          <template #default="{ row }">
            <div class="ref-cell">
              <span class="ref-link">{{ row.gongdanId || row.reference || '-' }}</span>
            </div>
            <el-tag v-if="isOverdue(row)" type="danger" size="small">逾期</el-tag>
          </template>
        </el-table-column>

        <el-table-column key="projectCode" label="项目编号" prop="projectCode" min-width="120" show-overflow-tooltip />
        <el-table-column key="moldCode" label="模具编号" prop="moldCode" min-width="130" show-overflow-tooltip />
        <el-table-column key="partCode" label="零件编号" prop="partCode" min-width="170" show-overflow-tooltip />
        <el-table-column key="processName" label="工序" prop="processName" min-width="110" show-overflow-tooltip />
        <el-table-column key="faceDetail" label="面别明细" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">{{ row.faceDetail || '-' }}</template>
        </el-table-column>
        <el-table-column key="equipment" label="设备" min-width="120" show-overflow-tooltip>
          <template #default="{ row }">{{ formatEquipment(row) }}</template>
        </el-table-column>
        <el-table-column key="operator" label="对应人员" min-width="100" show-overflow-tooltip>
          <template #default="{ row }">{{ row.operator || '-' }}</template>
        </el-table-column>

        <el-table-column key="startTime" label="计划开始" min-width="160" align="center">
          <template #default="{ row }">{{ formatDateTime(row.startTime) }}</template>
        </el-table-column>
        <el-table-column key="endTime" label="计划结束" min-width="160" align="center">
          <template #default="{ row }">{{ formatDateTime(row.endTime) }}</template>
        </el-table-column>
        <el-table-column key="actualStart" label="实际开始时间" min-width="160" align="center">
          <template #default="{ row }">{{ formatDateTime(row.actualStart) }}</template>
        </el-table-column>
        <el-table-column key="actualEnd" label="实际结束时间" min-width="160" align="center">
          <template #default="{ row }">{{ formatDateTime(row.actualEnd) }}</template>
        </el-table-column>

        <el-table-column label="单位" prop="unit" width="70" align="center" />
        <el-table-column label="是否委外" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.isOutsourced ? 'warning' : 'info'">
              {{ row.isOutsourced ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(statusState(row))">
              {{ statusText(statusState(row)) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="计划数" width="90" align="center">
          <template #default="{ row }">{{ formatQuantity(row.quantity) }}</template>
        </el-table-column>

        <el-table-column label="操作" width="360" align="center" fixed="right">
          <template #default="{ row }">
            <el-space :size="2">
              <el-button
                link
                type="primary"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'start') || isActionLoading(row)"
                :loading="isActionLoading(row, 'start')"
                @click="runRowAction(row, 'start')"
              >
                开始
              </el-button>
              <el-button
                link
                type="primary"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'sendback') || isActionLoading(row)"
                :loading="isActionLoading(row, 'sendback')"
                @click="runRowAction(row, 'sendback')"
              >
                派回
              </el-button>
              <el-button
                link
                type="primary"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'complete') || isActionLoading(row)"
                :loading="isActionLoading(row, 'complete')"
                @click="runRowAction(row, 'complete')"
              >
                完成
              </el-button>
              <el-button
                link
                type="primary"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'cancel') || isActionLoading(row)"
                :loading="isActionLoading(row, 'cancel')"
                @click="runRowAction(row, 'cancel')"
              >
                取消
              </el-button>
              <el-button
                link
                type="primary"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'pause') || isActionLoading(row)"
                :loading="isActionLoading(row, 'pause')"
                @click="runRowAction(row, 'pause')"
              >
                暂停
              </el-button>
              <el-button
                link
                type="success"
                v-hasPermi="['production:procedureWorkReport:add']"
                :disabled="!canRowAction(row, 'quality') || isActionLoading(row)"
                :loading="isActionLoading(row, 'quality')"
                @click="openQualityDialog(row)"
              >
                质检
              </el-button>
            </el-space>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          background
          layout="total, sizes, prev, pager, next, jumper"
          :total="filteredRows.length"
          :page-sizes="[20, 50, 100]"
          :current-page="pagination.pageNum"
          :page-size="pagination.pageSize"
          @size-change="handlePageSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="qualityDialogOpen" title="工序质检" width="520px" append-to-body>
      <el-form ref="qualityFormRef" :model="qualityForm" :rules="qualityRules" label-width="96px">
        <el-form-item label="工序">
          <el-input :model-value="qualityForm.processName" disabled />
        </el-form-item>
        <el-form-item label="面别">
          <el-input :model-value="qualityForm.faceDetail || '-'" disabled />
        </el-form-item>
        <el-form-item label="质检结果" prop="qualityResult">
          <el-radio-group v-model="qualityForm.qualityResult" @change="handleQualityResultChange">
            <el-radio-button label="pass">合格</el-radio-button>
            <el-radio-button label="fail">不合格</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="qualityForm.qualityResult === 'fail'" label="处置" prop="qualityDisposition">
          <el-radio-group v-model="qualityForm.qualityDisposition">
            <el-radio-button label="scrap">零件报废</el-radio-button>
            <el-radio-button label="rework">零件返修</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="qualityForm.qualityResult === 'fail'" label="原因" prop="qualityReason" required>
          <el-input v-model="qualityForm.qualityReason" type="textarea" :rows="3" maxlength="500" show-word-limit />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="qualityForm.remark" type="textarea" :rows="2" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="qualityDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="isActionLoading(qualityForm, 'quality')" @click="submitQualityDialog">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProcedureWorkReport">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import {
  listDashboardOrders,
  runDashboardOrderAction
} from '@/api/production/procedureWorkReport'

const ACTION_LABEL_MAP = {
  start: '开始',
  sendback: '派回',
  complete: '完成',
  quality: '质检',
  cancel: '取消',
  pause: '暂停'
}

const loading = ref(false)
const orderRows = ref([])
const activeFilter = ref('all')
const actionLoading = ref({})
const qualityDialogOpen = ref(false)
const qualityFormRef = ref()
const qualityRow = ref(null)

const queryParams = reactive({
  keyword: ''
})

function showVirtualSyncMessages(data) {
  const syncMessages = Array.isArray(data?.syncMessages) ? data.syncMessages : []
  syncMessages.filter(Boolean).forEach((item) => {
    ElMessage.success(item)
  })
}

const qualityForm = reactive({
  reference: '',
  processName: '',
  faceDetail: '',
  qualityResult: 'pass',
  qualityDisposition: '',
  qualityReason: '',
  remark: ''
})

const qualityRules = {
  qualityResult: [{ required: true, message: '请选择质检结果', trigger: 'change' }],
  qualityDisposition: [
    {
      validator: (rule, value, callback) => {
        if (qualityForm.qualityResult === 'fail' && !value) {
          callback(new Error('请选择不合格处置方式'))
          return
        }
        callback()
      },
      trigger: 'change'
    }
  ],
  qualityReason: [
    {
      validator: (rule, value, callback) => {
        if (qualityForm.qualityResult === 'fail' && !normalizeText(value)) {
          callback(new Error('请输入不合格原因'))
          return
        }
        callback()
      },
      trigger: ['blur', 'change']
    }
  ]
}

const pagination = reactive({
  pageNum: 1,
  pageSize: 20
})

const filterTabs = [
  { label: '全部', value: 'all' },
  { label: '未开始', value: 'not_started' },
  { label: '执行中', value: 'running' },
  { label: '3天内到期', value: 'due_3d' },
  { label: '超期未完工', value: 'overdue' },
  { label: '本月超期完成', value: 'month_overdue_done' },
  { label: '今日完成', value: 'today_done' },
  { label: '本月完成', value: 'month_done' }
]

function normalizeText(value) {
  return String(value ?? '').trim()
}

function normalizeProcessName(value) {
  return normalizeText(value).replace(/-U[0-9A-Fa-f]{8}$/, '')
}

function normalizeNumber(value, fallback = 0) {
  const numericValue = Number(value)
  return Number.isFinite(numericValue) ? numericValue : fallback
}

function clampProgress(value, min = 0, max = 100) {
  return Math.max(min, Math.min(max, normalizeNumber(value, 0)))
}

function normalizeStatus(value) {
  return normalizeText(value).toLowerCase()
}

function safeJsonParse(value) {
  if (typeof value !== 'string') return null
  try {
    return JSON.parse(value)
  } catch {
    return null
  }
}

function resolveFaceDetail(row = {}) {
  const candidates = [
    row.faceDetail,
    row.face_detail,
    row.face,
    row.faceName,
    row.face_name,
    row.faceCode,
    row.face_code,
    row.surface,
    row.surfaceName,
    row.surface_name,
    row.faceDetailName,
    row.face_detail_name
  ]
  const direct = candidates.map((item) => normalizeText(item)).find(Boolean)
  if (direct) return direct

  const planObject =
    row.plan && typeof row.plan === 'object'
      ? row.plan
      : safeJsonParse(row.plan) || safeJsonParse(row.plan_json) || safeJsonParse(row.planJson)
  if (planObject && typeof planObject === 'object') {
    const faceCode = normalizeText(planObject.face_code ?? planObject.faceCode)
    const faceName = normalizeText(planObject.face_name ?? planObject.faceName)
    const merged = [faceCode, faceName].filter(Boolean).join(' ').trim()
    if (merged) return merged
  }
  return ''
}

function statusFromLatestReportType(reportType) {
  const normalized = normalizeStatus(reportType)
  return (
    {
      start: 'running',
      progress: 'running',
      pause: 'paused',
      complete: 'pending_quality',
      quality: 'completed',
      sendback: 'sendback',
      cancel: 'canceled',
      canceled: 'canceled',
      outsource: 'outsourced',
      outsourced: 'outsourced'
    }[normalized] || ''
  )
}

function normalizeOrderRow(row = {}) {
  const latestReportType = normalizeStatus(row.latestReportType ?? row.latest_report_type)
  return {
    reference: normalizeText(row.reference ?? row.action_reference),
    gongdanId: normalizeText(row.workOrderNo ?? row.work_order_no ?? row.gongdanId ?? row.gongdan_id),
    projectCode: normalizeText(row.projectCode ?? row.project_code),
    moldCode: normalizeText(row.moldCode ?? row.mold_code),
    partCode: normalizeText(row.partCode ?? row.part_code),
    processName: normalizeProcessName(row.processName ?? row.process_name ?? row.process_label),
    faceDetail: resolveFaceDetail(row),
    unit: normalizeText(row.unit) || '件',
    scheduledResource: normalizeText(row.scheduledResource ?? row.scheduled_resource),
    resourceName: normalizeText(row.resourceName ?? row.resource_name),
    operator: normalizeText(row.operator ?? row.operatorName ?? row.operator_name),
    operationplanStatus: normalizeStatus(row.operationplanStatus ?? row.operationplan_status ?? row.db_status),
    operationStatus:
      normalizeStatus(row.operationStatus ?? row.operation_status ?? row.business_status ?? row.status) ||
      statusFromLatestReportType(latestReportType),
    latestReportType,
    progress: clampProgress(row.progress, 0, 100),
    quantity: normalizeNumber(row.quantity, 0),
    quantityCompleted: normalizeNumber(row.quantityCompleted ?? row.quantity_completed, 0),
    startTime: row.startTime ?? row.start_time ?? row.startdate ?? null,
    endTime: row.endTime ?? row.end_time ?? row.enddate ?? null,
    actualStart: row.actualStart ?? row.actual_start ?? null,
    actualEnd: row.actualEnd ?? row.actual_end ?? null,
    isOutsourced:
      Boolean(row.isOutsourced ?? row.is_outsourced) || ['outsource', 'outsourced'].includes(latestReportType),
    outsourceId: normalizeText(row.outsourceId ?? row.outsource_id)
  }
}

function formatDateTime(value) {
  if (!value) return '-'
  return parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-'
}

function formatQuantity(value) {
  return Number.isFinite(Number(value)) ? Number(value) : '-'
}

function formatEquipment(row = {}) {
  const resourceCode = normalizeText(row.scheduledResource)
  return resourceCode || '-'
}

function toDate(value) {
  if (!value) return null
  const dateValue = new Date(value)
  return Number.isNaN(dateValue.getTime()) ? null : dateValue
}

function isSameDay(left, right) {
  return (
    left.getFullYear() === right.getFullYear() &&
    left.getMonth() === right.getMonth() &&
    left.getDate() === right.getDate()
  )
}

function isSameMonth(left, right) {
  return left.getFullYear() === right.getFullYear() && left.getMonth() === right.getMonth()
}

function statusState(row) {
  if (row.isOutsourced) return 'outsourced'
  if (row.operationStatus) return row.operationStatus

  const operationplanStatusMap = {
    proposed: 'pending',
    approved: 'scheduled',
    confirmed: 'running',
    completed: 'completed',
    closed: 'closed'
  }
  return operationplanStatusMap[row.operationplanStatus] || 'pending'
}

function isCompletedStatus(status) {
  return ['completed', 'closed'].includes(status)
}

function statusText(status) {
  return (
    {
      outsourced: '委外',
      pending: '待排',
      scheduled: '已排未开工',
      approved: '已批准',
      running: '执行中',
      paused: '暂停中',
      pending_quality: '待质检',
      sendback: '已派回',
      completed: '已完成',
      canceled: '已取消',
      closed: '已关闭'
    }[status] || '待排'
  )
}

function statusTagType(status) {
  return (
    {
      outsourced: 'warning',
      pending: 'info',
      scheduled: 'primary',
      approved: 'warning',
      running: 'success',
      paused: 'warning',
      pending_quality: 'warning',
      sendback: 'warning',
      completed: 'success',
      canceled: 'danger',
      closed: 'info'
    }[status] || 'info'
  )
}

function isOverdue(row) {
  const endDate = toDate(row.endTime)
  if (!endDate) return false
  return !isCompletedStatus(statusState(row)) && endDate.getTime() < Date.now()
}

function canRowAction(row, actionType) {
  const dbStatus = normalizeStatus(row.operationplanStatus)
  const businessStatus = normalizeStatus(row.operationStatus || row.status)
  if (row.isOutsourced) return false
  if (actionType === 'start') {
    return ['proposed', 'approved'].includes(dbStatus) || ['paused', 'sendback', 'canceled'].includes(businessStatus)
  }
  if (actionType === 'sendback') {
    return ['approved', 'confirmed'].includes(dbStatus) || ['running', 'paused'].includes(businessStatus)
  }
  if (actionType === 'complete') {
    return ['approved', 'confirmed'].includes(dbStatus) || ['running', 'paused'].includes(businessStatus)
  }
  if (actionType === 'quality') {
    if (row.latestReportType === 'quality' || businessStatus === 'completed') return false
    return (
      ['completed', 'closed'].includes(dbStatus) ||
      ['pending_quality', 'closed'].includes(businessStatus) ||
      Boolean(row.actualEnd) ||
      (Number(row.quantity || 0) > 0 && Number(row.quantityCompleted || 0) >= Number(row.quantity || 0))
    )
  }
  if (actionType === 'cancel') {
    return (
      ['proposed', 'approved', 'confirmed'].includes(dbStatus) ||
      ['running', 'paused', 'sendback'].includes(businessStatus)
    )
  }
  if (actionType === 'pause') {
    return businessStatus === 'running'
  }
  return false
}

function isActionLoading(row, actionType = null) {
  const currentAction = actionLoading.value[row.reference]
  return actionType ? currentAction === actionType : Boolean(currentAction)
}

function setActionLoading(reference, actionType) {
  actionLoading.value = {
    ...actionLoading.value,
    [reference]: actionType
  }
}

function clearActionLoading(reference) {
  const nextLoading = { ...actionLoading.value }
  delete nextLoading[reference]
  actionLoading.value = nextLoading
}

function buildActionPayload(row, actionType) {
  const dashboardAction = {
    start: 'start',
    sendback: 'sendback',
    complete: 'finish',
    quality: 'quality',
    cancel: 'cancel',
    pause: 'pause'
  }[actionType]
  return {
    reference: row.reference,
    action: dashboardAction,
    qualityResult: actionType === 'quality' ? qualityForm.qualityResult : undefined,
    qualityDisposition: actionType === 'quality' ? qualityForm.qualityDisposition || undefined : undefined,
    qualityReason: actionType === 'quality' ? qualityForm.qualityReason || undefined : undefined,
    remark: actionType === 'quality' ? qualityForm.remark || undefined : undefined
  }
}

function handleQualityResultChange(value) {
  if (value === 'pass') {
    qualityForm.qualityDisposition = ''
    qualityForm.qualityReason = ''
  } else if (!qualityForm.qualityDisposition) {
    qualityForm.qualityDisposition = 'scrap'
  }
  qualityFormRef.value?.clearValidate?.()
}

function openQualityDialog(row) {
  if (!row?.reference || !canRowAction(row, 'quality') || isActionLoading(row)) {
    return
  }
  qualityForm.reference = row.reference
  qualityForm.processName = row.processName || ''
  qualityForm.faceDetail = row.faceDetail || ''
  qualityForm.qualityResult = 'pass'
  qualityForm.qualityDisposition = ''
  qualityForm.qualityReason = ''
  qualityForm.remark = ''
  qualityRow.value = row
  qualityDialogOpen.value = true
}

async function submitQualityDialog() {
  const valid = await qualityFormRef.value?.validate?.().catch(() => false)
  if (!valid) return
  await runRowAction(qualityRow.value || { ...qualityForm }, 'quality')
  qualityDialogOpen.value = false
}

async function runRowAction(row, actionType) {
  if (!row?.reference || !canRowAction(row, actionType) || isActionLoading(row)) {
    return
  }

  setActionLoading(row.reference, actionType)
  try {
    const payload = buildActionPayload(row, actionType)
    const { data } = await runDashboardOrderAction(payload)
    ElMessage.success(`${ACTION_LABEL_MAP[actionType] || '操作'}成功`)
    showVirtualSyncMessages(data)
    await loadOrders()
  } catch (error) {
    ElMessage.error(error?.message || `${ACTION_LABEL_MAP[actionType] || '操作'}失败`)
  } finally {
    clearActionLoading(row.reference)
  }
}

const filteredRows = computed(() => {
  const now = new Date()
  const threeDaysLater = new Date(now.getTime() + 3 * 24 * 60 * 60 * 1000)
  const keyword = normalizeText(queryParams.keyword).toLowerCase()

  return orderRows.value.filter((item) => {
    const state = statusState(item)
    const endDate = toDate(item.endTime)
    const actualEnd = toDate(item.actualEnd)
    const completed = isCompletedStatus(state)

    if (keyword) {
      const haystack = [
        item.reference,
        item.gongdanId,
        item.projectCode,
        item.moldCode,
        item.partCode,
        item.processName,
        item.faceDetail,
        item.scheduledResource,
        item.resourceName,
        item.operator
      ]
      const matched = haystack.some((value) => normalizeText(value).toLowerCase().includes(keyword))
      if (!matched) return false
    }

    switch (activeFilter.value) {
      case 'not_started':
        return ['pending', 'scheduled', 'approved', 'canceled', 'sendback'].includes(state)
      case 'running':
        return ['running', 'paused'].includes(state)
      case 'due_3d':
        return Boolean(!completed && endDate && endDate >= now && endDate <= threeDaysLater)
      case 'overdue':
        return Boolean(!completed && endDate && endDate < now)
      case 'month_overdue_done':
        return Boolean(completed && endDate && actualEnd && actualEnd > endDate && isSameMonth(actualEnd, now))
      case 'today_done':
        return Boolean(completed && actualEnd && isSameDay(actualEnd, now))
      case 'month_done':
        return Boolean(completed && actualEnd && isSameMonth(actualEnd, now))
      default:
        return true
    }
  })
})

const pagedRows = computed(() => {
  const start = (pagination.pageNum - 1) * pagination.pageSize
  const end = start + pagination.pageSize
  return filteredRows.value.slice(start, end)
})

watch(filteredRows, (rows) => {
  const maxPage = Math.max(1, Math.ceil(rows.length / pagination.pageSize))
  if (pagination.pageNum > maxPage) {
    pagination.pageNum = maxPage
  }
})

function changeFilter(filterValue) {
  if (activeFilter.value === filterValue) return
  activeFilter.value = filterValue
  pagination.pageNum = 1
}

function handlePageSizeChange(size) {
  pagination.pageSize = size
  pagination.pageNum = 1
}

function handleCurrentChange(page) {
  pagination.pageNum = page
}

async function loadOrders() {
  if (loading.value) return
  loading.value = true
  try {
    const response = await listDashboardOrders({
      filter: 'all',
      page: 1,
      page_size: 1000
    })
    orderRows.value = (response.rows || []).map((item) => normalizeOrderRow(item))
  } catch (error) {
    orderRows.value = []
    ElMessage.error(error?.message || '工单进度加载失败')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pagination.pageNum = 1
  loadOrders()
}

function handleReset() {
  queryParams.keyword = ''
  pagination.pageNum = 1
  loadOrders()
}

onMounted(() => {
  loadOrders()
})
</script>

<style scoped>
.procedure-work-progress {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.toolbar-card,
.content-card {
  border-radius: 10px;
}

.toolbar-card :deep(.el-card__body) {
  padding: 10px 18px 8px;
}

.content-card :deep(.el-card__body) {
  padding: 10px 18px 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.page-subtitle {
  margin-top: 3px;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-tabs {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.status-tab {
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  background: var(--el-fill-color-light);
  cursor: pointer;
  user-select: none;
}

.status-tab.active {
  color: #fff;
  background: var(--el-color-primary);
}

.filter-form {
  margin-top: 8px;
  margin-bottom: 0;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 0;
}

.progress-table {
  width: 100%;
}

.ref-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.ref-link {
  color: var(--el-color-primary);
  font-weight: 600;
}

.pagination-wrap {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}
</style>

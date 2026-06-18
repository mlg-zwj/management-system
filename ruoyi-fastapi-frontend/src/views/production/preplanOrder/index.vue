<template>
  <div class="app-container preplan-order-page">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">预排产工单</div>
          <div class="page-subtitle">用于未齐套但已具备工艺基础的零件提前测算排产，不进入正式生产执行链路。</div>
        </div>
        <div class="toolbar-actions">
          <el-button type="primary" icon="Plus" @click="openCreateDialog" v-hasPermi="['production:preplanOrder:add']">
            新建预排产
          </el-button>
          <el-button icon="Refresh" :loading="loading" @click="getList">刷新</el-button>
        </div>
      </div>

      <el-form :model="queryParams" ref="queryRef" inline class="filter-form">
        <el-form-item label="任务号" prop="preplanNo">
          <el-input v-model="queryParams.preplanNo" placeholder="预排产任务号" clearable style="width: 180px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="项目" prop="projectNo">
          <el-input v-model="queryParams.projectNo" placeholder="项目编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="模具" prop="moldNo">
          <el-input v-model="queryParams.moldNo" placeholder="模具编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="零件编号" prop="partNo">
          <el-input v-model="queryParams.partNo" placeholder="零件编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="零件名称" prop="partName">
          <el-input v-model="queryParams.partName" placeholder="零件名称" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="物料" prop="materialStatus">
          <el-select v-model="queryParams.materialStatus" clearable placeholder="物料状态" style="width: 140px" @change="handleQuery">
            <el-option v-for="item in materialStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" :loading="loading" @click="handleQuery">搜索</el-button>
          <el-button icon="Refresh" :disabled="loading" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col v-for="item in statCards" :key="item.key" :xs="12" :sm="6">
        <div class="stat-card">
          <span class="stat-label">{{ item.label }}</span>
          <strong :class="['stat-value', item.tone]">{{ item.value }}</strong>
          <span class="stat-foot">{{ item.foot }}</span>
        </div>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <div class="table-actions">
        <el-button
          type="danger"
          icon="Delete"
          :disabled="!discardableSelectedRows.length"
          :loading="batchDiscardLoading"
          @click="handleBatchDiscard"
          v-hasPermi="['production:preplanOrder:discard']"
        >
          批量废弃
        </el-button>
        <span v-if="selectedPreplanRows.length" class="table-actions__summary">
          已选择 {{ selectedPreplanRows.length }} 条
        </span>
      </div>
      <el-table
        v-loading="loading"
        :data="preplanOrderList"
        row-key="id"
        class="preplan-table"
        @selection-change="handlePreplanSelectionChange"
      >
        <el-table-column type="selection" width="48" align="center" :selectable="preplanRowSelectable" />
        <el-table-column label="任务号" prop="preplanNo" min-width="145" show-overflow-tooltip />
        <el-table-column label="项目编号" prop="projectNo" min-width="105" show-overflow-tooltip />
        <el-table-column label="模具编号" prop="moldNo" min-width="125" show-overflow-tooltip />
        <el-table-column label="零件编号" prop="partNo" min-width="110" show-overflow-tooltip />
        <el-table-column label="零件名称" prop="partName" min-width="115" show-overflow-tooltip />
        <el-table-column label="数量" prop="quantity" width="60" align="center">
          <template #default="{ row }">{{ formatQuantity(row.quantity) }}</template>
        </el-table-column>
        <el-table-column label="计划交期" min-width="110" align="center" show-overflow-tooltip>
          <template #default="{ row }">{{ formatDateTime(row.plannedDueTime) }}</template>
        </el-table-column>
        <el-table-column label="物料状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="materialStatusTag(row.materialStatus)">{{ materialStatusText(row.materialStatus) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预计到料" min-width="110" align="center" show-overflow-tooltip>
          <template #default="{ row }">{{ formatDateTime(row.materialEta) }}</template>
        </el-table-column>
        <el-table-column label="转正式工单" min-width="115" show-overflow-tooltip>
          <template #default="{ row }">{{ row.convertedWorkOrderNo || '-' }}</template>
        </el-table-column>
        <el-table-column label="创建时间" min-width="155" align="center" class-name="datetime-cell" show-overflow-tooltip>
          <template #default="{ row }">{{ formatDateTime(row.createdAt) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="enterPreplan(row)">进入预排产</el-button>
            <el-button
              link
              type="danger"
              :loading="isRowActionLoading(row, 'discard')"
              :disabled="isDiscarded(row)"
              @click="handleDiscard(row)"
              v-hasPermi="['production:preplanOrder:discard']"
            >
              废弃
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-show="total > 0"
        :total="total"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="getList"
      />
    </el-card>

    <el-dialog
      v-model="createOpen"
      title="新建预排产工单"
      width="calc(100vw - 96px)"
      top="4vh"
      append-to-body
      class="preplan-create-dialog"
      @closed="handleCreateClosed"
    >
      <div class="candidate-toolbar">
        <el-form :model="candidateQuery" inline>
          <el-form-item label="关键字">
            <el-input v-model="candidateQuery.keyword" placeholder="项目/模具/零件" clearable style="width: 220px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="模具">
            <el-input v-model="candidateQuery.moldNo" placeholder="模具编号" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="零件编号">
            <el-input v-model="candidateQuery.partNo" placeholder="零件编号" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="零件名称">
            <el-input v-model="candidateQuery.partName" placeholder="零件名称" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" :loading="candidateLoading" @click="getCandidateList">查询候选</el-button>
          </el-form-item>
          <el-form-item>
            <el-checkbox v-model="showUnavailableCandidates">显示不可下达</el-checkbox>
          </el-form-item>
        </el-form>
        <el-form :model="generateForm" inline>
          <el-form-item label="目标交期">
            <el-date-picker
              v-model="generateForm.plannedDueTime"
              type="datetime"
              value-format="YYYY-MM-DD HH:mm:ss"
              placeholder="可选"
              style="width: 190px"
            />
          </el-form-item>
          <el-form-item label="预计到料">
            <el-date-picker
              v-model="generateForm.materialEta"
              type="datetime"
              value-format="YYYY-MM-DD HH:mm:ss"
              placeholder="可选"
              style="width: 190px"
            />
          </el-form-item>
        </el-form>
      </div>

      <el-alert
        class="candidate-alert"
        type="info"
        :closable="false"
        :title="`候选池 ${candidateList.length} 条，可下达 ${selectableCandidateCount} 条，不可下达 ${unavailableCandidateCount} 条，已选择 ${selectedCandidateRows.length} 个`"
      />

      <el-table
        ref="candidateTableRef"
        v-loading="candidateLoading"
        :data="displayedCandidateList"
        row-key="rowKey"
        border
        class="candidate-table"
        @selection-change="handleCandidateSelectionChange"
      >
        <el-table-column type="selection" width="52" align="center" :selectable="candidateSelectable" />
        <el-table-column label="项目编号" prop="projectNo" width="110" show-overflow-tooltip />
        <el-table-column label="模具编号" prop="moldNo" width="130" show-overflow-tooltip />
        <el-table-column label="零件编号" prop="partNo" width="120" show-overflow-tooltip />
        <el-table-column label="零件名称" prop="partName" width="120" show-overflow-tooltip />
        <el-table-column label="数量" prop="quantity" width="70" align="center">
          <template #default="{ row }">{{ formatQuantity(row.quantity) }}</template>
        </el-table-column>
        <el-table-column label="工艺路线" prop="processRouteText" min-width="260" show-overflow-tooltip />
        <el-table-column label="物料状态" width="96" align="center">
          <template #default="{ row }">
            <el-tag :type="materialStatusTag(row.materialStatus)">{{ materialStatusText(row.materialStatus) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="可下达" width="108" align="center">
          <template #default="{ row }">
            <el-tag :type="row.selectable ? 'success' : 'warning'">{{ row.selectable ? '可下达' : '不可下达' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="showUnavailableCandidates" label="说明" prop="blockReason" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">{{ row.blockReason || row.existingPreplanNo || '-' }}</template>
        </el-table-column>
      </el-table>

      <el-form :model="generateForm" class="remark-form">
        <el-form-item label="备注">
          <el-input v-model="generateForm.remark" type="textarea" :rows="2" maxlength="300" show-word-limit />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="generateLoading" :disabled="selectedCandidateRows.length === 0" @click="submitGenerate">
            生成并推送排产
          </el-button>
          <el-button @click="createOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PreplanOrder">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import {
  discardPreplanOrder,
  generatePreplanOrder,
  listPreplanOrder,
  listPreplanOrderCandidates
} from '@/api/production/preplanOrder'

const router = useRouter()

const loading = ref(false)
const candidateLoading = ref(false)
const generateLoading = ref(false)
const batchDiscardLoading = ref(false)
const createOpen = ref(false)
const total = ref(0)
const preplanOrderList = ref([])
const candidateList = ref([])
const selectedPreplanRows = ref([])
const selectedCandidateRows = ref([])
const showUnavailableCandidates = ref(false)
const rowActionLoading = ref({})
const queryRef = ref()
const candidateTableRef = ref()

const queryParams = reactive({
  pageNum: 1,
  pageSize: 10,
  preplanNo: undefined,
  projectNo: undefined,
  moldNo: undefined,
  partNo: undefined,
  partName: undefined,
  materialStatus: undefined
})

const candidateQuery = reactive({
  keyword: undefined,
  moldNo: undefined,
  partNo: undefined,
  partName: undefined
})

const generateForm = reactive({
  plannedDueTime: undefined,
  materialEta: undefined,
  remark: undefined
})

const materialStatusOptions = [
  { value: 'pending_material', label: '待到料' },
  { value: 'pending', label: '待到料' },
  { value: 'partial', label: '部分到料' },
  { value: 'arrived', label: '已到料' },
  { value: 'delayed', label: '延期' }
]

const statCards = computed(() => {
  const rows = preplanOrderList.value
  const pendingMaterial = rows.filter((item) => ['pending_material', 'pending'].includes(normalizedStatus(item.materialStatus))).length
  const partialMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'partial').length
  const arrivedMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'arrived').length
  const delayedMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'delayed').length
  return [
    { key: 'total', label: '当前页任务', value: rows.length, foot: `列表总数 ${total.value}`, tone: 'primary' },
    { key: 'pending', label: '待到料', value: pendingMaterial, foot: '默认预排产物料状态', tone: 'warning' },
    { key: 'partial', label: '部分到料', value: partialMaterial, foot: '需要继续跟踪到料', tone: 'primary' },
    { key: 'arrived', label: '已到料/延期', value: arrivedMaterial, foot: `延期 ${delayedMaterial}`, tone: delayedMaterial ? 'danger' : 'success' }
  ]
})

const displayedCandidateList = computed(() => {
  if (showUnavailableCandidates.value) return candidateList.value
  return candidateList.value.filter((item) => candidateSelectable(item))
})

const selectableCandidateCount = computed(() => candidateList.value.filter((item) => candidateSelectable(item)).length)

const unavailableCandidateCount = computed(() => candidateList.value.length - selectableCandidateCount.value)

const discardableSelectedRows = computed(() => selectedPreplanRows.value.filter((item) => preplanRowSelectable(item)))

function rowsOf(response) {
  const data = response?.data
  if (Array.isArray(response?.rows)) return response.rows
  if (Array.isArray(data?.rows)) return data.rows
  if (Array.isArray(data?.list)) return data.list
  if (Array.isArray(data)) return data
  return []
}

function totalOf(response, rows = []) {
  return Number(response?.total ?? response?.data?.total ?? response?.data?.count ?? rows.length)
}

function pick(row, ...keys) {
  for (const key of keys) {
    if (row?.[key] !== undefined && row?.[key] !== null) {
      return row[key]
    }
  }
  return undefined
}

function normalizePreplanOrder(row = {}) {
  return {
    ...row,
    id: pick(row, 'id', 'preplanOrderId', 'preplan_order_id'),
    preplanNo: pick(row, 'preplanNo', 'preplan_no', 'orderNo', 'order_no'),
    projectNo: pick(row, 'projectNo', 'project_no', 'projectCode', 'project_code'),
    moldNo: pick(row, 'moldNo', 'mold_no', 'moldCode', 'mold_code'),
    partNo: pick(row, 'partNo', 'part_no', 'partCode', 'part_code'),
    partName: pick(row, 'partName', 'part_name', 'name'),
    partId: pick(row, 'partId', 'part_id'),
    quantity: pick(row, 'quantity', 'planQuantity', 'plan_quantity', 'partQuantity', 'part_quantity'),
    processName: pick(row, 'processName', 'process_name', 'routeName', 'route_name'),
    processRouteText: pick(row, 'processRouteText', 'process_route_text', 'routeText', 'route_text'),
    plannedDueTime: pick(row, 'plannedDueTime', 'planned_due_time', 'dueTime', 'due_time', 'due'),
    materialStatus: pick(row, 'materialStatus', 'material_status'),
    status: pick(row, 'status', 'preplanStatus', 'preplan_status'),
    materialEta: pick(row, 'materialEta', 'material_eta', 'expectedArrivalTime', 'expected_arrival_time'),
    remoteDemandName: pick(row, 'remoteDemandName', 'remote_demand_name', 'demandName', 'demand_name'),
    remoteSyncStatus: pick(row, 'remoteSyncStatus', 'remote_sync_status', 'syncStatus', 'sync_status'),
    remoteSyncMessage: pick(row, 'remoteSyncMessage', 'remote_sync_message', 'syncMessage', 'sync_message'),
    convertedWorkOrderNo: pick(row, 'convertedWorkOrderNo', 'converted_work_order_no'),
    createdAt: pick(row, 'createdAt', 'created_at', 'createTime', 'create_time'),
    discardedAt: pick(row, 'discardedAt', 'discarded_at')
  }
}

function normalizeCandidate(row = {}, index = 0) {
  const normalized = normalizePreplanOrder(row)
  const partId = pick(row, 'partId', 'part_id', 'id')
  const selectableValue = pick(row, 'selectable', 'canGenerate', 'can_generate', 'available')
  const blockReason = pick(row, 'blockReason', 'block_reason', 'reason', 'message')
  return {
    ...normalized,
    processRouteText: pick(row, 'processRouteText', 'process_route_text', 'routeText', 'route_text') || normalized.processName,
    rowKey: String(pick(row, 'rowKey', 'row_key', 'id', 'partId', 'part_id') ?? index),
    partId,
    selectable: selectableValue === undefined ? !blockReason : Boolean(selectableValue),
    blockReason,
    formalWorkOrderCount: pick(row, 'formalWorkOrderCount', 'formal_work_order_count') || 0,
    existingPreplanNo: pick(row, 'existingPreplanNo', 'existing_preplan_no')
  }
}

async function getList() {
  loading.value = true
  try {
    const response = await listPreplanOrder({ ...queryParams })
    const rows = rowsOf(response).map((item) => normalizePreplanOrder(item))
    preplanOrderList.value = rows
    total.value = totalOf(response, rows)
  } finally {
    loading.value = false
  }
}

function handleQuery() {
  queryParams.pageNum = 1
  getList()
}

function resetQuery() {
  queryRef.value?.resetFields()
  handleQuery()
}

function openCreateDialog() {
  createOpen.value = true
  selectedCandidateRows.value = []
  getCandidateList()
}

function handleCreateClosed() {
  selectedCandidateRows.value = []
  candidateTableRef.value?.clearSelection?.()
}

async function getCandidateList() {
  candidateLoading.value = true
  try {
    const response = await listPreplanOrderCandidates({ ...candidateQuery })
    candidateList.value = rowsOf(response).map((item, index) => normalizeCandidate(item, index))
  } finally {
    candidateLoading.value = false
  }
}

function candidateSelectable(row) {
  return Boolean(row?.selectable && row?.partId)
}

function handleCandidateSelectionChange(selection) {
  selectedCandidateRows.value = selection.filter((item) => candidateSelectable(item))
}

function handlePreplanSelectionChange(selection) {
  selectedPreplanRows.value = selection || []
}

function preplanRowSelectable(row) {
  return Boolean(row?.id && !isDiscarded(row))
}

async function submitGenerate() {
  const partIds = [...new Set(selectedCandidateRows.value.map((item) => Number(item.partId)).filter((item) => Number.isInteger(item) && item > 0))]
  if (!partIds.length) {
    ElMessage.warning('请选择可下达的候选零件')
    return
  }
  generateLoading.value = true
  try {
    const response = await generatePreplanOrder({
      partIds,
      targets: selectedCandidateRows.value.map((item) => ({ targetType: 'part', partId: item.partId })),
      candidateQuery: { ...candidateQuery },
      plannedDueTime: generateForm.plannedDueTime,
      materialEta: generateForm.materialEta,
      remark: generateForm.remark,
      autoSync: true
    })
    const result = response?.data || {}
    const count = Number(result.generatedPreplanOrderCount ?? result.generatedCount ?? result.count ?? partIds.length)
    const syncResult = result.remoteSync || {}
    if (syncResult.success === false) {
      ElMessage.warning(`预排产工单已生成 ${count} 条，但推送排产失败，请检查排产桥接配置`)
    } else {
      ElMessage.success(`预排产工单已生成并推送排产，共 ${count} 条`)
    }
    createOpen.value = false
    getList()
  } finally {
    generateLoading.value = false
  }
}

async function handleDiscard(row) {
  if (!row?.id) return
  try {
    await ElMessageBox.confirm(`确认废弃预排产工单 ${row.preplanNo || row.id}？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  removePreplanRows([row])
  await runRowAction(row, 'discard', async () => {
    try {
      await discardPreplanOrder(row.id)
      ElMessage.success('预排产工单已废弃')
    } catch (error) {
      getList()
      throw error
    }
  })
}

async function handleBatchDiscard() {
  const rows = discardableSelectedRows.value
  if (!rows.length) {
    ElMessage.warning('请选择需要废弃的预排产工单')
    return
  }
  try {
    await ElMessageBox.confirm(`确认批量废弃选中的 ${rows.length} 张预排产工单？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  removePreplanRows(rows)
  batchDiscardLoading.value = true
  try {
    const results = await Promise.allSettled(rows.map((row) => discardPreplanOrder(row.id)))
    const failedCount = results.filter((item) => item.status === 'rejected').length
    const successCount = results.length - failedCount
    if (failedCount) {
      ElMessage.warning(`批量废弃完成：成功 ${successCount} 条，失败 ${failedCount} 条`)
    } else {
      ElMessage.success(`已废弃 ${successCount} 张预排产工单`)
    }
    selectedPreplanRows.value = []
    if (failedCount) {
      getList()
    }
  } finally {
    batchDiscardLoading.value = false
  }
}

function removePreplanRows(rows) {
  const ids = new Set(rows.map((row) => row?.id).filter(Boolean))
  if (!ids.size) return
  preplanOrderList.value = preplanOrderList.value.filter((item) => !ids.has(item.id))
  selectedPreplanRows.value = selectedPreplanRows.value.filter((item) => !ids.has(item.id))
  total.value = Math.max(0, Number(total.value || 0) - ids.size)
}

async function runRowAction(row, action, runner) {
  const key = rowActionKey(row, action)
  rowActionLoading.value = { ...rowActionLoading.value, [key]: true }
  try {
    await runner()
  } finally {
    const next = { ...rowActionLoading.value }
    delete next[key]
    rowActionLoading.value = next
  }
}

function isRowActionLoading(row, action) {
  return Boolean(rowActionLoading.value[rowActionKey(row, action)])
}

function rowActionKey(row, action) {
  return `${row?.id || row?.preplanNo || 'unknown'}:${action}`
}

function enterPreplan(row) {
  router.push({
    path: '/scheduling/planning/smart',
    query: {
      order: row.remoteDemandName || row.preplanNo || undefined,
      project: row.projectNo || undefined,
      mold: row.moldNo || undefined,
      part: row.partName || row.partNo || undefined,
      preplan_order: row.id || undefined
    }
  })
}

function normalizedStatus(value) {
  return String(value || '').trim().toLowerCase()
}

function isDiscarded(row) {
  const status = normalizedStatus(row?.status)
  const syncStatus = normalizedStatus(row?.remoteSyncStatus)
  const materialStatus = normalizedStatus(row?.materialStatus)
  return Boolean(row?.discardedAt || status === 'discarded' || syncStatus === 'discarded' || materialStatus === 'discarded')
}

function materialStatusText(status) {
  const value = normalizedStatus(status)
  const map = {
    pending_material: '待到料',
    pending: '待到料',
    partial: '部分到料',
    arrived: '已到料',
    delayed: '延期',
    discarded: '已废弃'
  }
  return map[value] || '未确认'
}

function materialStatusTag(status) {
  const value = normalizedStatus(status)
  if (value === 'arrived') return 'success'
  if (value === 'delayed') return 'danger'
  if (value === 'partial') return 'warning'
  if (value === 'discarded') return 'info'
  return 'warning'
}

function formatDateTime(value) {
  return value ? parseTime(value) : '-'
}

function formatQuantity(value) {
  const number = Number(value)
  return Number.isFinite(number) ? number : '-'
}

onMounted(() => {
  getList()
})
</script>

<style scoped>
.preplan-order-page {
  background: #fff;
}

.toolbar-card,
.content-card {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.page-title {
  color: #1f2937;
  font-size: 20px;
  font-weight: 700;
  line-height: 28px;
}

.page-subtitle {
  margin-top: 4px;
  color: #6b7280;
  font-size: 13px;
}

.toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-form {
  margin-bottom: -18px;
}

.preplan-table {
  width: 100%;
}

.table-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.table-actions__summary {
  color: #6b7280;
  font-size: 13px;
}

.preplan-table :deep(.datetime-cell .cell) {
  white-space: nowrap;
}

.stat-row {
  margin: 12px 0;
}

.stat-card {
  min-height: 88px;
  padding: 14px 16px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.stat-label,
.stat-foot {
  display: block;
  color: #6b7280;
  font-size: 12px;
}

.stat-value {
  display: block;
  margin: 6px 0 4px;
  color: #1f2937;
  font-size: 24px;
  line-height: 30px;
}

.stat-value.primary {
  color: #2563eb;
}

.stat-value.warning {
  color: #d97706;
}

.stat-value.success {
  color: #059669;
}

.stat-value.danger {
  color: #dc2626;
}

.candidate-toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.candidate-toolbar :deep(.el-form) {
  display: flex;
  flex-wrap: wrap;
  gap: 0 12px;
}

.candidate-alert {
  margin-bottom: 10px;
}

.candidate-table {
  width: 100%;
}

.candidate-table :deep(.el-table__body-wrapper) {
  overflow-x: hidden;
}

.candidate-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.remark-form {
  margin-top: 14px;
}

:global(.preplan-create-dialog) {
  max-width: 1480px;
}

:global(.preplan-create-dialog .el-dialog__body) {
  max-height: calc(92vh - 136px);
  overflow-y: auto;
  padding-top: 14px;
}

@media (max-width: 768px) {
  .toolbar,
  .candidate-toolbar {
    flex-direction: column;
  }
}
</style>

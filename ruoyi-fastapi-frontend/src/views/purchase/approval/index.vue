<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="申请单号" prop="requestNo">
        <el-input
          v-model="queryParams.requestNo"
          placeholder="请输入申请单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="申请人" prop="applicantName">
        <el-input
          v-model="queryParams.applicantName"
          placeholder="请输入申请人"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="todoList">
      <el-table-column label="申请单号" align="center" prop="businessNo" width="160" />
      <el-table-column label="申请标题" align="center" prop="title" min-width="180" show-overflow-tooltip />
      <el-table-column label="申请人" align="center" prop="applicantName" width="100" />
      <el-table-column label="部门" align="center" prop="department" width="120" />
      <el-table-column label="物料数" align="center" prop="itemCount" width="90" />
      <el-table-column label="预估金额" align="center" prop="totalAmount" width="100" />
      <el-table-column label="期望到货日期" align="center" prop="expectedDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="当前审批节点" align="center" prop="nodeName" width="120" />
      <el-table-column label="审批来源" align="center" width="140">
        <template #default="scope">
          <el-tag :type="scope.row.sourceMode === 'legacy_pending' ? 'warning' : 'success'">
            {{ approvalSourceLabel(scope.row.sourceMode) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="提交时间" align="center" prop="createdAt" width="180">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200">
        <template #default="scope">
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看</el-button>
          <el-button link type="success" icon="Check" @click="handleApprove(scope.row)">通过</el-button>
          <el-button link type="danger" icon="Close" @click="handleReject(scope.row)">驳回</el-button>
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

    <el-dialog title="采购审批详情" v-model="detailOpen" width="1100px" append-to-body>
      <template v-if="detailData.request">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="申请单号">{{ detailData.request.requestNo }}</el-descriptions-item>
          <el-descriptions-item label="申请标题">{{ detailData.request.title }}</el-descriptions-item>
          <el-descriptions-item label="申请人">{{ detailData.request.applicantName }}</el-descriptions-item>
          <el-descriptions-item label="申请部门">{{ detailData.request.department }}</el-descriptions-item>
          <el-descriptions-item label="预估金额">{{ detailData.request.totalAmount }}</el-descriptions-item>
          <el-descriptions-item label="期望到货日期">
            <el-date-picker
              v-if="pendingActionRow"
              v-model="actionForm.expectedDate"
              type="date"
              value-format="YYYY-MM-DD"
              placeholder="请选择日期"
              style="width: 100%"
              clearable
            />
            <span v-else>{{ parseTime(detailData.request.expectedDate, '{y}-{m}-{d}') }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="业务类型">{{ detailData.request.designOrderType || '-' }}</el-descriptions-item>
          <el-descriptions-item label="加急状态">{{ detailData.request.urgencyLevel || '-' }}</el-descriptions-item>
          <el-descriptions-item label="总数量">{{ detailData.request.totalQuantity ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前节点">{{ detailData.task?.nodeName || '审批确认' }}</el-descriptions-item>
          <el-descriptions-item label="审批来源">
            {{ approvalSourceLabel(detailData.task?.sourceMode) }}
          </el-descriptions-item>
          <el-descriptions-item label="审批状态">
            <el-tag :type="approvalStatusTag(detailData.request.approvalStatus)">
              {{ approvalStatusLabel(detailData.request.approvalStatus) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="备注" :span="2">{{ detailData.request.remark || '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">物料明细</el-divider>
        <el-table :data="detailData.items || []" max-height="360">
          <el-table-column label="序号" width="70" align="center" prop="seq" />
          <el-table-column label="编码" min-width="110" prop="materialNo" show-overflow-tooltip />
          <el-table-column label="名称" min-width="120" prop="materialName" show-overflow-tooltip />
          <el-table-column label="材质" width="100" prop="materialMark" show-overflow-tooltip />
          <el-table-column label="规格" min-width="160" prop="specification" show-overflow-tooltip />
          <el-table-column label="数量" width="80" align="center" prop="quantity" />
          <el-table-column label="状态" width="110" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="itemStatusTag(row.statusLabel)">
                {{ row.statusLabel || '-' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="供应商" min-width="120" prop="supplierName" show-overflow-tooltip />
        </el-table>

        <el-divider content-position="left">审批记录</el-divider>
        <el-timeline>
          <el-timeline-item
            v-for="record in detailData.records || []"
            :key="record.id"
            :timestamp="parseTime(record.actionTime)"
            placement="top"
          >
            <el-card>
              <div>{{ record.nodeName }}</div>
              <div>操作人：{{ record.approverName }}</div>
              <div>动作：{{ approvalActionLabel(record.action) }}</div>
              <div v-if="record.comment">意见：{{ record.comment }}</div>
            </el-card>
          </el-timeline-item>
        </el-timeline>

        <div v-if="pendingActionRow" style="margin-top: 16px; border-top: 1px solid var(--el-border-color); padding-top: 16px;">
          <el-form :model="actionForm" label-width="90px">
            <el-form-item label="审批意见">
              <el-input v-model="actionForm.comment" type="textarea" :rows="3" placeholder="请输入审批意见" />
            </el-form-item>
          </el-form>
        </div>
      </template>
      <template #footer>
        <div class="dialog-footer">
          <template v-if="pendingActionRow">
            <el-button type="success" @click="submitAction('approve')">通过</el-button>
            <el-button type="danger" @click="submitAction('reject')">驳回</el-button>
          </template>
          <el-button @click="detailOpen = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import {
  listPurchaseApprovalTodo,
  getPurchaseApprovalTaskDetail,
  getPurchaseApprovalRequestDetail,
  approvePurchaseApprovalTask,
  rejectPurchaseApprovalTask
} from '@/api/purchase/approval'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()
const todoList = ref([])
const total = ref(0)
const loading = ref(false)
const showSearch = ref(true)
const detailOpen = ref(false)
const detailData = ref(createEmptyDetailData())
const pendingActionRow = ref(null)

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    requestNo: undefined,
    applicantName: undefined
  },
  actionForm: {
    taskId: undefined,
    requestId: undefined,
    sourceMode: undefined,
    expectedDate: undefined,
    comment: ''
  }
})

const { queryParams, actionForm } = toRefs(data)

function createEmptyDetailData() {
  return {
    request: null,
    task: null,
    details: [],
    items: [],
    records: []
  }
}

function toNumber(value) {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : 0
}

function normalizeExpectedDate(value) {
  if (!value) {
    return undefined
  }
  if (typeof value === 'string') {
    return value.slice(0, 10)
  }
  return parseTime(value, '{y}-{m}-{d}') || undefined
}

function buildApprovalItemStatusLabel(item) {
  if (toNumber(item?.inboundQuantity ?? item?.inbound_quantity) > 0) {
    return '已入库'
  }
  if (toNumber(item?.arrivalConfirmedQuantity ?? item?.arrival_confirmed_quantity) > 0) {
    return '已收货'
  }
  if (toNumber(item?.orderedQuantity ?? item?.ordered_quantity) > 0) {
    return '跟单中'
  }
  return '待下单'
}

function normalizeApprovalItems(source = {}) {
  const sourceItems = Array.isArray(source.items) && source.items.length
    ? source.items
    : Array.isArray(source.details)
      ? source.details
      : []

  return sourceItems.map((item, index) => ({
    id: item.id,
    seq: Number(item.seq ?? index + 1),
    materialNo: item.materialNo ?? item.material_no ?? item.partNo ?? item.part_no ?? '',
    materialName: item.materialName ?? item.material_name ?? item.partName ?? item.part_name ?? '',
    materialMark: item.materialMark ?? item.material_mark ?? item.materialName ?? item.material_name ?? '',
    specification: item.specification ?? '',
    quantity: item.quantity ?? 0,
    statusLabel: item.statusLabel ?? item.status_label ?? buildApprovalItemStatusLabel(item),
    supplierName: item.supplierName ?? item.supplier_name ?? ''
  }))
}

function normalizeApprovalDetail(source = {}) {
  return {
    ...createEmptyDetailData(),
    ...source,
    request: source.request || null,
    task: source.task || null,
    details: Array.isArray(source.details) ? source.details : [],
    items: normalizeApprovalItems(source),
    records: Array.isArray(source.records) ? source.records : []
  }
}

async function getList() {
  loading.value = true
  try {
    const response = await listPurchaseApprovalTodo(queryParams.value)
    todoList.value = response.rows || []
    total.value = response.total || 0
  } finally {
    loading.value = false
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  handleQuery()
}

function fillActionForm(row) {
  actionForm.value.taskId = row.taskId
  actionForm.value.requestId = row.requestId
  actionForm.value.sourceMode = row.sourceMode
  actionForm.value.expectedDate = normalizeExpectedDate(row.expectedDate)
  actionForm.value.comment = ''
}

function clearActionForm() {
  actionForm.value.taskId = undefined
  actionForm.value.requestId = undefined
  actionForm.value.sourceMode = undefined
  actionForm.value.expectedDate = undefined
  actionForm.value.comment = ''
}

function handleView(row) {
  pendingActionRow.value = null
  clearActionForm()
  loadDetail(row)
}

function handleApprove(row) {
  pendingActionRow.value = row
  fillActionForm(row)
  loadDetail(row)
}

function handleReject(row) {
  pendingActionRow.value = row
  fillActionForm(row)
  loadDetail(row)
}

function loadDetail(row) {
  const requestFn = row.sourceMode === 'legacy_pending' || !row.taskId
    ? getPurchaseApprovalRequestDetail(row.requestId)
    : getPurchaseApprovalTaskDetail(row.taskId)
  requestFn.then(response => {
    detailData.value = normalizeApprovalDetail(response.data || {})
    if (pendingActionRow.value) {
      actionForm.value.expectedDate = normalizeExpectedDate(detailData.value.request?.expectedDate)
    }
    detailOpen.value = true
  })
}

function resetPendingAction() {
  pendingActionRow.value = null
  clearActionForm()
}

async function openRequestDetailByRoute(requestId) {
  if (!requestId) {
    return
  }
  const matchedRow = todoList.value.find(item => Number(item.requestId || 0) === Number(requestId))
  if (matchedRow) {
    handleView(matchedRow)
    return
  }
  resetPendingAction()
  const response = await getPurchaseApprovalRequestDetail(requestId)
  detailData.value = normalizeApprovalDetail(response.data || {})
  detailOpen.value = true
}

async function handleRouteAutoOpen() {
  const requestId = Number(route.query.requestId || 0)
  if (requestId <= 0) {
    return
  }
  await openRequestDetailByRoute(requestId)
  const nextQuery = { ...route.query }
  delete nextQuery.requestId
  delete nextQuery.requestNo
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

function submitAction(action) {
  if (action === 'reject' && !actionForm.value.comment) {
    proxy.$modal.msgError('驳回时请填写审批意见')
    return
  }
  const requestFn = action === 'approve' ? approvePurchaseApprovalTask : rejectPurchaseApprovalTask
  requestFn({
    taskId: actionForm.value.taskId,
    requestId: actionForm.value.requestId,
    sourceMode: actionForm.value.sourceMode,
    expectedDate: actionForm.value.expectedDate,
    comment: actionForm.value.comment
  }).then(() => {
    proxy.$modal.msgSuccess('处理成功')
    detailOpen.value = false
    pendingActionRow.value = null
    clearActionForm()
    getList()
  })
}

function approvalStatusLabel(status) {
  const map = {
    pending: '待审批',
    approved: '已通过',
    rejected: '已驳回',
    cancelled: '已取消'
  }
  return map[status] || status || '-'
}

function approvalStatusTag(status) {
  const map = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info'
  }
  return map[status] || 'info'
}

function approvalActionLabel(action) {
  const map = {
    submit: '提交',
    approve: '通过',
    reject: '驳回',
    cancel: '取消',
    transfer: '转交'
  }
  return map[action] || action
}

function itemStatusTag(statusLabel) {
  const value = String(statusLabel || '').trim()
  if (value === '已入库') {
    return 'success'
  }
  if (value === '已收货') {
    return 'primary'
  }
  if (value === '跟单中') {
    return 'warning'
  }
  return 'info'
}

function approvalSourceLabel(sourceMode) {
  if (sourceMode === 'legacy_pending') {
    return '旧待审批主单'
  }
  if (sourceMode === 'workflow') {
    return 'workflow审批待办'
  }
  return '-'
}

onMounted(async () => {
  if (route.query.requestNo && !queryParams.value.requestNo) {
    queryParams.value.requestNo = String(route.query.requestNo)
  }
  await getList()
  await handleRouteAutoOpen()
})
</script>

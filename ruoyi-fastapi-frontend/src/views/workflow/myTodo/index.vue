<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryFormRef" :inline="true" v-show="showSearch">
      <el-form-item label="任务来源" prop="taskScope">
        <el-select v-model="queryParams.taskScope" placeholder="请选择任务来源" clearable style="width: 200px">
          <el-option label="全部" value="all" />
          <el-option label="流程审批" value="workflow" />
          <el-option label="业务待办" value="business" />
          <el-option label="整修待办" value="repair" />
        </el-select>
      </el-form-item>
      <el-form-item label="业务类型" prop="businessType">
        <el-select v-model="queryParams.businessType" placeholder="请选择业务类型" clearable style="width: 200px">
          <el-option label="采购申请" value="purchase_request" />
          <el-option label="采购订单" value="purchase_order" />
          <el-option label="物料入库" value="material_inbound" />
          <el-option label="交期变更" value="delivery_change" />
          <el-option label="设变申请" value="design_change" />
          <el-option label="整修单" value="repair_order" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-card shadow="never" class="guide-card">
      <div class="guide-card__content">
        <div>
          <div class="guide-card__title">统一审批中心</div>
          <div class="guide-card__desc">
            把流程审批、业务确认和整修待办放在一个入口处理，优先看需要你确认、审批或推进的单据。
          </div>
        </div>
        <div class="guide-card__actions">
          <el-button :type="queryParams.taskScope === 'all' ? 'primary' : 'default'" @click="applyQuickFilter({ taskScope: 'all', businessType: null })">全部待办</el-button>
          <el-button :type="queryParams.taskScope === 'workflow' ? 'primary' : 'default'" @click="applyQuickFilter({ taskScope: 'workflow', businessType: null })">流程审批</el-button>
          <el-button :type="queryParams.taskScope === 'business' ? 'primary' : 'default'" @click="applyQuickFilter({ taskScope: 'business', businessType: null })">业务待办</el-button>
          <el-button :type="queryParams.taskScope === 'repair' ? 'primary' : 'default'" @click="applyQuickFilter({ taskScope: 'repair', businessType: 'repair_order' })">整修待办</el-button>
        </div>
      </div>
      <div class="guide-card__focus">{{ todoFocusText }}</div>
    </el-card>

    <el-row :gutter="12" class="summary-row">
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.taskScope === 'all' }" @click="applyQuickFilter({ taskScope: 'all', businessType: null })">
          <div class="summary-label">全部待办</div>
          <div class="summary-value">{{ total }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.taskScope === 'workflow' }" @click="applyQuickFilter({ taskScope: 'workflow', businessType: null })">
          <div class="summary-label">流程审批</div>
          <div class="summary-value">{{ workflowTodoList.length }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.taskScope === 'business' && !queryParams.businessType }" @click="applyQuickFilter({ taskScope: 'business', businessType: null })">
          <div class="summary-label">业务待办</div>
          <div class="summary-value">{{ businessTodoList.length }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.taskScope === 'repair' }" @click="applyQuickFilter({ taskScope: 'repair', businessType: 'repair_order' })">
          <div class="summary-label">整修待办</div>
          <div class="summary-value">{{ repairTodoList.length }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.businessType === 'purchase_request' }" @click="applyQuickFilter({ taskScope: 'business', businessType: 'purchase_request' })">
          <div class="summary-label">待批采购</div>
          <div class="summary-value">{{ purchaseRequestTodoCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.businessType === 'purchase_order' }" @click="applyQuickFilter({ taskScope: 'business', businessType: 'purchase_order' })">
          <div class="summary-label">待确认订单</div>
          <div class="summary-value">{{ purchaseOrderTodoCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.businessType === 'material_inbound' }" @click="applyQuickFilter({ taskScope: 'business', businessType: 'material_inbound' })">
          <div class="summary-label">待入库确认</div>
          <div class="summary-value">{{ inboundTodoCount }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="pagedRows">
      <el-table-column label="任务标题" prop="title" min-width="240" show-overflow-tooltip />
      <el-table-column label="业务上下文" min-width="220" show-overflow-tooltip>
        <template #default="{ row }">
          <span>{{ row.contextSummary || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="来源" prop="taskScopeLabel" width="110">
        <template #default="{ row }">
          <el-tag :type="row.taskScope === 'repair' ? 'danger' : row.taskScope === 'business' ? 'success' : 'primary'" effect="plain">
            {{ row.taskScopeLabel }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="业务类型" prop="businessTypeLabel" width="120" />
      <el-table-column label="业务单号" prop="businessNo" width="170" show-overflow-tooltip />
      <el-table-column label="当前节点" prop="nodeName" width="140" />
      <el-table-column label="发起/责任" min-width="140" show-overflow-tooltip>
        <template #default="{ row }">
          <span>{{ row.ownerName || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="建议动作" width="120">
        <template #default="{ row }">
          <el-tag :type="row.actionType" size="small">{{ row.actionLabel }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" prop="createdAt" width="180" />
      <el-table-column label="操作" align="center" width="340">
        <template #default="{ row }">
          <template v-if="row.taskScope === 'workflow'">
            <el-button link type="primary" icon="Check" @click="handleApprove(row, 'approve')">通过</el-button>
            <el-button link type="danger" icon="Close" @click="handleApprove(row, 'reject')">驳回</el-button>
            <el-button link type="primary" icon="Position" @click="openBusinessPage(row)">去业务页</el-button>
            <el-button link type="primary" icon="View" @click="handleView(row)">查看</el-button>
          </template>
          <template v-else-if="row.taskScope === 'business'">
            <el-button v-if="row.businessType === 'purchase_request'" link type="primary" icon="Check" @click="handleBusinessPrimary(row)">通过</el-button>
            <el-button v-if="row.businessType === 'purchase_request'" link type="danger" icon="Close" @click="handleBusinessSecondary(row)">取消</el-button>
            <el-button v-else link type="primary" icon="Check" @click="handleBusinessPrimary(row)">{{ row.actionLabel }}</el-button>
            <el-button link type="primary" icon="Position" @click="openBusinessPage(row)">去业务页</el-button>
            <el-button link type="primary" icon="View" @click="handleView(row)">查看</el-button>
          </template>
          <template v-else>
            <el-button link type="primary" icon="Position" @click="openRepairTask(row)">去处理</el-button>
            <el-button link type="primary" icon="View" @click="openRepairTask(row)">查看</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="handlePagination"
    />

    <el-dialog title="审批" v-model="approveOpen" width="500px" append-to-body>
      <el-form ref="approveFormRef" :model="approveForm" label-width="80px">
        <el-form-item label="审批意见">
          <el-input v-model="approveForm.comment" type="textarea" :rows="3" placeholder="请输入审批意见" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitApprove">确 定</el-button>
          <el-button @click="approveOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="审批详情" v-model="detailOpen" width="800px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="流程名称">{{ instanceDetail.instance?.processName }}</el-descriptions-item>
        <el-descriptions-item label="业务类型">{{ workflowTypeLabel(instanceDetail.instance?.businessType) }}</el-descriptions-item>
        <el-descriptions-item label="业务单号">{{ instanceDetail.instance?.businessNo }}</el-descriptions-item>
        <el-descriptions-item label="当前状态">
          <el-tag :type="instanceDetail.instance?.status === 'pending' ? 'warning' : instanceDetail.instance?.status === 'approved' ? 'success' : 'danger'">
            {{ instanceDetail.instance?.status === 'pending' ? '审批中' : instanceDetail.instance?.status === 'approved' ? '已通过' : '已驳回' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="发起人">{{ instanceDetail.instance?.initiatorName }}</el-descriptions-item>
        <el-descriptions-item label="发起时间">{{ instanceDetail.instance?.startTime }}</el-descriptions-item>
      </el-descriptions>
      <el-divider content-position="left">审批记录</el-divider>
      <el-timeline>
        <el-timeline-item
          v-for="record in instanceDetail.records"
          :key="record.id"
          :timestamp="record.actionTime"
          placement="top"
        >
          <el-card>
            <h4>{{ record.nodeName }}</h4>
            <p>操作人：{{ record.approverName }}</p>
            <p>操作：{{ getActionLabel(record.action) }}</p>
            <p v-if="record.comment">意见：{{ record.comment }}</p>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, getCurrentInstance, reactive, ref, toRefs, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getMyTodoList, approve, getProcessInstanceDetail } from '@/api/workflow'
import { listRepair } from '@/api/system/repair'
import { listPurchaseRequest, approvePurchaseRequest, cancelPurchaseRequest } from '@/api/purchase/request'
import { listPurchaseOrder, confirmPurchaseOrder } from '@/api/purchase/order'
import { listMaterialInbound, confirmMaterialInbound } from '@/api/material/inbound'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()

const loading = ref(true)
const showSearch = ref(true)
const approveOpen = ref(false)
const detailOpen = ref(false)
const instanceDetail = ref({ instance: null, records: [] })
const workflowTodoList = ref([])
const repairTodoList = ref([])
const businessTodoList = ref([])

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    businessType: null,
    taskScope: 'all'
  },
  approveForm: {
    taskId: null,
    action: null,
    comment: null
  }
})

const { queryParams, approveForm } = toRefs(data)

const filteredRows = computed(() => {
  const mergedRows = [
    ...workflowTodoList.value,
    ...businessTodoList.value,
    ...repairTodoList.value
  ]
    .filter((item) => {
      if (queryParams.value.taskScope && queryParams.value.taskScope !== 'all' && item.taskScope !== queryParams.value.taskScope) {
        return false
      }
      if (queryParams.value.businessType && item.businessType !== queryParams.value.businessType) {
        return false
      }
      return true
    })
    .sort((a, b) => new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime())

  return mergedRows
})

const total = computed(() => filteredRows.value.length)
const purchaseRequestTodoCount = computed(() => businessTodoList.value.filter((item) => item.businessType === 'purchase_request').length)
const purchaseOrderTodoCount = computed(() => businessTodoList.value.filter((item) => item.businessType === 'purchase_order').length)
const inboundTodoCount = computed(() => businessTodoList.value.filter((item) => item.businessType === 'material_inbound').length)
const todoFocusText = computed(() => {
  if (queryParams.value.taskScope === 'repair') {
    return `当前聚焦整修待办，共 ${repairTodoList.value.length} 条，优先处理待审批、待验收和退回任务。`
  }
  if (queryParams.value.businessType === 'purchase_request') {
    return `当前聚焦采购申请审批，共 ${purchaseRequestTodoCount.value} 条。`
  }
  if (queryParams.value.businessType === 'purchase_order') {
    return `当前聚焦采购订单确认，共 ${purchaseOrderTodoCount.value} 条。`
  }
  if (queryParams.value.businessType === 'material_inbound') {
    return `当前聚焦物料入库确认，共 ${inboundTodoCount.value} 条。`
  }
  if (queryParams.value.taskScope === 'workflow') {
    return `当前聚焦流程审批，共 ${workflowTodoList.value.length} 条，建议优先处理真正卡业务推进的审批项。`
  }
  if (queryParams.value.taskScope === 'business') {
    return `当前聚焦业务待办，共 ${businessTodoList.value.length} 条。`
  }
  return `当前统一待办共 ${total.value} 条，其中整修待办 ${repairTodoList.value.length} 条、流程审批 ${workflowTodoList.value.length} 条。`
})

const pagedRows = computed(() => {
  const start = (queryParams.value.pageNum - 1) * queryParams.value.pageSize
  const end = start + queryParams.value.pageSize
  return filteredRows.value.slice(start, end)
})

async function getList() {
  loading.value = true
  try {
    const [workflowResponse, repairResponse, purchaseRequestResponse, purchaseOrderResponse, inboundResponse] = await Promise.allSettled([
      getMyTodoList({ pageNum: 1, pageSize: 100 }),
      listRepair({ pageNum: 1, pageSize: 200 }),
      listPurchaseRequest({ pageNum: 1, pageSize: 100, status: 0 }),
      listPurchaseOrder({ pageNum: 1, pageSize: 100, status: 0 }),
      listMaterialInbound({ pageNum: 1, pageSize: 100, status: 0 })
    ])

    workflowTodoList.value = workflowResponse.status === 'fulfilled'
      ? (workflowResponse.value?.rows || []).map((item) => ({
          ...item,
          taskScope: 'workflow',
          taskScopeLabel: '流程审批',
          businessTypeLabel: workflowTypeLabel(item.businessType),
          actionLabel: '去审批',
          actionType: 'warning',
          ownerName: item.assigneeName || item.initiatorName || '-',
          contextSummary: workflowContextSummary(item),
        }))
      : []

    repairTodoList.value = repairResponse.status === 'fulfilled'
      ? (repairResponse.value?.rows || [])
          .filter((item) => [2, 3, 4, 7].includes(Number(item.status)))
          .map((item) => ({
            id: `repair-${item.id}`,
            repairId: item.id,
            taskScope: 'repair',
            taskScopeLabel: '整修待办',
            businessType: 'repair_order',
            businessTypeLabel: '整修单',
            businessNo: item.repairNo,
            title: `${item.repairNo || '整修单'} / ${item.abnormalDesc || item.partDisplay || item.projectDisplay || '待处理异常'}`,
            nodeName: repairNodeLabel(item.currentNode, item.status),
            actionLabel: repairActionLabel(item.status),
            actionType: repairActionType(item.status),
            createdAt: item.createdAt,
            repairStatus: Number(item.status),
            ownerName: item.responsibleUserName || item.responsibleDeptName || '-',
            contextSummary: repairContextSummary(item),
          }))
      : []

    const purchaseRequestRows = purchaseRequestResponse.status === 'fulfilled'
      ? (purchaseRequestResponse.value?.rows || []).map((item) => ({
          id: `purchase-request-${item.id}`,
          businessId: item.id,
          taskScope: 'business',
          taskScopeLabel: '业务待办',
          businessType: 'purchase_request',
          businessTypeLabel: '采购申请',
          businessNo: item.requestNo,
          title: `${item.requestNo || '采购申请'} / ${item.title || '待审批采购申请'}`,
          nodeName: '申请审批',
          actionLabel: '通过',
          actionType: 'warning',
          createdAt: item.createdAt,
          ownerName: item.applicantName || item.createBy || '-',
          contextSummary: purchaseRequestContextSummary(item),
        }))
      : []

    const purchaseOrderRows = purchaseOrderResponse.status === 'fulfilled'
      ? (purchaseOrderResponse.value?.rows || []).map((item) => ({
          id: `purchase-order-${item.id}`,
          businessId: item.id,
          taskScope: 'business',
          taskScopeLabel: '业务待办',
          businessType: 'purchase_order',
          businessTypeLabel: '采购订单',
          businessNo: item.orderNo,
          title: `${item.orderNo || '采购订单'} / ${item.partnerName || '待确认订单'}`,
          nodeName: '订单确认',
          actionLabel: '确认',
          actionType: 'primary',
          createdAt: item.createdAt,
          ownerName: item.createBy || item.partnerName || '-',
          contextSummary: purchaseOrderContextSummary(item),
        }))
      : []

    const inboundRows = inboundResponse.status === 'fulfilled'
      ? (inboundResponse.value?.rows || []).map((item) => ({
          id: `material-inbound-${item.id}`,
          businessId: item.id,
          taskScope: 'business',
          taskScopeLabel: '业务待办',
          businessType: 'material_inbound',
          businessTypeLabel: '物料入库',
          businessNo: item.inboundNo,
          title: `${item.inboundNo || '入库单'} / ${item.orderNo || item.partnerName || '待确认入库'}`,
          nodeName: Number(item.inspectResult) === 1 ? '确认入库' : '待检验',
          actionLabel: Number(item.inspectResult) === 1 ? '确认' : '查看',
          actionType: Number(item.inspectResult) === 1 ? 'success' : 'info',
          createdAt: item.createdAt,
          inspectResult: Number(item.inspectResult ?? 0),
          ownerName: item.createBy || item.operatorName || '-',
          contextSummary: inboundContextSummary(item),
        }))
      : []

    businessTodoList.value = [...purchaseRequestRows, ...purchaseOrderRows, ...inboundRows]
  } finally {
    loading.value = false
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1
}

function applyQuickFilter({ taskScope = 'all', businessType = null } = {}) {
  queryParams.value.taskScope = taskScope
  queryParams.value.businessType = businessType
  queryParams.value.pageNum = 1
}

function handlePagination() {
  // 客户端分页，无需额外请求
}

function resetQuery() {
  proxy.resetForm('queryFormRef')
  applyQuickFilter({ taskScope: 'all', businessType: null })
}

function applyRouteFilters(query = route.query) {
  const taskScope = ['all', 'workflow', 'business', 'repair'].includes(query?.taskScope) ? query.taskScope : 'all'
  const businessType = [
    'purchase_request',
    'purchase_order',
    'material_inbound',
    'delivery_change',
    'design_change',
    'repair_order'
  ].includes(query?.businessType)
    ? query.businessType
    : null

  queryParams.value.taskScope = taskScope
  queryParams.value.businessType = businessType
  queryParams.value.pageNum = 1
}

function handleApprove(row, action) {
  approveForm.value.taskId = row.id
  approveForm.value.action = action
  approveForm.value.comment = null
  approveOpen.value = true
}

function submitApprove() {
  approve(approveForm.value).then(() => {
    proxy.$modal.msgSuccess('处理成功')
    approveOpen.value = false
    getList()
  })
}

function handleView(row) {
  if (row.taskScope === 'business') {
    openBusinessPage(row)
    return
  }
  if (row.taskScope === 'repair') {
    openRepairTask(row)
    return
  }
  getProcessInstanceDetail(row.instanceId).then(response => {
    instanceDetail.value = response.data
    detailOpen.value = true
  })
}

async function handleBusinessPrimary(row) {
  if (row.businessType === 'purchase_request') {
    await approvePurchaseRequest(row.businessId)
    proxy.$modal.msgSuccess('采购申请已审批通过')
    getList()
    return
  }
  if (row.businessType === 'purchase_order') {
    await confirmPurchaseOrder(row.businessId)
    proxy.$modal.msgSuccess('采购订单已确认')
    getList()
    return
  }
  if (row.businessType === 'material_inbound') {
    if (Number(row.inspectResult) !== 1) {
      handleView(row)
      return
    }
    await confirmMaterialInbound(row.businessId)
    proxy.$modal.msgSuccess('入库单已确认')
    getList()
  }
}

async function handleBusinessSecondary(row) {
  if (row.businessType === 'purchase_request') {
    await cancelPurchaseRequest(row.businessId)
    proxy.$modal.msgSuccess('采购申请已取消')
    getList()
  }
}

function openRepairTask(row) {
  router.push({
    path: '/abnormal/repair',
    query: {
      from: 'myTodo',
      repairNo: row.businessNo,
      openDetail: '1',
      t: String(Date.now())
    }
  })
}

function openBusinessPage(row) {
  if (row.taskScope === 'repair' || row.businessType === 'repair_order') {
    openRepairTask(row)
    return
  }

  if (row.businessType === 'purchase_request') {
    router.push({
      path: '/purchase/request',
      query: {
        requestId: String(row.businessId || ''),
        autoOpen: '1',
        t: String(Date.now())
      }
    })
    return
  }

  if (row.businessType === 'purchase_order') {
    router.push({
      path: '/purchase/order',
      query: {
        orderId: String(row.businessId || ''),
        autoOpen: '1',
        t: String(Date.now())
      }
    })
    return
  }

  if (row.businessType === 'material_inbound') {
    router.push({
      path: '/warehouse/inbound',
      query: {
        inboundId: String(row.businessId || ''),
        autoOpen: '1',
        t: String(Date.now())
      }
    })
    return
  }

  if (row.businessType === 'delivery_change') {
    router.push({ path: '/system/deliveryChange' })
    return
  }

  if (row.businessType === 'design_change') {
    router.push({ path: '/designChange/apply' })
    return
  }

  router.push('/workbench/todo')
}

function workflowTypeLabel(action) {
  return {
    purchase_request: '采购申请',
    purchase_order: '采购订单',
    material_inbound: '物料入库',
    delivery_change: '交期变更',
    design_change: '设变申请',
    repair_order: '整修单'
  }[action] || action || '-'
}

function compactJoin(parts = []) {
  return parts.map(item => String(item || '').trim()).filter(Boolean).join(' / ')
}

function workflowContextSummary(item = {}) {
  return compactJoin([
    item.nodeName,
    item.businessNo,
    item.title
  ]) || '流程审批待办'
}

function repairContextSummary(item = {}) {
  return compactJoin([
    item.projectDisplay,
    item.moldDisplay,
    item.partDisplay,
    repairStatusLabel(item.status)
  ]) || '待处理整修异常'
}

function purchaseRequestContextSummary(item = {}) {
  return compactJoin([
    item.requestType || '采购申请',
    item.partnerName,
    item.requestReason || item.remark
  ]) || '待审批采购申请'
}

function purchaseOrderContextSummary(item = {}) {
  return compactJoin([
    item.partnerName,
    item.deliveryDate,
    item.remark
  ]) || '待确认采购订单'
}

function inboundContextSummary(item = {}) {
  return compactJoin([
    item.orderNo,
    item.partnerName,
    Number(item.inspectResult) === 1 ? '待确认入库' : '待检验'
  ]) || '待处理物料入库'
}

function repairNodeLabel(currentNode, status) {
  return {
    1: '单据审批',
    2: '方案评审',
    3: '整改执行',
    4: '验收评审'
  }[Number(currentNode)] || repairStatusLabel(status)
}

function repairStatusLabel(status) {
  return {
    2: '待审批',
    3: '整改中',
    4: '待验收',
    7: '验收退回'
  }[Number(status)] || '-'
}

function repairActionLabel(status) {
  return {
    2: '去审批',
    3: '上报进展',
    4: '去验收',
    7: '去处理'
  }[Number(status)] || '查看'
}

function repairActionType(status) {
  return {
    2: 'warning',
    3: 'primary',
    4: 'success',
    7: 'danger'
  }[Number(status)] || 'info'
}

function getActionLabel(action) {
  return {
    submit: '提交',
    approve: '通过',
    reject: '驳回',
    cancel: '撤销',
    transfer: '转交'
  }[action] || action
}

watch(
  () => route.query,
  (query) => {
    applyRouteFilters(query)
  },
  { immediate: true }
)

getList()
</script>

<style scoped>
.guide-card {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
}

.guide-card__content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.guide-card__title {
  font-size: 16px;
  font-weight: 600;
  color: #101828;
}

.guide-card__desc {
  margin-top: 4px;
  color: #667085;
  line-height: 1.6;
  font-size: 13px;
}

.guide-card__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.guide-card__focus {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary-dark-2);
  font-size: 13px;
  line-height: 1.6;
}

.summary-row {
  margin-bottom: 16px;
}

.summary-card {
  border-radius: 14px;
}

.summary-card.clickable {
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.summary-card.clickable:hover {
  transform: translateY(-2px);
}

.summary-card.active {
  border-color: var(--el-color-primary);
  box-shadow: 0 10px 24px rgba(64, 158, 255, 0.12);
}

.summary-label {
  color: #667085;
  font-size: 13px;
}

.summary-value {
  margin-top: 8px;
  color: #101828;
  font-size: 28px;
  font-weight: 700;
}
</style>

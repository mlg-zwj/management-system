<template>
  <div class="app-container workshop-virtual-page">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" class="workshop-virtual-query">
      <el-form-item label="库存号" prop="inventoryNo">
        <el-input
          v-model="queryParams.inventoryNo"
          placeholder="请输入库存号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="工单号" prop="workOrderNo">
        <el-input
          v-model="queryParams.workOrderNo"
          placeholder="请输入工单号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="零件编号" prop="partNo">
        <el-input
          v-model="queryParams.partNo"
          placeholder="请输入零件编号"
          clearable
          style="width: 150px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="工序" prop="operationId">
        <el-input
          v-model="queryParams.operationId"
          placeholder="来源/目标工序"
          clearable
          style="width: 150px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="设备" prop="equipmentCode">
        <el-input
          v-model="queryParams.equipmentCode"
          placeholder="请输入设备编码"
          clearable
          style="width: 150px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 130px">
          <el-option label="可用" value="available" />
          <el-option label="已耗尽" value="depleted" />
          <el-option label="锁定" value="locked" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()">批量删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table
      ref="inventoryTableRef"
      v-loading="loading"
      :data="inventoryList"
      row-key="id"
      class="workshop-virtual-table"
      @selection-change="handleSelectionChange"
      @row-dblclick="handleDetail"
    >
      <el-table-column type="selection" width="48" fixed />
      <el-table-column label="库存号" prop="inventoryNo" min-width="170" fixed :show-overflow-tooltip="true" />
      <el-table-column label="状态" prop="status" width="95">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)" effect="plain">{{ row.statusLabel || statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="工单号" prop="workOrderNo" min-width="160" :show-overflow-tooltip="true" />
      <el-table-column label="模具编号" prop="moldNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="零件编号" prop="partNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="零件名称" prop="partName" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="当前数量" prop="availableQuantity" width="105" align="right">
        <template #default="{ row }">{{ formatQuantity(row.availableQuantity ?? row.quantity) }}</template>
      </el-table-column>
      <el-table-column label="原始数量" prop="originalQuantity" width="105" align="right">
        <template #default="{ row }">{{ formatQuantity(row.originalQuantity) }}</template>
      </el-table-column>
      <el-table-column label="完成工序" min-width="170" :show-overflow-tooltip="true">
        <template #default="{ row }">{{ formatOperation(row, "source") }}</template>
      </el-table-column>
      <el-table-column label="目标工序" min-width="170" :show-overflow-tooltip="true">
        <template #default="{ row }">{{ formatOperation(row, "target") }}</template>
      </el-table-column>
      <el-table-column label="设备" min-width="150" :show-overflow-tooltip="true">
        <template #default="{ row }">{{ formatEquipment(row) }}</template>
      </el-table-column>
      <el-table-column label="入库时间" prop="inboundTime" width="160">
        <template #default="{ row }">{{ parseTime(row.inboundTime || row.createdAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="最近出库" prop="lastOutboundTime" width="160">
        <template #default="{ row }">{{ parseTime(row.lastOutboundTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="操作" width="132" align="center" fixed="right">
        <template #default="{ row }">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(row)" />
          </el-tooltip>
          <el-tooltip :content="'\u5220\u9664'" placement="top">
            <el-button link type="danger" icon="Delete" @click="handleDelete(row)" />
          </el-tooltip>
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

    <el-drawer v-model="detailOpen" title="临时库详情" size="920px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="库存号">{{ detail.inventoryNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTag(detail.status)" effect="plain">{{ detail.statusLabel || statusLabel(detail.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="工单号">{{ detail.workOrderNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="批次号">{{ detail.batchNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="模具编号">{{ detail.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="零件编号">{{ detail.partNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="零件名称">{{ detail.partName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ formatQuantity(detail.availableQuantity ?? detail.quantity) }}</el-descriptions-item>
        <el-descriptions-item label="完成工序">{{ formatOperation(detail, "source") }}</el-descriptions-item>
        <el-descriptions-item label="目标工序">{{ formatOperation(detail, "target") }}</el-descriptions-item>
        <el-descriptions-item label="设备">{{ formatEquipment(detail) }}</el-descriptions-item>
        <el-descriptions-item label="来源系统">{{ detail.sourceSystem || "-" }}</el-descriptions-item>
        <el-descriptions-item label="业务事件" :span="2">{{ detail.bizEventId || "-" }}</el-descriptions-item>
        <el-descriptions-item label="回调标识" :span="2">{{ detail.callbackRef || "-" }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detail.remark || "-" }}</el-descriptions-item>
      </el-descriptions>

      <div class="flow-header">
        <span>库存流水</span>
        <el-button link type="primary" icon="Refresh" @click="loadFlowList">刷新</el-button>
      </div>
      <el-table v-loading="flowLoading" :data="flowList" height="320">
        <el-table-column label="流水号" prop="flowNo" min-width="160" :show-overflow-tooltip="true" />
        <el-table-column label="类型" prop="businessTypeLabel" min-width="160" :show-overflow-tooltip="true" />
        <el-table-column label="数量" prop="quantity" width="90" align="right">
          <template #default="{ row }">{{ formatQuantity(row.quantity) }}</template>
        </el-table-column>
        <el-table-column label="变动前" prop="beforeQuantity" width="90" align="right">
          <template #default="{ row }">{{ formatQuantity(row.beforeQuantity) }}</template>
        </el-table-column>
        <el-table-column label="变动后" prop="afterQuantity" width="90" align="right">
          <template #default="{ row }">{{ formatQuantity(row.afterQuantity) }}</template>
        </el-table-column>
        <el-table-column label="来源工序" min-width="150" :show-overflow-tooltip="true">
          <template #default="{ row }">{{ formatFlowOperation(row, "source") }}</template>
        </el-table-column>
        <el-table-column label="目标工序" min-width="150" :show-overflow-tooltip="true">
          <template #default="{ row }">{{ formatFlowOperation(row, "target") }}</template>
        </el-table-column>
        <el-table-column label="时间" prop="createdAt" width="160">
          <template #default="{ row }">{{ parseTime(row.createdAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup name="WorkshopVirtual">
import { getCurrentInstance, onMounted, reactive, ref, toRefs } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  delWorkshopVirtualInventory,
  listWorkshopVirtualFlow,
  listWorkshopVirtualInventory
} from '@/api/warehouse/workshopVirtual'

const { proxy } = getCurrentInstance()

const loading = ref(false)
const flowLoading = ref(false)
const showSearch = ref(true)
const inventoryList = ref([])
const flowList = ref([])
const total = ref(0)
const inventoryTableRef = ref()
const selectedRows = ref([])
const selectedIds = ref([])
const multiple = ref(true)
const detailOpen = ref(false)
const detail = ref({})

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inventoryNo: undefined,
    workOrderNo: undefined,
    partNo: undefined,
    operationId: undefined,
    equipmentCode: undefined,
    status: undefined
  }
})

const { queryParams } = toRefs(data)

function rowsOf(response) {
  return response.rows || response.data?.rows || []
}

function totalOf(response) {
  return Number(response.total ?? response.data?.total ?? 0)
}

function formatQuantity(value) {
  const number = Number(value ?? 0)
  if (!Number.isFinite(number)) return '-'
  return Number(number.toFixed(3)).toString()
}

function statusLabel(value) {
  const labels = {
    available: '可用',
    depleted: '已耗尽',
    locked: '锁定'
  }
  return labels[value] || value || '-'
}

function statusTag(value) {
  if (value === 'available') return 'success'
  if (value === 'depleted') return 'info'
  if (value === 'locked') return 'warning'
  return ''
}

function formatOperation(row, type) {
  if (type === 'source') {
    return [row.sourceOperationId || row.operationId, row.sourceOperationName || row.operationName].filter(Boolean).join(' ') || '-'
  }
  return [row.targetOperationId, row.targetOperationName].filter(Boolean).join(' ') || '-'
}

function formatFlowOperation(row, type) {
  if (type === 'source') {
    return [row.sourceOperationId, row.sourceOperationName].filter(Boolean).join(' ') || '-'
  }
  return [row.targetOperationId, row.targetOperationName].filter(Boolean).join(' ') || '-'
}

function formatEquipment(row) {
  const values = [row.equipmentCode, row.equipmentName]
    .map((item) => String(item || '').trim())
    .filter(Boolean)
  return Array.from(new Set(values)).join(' ') || '-'
}

async function getList() {
  loading.value = true
  try {
    const response = await listWorkshopVirtualInventory(queryParams.value)
    inventoryList.value = rowsOf(response)
    total.value = totalOf(response)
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

function handleSelectionChange(selection) {
  selectedRows.value = selection || []
  selectedIds.value = selectedRows.value.map((item) => item.id).filter(Boolean)
  multiple.value = selectedIds.value.length === 0
}

async function loadFlowList() {
  if (!detail.value?.id && !detail.value?.inventoryNo) {
    flowList.value = []
    return
  }
  flowLoading.value = true
  try {
    const response = await listWorkshopVirtualFlow({
      pageNum: 1,
      pageSize: 50,
      inventoryId: detail.value.id,
      inventoryNo: detail.value.inventoryNo
    })
    flowList.value = rowsOf(response)
  } finally {
    flowLoading.value = false
  }
}

function handleDetail(row) {
  detail.value = { ...row }
  detailOpen.value = true
  loadFlowList()
}

function resetDeletedDetail(ids) {
  const deletedIdSet = new Set(ids.map((id) => String(id)))
  if (!detail.value?.id || !deletedIdSet.has(String(detail.value.id))) {
    return
  }
  detailOpen.value = false
  detail.value = {}
  flowList.value = []
}

async function handleDelete(row) {
  const deleteRows = row?.id ? [row] : selectedRows.value
  const ids = deleteRows.map((item) => item.id).filter(Boolean)
  if (!ids.length) {
    ElMessage.warning('\u8bf7\u9009\u62e9\u9700\u8981\u5220\u9664\u7684\u4e34\u65f6\u5e93\u8bb0\u5f55')
    return
  }
  const displayNames = deleteRows
    .map((item) => item.inventoryNo || item.id)
    .filter(Boolean)
    .slice(0, 3)
    .join('\u3001')
  const suffix = ids.length > 3 ? `\u7b49 ${ids.length} \u6761` : ''
  const message = ids.length === 1
    ? `\u662f\u5426\u786e\u8ba4\u5220\u9664\u4e34\u65f6\u5e93\u8bb0\u5f55 ${displayNames}\uff1f`
    : `\u662f\u5426\u786e\u8ba4\u6279\u91cf\u5220\u9664\u4e34\u65f6\u5e93\u8bb0\u5f55 ${displayNames}${suffix}\uff1f`
  await ElMessageBox.confirm(message, '\u63d0\u793a', { type: 'warning' })
  await delWorkshopVirtualInventory(ids.join(','))
  ElMessage.success('\u5220\u9664\u6210\u529f')
  resetDeletedDetail(ids)
  inventoryTableRef.value?.clearSelection?.()
  await getList()
}

onMounted(() => {
  getList()
})
</script>

<style scoped>
.workshop-virtual-query {
  margin-bottom: 8px;
}

.workshop-virtual-table {
  width: 100%;
}

.flow-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 18px 0 10px;
  font-weight: 600;
}
</style>

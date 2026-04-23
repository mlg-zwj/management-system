<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="申请单号" prop="requestNo">
        <el-input
          v-model="queryParams.requestNo"
          placeholder="请输入申请单号"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
          <el-option label="待审批" :value="0" />
          <el-option label="已审批" :value="1" />
          <el-option label="采购中" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:request:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['purchase:request:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['purchase:request:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Check" :disabled="single" @click="handleApprove()" v-hasPermi="['purchase:request:approve']">审批</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Close" :disabled="single" @click="handleCancel()" v-hasPermi="['purchase:request:cancel']">取消</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="ShoppingCart" :disabled="multiple" @click="handleConvertToOrder()" v-hasPermi="['purchase:order:add']">转采购订单</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Connection" :disabled="single" @click="handleSupplierDecision()" v-hasPermi="['purchase:request:edit']">供应商决策</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="requestList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="申请单号" align="center" prop="requestNo" width="170" />
      <el-table-column label="申请标题" align="center" prop="title" min-width="220" show-overflow-tooltip />
      <el-table-column label="模具" align="center" prop="moldNo" width="150" />
      <el-table-column label="申请类型" align="center" width="110">
        <template #default>
          <el-tag type="success" size="small">板材采购</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="物料分类" align="center" prop="materialCategorySummary" min-width="150" show-overflow-tooltip />
      <el-table-column label="采购策略" align="center" prop="procurementStrategySummary" min-width="150" show-overflow-tooltip />
      <el-table-column label="决策状态" align="center" prop="decisionStatus" width="110">
        <template #default="scope">
          <el-tag :type="getDecisionStatusTag(scope.row.decisionStatus)" size="small">
            {{ scope.row.decisionStatusLabel || '-' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="最终供应商" align="center" prop="finalSupplierSummary" min-width="180" show-overflow-tooltip />
      <el-table-column label="申请人" align="center" prop="applicantName" width="120" />
      <el-table-column label="申请部门" align="center" prop="department" width="140" />
      <el-table-column label="期望到货日期" align="center" prop="expectedDate" width="140">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待审批</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已审批</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">采购中</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="320" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="修改" placement="top" v-if="scope.row.status === 0">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 0 || scope.row.status === 4">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:request:remove']"></el-button>
          </el-tooltip>
          <el-tooltip content="审批" placement="top" v-if="scope.row.status === 0">
            <el-button link type="success" icon="Check" @click="handleApprove(scope.row)" v-hasPermi="['purchase:request:approve']"></el-button>
          </el-tooltip>
          <el-tooltip content="取消" placement="top" v-if="scope.row.status === 0 || scope.row.status === 1">
            <el-button link type="info" icon="Close" @click="handleCancel(scope.row)" v-hasPermi="['purchase:request:cancel']"></el-button>
          </el-tooltip>
          <el-tooltip content="转采购订单" placement="top" v-if="scope.row.status === 1 || scope.row.status === 2">
            <el-button link type="warning" icon="ShoppingCart" @click="handleConvertToOrder(scope.row)" v-hasPermi="['purchase:order:add']"></el-button>
          </el-tooltip>
          <el-tooltip content="供应商决策" placement="top" v-if="scope.row.status === 0 || scope.row.status === 1 || scope.row.status === 2">
            <el-button link type="info" icon="Connection" @click="handleSupplierDecision(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="1380px" append-to-body>
      <el-steps :active="currentStep" finish-status="success" simple class="mb20">
        <el-step title="选择模具" />
        <el-step title="选择板材需求" />
        <el-step title="申请信息" />
      </el-steps>

      <div v-show="currentStep === 0">
        <el-form :model="moldQueryParams" ref="moldQueryRef" :inline="true" class="mb10">
          <el-form-item label="模具编号" prop="moldNo">
            <el-input v-model="moldQueryParams.moldNo" placeholder="请输入模具编号" clearable style="width: 180px" @keyup.enter="getMoldList" />
          </el-form-item>
          <el-form-item label="模具名称" prop="moldName">
            <el-input v-model="moldQueryParams.moldName" placeholder="请输入模具名称" clearable style="width: 180px" @keyup.enter="getMoldList" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" @click="getMoldList">搜索</el-button>
          </el-form-item>
        </el-form>
        <el-table v-loading="moldLoading" :data="moldList" highlight-current-row @current-change="handleMoldSelect" height="360px">
          <el-table-column label="选择" width="60" align="center">
            <template #default="scope">
              <el-radio :label="scope.row.id" v-model="selectedMoldId" :disabled="isReadOnly">&nbsp;</el-radio>
            </template>
          </el-table-column>
          <el-table-column label="模具编号" align="center" prop="moldNo" width="140" />
          <el-table-column label="模具名称" align="center" prop="moldName" min-width="160" show-overflow-tooltip />
          <el-table-column label="项目" align="center" prop="projectName" min-width="180" show-overflow-tooltip />
          <el-table-column label="交期" align="center" prop="deliveryDate" width="160">
            <template #default="scope">
              <span>{{ parseTime(scope.row.deliveryDate, '{y}-{m}-{d}') }}</span>
            </template>
          </el-table-column>
        </el-table>
        <pagination
          v-show="moldTotal > 0"
          :total="moldTotal"
          v-model:page="moldQueryParams.pageNum"
          v-model:limit="moldQueryParams.pageSize"
          @pagination="getMoldList"
          :page-sizes="[10, 20, 50]"
        />
      </div>

      <div v-show="currentStep === 1">
        <el-alert
          v-if="selectedMold"
          :title="'模具：' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-table ref="requirementTableRef" v-loading="requirementLoading" :data="requirementList" height="420px" @selection-change="handleRequirementSelectionChange">
          <el-table-column type="selection" width="55" align="center" :selectable="checkRequirementSelectable" />
          <el-table-column label="材质" align="center" min-width="170" show-overflow-tooltip>
            <template #default="scope">
              <span>{{ scope.row.materialName || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="物料分类" align="center" width="120">
            <template #default="scope">
              <span>{{ scope.row.materialCategoryLabel || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="采购策略" align="center" width="120">
            <template #default="scope">
              <span>{{ scope.row.procurementStrategyLabel || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="模具编号" align="center" min-width="140" show-overflow-tooltip>
            <template #default="scope">
              <span>{{ scope.row.moldNo || selectedMold?.moldNo || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="零件编号" align="center" prop="partNoText" min-width="180" show-overflow-tooltip />
          <el-table-column label="零件名称" align="center" prop="partNameText" min-width="220" show-overflow-tooltip />
          <el-table-column label="数量" align="center" prop="displayQuantity" width="90" />
          <el-table-column label="长宽高(mm)" align="center" min-width="180">
            <template #default="scope">
              <span>{{ scope.row.dimensionText }}</span>
            </template>
          </el-table-column>
          <el-table-column label="重量(KG)" align="center" prop="weight" width="110" />
        </el-table>
        <div class="mt10">
          <el-tag type="info">共 {{ requirementList.length }} 条板材需求，已选择 {{ selectedRequirementList.length }} 条</el-tag>
        </div>
      </div>

      <div v-show="currentStep === 2">
        <el-alert
          v-if="selectedMold"
          :title="'模具：' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-form ref="requestRef" :model="form" :rules="rules" label-width="110px">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="申请标题" prop="title">
                <el-input v-model="form.title" placeholder="请输入板材采购申请标题" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="申请部门" prop="department">
                <el-input v-model="form.department" placeholder="请输入申请部门" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="期望到货" prop="expectedDate">
            <el-date-picker
              clearable
              v-model="form.expectedDate"
              type="date"
              value-format="YYYY-MM-DD"
              placeholder="请选择到货日期"
              style="width: 100%"
              :disabled="isReadOnly"
            />
          </el-form-item>
          <el-form-item label="备注" prop="remark">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" :disabled="isReadOnly" />
          </el-form-item>
          <el-form-item label="板材明细">
            <el-table :data="selectedRequirementList" size="small" max-height="360px">
              <el-table-column label="材质" align="center" min-width="160" show-overflow-tooltip>
                <template #default="scope">
                  <span>{{ scope.row.materialName || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="物料分类" align="center" width="120">
                <template #default="scope">
                  <span>{{ scope.row.materialCategoryLabel || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="采购策略" align="center" width="120">
                <template #default="scope">
                  <span>{{ scope.row.procurementStrategyLabel || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="模具编号" align="center" min-width="140" show-overflow-tooltip>
                <template #default="scope">
                  <span>{{ scope.row.moldNo || selectedMold?.moldNo || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="零件编号" align="center" prop="partNoText" min-width="180" show-overflow-tooltip />
              <el-table-column label="零件名称" align="center" prop="partNameText" min-width="220" show-overflow-tooltip />
              <el-table-column label="数量" align="center" prop="displayQuantity" width="90" />
              <el-table-column label="长宽高(mm)" align="center" min-width="190">
                <template #default="scope">
                  <span>{{ scope.row.dimensionText }}</span>
                </template>
              </el-table-column>
              <el-table-column label="重量(KG)" align="center" width="110" prop="weight" />
            </el-table>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="!isReadOnly && currentStep > 0" @click="prevStep">上一步</el-button>
          <el-button v-if="!isReadOnly && currentStep < 2" type="primary" @click="nextStep" :disabled="!canNextStep">下一步</el-button>
          <el-button v-if="!isReadOnly && currentStep === 2" type="primary" @click="submitForm" :loading="submitting">提交</el-button>
          <el-button @click="cancel">{{ isReadOnly ? '关闭' : '取消' }}</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchasePlate">
import { ref, reactive, toRefs, computed, getCurrentInstance, nextTick, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import {
  listPurchaseRequest,
  getPurchaseRequest,
  delPurchaseRequest,
  addPurchaseRequest,
  updatePurchaseRequest,
  listPurchaseRequestDetail,
  addPurchaseRequestDetail,
  delPurchaseRequestDetail,
  listMoldForPurchase,
  approvePurchaseRequest,
  cancelPurchaseRequest
} from '@/api/purchase/request'
import { getMold } from '@/api/system/mold'
import { listMaterialRequirementByMold } from '@/api/system/materialRequirement'
import { parseTime } from '@/utils/ruoyi'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()

const requestList = ref([])
const open = ref(false)
const loading = ref(true)
const showSearch = ref(true)
const ids = ref([])
const selectedRequestRows = ref([])
const single = ref(true)
const multiple = ref(true)
const total = ref(0)
const title = ref('')
const currentStep = ref(0)
const submitting = ref(false)
const dialogMode = ref('edit')

const moldList = ref([])
const moldLoading = ref(false)
const moldTotal = ref(0)
const selectedMoldId = ref(null)
const selectedMold = ref(null)

const requirementList = ref([])
const requirementLoading = ref(false)
const selectedRequirementList = ref([])
const originalRequestDetailIds = ref([])
const requirementTableRef = ref(null)

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    requestNo: undefined,
    status: undefined,
    requestTypeList: '3'
  },
  moldQueryParams: {
    pageNum: 1,
    pageSize: 10,
    moldNo: undefined,
    moldName: undefined
  },
  rules: {
    title: [{ required: true, message: '申请标题不能为空', trigger: 'blur' }],
    expectedDate: [{ required: true, message: '期望到货日期不能为空', trigger: 'change' }]
  }
})

const { queryParams, form, rules, moldQueryParams } = toRefs(data)

const isReadOnly = computed(() => dialogMode.value === 'view')

const canNextStep = computed(() => {
  if (currentStep.value === 0) {
    return selectedMoldId.value !== null
  }
  if (currentStep.value === 1) {
    return selectedRequirementList.value.length > 0
  }
  return true
})

function getDecisionStatusTag(status) {
  const tagMap = {
    pending: 'warning',
    partial_confirmed: 'info',
    confirmed: 'success',
    cancelled: 'danger'
  }
  return tagMap[status] || 'info'
}

function getList() {
  loading.value = true
  listPurchaseRequest(queryParams.value)
    .then((response) => {
      requestList.value = response.rows || []
      total.value = response.total || 0
    })
    .finally(() => {
      loading.value = false
    })
}

async function getMoldList() {
  moldLoading.value = true
  try {
    const response = await listMoldForPurchase(moldQueryParams.value)
    moldList.value = response.rows || []
    moldTotal.value = response.total || 0
  } finally {
    moldLoading.value = false
  }
}

function formatDimension(row = {}) {
  const values = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  return values.length ? values.join(' × ') : '-'
}

function getScopeLabel(row = {}) {
  return row.scopeType === 'shared_group' ? '共料板' : '独料板'
}

function getRequirementPartSummary(row = {}) {
  if (row.scopeType === 'shared_group') {
    const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : []
    if (!linkedParts.length) {
      return row.boardPartName || row.boardPartCode || '-'
    }
    return linkedParts
      .map((item) => item.partName || item.sourcePartName || item.partNo || item.sourcePartCode)
      .filter(Boolean)
      .join('、') || '-'
  }
  return row.boardPartName || row.boardPartCode || '-'
}

function getRequirementPartNo(row = {}) {
  if (row.scopeType === 'shared_group') {
    const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : []
    if (!linkedParts.length) {
      return row.partNo || row.part_no || row.boardPartCode || '-'
    }
    return linkedParts
      .map((item) => item.partNo || item.sourcePartCode)
      .filter(Boolean)
      .join('、') || '-'
  }
  return row.partNo || row.part_no || row.boardPartCode || '-'
}

function getRequirementPartName(row = {}) {
  if (row.scopeType === 'shared_group') {
    const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : []
    if (!linkedParts.length) {
      return row.partName || row.part_name || row.boardPartName || '-'
    }
    return linkedParts
      .map((item) => item.partName || item.sourcePartName)
      .filter(Boolean)
      .join('、') || '-'
  }
  return row.partName || row.part_name || row.boardPartName || '-'
}

function getRequirementQuantity(row = {}) {
  const quantity = row.quantity ?? row.requiredQuantity ?? row.required_quantity
  return quantity === undefined || quantity === null || quantity === '' ? 1 : quantity
}

const PROCUREMENT_META_LABELS = {
  hardware_standard: '五金',
  steel_plate: '钢料/板材',
  auxiliary: '辅材',
  project_custom: '项目非标',
  outsource_supply: '委外供料'
}

function resolvePlateProcurementMeta(row = {}) {
  const materialCategory = String(row.materialCategory ?? row.material_category ?? 'steel_plate').trim().toLowerCase() || 'steel_plate'
  const procurementStrategy =
    String(row.procurementStrategy ?? row.procurement_strategy ?? materialCategory).trim().toLowerCase() || materialCategory
  return {
    materialCategory,
    procurementStrategy,
    materialCategoryLabel: PROCUREMENT_META_LABELS[materialCategory] || materialCategory || '-',
    procurementStrategyLabel: PROCUREMENT_META_LABELS[procurementStrategy] || procurementStrategy || '-'
  }
}

function normalizeRequirementRow(row = {}) {
  const procurementMeta = resolvePlateProcurementMeta(row)
  return {
    ...row,
    ...procurementMeta,
    displayTypeLabel: getScopeLabel(row),
    partSummary: getRequirementPartSummary(row),
    partNoText: getRequirementPartNo(row),
    partNameText: getRequirementPartName(row),
    displayQuantity: getRequirementQuantity(row),
    dimensionText: formatDimension(row)
  }
}

function buildSelectedRequirementMap() {
  return new Map(selectedRequirementList.value.map((item) => [String(item.id), item]))
}

function mergeRequirementRowWithSelected(row = {}, selectedMap = new Map()) {
  const current = selectedMap.get(String(row.id)) || {}
  return normalizeRequirementRow({
    ...current,
    ...row
  })
}

function resetRequirementState() {
  requirementList.value = []
  selectedRequirementList.value = []
  originalRequestDetailIds.value = []
}

function handleMoldSelect(row, options = {}) {
  if (!row) {
    return
  }
  const changed = String(selectedMoldId.value ?? '') !== String(row.id)
  selectedMoldId.value = row.id
  selectedMold.value = row
  if (changed && !options.preserveSelection) {
    resetRequirementState()
    if (!form.value.title) {
      form.value.title = `模具${row.moldNo}板材采购申请`
    }
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  proxy.resetForm('queryRef')
  queryParams.value.requestTypeList = '3'
  handleQuery()
}

function handleSelectionChange(selection) {
  selectedRequestRows.value = selection
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = !selection.length
}

function findSelectedRequestRow(row, requestId) {
  if (row) {
    return row
  }
  if (selectedRequestRows.value.length === 1) {
    return selectedRequestRows.value[0]
  }
  if (requestId === undefined || requestId === null) {
    return undefined
  }
  return requestList.value.find((item) => String(item.id) === String(requestId))
}

function getRequestRowStatus(row) {
  return Number(row?.status ?? -1)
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

function normalizeRequestFormPayload(source = {}) {
  return {
    ...source,
    expectedDate: normalizeExpectedDate(source.expectedDate ?? source.expected_date)
  }
}

function resolveDetailPartSnapshot(row = {}) {
  if (row.scopeType === 'shared_group') {
    return {
      partId: row.partId ?? row.part_id,
      partName: row.partName || row.part_name || row.boardPartName || row.boardPartCode || '-'
    }
  }
  return {
    partId: row.partId ?? row.part_id,
    partName: row.partName || row.part_name || row.boardPartName || row.boardPartCode || '-'
  }
}

async function restoreRequirementSelection() {
  await nextTick()
  requirementTableRef.value?.clearSelection?.()
  const selectedIds = new Set(selectedRequirementList.value.map((item) => String(item.id)))
  requirementList.value.forEach((row) => {
    if (selectedIds.has(String(row.id))) {
      requirementTableRef.value?.toggleRowSelection(row, true)
    }
  })
}

async function loadRequirementList() {
  if (!selectedMoldId.value) {
    requirementList.value = []
    return
  }
  requirementLoading.value = true
  try {
    const response = await listMaterialRequirementByMold(selectedMoldId.value)
    const selectedMap = buildSelectedRequirementMap()
    requirementList.value = (response?.data || []).map((item) => mergeRequirementRowWithSelected(item, selectedMap))
    await restoreRequirementSelection()
  } finally {
    requirementLoading.value = false
  }
}

function handleRequirementSelectionChange(selection) {
  const selectedMap = buildSelectedRequirementMap()
  selectedRequirementList.value = selection.map((item) => mergeRequirementRowWithSelected(item, selectedMap))
}

function checkRequirementSelectable() {
  return !isReadOnly.value
}

function reset() {
  dialogMode.value = 'edit'
  form.value = {
    id: undefined,
    requestType: 3,
    title: undefined,
    department: undefined,
    expectedDate: undefined,
    totalAmount: 0,
    remark: undefined
  }
  currentStep.value = 0
  selectedMoldId.value = null
  selectedMold.value = null
  resetRequirementState()
  proxy.resetForm('requestRef')
}

async function ensureSelectedMold(moldId, options = {}) {
  if (!moldId) {
    return
  }
  const matched = moldList.value.find((item) => String(item.id) === String(moldId))
  if (matched) {
    handleMoldSelect(matched, options)
    return
  }
  const response = await getMold(moldId)
  const mold = response?.data || response || {}
  handleMoldSelect(mold, options)
}

async function openCreateDialog(options = {}) {
  reset()
  open.value = true
  title.value = '新建板材采购申请'
  await getMoldList()
  if (options.moldId) {
    await ensureSelectedMold(options.moldId)
    await loadRequirementList()
    currentStep.value = 1
  }
}

function handleAdd() {
  openCreateDialog()
}

async function loadRequestDetails(requestId) {
  const detailResponse = await listPurchaseRequestDetail({
    requestId,
    pageNum: 1,
    pageSize: 1000
  })
  const details = detailResponse.rows || []
  originalRequestDetailIds.value = details.map((item) => item.id).filter((item) => item !== undefined && item !== null)
  selectedRequirementList.value = details.map((item) => normalizeRequirementRow({
    id: item.materialRequirementId ?? item.material_requirement_id ?? item.id,
    scopeType: item.scopeType ?? item.scope_type,
    sharedGroupCode: item.sharedGroupCode ?? item.shared_group_code,
    boardPartCode: item.boardPartCode ?? item.board_part_code,
    boardPartName: item.boardPartName ?? item.board_part_name,
    length: item.length,
    width: item.width,
    height: item.height,
    weight: item.weight,
    materialId: item.materialId ?? item.material_id,
    materialName: item.materialName ?? item.material_name,
    materialSpecification: item.specification,
    quantity: item.quantity,
    moldId: item.moldId ?? item.mold_id,
    moldNo: item.moldNo ?? item.mold_no,
    partId: item.partId ?? item.part_id,
    partNo: item.partNo ?? item.part_no,
    partName: item.partName ?? item.part_name,
    materialCategory: item.materialCategory ?? item.material_category,
    procurementStrategy: item.procurementStrategy ?? item.procurement_strategy
  }))
  if (!details.length) {
    return
  }
  const firstDetail = details[0]
  if (firstDetail.moldId) {
    await ensureSelectedMold(firstDetail.moldId, { preserveSelection: true })
    await loadRequirementList()
  }
}

async function openRequestDialog(row, mode = 'edit') {
  reset()
  const requestId = row?.id || ids.value[0]
  const selectedRow = findSelectedRequestRow(row, requestId)
  const currentStatus = getRequestRowStatus(selectedRow)
  dialogMode.value = mode === 'view' || currentStatus !== 0 ? 'view' : 'edit'
  try {
    await getMoldList()
    const response = await getPurchaseRequest(requestId)
    const payload = response.data || {}
    form.value = {
      ...form.value,
      ...normalizeRequestFormPayload(payload)
    }
    await loadRequestDetails(requestId)
    currentStep.value = 2
    open.value = true
    title.value = dialogMode.value === 'view' ? '查看板材采购申请' : '修改板材采购申请'
  } catch (error) {
    console.error('加载板材采购申请失败:', error)
  }
}

async function handleUpdate(row) {
  const requestId = row?.id || ids.value[0]
  if (!requestId) {
    ElMessage.warning('请选择一条板材采购申请')
    return
  }
  const selectedRow = findSelectedRequestRow(row, requestId)
  const currentStatus = getRequestRowStatus(selectedRow)
  if (currentStatus !== 0) {
    await openRequestDialog(selectedRow || { id: requestId }, 'view')
    return
  }
  await openRequestDialog(selectedRow || { id: requestId }, 'edit')
}

async function handleRouteAutoOpen() {
  if (route.query.autoOpen !== '1') {
    return
  }

  const requestId = Number(route.query.requestId)
  const moldId = Number(route.query.moldId)

  try {
    if (requestId) {
      const detailResponse = await getPurchaseRequest(requestId)
      const detail = detailResponse?.data || detailResponse || {}
      const mode = Number(detail?.status ?? -1) === 0 ? 'edit' : 'view'
      await openRequestDialog({ id: requestId, status: detail?.status }, mode)
    } else if (moldId) {
      await openCreateDialog({ moldId })
    }
  } catch (error) {
    console.error('自动打开板材采购申请失败:', error)
  }

  const nextQuery = { ...route.query }
  delete nextQuery.requestId
  delete nextQuery.moldId
  delete nextQuery.autoOpen
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

async function nextStep() {
  if (currentStep.value === 0) {
    if (!selectedMoldId.value) {
      ElMessage.warning('请选择模具')
      return
    }
    if (!form.value.title && selectedMold.value?.moldNo) {
      form.value.title = `模具${selectedMold.value.moldNo}板材采购申请`
    }
    await loadRequirementList()
    if (!requirementList.value.length) {
      ElMessage.warning('当前模具下没有板材需求')
      return
    }
  }

  if (currentStep.value === 1 && !selectedRequirementList.value.length) {
    ElMessage.warning('请选择板材需求')
    return
  }

  currentStep.value++
}

function prevStep() {
  currentStep.value--
}

async function createRequestDetails(requestId) {
  const detailRequests = selectedRequirementList.value.map((item) => {
    const partSnapshot = resolveDetailPartSnapshot(item)
    return addPurchaseRequestDetail({
      requestId,
      materialRequirementId: item.id,
      scopeType: item.scopeType,
      sharedGroupCode: item.sharedGroupCode,
      boardPartCode: item.boardPartCode,
      boardPartName: item.boardPartName,
      length: item.length,
      width: item.width,
      height: item.height,
      weight: item.weight,
      materialId: item.materialId,
      materialName: item.materialName,
      materialCategory: item.materialCategory,
      procurementStrategy: item.procurementStrategy,
      specification: item.materialSpecification,
      unit: '张',
      quantity: Number(item.quantity ?? 1),
      moldId: selectedMoldId.value,
      moldNo: selectedMold.value?.moldNo,
      partId: partSnapshot.partId,
      partName: partSnapshot.partName
    })
  })
  await Promise.all(detailRequests)
}

async function submitForm() {
  if (isReadOnly.value) {
    return
  }

  const valid = await proxy.$refs.requestRef.validate().catch(() => false)
  if (!valid) {
    return
  }

  if (!selectedRequirementList.value.length) {
    ElMessage.warning('请选择板材需求')
    return
  }

  submitting.value = true
  const data = {
    ...form.value,
    requestType: 3,
    totalAmount: 0
  }

  try {
    if (form.value.id) {
      await updatePurchaseRequest(data)
      if (originalRequestDetailIds.value.length > 0) {
        await delPurchaseRequestDetail(originalRequestDetailIds.value.join(','))
      }
      await createRequestDetails(form.value.id)
      ElMessage.success('修改成功')
    } else {
      const response = await addPurchaseRequest(data)
      const requestId = response.data?.id
      if (requestId) {
        await createRequestDetails(requestId)
      }
      ElMessage.success('新增成功')
    }
    open.value = false
    getList()
  } finally {
    submitting.value = false
  }
}

function handleDelete(row) {
  const requestIds = row?.id ?? ids.value
  const normalizedIds = Array.isArray(requestIds) ? requestIds.filter((item) => item !== undefined && item !== null) : [requestIds]
  if (!normalizedIds.length) {
    ElMessage.warning('请选择需要删除的板材采购申请')
    return
  }
  const requestIdText = normalizedIds.join(',')
  ElMessageBox.confirm(`是否确认删除板材采购申请编号为"${requestIds}"的数据项？`, '提示', {
    type: 'warning'
  })
    .then(() => delPurchaseRequest(requestIdText))
    .then(() => {
      getList()
      ElMessage.success('删除成功')
    })
    .catch(() => {})
}

async function handleApprove(row) {
  const requestId = row?.id || ids.value[0]
  if (!requestId) {
    ElMessage.warning('请选择一条板材采购申请')
    return
  }
  const selectedRow = findSelectedRequestRow(row, requestId)
  if (!selectedRow) {
    ElMessage.warning('未找到选中的板材采购申请')
    return
  }
  if (getRequestRowStatus(selectedRow) !== 0) {
    ElMessage.warning('只有待审批状态的板材采购申请才能审批')
    return
  }
  try {
    await ElMessageBox.confirm('是否确认审批通过该板材采购申请？', '提示', { type: 'warning' })
    await approvePurchaseRequest(requestId)
    ElMessage.success('审批成功')
    getList()
  } catch {
    // 用户取消
  }
}

async function handleCancel(row) {
  const requestId = row?.id || ids.value[0]
  if (!requestId) {
    ElMessage.warning('请选择一条板材采购申请')
    return
  }
  const selectedRow = findSelectedRequestRow(row, requestId)
  if (!selectedRow) {
    ElMessage.warning('未找到选中的板材采购申请')
    return
  }
  const status = getRequestRowStatus(selectedRow)
  if (status !== 0 && status !== 1) {
    ElMessage.warning('只有待审批或已审批状态的板材采购申请才能取消')
    return
  }
  try {
    await ElMessageBox.confirm('是否确认取消该板材采购申请？', '提示', { type: 'warning' })
    await cancelPurchaseRequest(requestId)
    ElMessage.success('取消成功')
    getList()
  } catch {
    // 用户取消
  }
}

async function handleConvertToOrder(row) {
  const selectedRows = row ? [row] : selectedRequestRows.value.slice()
  if (!selectedRows.length) {
    ElMessage.warning('请至少选择一条板材采购申请')
    return
  }
  const invalidRow = selectedRows.find((item) => ![1, 2].includes(getRequestRowStatus(item)))
  if (invalidRow) {
    ElMessage.warning('只有已审批或采购中的板材采购申请才能转采购订单')
    return
  }
  const requestIds = selectedRows
    .map((item) => item.id)
    .filter((item) => item !== undefined && item !== null)
  router.push({
    path: '/purchase/order',
    query: {
      fromRequest: '1',
      requestId: requestIds.length === 1 ? String(requestIds[0]) : undefined,
      requestIds: requestIds.length > 1 ? requestIds.join(',') : undefined
    }
  })
}

function handleSupplierDecision(row) {
  const requestId = row?.id || ids.value[0]
  if (!requestId) {
    ElMessage.warning('请选择一条板材采购申请')
    return
  }
  router.push({
    path: '/purchase/request',
    query: {
      requestId: String(requestId),
      autoOpenDecision: '1'
    }
  })
}

function cancel() {
  open.value = false
  reset()
}

onMounted(async () => {
  getList()
  await handleRouteAutoOpen()
})
</script>

<style scoped>
.mb8 {
  margin-bottom: 8px;
}

.mb10 {
  margin-bottom: 10px;
}

.mb20 {
  margin-bottom: 20px;
}

.mt10 {
  margin-top: 10px;
}
</style>

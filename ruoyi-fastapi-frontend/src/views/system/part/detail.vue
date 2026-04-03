<template>
  <div class="app-container" v-loading="loading">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">零件详情 - {{ part.partNo || '-' }}</span>
      </template>
      <template #extra>
        <el-button type="warning" @click="handleDesignChange">申请设计变更</el-button>
      </template>
    </el-page-header>

    <el-row :gutter="20">
      <el-col :xs="24" :lg="18">
        <el-card class="mb20" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>基础信息</span>
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
            </div>
          </template>
          <el-form label-width="120px">
            <el-descriptions :column="3" border>
              <el-descriptions-item label="零件编号">
                <span>{{ part.partNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="零件名称">
                <span>{{ part.partName || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="关联模具">
                <span>{{ part.moldNo || part.moldId || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="零件类别">
                <span>{{ part.category || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="材质">
                <span>{{ part.material || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="重量(KG)">
                <span>{{ part.weight ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图号">
                <span>{{ part.drawingNo || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="图纸版本">
                <span>{{ part.drawingVersion || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="工艺路线">
                <span>{{ part.processName || part.processRoute || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="数量">
                <span>{{ part.quantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="完成数量">
                <span>{{ part.completedQuantity ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="长度(mm)">
                <span>{{ part.length ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="宽度(mm)">
                <span>{{ part.width ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="高度(mm)">
                <span>{{ part.height ?? '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="尺寸规格">
                <span>{{ part.dimension || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="硬度要求">
                <span>{{ part.hardness || '-' }}</span>
              </el-descriptions-item>
              <el-descriptions-item label="表面处理">
                <span>{{ part.surfaceTreatment || '-' }}</span>
              </el-descriptions-item>
            </el-descriptions>
          </el-form>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="6">
        <el-card class="mb20 info-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>零件进度</span>
            </div>
          </template>
          <div class="progress-container">
            <el-progress :percentage="completionProgress" :width="150" type="dashboard">
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
                <span class="percentage-label">完成进度</span>
              </template>
            </el-progress>

            <div class="status-summary">
              <el-tag :type="statusTagType">{{ statusLabel }}</el-tag>
            </div>

            <div class="progress-stats">
              <div class="stat-item">
                <span class="stat-label">计划数</span>
                <span class="stat-value">{{ part.quantity ?? 0 }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">完成数</span>
                <span class="stat-value">{{ part.completedQuantity ?? 0 }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="mb20">
      <el-col v-for="card in partSummaryCards" :key="card.key" :xs="24" :sm="12" :lg="8">
        <el-card shadow="never" class="part-summary-card">
          <div class="part-summary-card__label">{{ card.label }}</div>
          <div class="part-summary-card__value">{{ card.value }}</div>
          <div class="part-summary-card__meta">{{ card.meta }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="mb20" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>工艺工时</span>
          <el-tag :type="processOperations.length ? 'success' : 'info'">
            {{ processOperations.length ? `共 ${processOperations.length} 道工序` : '暂无工艺工时' }}
          </el-tag>
        </div>
      </template>
      <el-row :gutter="16" class="mb16">
        <el-col :xs="24" :sm="8">
          <div class="process-hour-stat">
            <div class="process-hour-stat__label">工艺总工时</div>
            <div class="process-hour-stat__value">{{ totalProcessHours }} h</div>
          </div>
        </el-col>
        <el-col :xs="24" :sm="8">
          <div class="process-hour-stat">
            <div class="process-hour-stat__label">工序数量</div>
            <div class="process-hour-stat__value">{{ processOperations.length || 0 }}</div>
          </div>
        </el-col>
        <el-col :xs="24" :sm="8">
          <div class="process-hour-stat">
            <div class="process-hour-stat__label">当前工艺</div>
            <div class="process-hour-stat__value process-hour-stat__value--small">
              {{ part.processName || '-' }}
            </div>
          </div>
        </el-col>
      </el-row>
      <el-table v-if="processOperations.length" :data="processOperations" border stripe>
        <el-table-column label="顺序" align="center" prop="sequence" width="80" />
        <el-table-column label="工序编号" align="center" prop="operationNo" width="140" />
        <el-table-column label="工序名称" align="center" prop="operationName" min-width="180" />
        <el-table-column label="工时(h)" align="center" width="100">
          <template #default="scope">
            {{ formatHours(scope.row.hours) }}
          </template>
        </el-table-column>
        <el-table-column label="说明" align="center" prop="description" min-width="220" show-overflow-tooltip />
      </el-table>
      <el-empty v-else description="当前零件还没有可展示的工艺工时" />
    </el-card>

    <el-alert
      :title="partActionGuide.title"
      :description="partActionGuide.description"
      :type="partActionGuide.type"
      :closable="false"
      show-icon
      class="mb20"
    />

    <div class="tabs-section">
      <el-card class="mb20 quick-entry-card" shadow="never">
        <div class="quick-entry-header">
          <div>
            <div class="quick-entry-title">常用业务入口</div>
            <div class="quick-entry-desc">从零件详情直接进入 BOM、整修和关联模具，减少来回查找页面。</div>
          </div>
          <div class="quick-entry-actions">
            <el-button type="primary" @click="handleViewWorkOrders">查看工单</el-button>
            <el-button type="primary" @click="handleOpenBomWorkbench()">查看全局 BOM</el-button>
            <el-button type="success" @click="handleViewPurchaseTrack()">查看采购跟踪</el-button>
            <el-button @click="handleViewRepairList">查看整修单</el-button>
            <el-button @click="handleViewMoldDetail">查看关联模具</el-button>
          </div>
        </div>
      </el-card>
      <el-tabs v-model="activeTab" class="project-tabs">
        <el-tab-pane label="BOM清单" name="bom">
          <el-table :data="bomList" border stripe>
            <el-table-column align="center" label="物料名称" min-width="180" prop="materialName" show-overflow-tooltip />
            <el-table-column align="center" label="规格型号" min-width="180" prop="specification" show-overflow-tooltip />
            <el-table-column align="center" label="需求数量" min-width="90" prop="quantity" />
            <el-table-column align="center" label="单位" min-width="80" prop="unit" />
            <el-table-column align="center" label="库存数量" min-width="100" prop="stockQuantity" />
            <el-table-column align="center" label="缺料数量" min-width="100">
              <template #default="scope">
                <span :style="{ color: scope.row.shortageQuantity > 0 ? 'red' : 'green' }">
                  {{ scope.row.shortageQuantity }}
                </span>
              </template>
            </el-table-column>
            <el-table-column align="center" label="采购状态" min-width="110">
              <template #default="scope">
                <el-tag :type="scope.row.isPurchased === 1 ? 'success' : 'danger'">
                  {{ scope.row.isPurchased === 1 ? '已采购' : '未采购' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column align="center" label="预计到货" min-width="120">
              <template #default="scope">{{ formatDate(scope.row.expectedDate) }}</template>
            </el-table-column>
            <el-table-column align="center" fixed="right" label="操作" width="180">
              <template #default="scope">
                <el-tooltip content="详情" placement="top">
                  <el-button link type="primary" icon="View" @click.stop="handleBomDetail(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="编辑" placement="top">
                  <el-button link type="primary" icon="Edit" @click.stop="handleBomEdit(scope.row)"></el-button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top">
                  <el-button link type="primary" icon="Delete" @click.stop="handleBomDelete(scope.row)"></el-button>
                </el-tooltip>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!bomList.length" description="暂无BOM数据" />
        </el-tab-pane>
      </el-tabs>
      <div class="tabs-actions">
        <el-button class="tabs-action" link type="primary" :icon="Plus" @click="handleAddBom">
          新增物料
        </el-button>
        <el-button class="tabs-action" link type="primary" :icon="RefreshRight" @click="handleRefreshCurrentTab">
          刷新
        </el-button>
      </div>
    </div>

    <el-dialog v-model="bomDialogVisible" :title="bomDialogTitle" width="800px" append-to-body>
      <el-form ref="bomFormRef" :model="bomForm" :rules="bomRules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="BOM编号" prop="bomNo">
              <el-input v-model="bomForm.bomNo" placeholder="请输入BOM编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-input :model-value="part.moldNo || part.mold_no || '无'" placeholder="模具编号" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="物料名称" prop="materialId">
              <el-select
                v-model="bomForm.materialId"
                placeholder="请选择物料"
                style="width: 100%"
                filterable
                clearable
                @change="handleMaterialChange"
              >
                <el-option
                  v-for="item in materialOptions"
                  :key="item.id"
                  :label="item.materialName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="bomForm.specification" placeholder="规格型号" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="bomForm.unit" placeholder="单位" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="需求数量" prop="quantity">
              <el-input-number v-model="bomForm.quantity" :precision="3" :min="0.001" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="bomForm.stockQuantity" :precision="3" :min="0" style="width: 100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否已采购" prop="isPurchased">
              <el-radio-group v-model="bomForm.isPurchased">
                <el-radio :label="0">否</el-radio>
                <el-radio :label="1">是</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货" prop="expectedDate">
              <el-date-picker
                v-model="bomForm.expectedDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择预计到货日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="bomForm.remark" type="textarea" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="bomDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="bomSubmitting" @click="submitBomForm">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PartDetail">
import { Plus, RefreshRight, View, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { parseTime } from '@/utils/ruoyi'
import { getPart } from '@/api/system/part'
import { getProcessOperations } from '@/api/system/process'
import { listBom, addBom, updateBom, delBom, getBom } from '@/api/system/bom'
import { listMaterial } from '@/api/master/material'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const part = ref({})
const activeTab = ref('bom')
const bomList = ref([])
const materialOptions = ref([])
const processOperations = ref([])

const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增BOM')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const statusLabel = computed(() => {
  const map = {
    pending: '待加工',
    machining: '加工中',
    completed: '已完成',
  }
  return map[part.value.status] || part.value.status || '-'
})

const statusTagType = computed(() => {
  const map = {
    pending: 'info',
    machining: 'warning',
    completed: 'success',
  }
  return map[part.value.status] || 'info'
})

const completionProgress = computed(() => {
  const quantity = Number(part.value?.quantity ?? 0)
  const completedQuantity = Number(part.value?.completedQuantity ?? 0)
  if (quantity > 0) {
    return Math.max(0, Math.min(100, Math.round((completedQuantity / quantity) * 100)))
  }
  return 0
})

const pendingQuantity = computed(() => {
  const quantity = Number(part.value?.quantity ?? 0)
  const completedQuantity = Number(part.value?.completedQuantity ?? 0)
  return Math.max(0, quantity - completedQuantity)
})

const shortageItemsCount = computed(() => {
  return bomList.value.filter(item => Number(item.shortageQuantity || 0) > 0).length
})

const shortageQuantityTotal = computed(() => {
  return bomList.value.reduce((sum, item) => sum + Number(item.shortageQuantity || 0), 0)
})

const pendingPurchaseCount = computed(() => {
  return bomList.value.filter(item => Number(item.isPurchased) !== 1).length
})

const latestExpectedDate = computed(() => {
  const dates = bomList.value
    .map(item => item.expectedDate)
    .filter(Boolean)
    .sort()
  return dates[0] || ''
})

const totalProcessHours = computed(() => {
  const total = processOperations.value.reduce((sum, item) => sum + Number(item?.hours || 0), 0)
  return Number.isFinite(total) ? total.toFixed(2) : '0.00'
})

const partSummaryCards = computed(() => {
  return [
    {
      key: 'production',
      label: '当前生产',
      value: `${statusLabel.value} · ${completionProgress.value}%`,
      meta: pendingQuantity.value > 0 ? `待完工 ${pendingQuantity.value} 件，建议继续跟进工单和报工。` : '已无待完工数量，可转入完工确认。'
    },
    {
      key: 'bom',
      label: 'BOM 齐套',
      value: shortageItemsCount.value > 0 ? `${shortageItemsCount.value} 项缺料` : '已齐套',
      meta: shortageItemsCount.value > 0
        ? `累计缺口 ${shortageQuantityTotal.value}，优先联动采购与到货跟踪。`
        : '当前未发现缺料项，可继续推进加工或装配。'
    },
    {
      key: 'abnormal',
      label: '异常与整修',
      value: pendingPurchaseCount.value > 0 ? `${pendingPurchaseCount.value} 项待采购` : '可直接跟进整修',
      meta: latestExpectedDate.value
        ? `最近预计到货 ${formatDate(latestExpectedDate.value)}，也可直接查看整修单。`
        : '当前没有到货时间约束时，可优先核对整修、设变和关联工单。'
    }
  ]
})

const partActionGuide = computed(() => {
  if (shortageItemsCount.value > 0) {
    return {
      title: '当前优先动作：先补料，再推进加工或整修',
      description: `该零件仍有 ${shortageItemsCount.value} 项缺料，建议先进入 BOM / 采购跟踪确认到货，再同步检查整修和工单执行状态。`,
      type: 'warning'
    }
  }
  if (pendingQuantity.value > 0) {
    return {
      title: '当前优先动作：跟进工单执行与异常闭环',
      description: `该零件还有 ${pendingQuantity.value} 件待完工，可直接查看工单、整修单和关联模具，减少来回切页。`,
      type: 'info'
    }
  }
  return {
    title: '当前优先动作：做完工确认与资料复核',
    description: '零件已接近或达到完工状态，建议复核 BOM、整修闭环和图纸/设变信息，准备后续交付。',
    type: 'success'
  }
})

const bomRules = {
  bomNo: [{ required: true, message: 'BOM编号不能为空', trigger: 'blur' }],
  materialId: [{ required: true, message: '请选择物料', trigger: 'change' }],
  quantity: [{ required: true, message: '数量不能为空', trigger: 'blur' }],
}

function dataOf(response) {
  return response?.data ?? response ?? {}
}

function rowsOf(response) {
  return response?.rows ?? response?.data ?? []
}

function listOf(response) {
  const data = response?.data ?? response ?? []
  return Array.isArray(data) ? data : []
}

function goBack() {
  router.back()
}

function handleDesignChange() {
  router.push({
    path: '/designChange/apply',
    query: {
      partId: part.value.id,
      partNo: part.value.partNo,
      partName: part.value.partName,
      moldId: part.value.moldId,
      changeType: 1,
    },
  })
}

function formatDate(value) {
  if (!value) {
    return '-'
  }
  return parseTime(value, '{y}-{m}-{d}') || '-'
}

function formatHours(value) {
  const num = Number(value || 0)
  return Number.isFinite(num) ? num.toFixed(2) : '0.00'
}

function newBomForm() {
  return {
    id: undefined,
    bomNo: undefined,
    moldId: undefined,
    partId: undefined,
    materialId: undefined,
    materialName: undefined,
    specification: undefined,
    quantity: 1,
    unit: 'PCS',
    stockQuantity: 0,
    isPurchased: 0,
    expectedDate: undefined,
    remark: undefined,
  }
}

function handleMaterialChange(materialId) {
  const selected = materialOptions.value.find(item => item.id === materialId)
  if (selected) {
    bomForm.value.materialName = selected.materialName
    bomForm.value.specification = selected.specification
    bomForm.value.unit = selected.unit
    bomForm.value.stockQuantity = selected.stockQuantity || 0
  }
}

async function loadMaterialOptions() {
  const res = await listMaterial({ pageNum: 1, pageSize: 1000 })
  materialOptions.value = res?.rows ?? []
}

async function getDetail() {
  loading.value = true
  try {
    const response = await getPart(route.params.partId)
    part.value = dataOf(response)
    await loadProcessOperations()
    await getBomList()
  } finally {
    loading.value = false
  }
}

async function loadProcessOperations() {
  processOperations.value = []
  if (!part.value.processId) {
    return
  }
  try {
    const response = await getProcessOperations(part.value.processId)
    processOperations.value = listOf(response)
  } catch (error) {
    console.error('获取工艺工时失败:', error)
    processOperations.value = []
  }
}

async function getBomList() {
  try {
    const response = await listBom({ partId: route.params.partId })
    bomList.value = rowsOf(response)
  } catch (error) {
    console.error('获取BOM列表失败:', error)
    bomList.value = []
  }
}

function handleRefreshCurrentTab() {
  if (activeTab.value === 'bom') {
    getBomList()
  }
}

async function handleAddBom() {
  await loadMaterialOptions()
  bomForm.value = newBomForm()
  bomForm.value.moldId = part.value.moldId
  bomForm.value.partId = Number(route.params.partId)
  bomDialogTitle.value = '新增BOM'
  bomDialogVisible.value = true
}

function handleOpenBomWorkbench(row) {
  const moldId = row?.moldId ?? part.value.moldId
  if (!moldId) {
    ElMessage.warning('当前零件未关联模具，无法打开 BOM 页面')
    return
  }
  router.push({
    path: '/system/bom',
    query: {
      moldId: String(moldId),
      partId: String(part.value.id ?? route.params.partId),
      materialNo: row?.materialNo || undefined,
      activeTab: 'detail',
      t: String(Date.now()),
    },
  })
}

function handleViewWorkOrders() {
  if (!part.value.partNo) {
    ElMessage.warning('当前零件缺少编号，无法定位工单')
    return
  }
  router.push({
    path: '/production/workOrder',
    query: {
      partNo: String(part.value.partNo),
      moldNo: part.value.moldNo ? String(part.value.moldNo) : undefined,
      t: String(Date.now()),
    },
  })
}

function handleViewRepairList() {
  if (!part.value.id) {
    ElMessage.warning('当前零件信息缺失，无法查看整修单')
    return
  }
  router.push({
    path: '/abnormal/repair',
    query: {
      from: 'partDetail',
      partId: String(part.value.id),
      t: String(Date.now()),
    },
  })
}

function handleViewMoldDetail() {
  const moldId = part.value.moldId
  if (!moldId) {
    ElMessage.warning('当前零件未关联模具')
    return
  }
  router.push(`/system/mold-detail/index/${moldId}`)
}

function handleViewPurchaseTrack(row) {
  const moldId = row?.moldId ?? part.value.moldId
  if (!moldId) {
    ElMessage.warning('当前零件未关联模具，无法打开采购跟踪')
    return
  }
  router.push({
    path: `/system/mold-detail/index/${moldId}`,
    query: {
      activeTab: 'bom',
      bomViewMode: 'purchase',
      materialNo: row?.materialNo || undefined,
      t: String(Date.now()),
    },
  })
}

function handleBomDetail(row) {
  handleOpenBomWorkbench(row)
}

async function handleBomEdit(row) {
  await loadMaterialOptions()
  const response = await getBom(row.id)
  bomForm.value = {
    ...newBomForm(),
    ...dataOf(response),
    moldId: part.value.moldId,
    partId: Number(route.params.partId),
  }
  bomDialogTitle.value = '编辑BOM'
  bomDialogVisible.value = true
}

async function handleBomDelete(row) {
  ElMessageBox.confirm('是否确认删除该条BOM信息？', '提示', { type: 'warning' })
    .then(() => delBom(row.id))
    .then(() => {
      ElMessage.success('删除成功')
      getBomList()
    })
    .catch(() => {})
}

async function submitBomForm() {
  await bomFormRef.value?.validate(async valid => {
    if (!valid) return
    bomSubmitting.value = true
    try {
      const payload = {
        ...bomForm.value,
        moldId: part.value.moldId,
        partId: Number(route.params.partId),
      }
      const request = payload.id ? updateBom(payload) : addBom(payload)
      await request
      ElMessage.success('提交成功')
      bomDialogVisible.value = false
      await getBomList()
    } finally {
      bomSubmitting.value = false
    }
  })
}

onMounted(() => {
  getDetail()
})
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.tabs-section {
  position: relative;
}

.tabs-actions {
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 40px;
  padding: 0 4px;
}

.tabs-action {
  height: 40px;
  padding: 0 4px;
}

.project-tabs :deep(.el-tabs__header) {
  padding-right: 220px;
}

.project-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.project-tabs :deep(.el-tabs__nav) {
  position: relative;
}

.project-tabs :deep(.el-tabs__nav)::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 2px;
  background-color: var(--el-border-color-lighter);
  z-index: 0;
}

.project-tabs :deep(.el-tabs__item) {
  position: relative;
  z-index: 1;
}

.el-row {
  display: flex;
  align-items: stretch;
}

.el-col {
  display: flex;
  flex-direction: column;
}

.el-card {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.el-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mb20 {
  margin-bottom: 20px;
}

.quick-entry-card {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
}

.part-summary-card {
  border: 1px solid var(--el-border-color-lighter);
}

.part-summary-card__label {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.part-summary-card__value {
  margin-top: 8px;
  color: var(--el-text-color-primary);
  font-size: 20px;
  font-weight: 600;
}

.part-summary-card__meta {
  margin-top: 8px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}

.mb16 {
  margin-bottom: 16px;
}

.process-hour-stat {
  height: 100%;
  padding: 16px;
  border-radius: 12px;
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-light);
}

.process-hour-stat__label {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.process-hour-stat__value {
  margin-top: 8px;
  color: var(--el-text-color-primary);
  font-size: 24px;
  font-weight: 600;
  line-height: 1.3;
}

.process-hour-stat__value--small {
  font-size: 18px;
}

.quick-entry-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.quick-entry-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.quick-entry-desc {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.quick-entry-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.info-card {
  height: 100%;
}

.progress-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 240px;
  height: 100%;
}

.percentage-value {
  display: block;
  font-size: 24px;
  font-weight: 700;
}

.percentage-label {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.status-summary {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 20px;
}

.progress-stats {
  display: flex;
  justify-content: center;
  gap: 40px;
  margin-top: 20px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #409eff;
}

.el-descriptions :deep(.el-descriptions__label) {
  width: 120px !important;
}
</style>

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

    <div class="tabs-section">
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
              <el-input v-model="bomForm.moldId" placeholder="模具ID" disabled />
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
import { listBom, addBom, updateBom, delBom, getBom } from '@/api/system/bom'
import { listMaterial } from '@/api/master/material'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const part = ref({})
const activeTab = ref('bom')
const bomList = ref([])
const materialOptions = ref([])

const bomDialogVisible = ref(false)
const bomDialogTitle = ref('新增BOM')
const bomSubmitting = ref(false)
const bomFormRef = ref()
const bomForm = ref(newBomForm())

const statusLabel = computed(() => {
  const map = {
    pending: '待开始',
    machining: '加工中',
    completed: '已完成',
    designing: '设计中',
  }
  return map[part.value.status] || part.value.status || '-'
})

const statusTagType = computed(() => {
  const map = {
    pending: 'info',
    machining: 'warning',
    completed: 'success',
    designing: 'primary',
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
    await getBomList()
  } finally {
    loading.value = false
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

function handleBomDetail() {
  ElMessage.info('BOM详情功能待完善')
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

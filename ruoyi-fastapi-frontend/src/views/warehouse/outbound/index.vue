<template>
  <div class="app-container">
    <el-card shadow="never" class="mb16">
      <template #header>
        <div class="section-header">
          <span>出库信息</span>
          <el-button link type="primary" @click="resetForm">重置</el-button>
        </div>
      </template>
      <el-form ref="outboundFormRef" :model="outboundForm" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="出库仓库" prop="warehouse">
              <el-select
                v-model="outboundForm.warehouse"
                placeholder="请选择出库仓库"
                filterable
                clearable
                style="width: 100%"
                @change="handleWarehouseChange"
              >
                <el-option
                  v-for="item in warehouseOptions"
                  :key="item.id"
                  :label="item.warehouseName"
                  :value="item.warehouseName"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="出库日期" prop="outboundDate">
              <el-date-picker
                v-model="outboundForm.outboundDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择出库日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="用途" prop="purpose">
              <el-input v-model="outboundForm.purpose" placeholder="例如：生产领料" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="outboundForm.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <el-alert
        title="出库流程为：先选择物料，再查看该物料在当前仓库下的可用批次，最后按批次填写出库数量。"
        type="info"
        :closable="false"
        show-icon
      />
    </el-card>

    <el-row :gutter="16">
      <el-col :span="11">
        <el-card shadow="never" class="panel-card">
          <template #header>
            <div class="section-header">
              <span>第一步：选择物料</span>
              <div class="toolbar-inline">
                <el-button type="primary" link @click="loadMaterialList">搜索</el-button>
                <el-button link @click="resetMaterialQuery">重置</el-button>
              </div>
            </div>
          </template>

          <el-form :model="materialQuery" :inline="true" class="compact-form">
            <el-form-item label="物料编号">
              <el-input
                v-model="materialQuery.materialNo"
                placeholder="请输入物料编号"
                clearable
                style="width: 180px"
                @keyup.enter="loadMaterialList"
              />
            </el-form-item>
            <el-form-item label="物料名称">
              <el-input
                v-model="materialQuery.materialName"
                placeholder="请输入物料名称"
                clearable
                style="width: 180px"
                @keyup.enter="loadMaterialList"
              />
            </el-form-item>
          </el-form>

          <el-table
            v-loading="materialLoading"
            :data="materialList"
            height="420"
            highlight-current-row
            @current-change="handleMaterialCurrentChange"
          >
            <el-table-column label="物料编号" prop="materialNo" min-width="140" />
            <el-table-column label="物料名称" prop="materialName" min-width="180" :show-overflow-tooltip="true" />
            <el-table-column label="规格型号" prop="specification" min-width="140" :show-overflow-tooltip="true" />
            <el-table-column label="库存" prop="stockQuantity" width="90" />
            <el-table-column label="单位" prop="unit" width="80" />
            <el-table-column label="操作" width="88" align="center">
              <template #default="scope">
                <el-button type="primary" link @click="selectMaterial(scope.row)">选择</el-button>
              </template>
            </el-table-column>
          </el-table>

          <div v-if="selectedMaterial" class="selected-material">
            <div class="selected-title">已选物料</div>
            <div class="selected-line">{{ selectedMaterial.materialNo }} / {{ selectedMaterial.materialName }}</div>
            <div class="selected-line muted">{{ selectedMaterial.specification || '无规格' }}</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="13">
        <el-card shadow="never" class="panel-card">
          <template #header>
            <div class="section-header">
              <span>第二步：选择该物料的批次</span>
              <div class="toolbar-inline">
                <el-button type="primary" link @click="loadBatchList">刷新批次</el-button>
                <el-button link @click="resetBatchQuery">重置</el-button>
              </div>
            </div>
          </template>

          <el-form :model="batchQuery" :inline="true" class="compact-form">
            <el-form-item label="批次号">
              <el-input
                v-model="batchQuery.batchNo"
                placeholder="请输入批次号"
                clearable
                style="width: 220px"
                @keyup.enter="loadBatchList"
              />
            </el-form-item>
          </el-form>

          <div v-if="!selectedMaterial" class="empty-hint">
            请先在左侧选择物料，再查看该物料下的可用批次。
          </div>
          <div v-else-if="!outboundForm.warehouse" class="empty-hint">
            请先选择出库仓库。
          </div>
          <el-table v-else v-loading="batchLoading" :data="batchList" height="420">
            <el-table-column label="批次号" prop="batchNo" min-width="150" />
            <el-table-column label="仓库" prop="warehouse" width="120" />
            <el-table-column label="可用库存" prop="remainingQuantity" width="110" />
            <el-table-column label="单价" prop="unitPrice" width="100">
              <template #default="scope">
                <span>{{ formatMoney(scope.row.unitPrice) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="供应商" prop="partnerName" min-width="140" :show-overflow-tooltip="true" />
            <el-table-column label="操作" width="88" align="center">
              <template #default="scope">
                <el-button type="primary" link @click="addBatch(scope.row)">加入</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="mt16">
      <template #header>
        <div class="section-header">
          <span>第三步：填写出库明细</span>
          <div class="summary-inline">
            <span>总数量：{{ formatNumber(totalQuantity, 3) }}</span>
            <span>总金额：{{ formatMoney(totalAmount) }}</span>
          </div>
        </div>
      </template>

      <el-table :data="detailList" border>
        <el-table-column type="index" label="序号" width="60" align="center" />
        <el-table-column label="物料编号" prop="materialNo" min-width="120" />
        <el-table-column label="物料名称" prop="materialName" min-width="160" :show-overflow-tooltip="true" />
        <el-table-column label="批次号" prop="batchNo" min-width="140" />
        <el-table-column label="仓库" prop="warehouse" width="120" />
        <el-table-column label="可用库存" prop="remainingQuantity" width="100" />
        <el-table-column label="单位" prop="unit" width="70" />
        <el-table-column label="单价" width="100">
          <template #default="scope">
            <span>{{ formatMoney(scope.row.unitPrice) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="出库数量" width="140">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.outboundQuantity"
              :min="0"
              :max="Number(scope.row.remainingQuantity || 0)"
              :precision="3"
              :step="1"
              controls-position="right"
              style="width: 120px"
              @change="handleDetailChange(scope.row)"
            />
          </template>
        </el-table-column>
        <el-table-column label="金额" width="120">
          <template #default="scope">
            <span>{{ formatMoney(lineAmount(scope.row)) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="备注" min-width="160">
          <template #default="scope">
            <el-input v-model="scope.row.remark" placeholder="请输入备注" maxlength="200" show-word-limit />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="88" align="center">
          <template #default="scope">
            <el-button type="danger" link @click="removeDetail(scope.$index)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="!detailList.length" class="empty-hint detail-empty">
        还没有加入任何批次，请先从上方批次列表中选择。
      </div>

      <div class="submit-bar">
        <el-button type="primary" :loading="submitLoading" @click="submitOutbound" v-hasPermi="['material:outbound:add']">
          提交出库单
        </el-button>
      </div>
    </el-card>

    <el-card shadow="never" class="mt16">
      <template #header>
        <div class="section-header">
          <span>最近出库记录</span>
          <el-button link type="primary" @click="loadRecentList">刷新</el-button>
        </div>
      </template>

      <el-table v-loading="recentLoading" :data="recentList">
        <el-table-column label="出库单号" prop="recordNo" min-width="160" />
        <el-table-column label="仓库" prop="warehouse" width="120" />
        <el-table-column label="总数量" prop="totalQuantity" width="100" />
        <el-table-column label="总金额" width="120">
          <template #default="scope">
            <span>{{ formatMoney(scope.row.totalAmount) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="出库日期" min-width="140">
          <template #default="scope">
            <span>{{ formatDate(scope.row.recordDate) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="用途" prop="purpose" min-width="160" :show-overflow-tooltip="true" />
        <el-table-column label="明细摘要" prop="detailSummary" min-width="260" :show-overflow-tooltip="true" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup name="MaterialOutbound">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { listMaterial } from '@/api/master/material'
import { listWarehouse } from '@/api/master/warehouse'
import {
  listMaterialOutboundBatches,
  listMaterialOutboundRecent,
  saveMaterialOutbound
} from '@/api/material/outbound'

const outboundFormRef = ref()
const materialLoading = ref(false)
const batchLoading = ref(false)
const submitLoading = ref(false)
const recentLoading = ref(false)

const warehouseOptions = ref([])
const materialList = ref([])
const batchList = ref([])
const recentList = ref([])
const detailList = ref([])
const selectedMaterial = ref(null)

const outboundForm = reactive({
  warehouse: '',
  outboundDate: formatDateValue(new Date()),
  purpose: '',
  remark: ''
})

const materialQuery = reactive({
  pageNum: 1,
  pageSize: 20,
  materialNo: '',
  materialName: ''
})

const batchQuery = reactive({
  batchNo: ''
})

const rules = {
  warehouse: [{ required: true, message: '请选择出库仓库', trigger: 'change' }],
  outboundDate: [{ required: true, message: '请选择出库日期', trigger: 'change' }]
}

const totalQuantity = computed(() =>
  detailList.value.reduce((sum, item) => sum + Number(item.outboundQuantity || 0), 0)
)
const totalAmount = computed(() =>
  detailList.value.reduce((sum, item) => sum + lineAmount(item), 0)
)

function formatDateValue(date) {
  const year = date.getFullYear()
  const month = `${date.getMonth() + 1}`.padStart(2, '0')
  const day = `${date.getDate()}`.padStart(2, '0')
  return `${year}-${month}-${day}`
}

function formatDate(value) {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return `${date.getFullYear()}-${`${date.getMonth() + 1}`.padStart(2, '0')}-${`${date.getDate()}`.padStart(2, '0')}`
}

function formatNumber(value, precision = 2) {
  const numberValue = Number(value || 0)
  if (Number.isNaN(numberValue)) return '0'
  return numberValue.toFixed(precision).replace(/\.?0+$/, '') || '0'
}

function formatMoney(value) {
  return formatNumber(value, 2)
}

function normalizeMaterialRow(source = {}) {
  return {
    id: source.id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    unit: source.unit,
    stockQuantity: source.stockQuantity ?? source.stock_quantity ?? 0,
    unitPrice: source.unitPrice ?? source.unit_price ?? 0
  }
}

function normalizeBatchRow(source = {}) {
  return {
    id: source.id,
    batchNo: source.batchNo ?? source.batch_no,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    unit: source.unit,
    remainingQuantity: Number(source.remainingQuantity ?? source.remaining_quantity ?? 0),
    unitPrice: Number(source.unitPrice ?? source.unit_price ?? 0),
    warehouse: source.warehouse,
    partnerName: source.partnerName ?? source.partner_name
  }
}

function lineAmount(row) {
  return Number(row.outboundQuantity || 0) * Number(row.unitPrice || 0)
}

async function loadWarehouseOptions() {
  const response = await listWarehouse({ pageNum: 1, pageSize: 1000 })
  warehouseOptions.value = response.rows || []
}

async function loadMaterialList() {
  materialLoading.value = true
  try {
    const response = await listMaterial({
      pageNum: 1,
      pageSize: materialQuery.pageSize,
      status: "active",
      materialNo: materialQuery.materialNo || undefined,
      materialName: materialQuery.materialName || undefined
    })
    materialList.value = (response.rows || []).map((item) => normalizeMaterialRow(item))
  } finally {
    materialLoading.value = false
  }
}

async function loadBatchList() {
  if (!selectedMaterial.value) {
    batchList.value = []
    return
  }
  if (!outboundForm.warehouse) {
    batchList.value = []
    return
  }
  batchLoading.value = true
  try {
    const response = await listMaterialOutboundBatches({
      limit: 100,
      q: batchQuery.batchNo || undefined,
      warehouse: outboundForm.warehouse,
      materialId: selectedMaterial.value.id
    })
    batchList.value = (response.rows || []).map((item) => normalizeBatchRow(item))
  } finally {
    batchLoading.value = false
  }
}

async function loadRecentList() {
  recentLoading.value = true
  try {
    const response = await listMaterialOutboundRecent({ limit: 10 })
    recentList.value = response.rows || []
  } finally {
    recentLoading.value = false
  }
}

function handleMaterialCurrentChange(row) {
  selectedMaterial.value = row || null
}

async function selectMaterial(row) {
  selectedMaterial.value = row
  await loadBatchList()
}

function handleWarehouseChange() {
  batchList.value = []
  detailList.value = []
  if (selectedMaterial.value) {
    loadBatchList()
  }
}

function resetMaterialQuery() {
  materialQuery.materialNo = ''
  materialQuery.materialName = ''
  loadMaterialList()
}

function resetBatchQuery() {
  batchQuery.batchNo = ''
  loadBatchList()
}

function addBatch(row) {
  if (!outboundForm.warehouse) {
    ElMessage.warning('请先选择出库仓库')
    return
  }
  const existed = detailList.value.find((item) => String(item.batchId) === String(row.id))
  if (existed) {
    ElMessage.warning('该批次已在出库明细中')
    return
  }
  detailList.value.push({
    batchId: row.id,
    batchNo: row.batchNo,
    materialId: row.materialId,
    materialNo: row.materialNo,
    materialName: row.materialName,
    specification: row.specification,
    unit: row.unit,
    remainingQuantity: row.remainingQuantity,
    unitPrice: row.unitPrice,
    warehouse: row.warehouse,
    outboundQuantity: 0,
    remark: ''
  })
}

function removeDetail(index) {
  detailList.value.splice(index, 1)
}

function handleDetailChange(row) {
  const maxQuantity = Number(row.remainingQuantity || 0)
  if (Number(row.outboundQuantity || 0) > maxQuantity) {
    row.outboundQuantity = maxQuantity
  }
  if (Number(row.outboundQuantity || 0) < 0) {
    row.outboundQuantity = 0
  }
}

function buildSubmitPayload() {
  return {
    warehouse: outboundForm.warehouse,
    outboundDate: outboundForm.outboundDate,
    purpose: outboundForm.purpose || null,
    remark: outboundForm.remark || null,
    detailList: detailList.value
      .filter((item) => Number(item.outboundQuantity || 0) > 0)
      .map((item) => ({
        batchId: item.batchId,
        outboundQuantity: Number(Number(item.outboundQuantity || 0).toFixed(3)),
        remark: item.remark || null
      }))
  }
}

async function submitOutbound() {
  try {
    await outboundFormRef.value.validate()
  } catch {
    return
  }
  if (!detailList.value.length) {
    ElMessage.warning('请先添加出库批次')
    return
  }
  const invalidRow = detailList.value.find((item) => {
    const quantity = Number(item.outboundQuantity || 0)
    return quantity <= 0 || quantity > Number(item.remainingQuantity || 0)
  })
  if (invalidRow) {
    ElMessage.warning(`请检查批次 ${invalidRow.batchNo} 的出库数量`)
    return
  }
  submitLoading.value = true
  try {
    await saveMaterialOutbound(buildSubmitPayload())
    ElMessage.success('出库单提交成功')
    resetForm()
    await Promise.all([loadMaterialList(), loadRecentList()])
  } finally {
    submitLoading.value = false
  }
}

function resetForm() {
  outboundFormRef.value?.resetFields()
  outboundForm.warehouse = ''
  outboundForm.outboundDate = formatDateValue(new Date())
  outboundForm.purpose = ''
  outboundForm.remark = ''
  selectedMaterial.value = null
  batchQuery.batchNo = ''
  batchList.value = []
  detailList.value = []
}

onMounted(async () => {
  await Promise.all([loadWarehouseOptions(), loadMaterialList(), loadRecentList()])
})
</script>

<style scoped>
.mb16 {
  margin-bottom: 16px;
}

.mt16 {
  margin-top: 16px;
}

.panel-card {
  min-height: 620px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.toolbar-inline,
.summary-inline {
  display: flex;
  align-items: center;
  gap: 12px;
}

.compact-form {
  margin-bottom: 12px;
}

.selected-material {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 8px;
  background: #f4f8ff;
  border: 1px solid #d9ecff;
}

.selected-title {
  margin-bottom: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #409eff;
}

.selected-line {
  line-height: 22px;
}

.muted {
  color: var(--el-text-color-secondary);
}

.empty-hint {
  height: 420px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-secondary);
  border: 1px dashed var(--el-border-color);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
}

.detail-empty {
  height: 80px;
  margin-top: 12px;
}

.submit-bar {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

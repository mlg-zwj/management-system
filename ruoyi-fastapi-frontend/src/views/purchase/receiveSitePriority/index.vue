<template>
  <div class="app-container purchase-receive-site-priority-page">
    <div class="page-header">
      <div>
        <h2>收货供应商</h2>
        <p>维护某个收货点下供应商的优先级与排序规则。</p>
      </div>
      <el-button type="primary" @click="handleAdd">新增优先级</el-button>
    </div>

    <el-form :inline="true" :model="queryForm" class="query-form">
      <el-form-item label="收货点">
        <el-select v-model="queryForm.receiveSiteId" placeholder="全部" clearable filterable style="width: 220px">
          <el-option v-for="item in receiveSiteOptions" :key="item.id" :label="item.siteName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="供应商">
        <el-select v-model="queryForm.supplierId" placeholder="全部" clearable filterable style="width: 220px">
          <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="类型">
        <el-select v-model="queryForm.priorityType" placeholder="全部" clearable style="width: 140px">
          <el-option label="主选" value="preferred" />
          <el-option label="备选" value="backup" />
          <el-option label="普通" value="normal" />
          <el-option label="禁用" value="disabled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="handleSearch">查询</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="rows" border>
      <el-table-column prop="receiveSiteName" label="收货点" min-width="180" />
      <el-table-column prop="supplierName" label="供应商" min-width="180" />
      <el-table-column prop="priorityLevel" label="优先级" width="100" />
      <el-table-column prop="priorityTypeLabel" label="类型" width="120" />
      <el-table-column prop="remark" label="备注" min-width="220" show-overflow-tooltip />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-show="total > 0"
        :current-page="pageNum"
        :page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        background
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="handleCurrentChange"
        @size-change="handleSizeChange"
      />
    </div>

    <el-dialog v-model="dialogOpen" :title="dialogTitle" width="620px" append-to-body>
      <el-form :model="form" label-width="110px">
        <el-form-item label="收货点">
          <el-select v-model="form.receiveSiteId" placeholder="请选择收货点" filterable style="width: 100%" @change="handleReceiveSiteChange">
            <el-option v-for="item in receiveSiteOptions" :key="item.id" :label="item.siteName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="供应商">
          <el-select v-model="form.supplierId" placeholder="请选择供应商" filterable style="width: 100%" @change="handleSupplierChange">
            <el-option v-for="item in supplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="form.priorityLevel" :min="1" :max="99" style="width: 100%" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.priorityType" placeholder="请选择类型" style="width: 100%">
            <el-option label="主选" value="preferred" />
            <el-option label="备选" value="backup" />
            <el-option label="普通" value="normal" />
            <el-option label="禁用" value="disabled" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { listProcureSupplier } from '@/api/master/procureSupplier'
import { listReceiveSite } from '@/api/purchase/receiveSite'
import {
  addReceiveSitePriority,
  listReceiveSitePriority,
  updateReceiveSitePriority
} from '@/api/purchase/receiveSitePriority'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(10)
const dialogOpen = ref(false)
const submitting = ref(false)
const editingId = ref(null)
const receiveSiteOptions = ref([])
const supplierOptions = ref([])
const queryForm = ref({
  receiveSiteId: undefined,
  supplierId: undefined,
  priorityType: undefined
})
const form = ref(createEmptyForm())

const dialogTitle = computed(() => (editingId.value ? '编辑收货供应商' : '新增收货供应商'))

function createEmptyForm() {
  return {
    id: undefined,
    receiveSiteId: undefined,
    receiveSiteName: '',
    supplierId: undefined,
    supplierName: '',
    priorityLevel: 1,
    priorityType: 'preferred',
    remark: ''
  }
}

function normalizeRow(item = {}) {
  return {
    id: Number(item.id || 0),
    supplierId: item.supplierId ?? item.supplier_id,
    supplierName: item.supplierName ?? item.supplier_name ?? '',
    receiveSiteId: item.receiveSiteId ?? item.receive_site_id,
    receiveSiteName: item.receiveSiteName ?? item.receive_site_name ?? '',
    priorityLevel: item.priorityLevel ?? item.priority_level,
    priorityType: item.priorityType ?? item.priority_type ?? '',
    priorityTypeLabel: item.priorityTypeLabel ?? item.priority_type_label ?? priorityTypeLabel(item.priorityType ?? item.priority_type ?? ''),
    remark: item.remark ?? ''
  }
}

function priorityTypeLabel(value) {
  if (value === 'preferred') return '主选'
  if (value === 'backup') return '备选'
  if (value === 'disabled') return '禁用'
  if (value === 'normal') return '普通'
  return value || '-'
}

async function loadRows() {
  loading.value = true
  try {
    const response = await listReceiveSitePriority({ pageNum: pageNum.value, pageSize: pageSize.value, ...queryForm.value })
    const payload = response?.data ?? response ?? {}
    const source = payload.rows || payload.data?.rows || payload.data || []
    total.value = Number(payload.total ?? payload.data?.total ?? 0)
    rows.value = (source || []).map(item => normalizeRow(item))
  } catch (error) {
    ElMessage.error(error?.message || '加载收货供应商失败')
  } finally {
    loading.value = false
  }
}

async function handleSearch() {
  pageNum.value = 1
  await loadRows()
}

async function handleCurrentChange(value) {
  pageNum.value = value
  await loadRows()
}

async function handleSizeChange(value) {
  pageSize.value = value
  pageNum.value = 1
  await loadRows()
}

async function loadOptions() {
  const [siteResponse, supplierResponse] = await Promise.all([
    listReceiveSite({ pageNum: 1, pageSize: 200, status: 'active' }),
    listProcureSupplier({ pageSize: 1000 })
  ])
  const siteRows = siteResponse?.rows || siteResponse?.data?.rows || siteResponse?.data || siteResponse || []
  const supplierRows = supplierResponse?.rows || supplierResponse?.data?.rows || supplierResponse?.data || supplierResponse || []
  receiveSiteOptions.value = siteRows.map(item => ({
    id: Number(item.id || 0),
    siteName: item.siteName ?? item.site_name ?? ''
  }))
  supplierOptions.value = supplierRows.map(item => ({
    id: Number(item.id || 0),
    partnerName: item.partnerName ?? item.partner_name ?? ''
  }))
}

function handleAdd() {
  editingId.value = null
  form.value = createEmptyForm()
  dialogOpen.value = true
}

function handleEdit(row) {
  editingId.value = row.id
  form.value = {
    id: row.id,
    receiveSiteId: row.receiveSiteId,
    receiveSiteName: row.receiveSiteName,
    supplierId: row.supplierId,
    supplierName: row.supplierName,
    priorityLevel: row.priorityLevel,
    priorityType: row.priorityType,
    remark: row.remark
  }
  dialogOpen.value = true
}

function handleReceiveSiteChange(value) {
  const matched = receiveSiteOptions.value.find(item => item.id === value)
  form.value.receiveSiteName = matched?.siteName || ''
}

function handleSupplierChange(value) {
  const matched = supplierOptions.value.find(item => item.id === value)
  form.value.supplierName = matched?.partnerName || ''
}

async function submitForm() {
  if (!form.value.receiveSiteId || !form.value.supplierId) {
    ElMessage.warning('请先选择收货点和供应商')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await updateReceiveSitePriority({ ...form.value })
      ElMessage.success('收货供应商已修改')
    } else {
      await addReceiveSitePriority({ ...form.value })
      ElMessage.success('优先级已新增')
    }
    dialogOpen.value = false
    await loadRows()
  } catch (error) {
    ElMessage.error(error?.message || '保存优先级失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadRows()
  loadOptions()
})
</script>

<style scoped>
.purchase-receive-site-priority-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  padding: 20px 24px;
  border: 1px solid #e3e8f1;
  border-radius: 18px;
  background: #fff;
}

.page-header h2,
.page-header p {
  margin: 0;
}

.page-header p {
  margin-top: 6px;
  color: #64748b;
}

.query-form {
  margin-bottom: 12px;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>

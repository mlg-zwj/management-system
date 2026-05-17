<template>
  <div class="app-container">
    <div class="page-header">
      <div>
        <h2>收货点供应商优先级</h2>
        <p>维护某个收货点下供应商的主选、备选和排序等级。</p>
      </div>
      <el-button type="primary" @click="handleAdd">新增优先级</el-button>
    </div>

    <el-table v-loading="loading" :data="rows" border>
      <el-table-column prop="receiveSiteId" label="收货点ID" width="120" />
      <el-table-column prop="supplierId" label="供应商ID" width="120" />
      <el-table-column prop="priorityLevel" label="优先级" width="100" />
      <el-table-column prop="priorityType" label="类型" width="120" />
      <el-table-column prop="remark" label="备注" min-width="220" show-overflow-tooltip />
    </el-table>

    <el-dialog v-model="dialogOpen" title="新增收货点优先级" width="620px" append-to-body>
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
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { listPartner } from '@/api/system/partner'
import { listReceiveSite } from '@/api/purchase/receiveSite'
import { addReceiveSitePriority, listReceiveSitePriority } from '@/api/purchase/receiveSitePriority'

const loading = ref(false)
const rows = ref([])
const dialogOpen = ref(false)
const submitting = ref(false)
const receiveSiteOptions = ref([])
const supplierOptions = ref([])
const form = ref(createEmptyForm())

function createEmptyForm() {
  return {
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
    receiveSiteId: item.receiveSiteId ?? item.receive_site_id,
    priorityLevel: item.priorityLevel ?? item.priority_level,
    priorityType: item.priorityType ?? item.priority_type ?? '',
    remark: item.remark ?? ''
  }
}

async function loadRows() {
  loading.value = true
  try {
    const response = await listReceiveSitePriority({ pageNum: 1, pageSize: 500 })
    const source = response?.rows || response?.data?.rows || response?.data || response || []
    rows.value = (source || []).map(item => normalizeRow(item))
  } catch (error) {
    ElMessage.error(error?.message || '加载收货点优先级失败')
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  const [siteResponse, supplierResponse] = await Promise.all([
    listReceiveSite({ pageNum: 1, pageSize: 200, status: 'active' }),
    listPartner({ pageSize: 1000, partnerType: 2 })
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
  form.value = createEmptyForm()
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
    await addReceiveSitePriority({ ...form.value })
    ElMessage.success('优先级已新增')
    dialogOpen.value = false
    await loadRows()
  } catch (error) {
    ElMessage.error(error?.message || '新增优先级失败')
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
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.page-header h2 {
  margin: 0 0 6px;
}

.page-header p {
  margin: 0;
  color: #64748b;
}
</style>

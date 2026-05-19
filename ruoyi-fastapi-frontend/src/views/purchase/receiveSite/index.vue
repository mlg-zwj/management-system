<template>
  <div class="app-container purchase-receive-site-page">
    <div class="page-header">
      <div>
        <h2>收货点</h2>
        <p>维护本厂与委外收货点，供拆单分组和采购决策使用。</p>
      </div>
      <el-button type="primary" @click="handleAdd">新增收货点</el-button>
    </div>

    <el-form :inline="true" :model="queryForm" class="query-form">
      <el-form-item label="编码">
        <el-input v-model="queryForm.siteCode" placeholder="请输入编码" clearable style="width: 180px" />
      </el-form-item>
      <el-form-item label="名称">
        <el-input v-model="queryForm.siteName" placeholder="请输入名称" clearable style="width: 180px" />
      </el-form-item>
      <el-form-item label="类型">
        <el-select v-model="queryForm.siteType" placeholder="全部" clearable style="width: 140px">
          <el-option label="本厂" value="factory" />
          <el-option label="委外点" value="outsource" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="queryForm.status" placeholder="全部" clearable style="width: 140px">
          <el-option label="启用" value="active" />
          <el-option label="停用" value="inactive" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="loadRows">查询</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="rows" border>
      <el-table-column prop="siteCode" label="编码" min-width="120" />
      <el-table-column prop="siteName" label="收货点" min-width="180" />
      <el-table-column prop="siteTypeLabel" label="类型" width="100" />
      <el-table-column prop="statusLabel" label="状态" width="100" />
      <el-table-column prop="address" label="地址" min-width="260" show-overflow-tooltip />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogOpen" :title="dialogTitle" width="560px" append-to-body>
      <el-form :model="form" label-width="100px">
        <el-form-item label="编码">
          <el-input v-model="form.siteCode" placeholder="请输入编码" />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="form.siteName" placeholder="请输入收货点名称" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.siteType" placeholder="请选择类型" style="width: 100%">
            <el-option label="本厂" value="factory" />
            <el-option label="委外点" value="outsource" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
            <el-option label="启用" value="active" />
            <el-option label="停用" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" type="textarea" :rows="3" placeholder="请输入详细地址" />
        </el-form-item>
        <el-form-item label="联系人">
          <el-input v-model="form.contactName" placeholder="请输入联系人" />
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.contactPhone" placeholder="请输入联系电话" />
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
import { addReceiveSite, listReceiveSite, updateReceiveSite } from '@/api/purchase/receiveSite'

const loading = ref(false)
const rows = ref([])
const dialogOpen = ref(false)
const submitting = ref(false)
const editingId = ref(null)
const queryForm = ref({
  siteCode: '',
  siteName: '',
  siteType: '',
  status: ''
})
const form = ref(createEmptyForm())

const dialogTitle = computed(() => (editingId.value ? '编辑收货点' : '新增收货点'))

function createEmptyForm() {
  return {
    id: undefined,
    siteCode: '',
    siteName: '',
    siteType: 'factory',
    status: 'active',
    address: '',
    contactName: '',
    contactPhone: ''
  }
}

function normalizeRow(item = {}) {
  const siteType = item.siteType ?? item.site_type ?? ''
  const status = item.status ?? ''
  return {
    id: Number(item.id || 0),
    siteCode: item.siteCode ?? item.site_code ?? '',
    siteName: item.siteName ?? item.site_name ?? '',
    siteType,
    siteTypeLabel: siteType === 'outsource' ? '委外点' : siteType === 'factory' ? '本厂' : siteType || '-',
    status,
    statusLabel: status === 'active' ? '启用' : status === 'inactive' ? '停用' : status || '-',
    address: item.address ?? '',
    contactName: item.contactName ?? item.contact_name ?? '',
    contactPhone: item.contactPhone ?? item.contact_phone ?? ''
  }
}

async function loadRows() {
  loading.value = true
  try {
    const response = await listReceiveSite({ pageNum: 1, pageSize: 200, ...queryForm.value })
    const source = response?.rows || response?.data?.rows || response?.data || response || []
    rows.value = (source || []).map(item => normalizeRow(item))
  } catch (error) {
    ElMessage.error(error?.message || '加载收货点失败')
  } finally {
    loading.value = false
  }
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
    siteCode: row.siteCode,
    siteName: row.siteName,
    siteType: row.siteType,
    status: row.status,
    address: row.address,
    contactName: row.contactName,
    contactPhone: row.contactPhone
  }
  dialogOpen.value = true
}

async function submitForm() {
  if (!form.value.siteCode || !form.value.siteName || !form.value.siteType || !form.value.status) {
    ElMessage.warning('请先填写编码、名称、类型和状态')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await updateReceiveSite({ ...form.value })
      ElMessage.success('收货点已修改')
    } else {
      await addReceiveSite({ ...form.value })
      ElMessage.success('收货点已新增')
    }
    dialogOpen.value = false
    await loadRows()
  } catch (error) {
    ElMessage.error(error?.message || '保存收货点失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadRows()
})
</script>

<style scoped>
.purchase-receive-site-page {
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
</style>

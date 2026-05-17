<template>
  <div class="app-container">
    <div class="page-header">
      <div>
        <h2>收货点配置</h2>
        <p>维护本厂和委外点，供拆单分组与采购决策使用。</p>
      </div>
      <el-button type="primary" @click="handleAdd">新增收货点</el-button>
    </div>

    <el-table v-loading="loading" :data="rows" border>
      <el-table-column prop="siteCode" label="编码" min-width="120" />
      <el-table-column prop="siteName" label="收货点" min-width="180" />
      <el-table-column prop="siteTypeLabel" label="类型" width="100" />
      <el-table-column prop="address" label="地址" min-width="260" show-overflow-tooltip />
    </el-table>

    <el-dialog v-model="dialogOpen" title="新增收货点" width="560px" append-to-body>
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
        <el-form-item label="地址">
          <el-input v-model="form.address" type="textarea" :rows="3" placeholder="请输入详细地址" />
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
import { addReceiveSite, listReceiveSite } from '@/api/purchase/receiveSite'

const loading = ref(false)
const rows = ref([])
const dialogOpen = ref(false)
const submitting = ref(false)
const form = ref(createEmptyForm())

function createEmptyForm() {
  return {
    siteCode: '',
    siteName: '',
    siteType: 'factory',
    address: ''
  }
}

function normalizeRow(item = {}) {
  const siteType = item.siteType ?? item.site_type ?? ''
  return {
    id: Number(item.id || 0),
    siteCode: item.siteCode ?? item.site_code ?? '',
    siteName: item.siteName ?? item.site_name ?? '',
    siteType,
    siteTypeLabel: siteType === 'outsource' ? '委外点' : siteType === 'factory' ? '本厂' : siteType || '-',
    address: item.address ?? ''
  }
}

async function loadRows() {
  loading.value = true
  try {
    const response = await listReceiveSite({ pageNum: 1, pageSize: 200, status: 'active' })
    const source = response?.rows || response?.data?.rows || response?.data || response || []
    rows.value = (source || []).map(item => normalizeRow(item))
  } catch (error) {
    ElMessage.error(error?.message || '加载收货点失败')
  } finally {
    loading.value = false
  }
}

function handleAdd() {
  form.value = createEmptyForm()
  dialogOpen.value = true
}

async function submitForm() {
  if (!form.value.siteCode || !form.value.siteName || !form.value.siteType) {
    ElMessage.warning('请先填写编码、名称和类型')
    return
  }
  submitting.value = true
  try {
    await addReceiveSite({ ...form.value, status: 'active' })
    ElMessage.success('收货点已新增')
    dialogOpen.value = false
    await loadRows()
  } catch (error) {
    ElMessage.error(error?.message || '新增收货点失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadRows()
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

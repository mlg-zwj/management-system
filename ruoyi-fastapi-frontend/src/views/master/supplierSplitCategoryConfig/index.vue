<template>
  <div class="app-container supplier-split-category-config-page">
    <div class="page-header">
      <div>
        <h2>供应商分组配置</h2>
        <p>维护供应商在不同物料品类和分组下的参与状态与优先级。</p>
      </div>
      <el-button type="primary" @click="handleAdd">新增配置</el-button>
    </div>

    <el-form :inline="true" :model="queryForm" class="query-form">
      <el-form-item label="物料品类">
        <el-select v-model="queryForm.materialCategory" clearable placeholder="全部" style="width: 180px">
          <el-option label="钢料" value="steel_plate" />
          <el-option label="五金" value="hardware_standard" />
        </el-select>
      </el-form-item>
      <el-form-item label="分组名">
        <el-input v-model="queryForm.categoryName" clearable placeholder="请输入分组名" style="width: 220px" />
      </el-form-item>
      <el-form-item label="启用状态">
        <el-select v-model="queryForm.enabled" clearable placeholder="全部" style="width: 140px">
          <el-option label="启用" :value="1" />
          <el-option label="停用" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="loadRows">查询</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="rows" border>
      <el-table-column prop="materialCategory" label="物料品类" width="140">
        <template #default="{ row }">{{ materialCategoryLabel(row.materialCategory) }}</template>
      </el-table-column>
      <el-table-column prop="categoryName" label="分组名" min-width="160" />
      <el-table-column prop="priorityNo" label="优先级" width="100" />
      <el-table-column prop="supplierName" label="供应商" min-width="180" />
      <el-table-column prop="enabledLabel" label="启用" width="100" />
      <el-table-column prop="remark" label="备注" min-width="220" show-overflow-tooltip />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogOpen" :title="dialogTitle" width="620px" append-to-body>
      <el-form :model="form" label-width="100px">
        <el-form-item label="物料品类">
          <el-select v-model="form.materialCategory" placeholder="请选择物料品类" style="width: 100%">
            <el-option label="钢料" value="steel_plate" />
            <el-option label="五金" value="hardware_standard" />
          </el-select>
        </el-form-item>
        <el-form-item label="分组名">
          <el-input v-model="form.categoryName" placeholder="请输入分组名" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="form.priorityNo" :min="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="供应商">
          <el-input v-model="form.supplierName" placeholder="请输入该分组下的供应商名称" />
        </el-form-item>
        <el-form-item label="供应商ID">
          <el-input-number v-model="form.supplierId" :min="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="启用状态">
          <el-select v-model="form.enabled" style="width: 100%">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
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
import {
  addSupplierSplitCategoryConfig,
  listSupplierSplitCategoryConfig,
  updateSupplierSplitCategoryConfig
} from '@/api/master/supplierSplitCategoryConfig'

const loading = ref(false)
const rows = ref([])
const dialogOpen = ref(false)
const submitting = ref(false)
const editingId = ref(null)
const queryForm = ref({
  materialCategory: '',
  categoryName: '',
  enabled: undefined
})
const form = ref(createEmptyForm())

const dialogTitle = computed(() => (editingId.value ? '编辑供应商分组配置' : '新增供应商分组配置'))

function createEmptyForm() {
  return {
    id: undefined,
    supplierId: undefined,
    supplierName: '',
    materialCategory: 'steel_plate',
    categoryName: '',
    enabled: 1,
    priorityNo: undefined,
    remark: ''
  }
}

function normalizeRow(item = {}) {
  const enabled = item.enabled ?? item.enabled_flag ?? 0
  return {
    id: Number(item.id || 0),
    supplierId: item.supplierId ?? item.supplier_id,
    supplierName: item.supplierName ?? item.supplier_name ?? '',
    materialCategory: item.materialCategory ?? item.material_category ?? '',
    categoryName: item.categoryName ?? item.category_name ?? '',
    enabled,
    enabledLabel: Number(enabled) === 1 ? '启用' : '停用',
    priorityNo: item.priorityNo ?? item.priority_no ?? '',
    remark: item.remark ?? ''
  }
}

function materialCategoryLabel(value) {
  return {
    steel_plate: '钢料',
    hardware_standard: '五金'
  }[value] || value || ''
}

async function loadRows() {
  loading.value = true
  try {
    const response = await listSupplierSplitCategoryConfig({ pageNum: 1, pageSize: 500, ...queryForm.value })
    const source = response?.rows || response?.data?.rows || response?.data || response || []
    rows.value = (source || []).map(item => normalizeRow(item))
  } catch (error) {
    ElMessage.error(error?.message || '加载供应商分组配置失败')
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
    supplierId: row.supplierId,
    supplierName: row.supplierName,
    materialCategory: row.materialCategory,
    categoryName: row.categoryName,
    enabled: row.enabled,
    priorityNo: row.priorityNo || undefined,
    remark: row.remark
  }
  dialogOpen.value = true
}

async function submitForm() {
  if (!form.value.supplierId || !form.value.materialCategory || !form.value.categoryName) {
    ElMessage.warning('请先填写物料品类、分组名和该分组下的供应商')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await updateSupplierSplitCategoryConfig({ ...form.value })
      ElMessage.success('供应商分组配置已修改')
    } else {
      await addSupplierSplitCategoryConfig({ ...form.value })
      ElMessage.success('供应商分组配置已新增')
    }
    dialogOpen.value = false
    await loadRows()
  } catch (error) {
    ElMessage.error(error?.message || '保存供应商分组配置失败')
  } finally {
    submitting.value = false
  }
}

onMounted(loadRows)
</script>

<style scoped>
.supplier-split-category-config-page {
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

<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="工单号">
        <el-input v-model="queryParams.order_no" placeholder="工单号" clearable style="width:180px" />
      </el-form-item>
      <el-form-item label="操作类型">
        <el-select v-model="queryParams.action" placeholder="全部" clearable style="width:160px">
          <el-option label="接单" value="accept" />
          <el-option label="拒绝接单" value="reject" />
          <el-option label="发货" value="ship" />
          <el-option label="收货" value="receive" />
          <el-option label="上报进度" value="report_progress" />
          <el-option label="新建异常" value="create_exception" />
          <el-option label="处理异常" value="resolve_exception" />
          <el-option label="强制改阶段" value="change_stage" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="logList" border>
      <el-table-column label="工单号" prop="order_no" width="180" />
      <el-table-column label="操作类型" width="120" align="center">
        <template #default="scope">
          <el-tag :type="actionTagType(scope.row.action)" size="small">{{ actionLabel(scope.row.action) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作描述" :show-overflow-tooltip="true">
        <template #default="scope">{{ formatLogDetail(scope.row) }}</template>
      </el-table-column>
      <el-table-column label="目标类型" width="90" align="center">
        <template #default="scope">{{ targetTypeLabel(scope.row.target_type) }}</template>
      </el-table-column>
      <el-table-column label="变更" width="200">
        <template #default="scope">
          <span v-if="scope.row.change_before || scope.row.change_after">
            {{ scope.row.change_before || '-' }} → {{ scope.row.change_after || '-' }}
          </span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作人" prop="operator_name" width="100">
        <template #default="scope">{{ scope.row.operator_name || ('ID:' + scope.row.operator_id) }}</template>
      </el-table-column>
      <el-table-column label="操作时间" width="170" align="center">
        <template #default="scope">
          {{ scope.row.created_at ? scope.row.created_at.replace('T',' ').substring(0,19) : '-' }}
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.page_num" v-model:limit="queryParams.page_size" @pagination="getList" />
  </div>
</template>

<script setup name="OperationLog">
import { ref, onMounted } from 'vue'
import { getLogList } from '@/api/entrust/log'

const loading = ref(false)
const logList = ref([])
const total = ref(0)
const queryParams = ref({ page_num: 1, page_size: 20, action: '', order_id: null })

function actionLabel(a) {
  const m = { accept: '接单', reject: '拒绝', ship: '发货', receive: '收货', report_progress: '上报进度', create_exception: '新建异常', resolve_exception: '处理异常', change_stage: '改阶段' }
  return m[a] || a
}
function actionTagType(a) {
  const m = { accept: 'success', reject: 'danger', ship: 'primary', receive: 'success', report_progress: 'warning', create_exception: 'danger', resolve_exception: 'success', change_stage: 'info' }
  return m[a] || 'info'
}
function targetTypeLabel(t) {
  const m = { order: '工单', part: '零件', shipment: '发货单', exception: '异常', progress: '进度' }
  return m[t] || t
}

const PROGRESS_STATUS_ZH = {
  pending: '待开始',
  in_progress: '进行中',
  completed: '已完成',
}

function formatLogDetail(row) {
  const detail = row?.detail
  if (!detail) return '-'
  return detail.replace(/\b(pending|in_progress|completed)\b/g, (m) => PROGRESS_STATUS_ZH[m] || m)
}

function getList() {
  loading.value = true
  const params = { page_num: queryParams.value.page_num, page_size: queryParams.value.page_size }
  if (queryParams.value.action) params.action = queryParams.value.action
  // order_id 暂不支持按号搜索，后续可加
  getLogList(params).then(res => {
    logList.value = res.rows || []
    total.value = res.total || 0
    loading.value = false
  }).catch(() => { loading.value = false })
}

function handleQuery() { queryParams.value.page_num = 1; getList() }
function resetQuery() { queryParams.value.action = ''; queryParams.value.page_num = 1; getList() }

onMounted(getList)
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>

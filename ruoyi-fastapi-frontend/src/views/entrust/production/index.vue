<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="工单号">
        <el-input v-model="queryParams.order_no" placeholder="工单号" clearable style="width:180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div v-loading="loading">
      <el-collapse v-model="expandedOrders" v-if="progressList.length">
        <el-collapse-item v-for="group in filteredList" :key="group.order_id" :name="group.order_id">
          <template #title>
            <div style="display:flex;align-items:center;gap:12px;width:100%">
              <span style="font-weight:bold">{{ group.order_no }}</span>
              <span style="color:#909399">{{ group.project_name || group.project_no }}</span>
              <el-tag size="small" :type="stageTagType(group.stage)">{{ stageLabel(group.stage) }}</el-tag>
              <span style="margin-left:auto;color:#67c23a;font-weight:bold">
                {{ group.completed_parts }}/{{ group.total_parts }} 已完成
              </span>
              <el-progress :percentage="group.overall_pct" :stroke-width="12" style="width:160px"
                :color="group.overall_pct >= 100 ? '#67c23a' : '#409eff'" />
            </div>
          </template>

          <el-table :data="group.parts" border size="small">
            <el-table-column label="零件编号" prop="part_no" width="140" />
            <el-table-column label="零件名称" prop="part_name" width="160" />
            <el-table-column label="状态" width="110" align="center">
              <template #default="scope">
                <el-tag :type="partStatusType(scope.row.status)" size="small">{{ partStatusLabel(scope.row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="进度" width="180" align="center">
              <template #default="scope">
                <el-progress :percentage="scope.row.progress_pct" :stroke-width="10"
                  :color="scope.row.progress_pct >= 100 ? '#67c23a' : '#409eff'" />
              </template>
            </el-table-column>
            <el-table-column label="备注" prop="remark" :show-overflow-tooltip="true" />
            <el-table-column label="上报时间" width="160" align="center">
              <template #default="scope">
                {{ scope.row.reported_at ? scope.row.reported_at.replace('T',' ').substring(0,16) : '-' }}
              </template>
            </el-table-column>
          </el-table>
        </el-collapse-item>
      </el-collapse>
      <el-empty v-else description="暂无生产进度数据" />
    </div>
  </div>
</template>

<script setup name="ProductionProgress">
import { ref, computed, onMounted } from 'vue'
import { getProgressList } from '@/api/entrust/production'

const loading = ref(false)
const progressList = ref([])
const expandedOrders = ref([])
const queryParams = ref({ order_no: '' })

const filteredList = computed(() => {
  const kw = (queryParams.value.order_no || '').trim().toLowerCase()
  if (!kw) return progressList.value
  return progressList.value.filter(g => (g.order_no || '').toLowerCase().includes(kw))
})

function stageLabel(s) {
  const m = { pending_accept: '待接单', accepted: '已接单', material_receiving: '原料收货中', producing: '生产中', shipping: '成品在途', delivered: '已交付' }
  return m[s] || s || '-'
}
function stageTagType(s) {
  if (s === 'producing') return 'primary'
  if (s === 'delivered') return 'success'
  return 'info'
}
function partStatusLabel(s) {
  return { pending: '待开始', in_progress: '进行中', completed: '已完成' }[s] || s
}
function partStatusType(s) {
  return { pending: 'info', in_progress: 'warning', completed: 'success' }[s] || 'info'
}

function getList() {
  loading.value = true
  getProgressList().then(res => {
    progressList.value = res.data || []
    expandedOrders.value = progressList.value.map(g => g.order_id)
    loading.value = false
  }).catch(() => { loading.value = false })
}

function handleQuery() {
  // 前端过滤，不需要重新请求
}
function resetQuery() {
  queryParams.value.order_no = ''
}

onMounted(getList)
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>

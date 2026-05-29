<template>
  <div class="app-container">
    <el-row :gutter="16" class="mb16">
      <el-col :span="6">
        <el-card shadow="hover"><div class="stat-num">{{ stats.open_total || 0 }}</div><div class="stat-label">进行中工单</div></el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover"><div class="stat-num">{{ stats.pending_material_receiving || 0 }}</div><div class="stat-label">待原料收货</div></el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover"><div class="stat-num">{{ stats.pending_product_receipt || 0 }}</div><div class="stat-label">待成品确认</div></el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div v-for="(cnt, st) in stats.stage_counts || {}" :key="st" class="stage-row">
            <span>{{ stageLabel(st) }}</span><span>{{ cnt }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="stats.recent_orders || []" border>
      <el-table-column label="工单号" prop="order_no" width="180" />
      <el-table-column label="项目" prop="project_name" />
      <el-table-column label="加工方" prop="supplier_name" width="160" />
      <el-table-column label="阶段" width="120" align="center">
        <template #default="scope">{{ stageLabel(scope.row.stage) }}</template>
      </el-table-column>
      <el-table-column label="更新时间" prop="updated_at" width="170" />
      <el-table-column label="操作" width="140" align="center" v-hasPermi="['entrust:fulfillment:stage:force']">
        <template #default="scope">
          <el-button link type="warning" @click="openForce(scope.row)">改阶段</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="forceOpen" title="强制改阶段" width="400px">
      <el-select v-model="forceStage" placeholder="选择阶段" style="width:100%">
        <el-option v-for="(lb, k) in ORDER_STAGE_LABELS" :key="k" :label="lb" :value="k" />
      </el-select>
      <template #footer>
        <el-button @click="forceOpen = false">取消</el-button>
        <el-button type="primary" @click="submitForce">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="FulfillmentDashboard">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { getFulfillmentDashboard, forceOrderStage } from '@/api/entrust/fulfillment'
import { ORDER_STAGE_LABELS } from '@/utils/entrustOrder'

const { proxy } = getCurrentInstance()
const loading = ref(false)
const stats = ref({})
const forceOpen = ref(false)
const forceStage = ref('')
const forceRow = ref(null)

function stageLabel(st) {
  return ORDER_STAGE_LABELS[st] || st
}

function load() {
  loading.value = true
  getFulfillmentDashboard().then(res => {
    stats.value = res.data || {}
    loading.value = false
  }).catch(() => { loading.value = false })
}

function openForce(row) {
  forceRow.value = row
  forceStage.value = row.stage
  forceOpen.value = true
}

function submitForce() {
  if (!forceRow.value || !forceStage.value) return
  forceOrderStage(forceRow.value.id, forceStage.value).then(() => {
    proxy.$modal.msgSuccess('阶段已更新')
    forceOpen.value = false
    load()
  })
}

onMounted(load)
</script>

<style scoped>
.mb16 { margin-bottom: 16px; }
.stat-num { font-size: 28px; font-weight: bold; color: #409eff; }
.stat-label { color: #909399; margin-top: 4px; }
.stage-row { display: flex; justify-content: space-between; font-size: 13px; padding: 2px 0; }
</style>

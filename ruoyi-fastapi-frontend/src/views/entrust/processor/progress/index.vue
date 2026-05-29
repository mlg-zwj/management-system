<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item>
        <el-button type="primary" icon="Refresh" @click="getList">刷新</el-button>
        <el-button type="success" icon="Check" :disabled="!selectedParts.length" @click="openBatchReport">批量上报 ({{ selectedParts.length }})</el-button>
      </el-form-item>
    </el-form>

    <!-- 按工单分组展示 -->
    <div v-loading="loading">
      <el-collapse v-model="expandedOrders" v-if="progressList.length">
        <el-collapse-item v-for="group in progressList" :key="group.order_id" :name="group.order_id">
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

          <!-- 零件列表 -->
          <el-table :data="group.parts" border size="small" @selection-change="onSelectionChange">
            <el-table-column type="selection" width="45" />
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
            <el-table-column label="操作" width="100" align="center" fixed="right">
              <template #default="scope">
                <el-button link type="primary" @click="openReport(group, scope.row)">上报进度</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-collapse-item>
      </el-collapse>
      <el-empty v-else description="暂无生产中的工单" />
    </div>

    <!-- 单个上报进度弹窗 -->
    <el-dialog title="上报进度" v-model="reportOpen" width="480px" destroy-on-close>
      <el-form :model="reportForm" label-width="90px">
        <el-form-item label="工单号">
          <el-input :value="reportForm.order_no" disabled />
        </el-form-item>
        <el-form-item label="零件">
          <el-input :value="(reportForm.part_no || '') + ' ' + (reportForm.part_name || '')" disabled />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="reportForm.status" @change="onReportStatusChange">
            <el-radio value="pending">待开始</el-radio>
            <el-radio value="in_progress">进行中</el-radio>
            <el-radio value="completed">已完成</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="进度百分比">
          <el-slider v-model="reportForm.progress_pct" :min="0" :max="100" :step="5" show-input @change="onReportPctChange" />
        </el-form-item>
        <div class="progress-hint">待开始=0%；进行中=1–99%；已完成=100%（修改一项会自动联动另一项）</div>
        <el-form-item label="备注">
          <el-input v-model="reportForm.remark" type="textarea" :rows="2" placeholder="填写备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportOpen = false">取消</el-button>
        <el-button type="primary" @click="submitReport">确认上报</el-button>
      </template>
    </el-dialog>

    <!-- 批量上报弹窗 -->
    <el-dialog title="批量上报进度" v-model="batchOpen" width="520px" destroy-on-close>
      <div style="margin-bottom:12px;color:#909399;font-size:13px">
        已选 <b style="color:#409EFF">{{ batchItems.length }}</b> 个零件，统一设置进度：
      </div>
      <div style="max-height:160px;overflow-y:auto;margin-bottom:16px;padding:8px;background:#f5f7fa;border-radius:4px">
        <span v-for="(p, idx) in batchItems" :key="idx" style="margin-right:12px;font-size:12px;color:#606266">
          {{ p.part_no }}
        </span>
      </div>
      <el-form :model="batchForm" label-width="90px">
        <el-form-item label="状态">
          <el-radio-group v-model="batchForm.status" @change="onBatchFormStatusChange">
            <el-radio value="pending">待开始</el-radio>
            <el-radio value="in_progress">进行中</el-radio>
            <el-radio value="completed">已完成</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="进度百分比">
          <el-slider v-model="batchForm.progress_pct" :min="0" :max="100" :step="5" show-input @change="onBatchFormPctChange" />
        </el-form-item>
        <div class="progress-hint">待开始=0%；进行中=1–99%；已完成=100%（修改一项会自动联动另一项）</div>
        <el-form-item label="备注">
          <el-input v-model="batchForm.remark" type="textarea" :rows="2" placeholder="统一备注（选填）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchOpen = false">取消</el-button>
        <el-button type="primary" @click="submitBatch">确认上报</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProcessorProductionProgress">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { getProgressList, reportProgress, batchReportProgress } from '@/api/entrust/production'
import {
  normalizePartProgress,
  onProgressStatusChange,
  onProgressPctChange,
} from '@/utils/entrustProgress'

const { proxy } = getCurrentInstance()
const loading = ref(false)
const progressList = ref([])
const expandedOrders = ref([])

// 单个上报
const reportOpen = ref(false)
const reportForm = ref({})

// 批量上报
const selectedParts = ref([])
const batchOpen = ref(false)
const batchItems = ref([])
const batchForm = ref({ status: 'in_progress', progress_pct: 50, remark: '' })

function stageLabel(s) {
  const m = { pending_accept: '待接单', accepted: '已接单', material_receiving: '原料收货中', producing: '生产中', shipping: '发货中', delivered: '已交付' }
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
  selectedParts.value = []
  getProgressList().then(res => {
    progressList.value = res.data || []
    expandedOrders.value = progressList.value.map(g => g.order_id)
    loading.value = false
  }).catch(() => { loading.value = false })
}

function onSelectionChange(selection) {
  selectedParts.value = selection
}

// --- 单个上报 ---
function openReport(group, part) {
  const norm = normalizePartProgress(part.status, part.progress_pct)
  reportForm.value = {
    order_id: group.order_id,
    order_no: group.order_no,
    order_part_id: part.order_part_id,
    part_no: part.part_no,
    part_name: part.part_name,
    status: norm.status,
    progress_pct: norm.progress_pct,
    remark: '',
  }
  reportOpen.value = true
}

function onReportStatusChange(status) {
  const next = onProgressStatusChange(status, reportForm.value.progress_pct)
  reportForm.value.status = next.status
  reportForm.value.progress_pct = next.progress_pct
}

function onReportPctChange(pct) {
  const next = onProgressPctChange(pct)
  reportForm.value.status = next.status
  reportForm.value.progress_pct = next.progress_pct
}

function submitReport() {
  const norm = normalizePartProgress(reportForm.value.status, reportForm.value.progress_pct)
  const data = {
    order_id: reportForm.value.order_id,
    order_part_id: reportForm.value.order_part_id,
    status: norm.status,
    progress_pct: norm.progress_pct,
    remark: reportForm.value.remark,
  }
  reportProgress(data).then(() => {
    proxy.$modal.msgSuccess('进度已更新')
    reportOpen.value = false
    getList()
  })
}

// --- 批量上报 ---
function openBatchReport() {
  if (!selectedParts.value.length) return
  batchItems.value = selectedParts.value.map(p => ({
    order_id: findGroupByPart(p)?.order_id,
    order_part_id: p.order_part_id,
    part_no: p.part_no,
    part_name: p.part_name,
  }))
  batchForm.value = { status: 'in_progress', progress_pct: 50, remark: '' }
  batchOpen.value = true
}

function findGroupByPart(part) {
  return progressList.value.find(g => g.parts.some(p => p.id === part.id))
}

function onBatchFormStatusChange(status) {
  const next = onProgressStatusChange(status, batchForm.value.progress_pct)
  batchForm.value.status = next.status
  batchForm.value.progress_pct = next.progress_pct
}

function onBatchFormPctChange(pct) {
  const next = onProgressPctChange(pct)
  batchForm.value.status = next.status
  batchForm.value.progress_pct = next.progress_pct
}

function submitBatch() {
  const norm = normalizePartProgress(batchForm.value.status, batchForm.value.progress_pct)
  // 按 order_id 分组
  const groups = {}
  for (const item of batchItems.value) {
    const oid = item.order_id
    if (!groups[oid]) groups[oid] = []
    groups[oid].push({
      order_id: oid,
      order_part_id: item.order_part_id,
      status: norm.status,
      progress_pct: norm.progress_pct,
      remark: batchForm.value.remark,
    })
  }
  // 逐组调用（后端 batch_report 接受单个 order_id）
  const promises = Object.values(groups).map(items => {
    if (items.length === 1) {
      return reportProgress(items[0])
    }
    return batchReportProgress({ items })
  })
  Promise.all(promises).then(() => {
    proxy.$modal.msgSuccess('批量上报成功')
    batchOpen.value = false
    getList()
  })
}

onMounted(getList)
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.progress-hint { font-size: 12px; color: #909399; margin: -8px 0 8px 90px; line-height: 1.5; }
</style>

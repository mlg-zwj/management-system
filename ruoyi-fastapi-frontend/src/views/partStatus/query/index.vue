<template>
  <div class="app-container part-status-page">
    <section class="query-panel">
      <div class="query-title">
        <div>
          <h2>零件状态查询</h2>
          <p>按模具号和零件号追踪采购、发货、入库和库存状态</p>
        </div>
      </div>

      <el-form :model="queryForm" inline class="query-form" @submit.prevent>
        <el-form-item label="模具号" required>
          <el-input v-model.trim="queryForm.moldNo" clearable placeholder="请输入模具号" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="零件号" required>
          <el-input v-model.trim="queryForm.partNo" clearable placeholder="请输入零件号" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="项目号">
          <el-input v-model.trim="queryForm.projectNo" clearable placeholder="可选" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleQuery">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="resetQuery">
            <el-icon><RefreshRight /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </section>

    <section class="status-panel">
      <div class="status-main">
        <div class="status-label">当前状态</div>
        <div class="status-value">
          <el-tag :type="currentStatus.type || 'info'" size="large">{{ currentStatus.label || '待查询' }}</el-tag>
          <span>{{ currentStatus.description || '请输入模具号和零件号查询' }}</span>
        </div>
      </div>
      <div class="part-summary">
        <div>
          <span>零件名称</span>
          <strong>{{ partInfo.partName || '-' }}</strong>
        </div>
        <div>
          <span>图号/版本</span>
          <strong>{{ drawingText }}</strong>
        </div>
        <div>
          <span>来源记录</span>
          <strong>{{ summary.sourceCount || 0 }}</strong>
        </div>
        <div>
          <span>总数量</span>
          <strong>{{ formatQty(quantitySummary.totalQty) }} {{ quantitySummary.unit || '件' }}</strong>
        </div>
      </div>
    </section>

    <section class="quantity-panel">
      <div class="section-head">
        <h3>数量分布</h3>
        <span class="quantity-total">
          已覆盖 {{ formatQty(quantitySummary.allocatedQty) }} / {{ formatQty(quantitySummary.totalQty) }}
          {{ quantitySummary.unit || '件' }}
        </span>
      </div>
      <div v-if="quantityBuckets.length" class="quantity-list">
        <div v-for="bucket in quantityBuckets" :key="bucket.key" class="quantity-row">
          <div class="quantity-row__head">
            <el-tag :type="bucket.type || 'info'" effect="light">{{ bucket.label }}</el-tag>
            <strong>{{ formatQty(bucket.qty) }} {{ bucket.unit || quantitySummary.unit || '件' }}</strong>
          </div>
          <el-progress
            :percentage="bucketPercent(bucket)"
            :stroke-width="8"
            :show-text="false"
            :status="progressStatus(bucket.type)"
          />
          <div class="quantity-sources">
            <span v-for="source in bucket.sources" :key="`${bucket.key}-${source.docNo}-${source.qty}`">
              {{ source.docNo || source.docTypeLabel || '-' }} · {{ source.statusLabel || '-' }}
            </span>
            <span v-if="!bucket.sources?.length">-</span>
          </div>
        </div>
      </div>
      <el-empty v-else :image-size="70" description="暂无数量分布" />
    </section>

    <section class="flow-panel">
      <div class="section-head">
        <h3>流程节点</h3>
      </div>
      <div class="flow-list">
        <div v-for="node in nodes" :key="node.key" class="flow-node" :class="`flow-node--${node.state}`">
          <div class="node-dot">
            <el-icon v-if="node.state === 'current'"><Location /></el-icon>
            <el-icon v-else-if="node.state === 'done'"><CircleCheck /></el-icon>
            <el-icon v-else><Clock /></el-icon>
          </div>
          <div class="node-body">
            <strong>{{ node.label }}</strong>
            <span>{{ nodeText(node) }}</span>
          </div>
        </div>
      </div>
    </section>

    <section class="evidence-panel">
      <div class="section-head">
        <h3>状态来源</h3>
        <el-button text :disabled="!sourceRows.length" @click="handleQuery">
          <el-icon><RefreshRight /></el-icon>
          刷新
        </el-button>
      </div>
      <el-table v-loading="loading" :data="sourceRows" border height="100%" empty-text="暂无来源记录">
        <el-table-column label="阶段" prop="sourceTypeLabel" min-width="120" />
        <el-table-column label="单据类型" prop="docTypeLabel" min-width="120" />
        <el-table-column label="单据号" prop="docNo" min-width="160" show-overflow-tooltip />
        <el-table-column label="状态" min-width="130">
          <template #default="{ row }">
            <el-tag effect="plain">{{ row.statusLabel || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="数量" min-width="100" align="right">
          <template #default="{ row }">{{ formatQty(row.qty) }} {{ row.unit || '' }}</template>
        </el-table-column>
        <el-table-column label="时间" min-width="170">
          <template #default="{ row }">{{ formatTime(row.eventTime) }}</template>
        </el-table-column>
        <el-table-column label="模块" prop="module" min-width="100" />
        <el-table-column label="说明" prop="remark" min-width="180" show-overflow-tooltip />
        <el-table-column label="操作" fixed="right" width="90">
          <template #default="{ row }">
            <el-button text :disabled="!row.route" @click="openSource(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>

<script setup>
import { CircleCheck, Clock, Location, RefreshRight, Search } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPartStatus } from '@/api/partStatus/query'
import { parseTime } from '@/utils/ruoyi'

defineOptions({
  name: 'PartStatusQuery'
})

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const statusData = ref({})
const queryForm = reactive({
  moldNo: '',
  partNo: '',
  projectNo: ''
})

const currentStatus = computed(() => statusData.value.currentStatus || {})
const partInfo = computed(() => statusData.value.part || {})
const nodes = computed(() => statusData.value.nodes || [])
const sourceRows = computed(() => statusData.value.sourceRows || [])
const summary = computed(() => statusData.value.summary || {})
const quantitySummary = computed(() => statusData.value.quantitySummary || {})
const quantityBuckets = computed(() => quantitySummary.value.buckets || [])
const drawingText = computed(() => {
  const drawingNo = partInfo.value.drawingNo || '-'
  const version = partInfo.value.drawingVersion ? ` / ${partInfo.value.drawingVersion}` : ''
  return `${drawingNo}${version}`
})

function syncQueryFromRoute() {
  queryForm.moldNo = String(route.query.moldNo || '')
  queryForm.partNo = String(route.query.partNo || '')
  queryForm.projectNo = String(route.query.projectNo || '')
}

async function handleQuery() {
  if (!queryForm.moldNo || !queryForm.partNo) {
    ElMessage.warning('请先填写模具号和零件号')
    return
  }
  loading.value = true
  try {
    const params = {
      moldNo: queryForm.moldNo,
      partNo: queryForm.partNo,
      projectNo: queryForm.projectNo || undefined
    }
    const response = await getPartStatus(params)
    statusData.value = response.data || {}
    router.replace({ path: '/part-status/query', query: params })
  } finally {
    loading.value = false
  }
}

function resetQuery() {
  queryForm.moldNo = ''
  queryForm.partNo = ''
  queryForm.projectNo = ''
  statusData.value = {}
  router.replace({ path: '/part-status/query' })
}

function nodeText(node) {
  if (node.phaseStatus === 'pending') return '后续阶段接入'
  if (node.state === 'current') return '当前所在节点'
  if (node.evidenceCount) return `${node.evidenceCount} 条来源`
  return '暂无来源'
}

function formatQty(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return Number.isInteger(number) ? String(number) : number.toFixed(3).replace(/0+$/, '').replace(/\.$/, '')
}

function bucketPercent(bucket) {
  const total = Number(quantitySummary.value.totalQty || 0)
  const qty = Number(bucket.qty || 0)
  if (!total || !Number.isFinite(total) || !Number.isFinite(qty)) return 0
  return Math.min(100, Math.round((qty / total) * 100))
}

function progressStatus(type) {
  if (type === 'success') return 'success'
  if (type === 'warning') return 'warning'
  if (type === 'danger') return 'exception'
  return undefined
}

function formatTime(value) {
  return parseTime(value) || '-'
}

function openSource(row) {
  if (!row.route) return
  router.push(row.route)
}

onMounted(() => {
  syncQueryFromRoute()
  if (queryForm.moldNo && queryForm.partNo) {
    handleQuery()
  }
})
</script>

<style scoped>
.part-status-page {
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: calc(100vh - 84px);
  min-height: 0;
  overflow: hidden;
  background: #f5f7fb;
}

.query-panel,
.status-panel,
.quantity-panel,
.flow-panel,
.evidence-panel {
  border: 1px solid #e5eaf3;
  border-radius: 8px;
  background: #fff;
  padding: 12px 16px;
  min-height: 0;
}

.query-title,
.section-head,
.status-panel,
.part-summary,
.status-value,
.flow-node {
  display: flex;
  align-items: center;
}

.query-title,
.section-head,
.status-panel {
  justify-content: space-between;
  gap: 16px;
}

.query-title h2,
.section-head h3 {
  margin: 0;
  color: #1f2d3d;
}

.query-title p {
  margin: 4px 0 0;
  color: #718096;
  font-size: 13px;
}

.query-form {
  margin-top: 12px;
}

.query-form :deep(.el-form-item) {
  margin-bottom: 0;
}

.status-main {
  min-width: 260px;
}

.status-label {
  margin-bottom: 6px;
  color: #718096;
  font-size: 13px;
}

.status-value {
  gap: 10px;
  color: #25364a;
  font-size: 15px;
}

.part-summary {
  gap: 12px;
  flex-wrap: wrap;
}

.part-summary div {
  min-width: 130px;
  padding-left: 14px;
  border-left: 1px solid #e7edf5;
}

.part-summary span {
  display: block;
  color: #718096;
  font-size: 12px;
}

.part-summary strong {
  display: block;
  margin-top: 4px;
  color: #25364a;
}

.flow-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 8px;
  margin-top: 10px;
}

.quantity-total {
  color: #718096;
  font-size: 13px;
}

.quantity-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 8px;
  margin-top: 10px;
  max-height: 100%;
  overflow: auto;
}

.quantity-row {
  display: grid;
  gap: 6px;
  padding: 10px;
  border: 1px solid #e7edf5;
  border-radius: 8px;
  background: #fbfcff;
}

.quantity-row__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.quantity-row__head strong {
  color: #25364a;
  white-space: nowrap;
}

.quantity-sources {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  min-height: 20px;
  color: #718096;
  font-size: 12px;
}

.quantity-sources span {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.flow-node {
  gap: 10px;
  min-height: 52px;
  padding: 8px 10px;
  border: 1px solid #e7edf5;
  border-radius: 8px;
  background: #fbfcff;
}

.node-dot {
  display: grid;
  place-items: center;
  flex: 0 0 28px;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #edf2f7;
  color: #718096;
}

.node-body strong,
.node-body span {
  display: block;
}

.node-body strong {
  color: #25364a;
  font-size: 14px;
}

.node-body span {
  margin-top: 2px;
  color: #718096;
  font-size: 12px;
}

.quantity-panel,
.flow-panel,
.evidence-panel {
  display: flex;
  min-height: 0;
  flex-direction: column;
}

.quantity-panel {
  flex: 0 1 138px;
}

.flow-panel {
  flex: 0 0 auto;
}

.evidence-panel {
  flex: 1 1 190px;
}

.quantity-panel :deep(.el-empty) {
  flex: 1;
  min-height: 0;
  padding: 8px 0;
}

.evidence-panel :deep(.el-table) {
  flex: 1;
  min-height: 0;
  margin-top: 8px;
}

.flow-node--done .node-dot {
  background: #e7f7ef;
  color: #1f9d63;
}

.flow-node--current {
  border-color: #8bbcff;
  background: #f3f8ff;
}

.flow-node--current .node-dot {
  background: #1769d8;
  color: #fff;
}

.flow-node--uncovered {
  opacity: 0.62;
}

@media (max-width: 900px) {
  .status-panel,
  .query-title {
    align-items: flex-start;
    flex-direction: column;
  }

  .part-summary div {
    padding-left: 0;
    border-left: 0;
  }
}
</style>

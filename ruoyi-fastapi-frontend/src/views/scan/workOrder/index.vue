<template>
  <div class="scan-work-order-page" v-loading="loading">
    <header class="scan-header">
      <div>
        <div class="scan-kicker">工单扫码详情</div>
        <h1>{{ workOrder.orderNo || '生产派工单' }}</h1>
        <p>{{ workOrder.moldNo || '--' }} / {{ workOrder.partNo || '--' }} / {{ workOrder.partName || '--' }}</p>
      </div>
      <el-tag effect="dark" :type="statusTag">{{ workOrder.statusLabel || '--' }}</el-tag>
    </header>

    <main v-if="loaded" class="scan-main">
      <section class="info-grid">
        <div v-for="item in infoItems" :key="item.label" class="info-item">
          <span>{{ item.label }}</span>
          <strong>{{ item.value || '--' }}</strong>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">工序区</div>
        <div class="table-scroll">
          <el-table :data="operationRows" size="small" border>
            <el-table-column label="序号" prop="index" width="72" align="center" />
            <el-table-column label="工序编号" prop="operationNo" width="116" align="center" />
            <el-table-column label="工序名称" prop="operationName" min-width="120" align="center" />
            <el-table-column label="面名称" prop="faceName" min-width="96" align="center" />
            <el-table-column label="加工时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.planHours) }}</template>
            </el-table-column>
            <el-table-column label="预留时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.reserveHours) }}</template>
            </el-table-column>
            <el-table-column label="NC状态" prop="programStatus" width="96" align="center" />
            <el-table-column label="工作内容/注意事项" prop="workContent" min-width="180" show-overflow-tooltip />
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-head">
          <div class="section-title">NC程序单附件</div>
          <el-tag size="small" effect="plain">{{ ncAttachments.length }} 个</el-tag>
        </div>
        <el-empty v-if="!ncAttachments.length" description="当前工单暂无NC程序单附件" />
        <div v-else class="attachment-list">
          <article v-for="item in ncAttachments" :key="item.fileName || item.name" class="attachment-item">
            <div>
              <strong>{{ item.fileName || item.name }}</strong>
              <span>{{ attachmentMeta(item) }}</span>
            </div>
            <div class="attachment-actions">
              <el-button size="small" type="primary" plain @click="openAttachmentPreview(item)">预览</el-button>
              <el-button size="small" @click="downloadAttachment(item)">下载</el-button>
            </div>
          </article>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">用料区</div>
        <div class="table-scroll">
          <el-table :data="materialRows" size="small" border>
            <el-table-column label="物料编号" prop="materialNo" min-width="110" align="center" />
            <el-table-column label="物料名称" prop="materialName" min-width="130" align="center" />
            <el-table-column label="需求" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.requiredQuantity) }}</template>
            </el-table-column>
            <el-table-column label="预占" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.reservedQuantity) }}</template>
            </el-table-column>
            <el-table-column label="已领" width="82" align="center">
              <template #default="scope">{{ formatNumber(scope.row.issuedQuantity) }}</template>
            </el-table-column>
            <el-table-column label="批次/库位" min-width="120" align="center">
              <template #default="scope">{{ [scope.row.batchNo, scope.row.warehouse].filter(Boolean).join(' / ') || '--' }}</template>
            </el-table-column>
            <el-table-column label="状态/备注" min-width="150" align="center">
              <template #default="scope">{{ [scope.row.status, scope.row.remark].filter(Boolean).join(' ') || '--' }}</template>
            </el-table-column>
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">排产与现场记录</div>
        <div class="schedule-grid">
          <div><span>排产单号</span><strong>{{ scheduleInfo.scheduleNo || '待排产' }}</strong></div>
          <div><span>设备</span><strong>{{ scheduleInfo.equipmentName || '--' }}</strong></div>
          <div><span>人员</span><strong>{{ scheduleInfo.workerName || '--' }}</strong></div>
          <div><span>计划开始</span><strong>{{ formatDateTime(scheduleInfo.plannedStartTime) }}</strong></div>
        </div>
        <el-alert class="report-alert" :title="actionEntry.reportHint || '报工入口后续开放'" type="info" :closable="false" show-icon />
      </section>
    </main>

    <el-empty v-else-if="!loading" description="未找到工单扫码数据" />

    <el-dialog v-model="previewOpen" :title="previewTitle" width="92vw" class="scan-preview-dialog" append-to-body>
      <vue-office-excel v-if="previewSrc" :src="previewSrc" class="excel-preview" @rendered="previewLoading = false" @error="handlePreviewError" />
      <el-empty v-else description="暂无可预览文件" />
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { parseTime } from '@/utils/ruoyi'
import { getScanWorkOrderDetail } from '@/api/production/workOrder'

const route = useRoute()
const loading = ref(false)
const loaded = ref(false)
const scanData = ref({})
const previewOpen = ref(false)
const previewTitle = ref('')
const previewSrc = ref('')
const previewLoading = ref(false)
let previewObjectUrl = ''

const workOrder = computed(() => scanData.value.workOrder || {})
const operationRows = computed(() => Array.isArray(scanData.value.operationRows) ? scanData.value.operationRows : [])
const materialRows = computed(() => Array.isArray(scanData.value.materialRows) ? scanData.value.materialRows : [])
const ncAttachments = computed(() => Array.isArray(scanData.value.ncAttachments) ? scanData.value.ncAttachments : [])
const scheduleInfo = computed(() => scanData.value.scheduleInfo || {})
const actionEntry = computed(() => scanData.value.actionEntry || {})

const statusTag = computed(() => {
  const text = String(workOrder.value.statusLabel || '')
  if (text.includes('完成')) return 'success'
  if (text.includes('质检') || text.includes('排产')) return 'warning'
  if (text.includes('关闭')) return 'info'
  return 'primary'
})

const infoItems = computed(() => [
  { label: '项目号', value: workOrder.value.projectNo },
  { label: '模具名称', value: workOrder.value.moldName },
  { label: '零件名称', value: workOrder.value.partName },
  { label: '工艺路线', value: workOrder.value.processName },
  { label: '计划数量', value: formatNumber(workOrder.value.planQuantity) },
  { label: '计划工时', value: formatNumber(workOrder.value.planHours) },
  { label: '预留工时', value: formatNumber(workOrder.value.reserveHours) },
  { label: '排产状态', value: workOrder.value.scheduleStatusLabel },
  { label: '要求完成', value: formatDateTime(workOrder.value.requiredEndTime) }
])

onMounted(loadScanDetail)
onBeforeUnmount(revokePreviewUrl)

async function loadScanDetail() {
  const workOrderId = Number(route.params.workOrderId || 0)
  if (!workOrderId) {
    ElMessage.warning('二维码中的工单ID无效')
    return
  }
  loading.value = true
  try {
    const response = await getScanWorkOrderDetail(workOrderId)
    scanData.value = response?.data || {}
    loaded.value = Boolean(scanData.value?.workOrder)
  } finally {
    loading.value = false
  }
}

function attachmentMeta(item = {}) {
  const parts = []
  if (item.programCount !== undefined && item.programCount !== null) parts.push(`${item.programCount} 个程序`)
  if (Array.isArray(item.faceCodes) && item.faceCodes.length) parts.push(`面：${item.faceCodes.join(', ')}`)
  if (item.updatedAt) parts.push(formatDateTime(item.updatedAt))
  return parts.join(' / ') || '原始Excel附件'
}

function attachmentDownloadUrl(item = {}) {
  const workOrderId = Number(route.params.workOrderId || 0)
  const fileName = encodeURIComponent(item.sourceFileName || item.fileName || item.name || '')
  const baseApi = String(import.meta.env.VITE_APP_BASE_API || '').replace(/\/$/, '')
  return `${baseApi}/scan/work-order/${workOrderId}/nc-program-attachments/download?fileName=${fileName}`
}

async function openAttachmentPreview(item = {}) {
  revokePreviewUrl()
  previewTitle.value = item.fileName || item.name || 'NC程序单附件预览'
  previewOpen.value = true
  previewLoading.value = true
  try {
    const response = await fetch(attachmentDownloadUrl(item))
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const blob = await response.blob()
    previewObjectUrl = URL.createObjectURL(blob)
    previewSrc.value = previewObjectUrl
  } catch (error) {
    previewLoading.value = false
    ElMessage.error('NC程序单附件预览失败')
  }
}

function downloadAttachment(item = {}) {
  const url = attachmentDownloadUrl(item)
  window.open(url, '_blank')
}

function revokePreviewUrl() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl)
    previewObjectUrl = ''
  }
  previewSrc.value = ''
}

function handlePreviewError() {
  previewLoading.value = false
  ElMessage.error('NC程序单附件渲染失败')
}

function formatDateTime(value) {
  return value ? parseTime(value) : '--'
}

function formatNumber(value) {
  if (value === undefined || value === null || value === '') return '--'
  const next = Number(value)
  if (Number.isNaN(next)) return value
  return Number.isInteger(next) ? String(next) : next.toFixed(3).replace(/\.?0+$/, '')
}
</script>

<style scoped>
.scan-work-order-page {
  min-height: 100vh;
  background: #f4f6f8;
  color: #1f2937;
  padding: 16px;
}

.scan-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  max-width: 1180px;
  margin: 0 auto 12px;
  padding: 18px;
  background: #ffffff;
  border: 1px solid #d8dee6;
}

.scan-kicker {
  font-size: 13px;
  color: #64748b;
}

.scan-header h1 {
  margin: 4px 0;
  font-size: 24px;
  font-weight: 700;
}

.scan-header p {
  margin: 0;
  color: #475569;
}

.scan-main {
  max-width: 1180px;
  margin: 0 auto;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1px;
  border: 1px solid #d8dee6;
  background: #d8dee6;
  margin-bottom: 12px;
}

.info-item {
  background: #ffffff;
  padding: 10px 12px;
  min-height: 62px;
}

.info-item span,
.schedule-grid span,
.attachment-item span {
  display: block;
  color: #64748b;
  font-size: 12px;
}

.info-item strong,
.schedule-grid strong {
  display: block;
  margin-top: 5px;
  font-size: 15px;
  line-height: 1.35;
}

.scan-section {
  background: #ffffff;
  border: 1px solid #d8dee6;
  padding: 12px;
  margin-bottom: 12px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-title {
  font-size: 16px;
  font-weight: 700;
  margin-bottom: 10px;
}

.table-scroll {
  width: 100%;
  overflow-x: auto;
}

.attachment-list {
  display: grid;
  gap: 8px;
}

.attachment-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 10px;
  border: 1px solid #d8dee6;
  background: #fbfcfd;
}

.attachment-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.schedule-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border: 1px solid #d8dee6;
  background: #d8dee6;
  gap: 1px;
}

.schedule-grid > div {
  background: #ffffff;
  padding: 10px;
}

.report-alert {
  margin-top: 10px;
}

.excel-preview {
  height: 72vh;
}

@media (max-width: 768px) {
  .scan-work-order-page {
    padding: 10px;
  }

  .scan-header {
    padding: 14px;
  }

  .scan-header h1 {
    font-size: 20px;
  }

  .info-grid,
  .schedule-grid {
    grid-template-columns: 1fr;
  }

  .attachment-item {
    align-items: stretch;
    flex-direction: column;
  }

  .attachment-actions {
    justify-content: flex-end;
  }
}
</style>

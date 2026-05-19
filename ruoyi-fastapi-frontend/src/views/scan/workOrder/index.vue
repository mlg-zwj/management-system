<template>
  <div class="scan-work-order-page" v-loading="loading">
    <main v-if="loaded" class="scan-main">
      <section class="scan-header">
        <div>
          <div class="scan-kicker">工单扫码详情</div>
          <h1>{{ workOrder.orderNo || '生产派工单' }}</h1>
          <p>{{ workOrder.moldNo || '--' }} / {{ workOrder.partNo || '--' }} / {{ workOrder.partName || '--' }}</p>
        </div>
        <div class="scan-actions">
          <el-tag effect="dark" :type="statusTag">{{ workOrder.statusLabel || '--' }}</el-tag>
          <el-button-group>
            <el-button size="small" type="primary" :disabled="!canStartWorkOrder" @click="openWorkReportDialog(1)">开工</el-button>
            <el-button size="small" type="success" :disabled="!canFinishWorkOrder" @click="openWorkReportDialog(3)">完工</el-button>
            <el-button size="small" @click="openProcedureWorkReport">工序报工</el-button>
          </el-button-group>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">工单信息</div>
        <el-descriptions :column="3" border size="small" class="basic-descriptions">
          <el-descriptions-item label="工单号">{{ workOrder.orderNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="项目号">{{ workOrder.projectNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="排产状态">{{ workOrder.scheduleStatusLabel || '--' }}</el-descriptions-item>
          <el-descriptions-item label="模具名称">{{ workOrder.moldName || workOrder.moldNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="零件名称">{{ workOrder.partName || workOrder.partNo || '--' }}</el-descriptions-item>
          <el-descriptions-item label="计划数量">{{ formatNumber(workOrder.planQuantity) }}</el-descriptions-item>
          <el-descriptions-item label="工艺路线" :span="2">{{ workOrder.processName || '--' }}</el-descriptions-item>
          <el-descriptions-item label="计划工时">{{ formatNumber(workOrder.planHours) }}</el-descriptions-item>
          <el-descriptions-item label="预留工时">{{ formatNumber(workOrder.reserveHours) }}</el-descriptions-item>
          <el-descriptions-item label="要求完成">{{ formatDateTime(workOrder.requiredEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="更新时间">{{ formatDateTime(scanData.refreshedAt) }}</el-descriptions-item>
        </el-descriptions>
      </section>

      <section class="scan-section">
        <div class="section-title">工序区</div>
        <div class="table-scroll">
          <el-table :data="operationRows" size="small" border>
            <el-table-column label="序号" prop="index" width="64" align="center" />
            <el-table-column label="工序编号" prop="operationNo" width="110" align="center" />
            <el-table-column label="工序名称" prop="operationName" min-width="120" align="center" />
            <el-table-column label="面名称" prop="faceName" min-width="96" align="center" />
            <el-table-column label="加工时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.planHours) }}</template>
            </el-table-column>
            <el-table-column label="预留时间" width="96" align="center">
              <template #default="scope">{{ formatNumber(scope.row.reserveHours) }}</template>
            </el-table-column>
            <el-table-column label="机代码状态" prop="programStatus" width="110" align="center" />
            <el-table-column label="工作内容/注意事项" prop="workContent" min-width="180" show-overflow-tooltip />
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-head">
          <div class="section-title">NC程序单附件</div>
          <el-tag size="small" effect="plain">{{ ncAttachments.length }} 个</el-tag>
        </div>
        <el-empty v-if="!ncAttachments.length" description="当前工单暂无NC程序单附件" :image-size="72" />
        <el-table v-else :data="ncAttachments" size="small" border>
          <el-table-column label="附件名称" prop="fileName" min-width="220" show-overflow-tooltip />
          <el-table-column label="覆盖面" min-width="120" align="center">
            <template #default="scope">{{ formatFaceCodes(scope.row.faceCodes) }}</template>
          </el-table-column>
          <el-table-column label="程序数" prop="programCount" width="86" align="center" />
          <el-table-column label="操作" width="130" align="center">
            <template #default="scope">
              <el-button link type="primary" @click="openAttachmentPreview(scope.row)">预览</el-button>
              <el-button link type="primary" @click="downloadAttachment(scope.row)">下载</el-button>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <section class="scan-section">
        <div class="section-title">用料区</div>
        <div class="table-scroll">
          <el-table :data="materialRows" size="small" border>
            <el-table-column label="物料编号" prop="materialNo" min-width="110" align="center" />
            <el-table-column label="物料名称" prop="materialName" min-width="130" align="center" />
            <el-table-column label="规格/用途" prop="specification" min-width="130" align="center" />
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
            <el-table-column label="状态/备注" min-width="140" align="center">
              <template #default="scope">{{ [scope.row.status, scope.row.remark].filter(Boolean).join(' ') || '--' }}</template>
            </el-table-column>
          </el-table>
        </div>
      </section>

      <section class="scan-section">
        <div class="section-title">排产与现场记录</div>
        <el-descriptions :column="3" border size="small" class="basic-descriptions">
          <el-descriptions-item label="排产单号">{{ scheduleInfo.scheduleNo || workOrder.scheduleNo || '待排产' }}</el-descriptions-item>
          <el-descriptions-item label="设备">{{ scheduleInfo.equipmentName || '--' }}</el-descriptions-item>
          <el-descriptions-item label="人员">{{ scheduleInfo.workerName || '--' }}</el-descriptions-item>
          <el-descriptions-item label="计划开始">{{ formatDateTime(scheduleInfo.plannedStartTime || workOrder.planStartTime) }}</el-descriptions-item>
          <el-descriptions-item label="计划结束">{{ formatDateTime(scheduleInfo.plannedEndTime || workOrder.planEndTime) }}</el-descriptions-item>
          <el-descriptions-item label="要求完成">{{ formatDateTime(workOrder.requiredEndTime) }}</el-descriptions-item>
        </el-descriptions>
        <div v-if="scheduleRecordRows.length" class="schedule-record-table">
          <el-table :data="scheduleRecordRows" size="small" border>
            <el-table-column label="序号" prop="index" width="64" align="center" />
            <el-table-column label="加工工序" prop="operationName" min-width="120" align="center" />
            <el-table-column label="设备" prop="equipmentName" min-width="120" align="center" />
            <el-table-column label="人员" prop="operatorName" min-width="100" align="center" />
            <el-table-column label="实际工时" prop="actualHours" width="96" align="center" />
            <el-table-column label="备注" prop="scheduleRemark" min-width="140" align="center" />
          </el-table>
        </div>
      </section>
    </main>

    <el-empty v-else-if="!loading" description="未找到工单扫码数据" />

    <el-dialog v-model="reportOpen" :title="reportTitle" width="420px" append-to-body>
      <el-form :model="reportForm" label-width="90px">
        <el-form-item label="工单号">
          <el-input :model-value="workOrder.orderNo || '--'" disabled />
        </el-form-item>
        <el-form-item label="本次数量" v-if="reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :precision="3" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="工时">
          <el-input-number v-model="reportForm.workHours" :min="0" :precision="2" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="reportForm.remark" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportOpen = false">取消</el-button>
        <el-button type="primary" :loading="reportSubmitting" @click="submitWorkReport">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="previewOpen" :title="previewTitle" width="92vw" class="scan-preview-dialog" append-to-body>
      <div v-loading="previewLoading" class="excel-preview">
        <vue-office-excel
          v-if="previewSrc"
          :src="previewSrc"
          class="excel-preview__viewer"
          @rendered="previewLoading = false"
          @error="handlePreviewError"
        />
        <div v-else-if="previewFallbackVisible" class="scan-preview-fallback">
          <el-tabs v-model="previewActiveSheet">
            <el-tab-pane v-for="sheet in previewSheets" :key="sheet.name" :name="sheet.name" :label="sheet.name">
              <div class="fallback-table-wrap">
                <table class="fallback-table">
                  <tbody>
                    <tr v-for="rowIndex in sheet.maxRow" :key="rowIndex">
                      <th>{{ rowIndex }}</th>
                      <td v-for="colIndex in sheet.maxColumn" :key="colIndex">
                        {{ fallbackCellValue(sheet, rowIndex, colIndex) }}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
        <el-empty v-else-if="!previewLoading" description="暂无可预览文件" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import VueOfficeExcel from '@vue-office/excel'
import '@vue-office/excel/lib/index.css'
import { parseTime } from '@/utils/ruoyi'
import { getScanWorkOrderDetail, previewScanWorkOrderNcAttachment } from '@/api/production/workOrder'
import { addWorkReport } from '@/api/production/workReport'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const loaded = ref(false)
const scanData = ref({})
const reportOpen = ref(false)
const reportSubmitting = ref(false)
const previewOpen = ref(false)
const previewTitle = ref('')
const previewSrc = ref('')
const previewLoading = ref(false)
const previewFallbackVisible = ref(false)
const previewSheets = ref([])
const previewActiveSheet = ref('')
const previewCurrentAttachment = ref(null)
let previewObjectUrl = ''

const reportForm = reactive({
  reportType: 1,
  reportQuantity: 0,
  workHours: undefined,
  remark: '',
})

const workOrder = computed(() => scanData.value.workOrder || {})
const operationRows = computed(() => Array.isArray(scanData.value.operationRows) ? scanData.value.operationRows : [])
const materialRows = computed(() => Array.isArray(scanData.value.materialRows) ? scanData.value.materialRows : [])
const ncAttachments = computed(() => Array.isArray(scanData.value.ncAttachments) ? scanData.value.ncAttachments : [])
const scheduleInfo = computed(() => scanData.value.scheduleInfo || {})
const scheduleRecordRows = computed(() => Array.isArray(scanData.value.scheduleRecordRows) ? scanData.value.scheduleRecordRows : [])

const statusTag = computed(() => {
  const text = String(workOrder.value.statusLabel || '')
  if (text.includes('完成')) return 'success'
  if (text.includes('质检') || text.includes('排产')) return 'warning'
  if (text.includes('关闭')) return 'info'
  return 'primary'
})

const canStartWorkOrder = computed(() => {
  const status = Number(workOrder.value.status)
  return status === 0 || String(workOrder.value.statusLabel || '').includes('待开工')
})

const canFinishWorkOrder = computed(() => {
  const status = Number(workOrder.value.status)
  return status === 1 || String(workOrder.value.statusLabel || '').includes('进行中')
})

const reportTitle = computed(() => reportForm.reportType === 1 ? '工单开工' : '工单完工')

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

function openWorkReportDialog(reportType) {
  reportForm.reportType = reportType
  reportForm.reportQuantity = reportType === 3 ? remainingQuantity() : 0
  reportForm.workHours = undefined
  reportForm.remark = ''
  reportOpen.value = true
}

async function submitWorkReport() {
  if (!workOrder.value.id) {
    ElMessage.warning('未获取到工单ID')
    return
  }
  reportSubmitting.value = true
  try {
    await addWorkReport({
      orderId: workOrder.value.id,
      reportType: reportForm.reportType,
      reportQuantity: reportForm.reportType === 3 ? reportForm.reportQuantity : 0,
      workHours: reportForm.workHours,
      remark: reportForm.remark,
    })
    ElMessage.success(reportForm.reportType === 1 ? '开工成功' : '完工成功')
    reportOpen.value = false
    await loadScanDetail()
  } finally {
    reportSubmitting.value = false
  }
}

function openProcedureWorkReport() {
  router.push({
    path: '/production/procedureWorkReport/index',
    query: {
      orderNo: workOrder.value.orderNo,
      workOrderId: workOrder.value.id,
    },
  })
}

function formatFaceCodes(faceCodes) {
  return Array.isArray(faceCodes) && faceCodes.length ? faceCodes.join(', ') : '--'
}

function remainingQuantity() {
  return Math.max(Number(workOrder.value.planQuantity || 0) - Number(workOrder.value.completedQuantity || 0), 0)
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
  previewFallbackVisible.value = false
  previewSheets.value = []
  previewActiveSheet.value = ''
  previewCurrentAttachment.value = item
  previewOpen.value = true
  previewLoading.value = true
  try {
    const response = await fetch(attachmentDownloadUrl(item))
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const blob = await response.blob()
    previewObjectUrl = URL.createObjectURL(blob)
    previewSrc.value = previewObjectUrl
  } catch (error) {
    await loadAttachmentPreviewFallback(item)
  }
}

function downloadAttachment(item = {}) {
  window.open(attachmentDownloadUrl(item), '_blank')
}

function revokePreviewUrl() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl)
    previewObjectUrl = ''
  }
  previewSrc.value = ''
}

function handlePreviewError() {
  revokePreviewUrl()
  loadAttachmentPreviewFallback(previewCurrentAttachment.value)
}

async function loadAttachmentPreviewFallback(item = {}) {
  if (!item) {
    previewLoading.value = false
    ElMessage.error('NC程序单附件预览失败')
    return
  }
  try {
    const workOrderId = Number(route.params.workOrderId || 0)
    const fileName = item.sourceFileName || item.fileName || item.name
    const response = await previewScanWorkOrderNcAttachment(workOrderId, fileName)
    const data = response?.data ?? response ?? {}
    previewSheets.value = Array.isArray(data.sheets) ? data.sheets : []
    previewActiveSheet.value = previewSheets.value[0]?.name || ''
    previewFallbackVisible.value = previewSheets.value.length > 0
    if (!previewFallbackVisible.value) {
      ElMessage.error('NC程序单附件预览失败')
    }
  } catch (error) {
    ElMessage.error('NC程序单附件预览失败')
  } finally {
    previewLoading.value = false
  }
}

function fallbackCellValue(sheet, rowIndex, colIndex) {
  const cell = (sheet?.cells || []).find((item) => item.row === rowIndex && item.col === colIndex)
  return cell?.value || ''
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
  padding: 12px;
  color: #1f2937;
  background: #f4f6f8;
}

.scan-main {
  max-width: 1180px;
  margin: 0 auto;
}

.scan-header,
.scan-section {
  border: 1px solid #d8dee6;
  background: #fff;
}

.scan-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  padding: 14px;
  margin-bottom: 12px;
}

.scan-kicker {
  color: #64748b;
  font-size: 13px;
}

.scan-header h1 {
  margin: 4px 0;
  color: #111827;
  font-size: 24px;
  line-height: 1.2;
}

.scan-header p {
  margin: 0;
  color: #475569;
}

.scan-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
}

.scan-section {
  padding: 12px;
  margin-bottom: 12px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-title {
  margin-bottom: 10px;
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.section-head .section-title {
  margin-bottom: 0;
}

.table-scroll {
  width: 100%;
  overflow-x: auto;
}

.basic-descriptions :deep(.el-descriptions__label) {
  width: 96px;
  text-align: center;
}

.basic-descriptions :deep(.el-descriptions__content) {
  text-align: center;
}

.schedule-record-table {
  margin-top: 10px;
}

.excel-preview {
  height: 72vh;
}

.excel-preview__viewer {
  height: 100%;
}

.scan-preview-fallback {
  height: 100%;
  overflow: hidden;
}

.fallback-table-wrap {
  width: 100%;
  overflow: auto;
}

.fallback-table {
  width: max-content;
  min-width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

.fallback-table th,
.fallback-table td {
  min-width: 72px;
  padding: 4px 6px;
  border: 1px solid #e5e7eb;
  white-space: nowrap;
  text-align: center;
}

.fallback-table th {
  position: sticky;
  left: 0;
  background: #f8fafc;
  z-index: 1;
}

@media (max-width: 768px) {
  .scan-header {
    flex-direction: column;
  }

  .scan-actions {
    align-items: stretch;
    width: 100%;
  }

  .scan-actions :deep(.el-button-group) {
    display: flex;
    width: 100%;
  }

  .scan-actions :deep(.el-button) {
    flex: 1;
  }
}
</style>

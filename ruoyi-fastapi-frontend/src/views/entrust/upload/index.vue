<template>
  <div class="app-container">
    <el-form :inline="true" v-show="showSearch" class="mb8">
      <el-form-item label="类型">
        <el-select v-model="queryParams.outsourceType" clearable placeholder="全部" style="width: 140px">
          <el-option label="零件委外" value="part" />
          <el-option label="工序委外" value="operation" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Upload" @click="openUpload">上传委外单</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table ref="batchTableRef" v-loading="loading" :data="batchList" row-key="id" @expand-change="handleExpandChange">
      <el-table-column type="expand">
        <template #default="scope">
          <div style="padding: 12px 20px">
            <div class="detail-toolbar mb8">
              <el-button type="primary" plain size="small" @click="doRefreshPrices(scope.row)">刷新91价格</el-button>
              <el-button type="success" plain size="small" @click="openInquiryDialog(scope.row)">发起询价</el-button>
              <el-button plain size="small" @click="openAddLine(scope.row)">新增行</el-button>
            </div>
            <el-table :data="expandedLines" border size="small" max-height="400" v-loading="expandLoading">
              <el-table-column label="#" prop="lineNo" width="50" />
              <el-table-column label="模具号" prop="moldNo" width="120" />
              <el-table-column label="零件号" prop="partNo" width="100" />
              <el-table-column label="名称" prop="partName" width="120" show-overflow-tooltip />
              <el-table-column label="委外清单" width="88" align="center">
                <template #default="s">
                  <el-tag v-if="s.row.inOutsourceList" type="success" size="small">是</el-tag>
                  <el-tag v-else type="info" size="small">否</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="成本价" width="80" align="center">
                <template #default="s">
                  <el-tag v-if="s.row.costMatched" type="success" size="small">有</el-tag>
                  <el-tag v-else type="danger" size="small">无</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="重量" prop="weightKg" width="80" />
              <el-table-column label="热处理" prop="heatTreatment" width="100" />
              <el-table-column label="核算工艺" min-width="160" show-overflow-tooltip>
                <template #default="s">
                  <span>{{ s.row.accountingProcessDisplay || s.row.accountingProcess || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="加工费" prop="processingFee" width="90" />
              <el-table-column label="热处理费" prop="heatTreatmentFee" width="90" />
              <el-table-column label="合计" prop="totalAmount" width="90" />
              <el-table-column label="图纸" width="70" align="center">
                <template #default="s">
                  <el-tag v-if="s.row.drawingId" type="success" size="small">有</el-tag>
                  <el-tag v-else type="info" size="small">无</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="140" fixed="right">
                <template #default="s">
                  <el-button link type="primary" @click="editLine(s.row)">改</el-button>
                  <el-button link type="danger" @click="removeLine(s.row)">删</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="批次号" prop="batchNo" width="160" />
      <el-table-column label="标题" prop="title" min-width="160" show-overflow-tooltip />
      <el-table-column label="类型" width="100" align="center">
        <template #default="s">
          <el-tag v-if="s.row.outsourceType === 'part'" type="primary" size="small">零件委外</el-tag>
          <el-tag v-else type="warning" size="small">工序委外</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" prop="status" width="120" align="center" />
      <el-table-column label="询价单" width="90" align="center">
        <template #default="s">
          <el-link v-if="s.row.inquiryId" type="primary" @click="goInquiry(s.row.inquiryId)">#{{ s.row.inquiryId }}</el-link>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="上传时间" prop="createdAt" width="170" />
      <el-table-column label="操作" width="120" align="center">
        <template #default="s">
          <el-button link type="primary" @click="toggleExpand(s.row)">明细</el-button>
          <el-button link type="danger" @click="handleDeleteBatch(s.row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <!-- 上传 -->
    <el-dialog title="上传委外采购单" v-model="uploadOpen" width="520px" append-to-body destroy-on-close>
      <el-form label-width="120px">
        <el-form-item label="仅委外清单">
          <el-switch v-model="uploadForm.onlyOutsourceList" />
          <span class="tip">开启后只保留 178 委外清单中存在的行</span>
        </el-form-item>
        <el-form-item label="Excel 文件" required>
          <el-upload
            ref="uploadRef"
            v-model:file-list="uploadFileList"
            :auto-upload="false"
            :limit="1"
            accept=".xlsx,.xls"
            :on-exceed="onUploadExceed"
          >
            <el-button type="primary">选择文件</el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadOpen = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">解析并导入</el-button>
      </template>
    </el-dialog>

    <!-- 改行 -->
    <el-dialog title="编辑明细" v-model="lineEditOpen" width="480px" append-to-body>
      <el-form :model="lineForm" label-width="100px">
        <el-form-item label="模具号"><el-input v-model="lineForm.moldNo" /></el-form-item>
        <el-form-item label="零件号"><el-input v-model="lineForm.partNo" /></el-form-item>
        <el-form-item label="名称"><el-input v-model="lineForm.partName" /></el-form-item>
        <el-form-item label="加工费"><el-input-number v-model="lineForm.processingFee" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="热处理费"><el-input-number v-model="lineForm.heatTreatmentFee" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="合计"><el-input-number v-model="lineForm.totalAmount" :min="0" :precision="2" /></el-form-item>
        <el-form-item label="重取91价"><el-switch v-model="lineForm.refreshCost" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="lineEditOpen = false">取消</el-button>
        <el-button type="primary" @click="saveLineEdit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新增行 -->
    <el-dialog title="新增明细" v-model="lineAddOpen" width="400px" append-to-body>
      <el-form :model="lineAddForm" label-width="80px">
        <el-form-item label="模具号"><el-input v-model="lineAddForm.moldNo" /></el-form-item>
        <el-form-item label="零件号"><el-input v-model="lineAddForm.partNo" /></el-form-item>
        <el-form-item label="名称"><el-input v-model="lineAddForm.partName" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="lineAddOpen = false">取消</el-button>
        <el-button type="primary" @click="saveLineAdd">保存</el-button>
      </template>
    </el-dialog>

    <!-- 发起询价 -->
    <el-dialog title="从批次创建询价" v-model="inquiryOpen" width="480px" append-to-body>
      <el-form :model="inquiryForm" label-width="100px">
        <el-form-item label="项目" required>
          <el-select v-model="inquiryForm.projectId" filterable placeholder="选择项目" style="width: 100%">
            <el-option v-for="p in projectOptions" :key="p.id" :label="p.name + ' (' + p.projectNo + ')'" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="询价标题" required>
          <el-input v-model="inquiryForm.title" />
        </el-form-item>
        <el-form-item label="报价截止">
          <el-date-picker v-model="inquiryForm.deadline" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="inquiryOpen = false">取消</el-button>
        <el-button type="primary" :loading="inquiryCreating" @click="submitCreateInquiry">创建询价草稿</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="EntrustUpload">
import {
  listUploadBatch, getUploadBatch, parseUploadExcel, deleteUploadBatch,
  refreshUploadPrices, updateUploadLine, addUploadLine,
  deleteUploadLine, createInquiryFromBatch
} from '@/api/entrust/upload'
import { listProject } from '@/api/entrust/project'

const { proxy } = getCurrentInstance()

const loading = ref(false)
const showSearch = ref(true)
const batchList = ref([])
const total = ref(0)
const queryParams = ref({ pageNum: 1, pageSize: 10, outsourceType: undefined })

const uploadOpen = ref(false)
const uploading = ref(false)
const uploadRef = ref(null)
const uploadFileList = ref([])
const uploadForm = ref({ onlyOutsourceList: true })

function pickUploadFile() {
  if (!uploadFileList.value?.length) return null
  const item = uploadFileList.value[uploadFileList.value.length - 1]
  if (item?.raw instanceof File) return item.raw
  if (item instanceof File) return item
  return item?.raw ?? null
}

const batchTableRef = ref(null)
const expandedLines = ref([])
const expandLoading = ref(false)
const expandedBatchId = ref(null)

const lineEditOpen = ref(false)
const lineForm = ref({})
const lineAddOpen = ref(false)
const lineAddForm = ref({ moldNo: '', partNo: '', partName: '' })
let currentBatchId = null

const inquiryOpen = ref(false)
const inquiryCreating = ref(false)
const inquiryForm = ref({ projectId: undefined, title: '', deadline: '' })
const projectOptions = ref([])

function getList() {
  loading.value = true
  listUploadBatch({
    page_num: queryParams.value.pageNum,
    page_size: queryParams.value.pageSize,
    outsource_type: queryParams.value.outsourceType
  }).then(res => {
    batchList.value = res.rows || []
    total.value = res.total || 0
  }).finally(() => { loading.value = false })
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  queryParams.value.outsourceType = undefined
  handleQuery()
}

function openUpload() {
  uploadForm.value = { onlyOutsourceList: true }
  uploadFileList.value = []
  uploadOpen.value = true
}

function onUploadExceed(files) {
  uploadRef.value?.clearFiles()
  uploadFileList.value = []
  const file = files[0]
  if (file) uploadRef.value?.handleStart(file)
}

function submitUpload() {
  const file = pickUploadFile()
  if (!file) {
    proxy.$modal.msgWarning('请选择 Excel 文件')
    return
  }
  const fd = new FormData()
  fd.append('file', file)
  fd.append('only_outsource_list', uploadForm.value.onlyOutsourceList ? 'true' : 'false')
  uploading.value = true
  parseUploadExcel(fd).then(res => {
    const detectedType = res.data.outsource_type || 'part'
    const typeLabel = detectedType === 'operation' ? '工序委外' : '零件委外'
    proxy.$modal.msgSuccess(`导入 ${res.data.lineCount} 行（${typeLabel}），跳过 ${res.data.skipped} 行。图纸拆分已在后台进行。`)
    uploadOpen.value = false
    uploadFileList.value = []
    getList()
  }).finally(() => { uploading.value = false })
}

function toggleExpand(row) {
  batchTableRef.value.toggleRowExpansion(row)
}

function handleExpandChange(row, expandedRows) {
  const isExpanded = expandedRows.some(r => r.id === row.id)
  if (!isExpanded) {
    expandedLines.value = []
    expandedBatchId.value = null
    return
  }
  loadBatchLines(row.id)
}

async function loadBatchLines(batchId) {
  expandLoading.value = true
  expandedBatchId.value = batchId
  try {
    const res = await getUploadBatch(batchId)
    expandedLines.value = res.data.lines || []
  } finally {
    expandLoading.value = false
  }
}

function handleDeleteBatch(row) {
  proxy.$modal.confirm('确认删除该批次及全部明细？').then(() => {
    return deleteUploadBatch(row.id)
  }).then(() => {
    proxy.$modal.msgSuccess('已删除')
    getList()
    if (expandedBatchId.value === row.id) {
      expandedLines.value = []
      expandedBatchId.value = null
    }
  }).catch(() => {})
}

function doRefreshPrices(batchRow) {
  refreshUploadPrices(batchRow.id).then(res => {
    proxy.$modal.msgSuccess(`已更新 ${res.data.updated}/${res.data.total} 行`)
    loadBatchLines(batchRow.id)
  })
}

function editLine(row) {
  lineForm.value = { ...row, refreshCost: false }
  lineEditOpen.value = true
}

function saveLineEdit() {
  const id = lineForm.value.id
  updateUploadLine(id, {
    mold_no: lineForm.value.moldNo,
    part_no: lineForm.value.partNo,
    part_name: lineForm.value.partName,
    processing_fee: lineForm.value.processingFee,
    heat_treatment_fee: lineForm.value.heatTreatmentFee,
    total_amount: lineForm.value.totalAmount,
    refresh_cost: lineForm.value.refreshCost
  }).then(() => {
    lineEditOpen.value = false
    if (expandedBatchId.value) loadBatchLines(expandedBatchId.value)
  })
}

function openAddLine(batchRow) {
  currentBatchId = batchRow.id
  lineAddForm.value = { moldNo: '', partNo: '', partName: '' }
  lineAddOpen.value = true
}

function saveLineAdd() {
  addUploadLine(currentBatchId, {
    mold_no: lineAddForm.value.moldNo,
    part_no: lineAddForm.value.partNo,
    part_name: lineAddForm.value.partName
  }).then(() => {
    lineAddOpen.value = false
    if (expandedBatchId.value === currentBatchId) loadBatchLines(currentBatchId)
  })
}

function removeLine(row) {
  proxy.$modal.confirm('删除该行？').then(() => deleteUploadLine(row.id)).then(() => {
    if (expandedBatchId.value) loadBatchLines(expandedBatchId.value)
  }).catch(() => {})
}

function openInquiryDialog(batchRow) {
  listProject({ page_num: 1, page_size: 200, status: 'confirmed' }).then(res => {
    projectOptions.value = res.rows || []
  })
  currentBatchId = batchRow.id
  inquiryForm.value = {
    projectId: undefined,
    title: batchRow.title || batchRow.batchNo,
    deadline: ''
  }
  inquiryOpen.value = true
}

function submitCreateInquiry() {
  if (!inquiryForm.value.projectId) {
    proxy.$modal.msgWarning('请选择项目')
    return
  }
  inquiryCreating.value = true
  createInquiryFromBatch(currentBatchId, {
    project_id: inquiryForm.value.projectId,
    title: inquiryForm.value.title,
    deadline: inquiryForm.value.deadline || undefined,
    ensure_drawings: true
  }).then(res => {
    proxy.$modal.msgSuccess('询价草稿已创建 #' + res.data.inquiryId)
    inquiryOpen.value = false
    getList()
  }).finally(() => { inquiryCreating.value = false })
}

function goInquiry(id) {
  proxy.$router.push({ path: '/entrust/project', query: { inquiryId: id } })
}

onMounted(() => getList())
</script>

<style scoped>
.tip { margin-left: 8px; color: #909399; font-size: 12px; }
.detail-toolbar { display: flex; gap: 8px; flex-wrap: wrap; }
.mb8 { margin-bottom: 8px; }
</style>

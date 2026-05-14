<template>
  <div class="app-container">
    <el-form
      ref="queryRef"
      :model="queryParams"
      :inline="true"
      v-show="showSearch"
      label-width="80px"
    >
      <el-form-item label="合同编号" prop="contractNo">
        <el-input
          v-model="queryParams.contractNo"
          placeholder="请输入合同编号"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="合同名称" prop="contractName">
        <el-input
          v-model="queryParams.contractName"
          placeholder="请输入合同名称"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="供应商" prop="supplierName">
        <el-input
          v-model="queryParams.supplierName"
          placeholder="请输入供应商名称"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select
          v-model="queryParams.status"
          placeholder="请选择状态"
          clearable
          style="width: 180px"
        >
          <el-option
            v-for="item in statusOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar-row mb8">
      <div class="toolbar-left">
        <el-button
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['system:contract:add']"
        >
          新增
        </el-button>
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate()"
          v-hasPermi="['system:contract:edit']"
        >
          修改
        </el-button>
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['system:contract:remove']"
        >
          删除
        </el-button>
        <el-button
          type="warning"
          plain
          icon="Document"
          @click="handlePdfImport"
          v-hasPermi="['system:contract:add']"
        >
          PDF导入
        </el-button>
      </div>
      <div class="toolbar-right">
        <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
        <el-button
          type="success"
          icon="Upload"
          @click="openExcelImportDialog"
          v-hasPermi="['system:contract:add']"
        >
          导入
        </el-button>
        <el-dropdown @command="handleExportCommand" v-hasPermi="['system:contract:list']">
          <el-button type="warning" icon="Download">
            导出
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="page">按页导出</el-dropdown-item>
              <el-dropdown-item command="selected">选中导出</el-dropdown-item>
              <el-dropdown-item command="all">全部导出</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <el-table
      v-loading="loading"
      :data="contractList"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="合同编号" align="center" prop="contractNo" min-width="180" />
      <el-table-column
        label="合同名称"
        align="center"
        prop="contractName"
        min-width="240"
        show-overflow-tooltip
      />
      <el-table-column
        label="供应商"
        align="center"
        prop="supplierName"
        min-width="180"
        show-overflow-tooltip
      />
      <el-table-column label="合同类型" align="center" prop="contractType" width="120">
        <template #default="scope">{{ typeLabel(scope.row.contractType) }}</template>
      </el-table-column>
      <el-table-column label="合同金额" align="center" prop="contractAmount" width="130" />
      <el-table-column label="签署日期" align="center" prop="signDate" width="120">
        <template #default="scope">{{ dateText(scope.row.signDate) }}</template>
      </el-table-column>
      <el-table-column label="交付日期" align="center" min-width="210">
        <template #default="scope">{{ deliveryDateText(scope.row) || '-' }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="statusTag(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="附件" align="center" width="90">
        <template #default="scope">
          <el-button
            v-if="attachmentCount(scope.row.fileUrl || scope.row.file_url) > 0"
            link
            type="primary"
            @click.stop="viewAttachments(scope.row.fileUrl || scope.row.file_url)"
          >
            查看
          </el-button>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="180" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button
              link
              type="primary"
              icon="View"
              @click.stop="handleDetail(scope.row)"
              v-hasPermi="['system:contract:query']"
            />
          </el-tooltip>
          <el-button
            link
            type="primary"
            icon="Edit"
            @click.stop="handleUpdate(scope.row)"
            v-hasPermi="['system:contract:edit']"
          />
          <el-button
            link
            type="primary"
            icon="Delete"
            @click.stop="handleDelete(scope.row)"
            v-hasPermi="['system:contract:remove']"
          />
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />

    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form ref="contractRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同编号" prop="contractNo">
              <el-input v-model="form.contractNo" placeholder="请输入合同编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="合同名称" prop="contractName">
              <el-input v-model="form.contractName" placeholder="请输入合同名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="供应商ID" prop="supplierId">
              <el-input-number v-model="form.supplierId" :min="1" :precision="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商名称" prop="supplierName">
              <el-input v-model="form.supplierName" placeholder="请输入供应商名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同类型" prop="contractType">
              <el-select v-model="form.contractType" placeholder="请选择合同类型" style="width: 100%">
                <el-option
                  v-for="item in typeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option
                  v-for="item in statusOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="合同金额" prop="contractAmount">
              <el-input-number v-model="form.contractAmount" :precision="2" :step="0.01" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="签署日期" prop="signDate">
              <el-date-picker
                v-model="form.signDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择签署日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="最早交付" prop="earliestDeliveryDate">
              <el-date-picker
                v-model="form.earliestDeliveryDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择最早交付日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最晚交付" prop="latestDeliveryDate">
              <el-date-picker
                v-model="form.latestDeliveryDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择最晚交付日期"
                style="width: 100%"
                clearable
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="附件" prop="fileUrl">
          <FileUpload
            v-model="form.fileUrl"
            :limit="8"
            :file-type="['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'pdf', 'jpg', 'jpeg', 'png', 'gif', 'bmp']"
          />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="attachmentListVisible" title="附件列表" width="600px" append-to-body>
      <el-table :data="currentAttachmentList" border>
        <el-table-column label="序号" type="index" width="60" align="center" />
        <el-table-column label="文件名" prop="name" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button v-if="canPreviewAttachment(row)" type="primary" size="small" link @click="previewAttachment(row)">
              预览
            </el-button>
            <el-button type="success" size="small" link @click="downloadAttachment(row)">
              下载
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog
      v-model="attachmentPreviewVisible"
      :title="attachmentPreviewTitle"
      width="80%"
      append-to-body
      @closed="resetAttachmentPreview"
    >
      <div v-loading="attachmentPreviewLoading" style="min-height: 240px">
        <template v-if="attachmentPreviewType === 'excel'">
          <el-tabs v-model="attachmentPreviewActiveSheet">
            <el-tab-pane
              v-for="(sheet, sheetName) in attachmentPreviewSheets"
              :key="sheetName"
              :label="`${sheetName} (${sheet.total || 0})`"
              :name="sheetName"
            >
              <el-alert
                v-if="sheet.truncated"
                title="当前仅预览前 200 行数据"
                type="info"
                :closable="false"
                class="mb12"
              />
              <el-table :data="sheet.data || []" border max-height="460">
                <el-table-column
                  v-for="column in sheet.columns || []"
                  :key="column"
                  :prop="column"
                  :label="column"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </template>
        <template v-else-if="attachmentPreviewType === 'text'">
          <el-alert
            v-if="attachmentPreviewTruncated"
            title="当前仅预览前 20000 个字符"
            type="info"
            :closable="false"
            class="mb12"
          />
          <el-input v-model="attachmentPreviewText" type="textarea" :rows="22" readonly />
        </template>
        <template v-else-if="attachmentPreviewType === 'image'">
          <div class="contract-attachment-preview-image">
            <img :src="attachmentPreviewUrl" :alt="attachmentPreviewTitle" />
          </div>
        </template>
        <template v-else-if="attachmentPreviewType === 'pdf'">
          <iframe :src="attachmentPreviewUrl" class="contract-attachment-preview-pdf"></iframe>
        </template>
        <template v-else>
          <el-empty description="当前附件类型暂不支持站内预览" />
        </template>
      </div>
    </el-dialog>

    <el-dialog
      v-model="excelImportVisible"
      title="Excel导入"
      width="520px"
      append-to-body
      :close-on-click-modal="false"
      @closed="resetExcelImport"
    >
      <el-upload
        ref="excelUploadRef"
        drag
        :auto-upload="false"
        :show-file-list="true"
        :limit="1"
        accept=".xlsx,.xls"
        :on-change="handleExcelFileChange"
        :on-exceed="handleExcelFileExceed"
        :file-list="excelFileList"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将Excel文件拖到这里，或<em>点击选择文件</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">仅支持上传解析后的 Excel 文件（.xlsx / .xls）</div>
        </template>
      </el-upload>
      <div v-if="excelSelectedFileName" class="import-tip">
        当前文件：{{ excelSelectedFileName }}
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="excelImportLoading" @click="submitExcelImport">
            上传并导入
          </el-button>
          <el-button @click="excelImportVisible = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
    <PdfImportDialog v-model="pdfImportVisible" @success="getList" />
  </div>
</template>

<script setup name="Contract">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, UploadFilled } from '@element-plus/icons-vue'
import FileUpload from '@/components/FileUpload'
import {
  addContract,
  delContract,
  exportContract,
  getContract,
  listContract,
  previewContractAttachment,
  updateContract,
} from '@/api/system/contract'
import { importExcelData, previewExcel, uploadExcel } from '@/api/system/pdfImport'
import {
  canPreviewAttachment,
  downloadAttachmentWithAuth,
  extractFileName,
  fetchAttachmentObjectUrl,
  isImageAttachment,
  isPdfAttachment,
  openAttachment,
  parseAttachmentList,
  revokeAttachmentObjectUrl,
  resolveAttachmentUrl,
} from '@/utils/contractAttachment'
import { parseTime } from '@/utils/ruoyi'
import { loadViewState, saveViewState } from '@/utils/viewStateCache'
import PdfImportDialog from './components/PdfImportDialog.vue'

const VIEW_CACHE_KEY = 'system:contract:index'
const VIEW_CACHE_TTL = 2 * 60 * 1000

const route = useRoute()
const router = useRouter()

const typeOptions = [
  { label: '采购合同', value: 1 },
  { label: '销售合同', value: 2 },
  { label: '加工承揽合同', value: 3 },
  { label: '其他合同', value: 4 },
]

const statusOptions = [
  { label: '草稿', value: 1 },
  { label: '审批中', value: 2 },
  { label: '执行中', value: 3 },
  { label: '已完成', value: 4 },
  { label: '已作废', value: 5 },
]

const queryRef = ref()
const contractRef = ref()
const excelUploadRef = ref()
const loading = ref(false)
const excelImportLoading = ref(false)
const showSearch = ref(true)
const open = ref(false)
const excelImportVisible = ref(false)
const title = ref('')
const total = ref(0)
const contractList = ref([])
const ids = ref([])
const rows = ref([])
const single = ref(true)
const multiple = ref(true)
const pdfImportVisible = ref(false)
const excelFileList = ref([])
const excelRawFile = ref(null)
const excelSelectedFileName = ref('')
const attachmentListVisible = ref(false)
const currentAttachmentList = ref([])
const attachmentPreviewVisible = ref(false)
const attachmentPreviewLoading = ref(false)
const attachmentPreviewTitle = ref('附件预览')
const attachmentPreviewType = ref('')
const attachmentPreviewSheets = ref({})
const attachmentPreviewText = ref('')
const attachmentPreviewUrl = ref('')
const attachmentPreviewTruncated = ref(false)
const attachmentPreviewActiveSheet = ref('')
const queryParams = ref(newQuery())
const form = ref(newForm())

const rules = {
  contractNo: [{ required: true, message: '请输入合同编号', trigger: 'blur' }],
  contractName: [{ required: true, message: '请输入合同名称', trigger: 'blur' }],
  supplierId: [{ required: true, message: '请输入供应商ID', trigger: 'blur' }],
  supplierName: [{ required: true, message: '请输入供应商名称', trigger: 'blur' }],
  contractType: [{ required: true, message: '请选择合同类型', trigger: 'change' }],
  signDate: [{ required: true, message: '请选择签署日期', trigger: 'change' }],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }],
}

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    contractNo: undefined,
    contractName: undefined,
    supplierName: undefined,
    status: undefined,
  }
}

function newForm() {
  return {
    id: undefined,
    contractNo: undefined,
    contractName: undefined,
    supplierId: undefined,
    supplierName: undefined,
    contractType: 1,
    contractAmount: undefined,
    signDate: undefined,
    earliestDeliveryDate: undefined,
    latestDeliveryDate: undefined,
    status: 1,
    fileUrl: undefined,
    remark: undefined,
  }
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {}
}

function num(value) {
  if (value === undefined || value === null || value === '') return undefined
  const parsed = Number(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

function dateOf(value) {
  if (!value) return undefined
  return typeof value === 'string' ? value.slice(0, 10) : parseTime(value, '{y}-{m}-{d}')
}

function normalize(source = {}) {
  return {
    id: num(source.id),
    contractNo: source.contractNo ?? source.contract_no,
    contractName: source.contractName ?? source.contract_name,
    supplierId: num(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    contractType: num(source.contractType ?? source.contract_type) ?? 1,
    contractAmount: source.contractAmount ?? source.contract_amount,
    signDate: dateOf(source.signDate ?? source.sign_date),
    earliestDeliveryDate: dateOf(source.earliestDeliveryDate ?? source.earliest_delivery_date),
    latestDeliveryDate: dateOf(source.latestDeliveryDate ?? source.latest_delivery_date),
    status: num(source.status) ?? 1,
    fileUrl: source.fileUrl ?? source.file_url,
    remark: source.remark,
  }
}

function mergeDefined(base, extra) {
  const next = { ...base }
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined) {
      next[key] = extra[key]
    }
  })
  return next
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === Number(value))?.label || '-'
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === Number(value))?.label || '-'
}

function statusTag(value) {
  return ({ 1: 'info', 2: 'warning', 3: 'success', 4: '', 5: 'danger' })[Number(value)] ?? 'info'
}

function dateText(value) {
  return value ? parseTime(value, '{y}-{m}-{d}') : ''
}

function deliveryDateText(row = {}) {
  const earliest = dateText(row.earliestDeliveryDate ?? row.earliest_delivery_date)
  const latest = dateText(row.latestDeliveryDate ?? row.latest_delivery_date)
  if (earliest && latest) return `${earliest} 至 ${latest}`
  return latest || earliest
}

function exportFilename(scope) {
  const scopeText = { page: '按页', selected: '选中', all: '全部' }[scope] || '全部'
  return `合同列表_${scopeText}_${Date.now()}.xlsx`
}

function attachmentCount(value) {
  return parseAttachmentList(value).length
}

function getImportedExcelFilename(resource) {
  const match = String(resource || '').match(/\/system\/contract\/pdf\/excel\/([^/?#]+)/i)
  if (!match?.[1]) {
    return ''
  }
  try {
    return decodeURIComponent(match[1])
  } catch (_error) {
    return match[1]
  }
}

async function getList() {
  loading.value = true
  try {
    const res = await listContract(queryParams.value)
    contractList.value = res?.rows ?? []
    total.value = res?.total ?? 0
    persistViewState()
  } finally {
    loading.value = false
  }
}

function restoreViewState() {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  if (!cached) {
    return null
  }
  queryParams.value = {
    ...newQuery(),
    ...(cached.queryParams || {}),
  }
  contractList.value = Array.isArray(cached.contractList) ? cached.contractList : []
  total.value = Number(cached.total ?? 0)
  showSearch.value = cached.showSearch !== undefined ? Boolean(cached.showSearch) : showSearch.value
  return {
    queryParams: { ...queryParams.value },
  }
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    queryParams: { ...queryParams.value },
    contractList: contractList.value,
    total: total.value,
    showSearch: showSearch.value,
  })
}

function handleQuery() {
  queryParams.value.pageNum = 1
  getList()
}

function resetQuery() {
  queryRef.value?.resetFields()
  queryParams.value = newQuery()
  handleQuery()
}

function handleSelectionChange(selection) {
  rows.value = selection
  ids.value = selection.map((item) => item.id)
  single.value = selection.length !== 1
  multiple.value = selection.length === 0
}

function resetForm() {
  contractRef.value?.resetFields()
  form.value = newForm()
}

function resetAttachmentPreview() {
  revokeAttachmentObjectUrl(attachmentPreviewUrl.value)
  attachmentPreviewType.value = ''
  attachmentPreviewTitle.value = '附件预览'
  attachmentPreviewSheets.value = {}
  attachmentPreviewText.value = ''
  attachmentPreviewUrl.value = ''
  attachmentPreviewTruncated.value = false
  attachmentPreviewActiveSheet.value = ''
}

async function openAttachmentPreview(attachment) {
  const resource = attachment?.url
  if (!resource) {
    ElMessage.warning('暂无可预览附件')
    return false
  }
  if (isImageAttachment(attachment) || isPdfAttachment(attachment)) {
    resetAttachmentPreview()
    try {
      attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || '文件预览'
      attachmentPreviewType.value = isImageAttachment(attachment) ? 'image' : 'pdf'
      attachmentPreviewUrl.value = await fetchAttachmentObjectUrl(resource)
      attachmentPreviewVisible.value = Boolean(attachmentPreviewUrl.value)
      if (!attachmentPreviewVisible.value) {
        return await openAttachment(attachment)
      }
      return true
    } catch (_error) {
      return await openAttachment(attachment)
    }
  }

  attachmentPreviewLoading.value = true
  resetAttachmentPreview()
  try {
    const importedExcelFilename = getImportedExcelFilename(resource)
    if (importedExcelFilename) {
      try {
        attachmentPreviewTitle.value = attachment?.name || extractFileName(resource) || '文件预览'
        attachmentPreviewType.value = 'excel'
        attachmentPreviewSheets.value = dataOf(await previewExcel(importedExcelFilename))
        attachmentPreviewActiveSheet.value = Object.keys(attachmentPreviewSheets.value)[0] || ''
        attachmentPreviewVisible.value = true
        return true
      } catch (_excelPreviewError) {
        resetAttachmentPreview()
      }
    }

    const previewResult = dataOf(await previewContractAttachment(resource))
    if (!previewResult?.type || previewResult.type === 'direct') {
      return await openAttachment({
        ...attachment,
        url: previewResult?.url || resource,
      })
    }
    attachmentPreviewTitle.value = previewResult.name || extractFileName(resource) || '附件预览'
    attachmentPreviewType.value = previewResult.type
    if (previewResult.type === 'excel') {
      attachmentPreviewSheets.value = previewResult.sheets || {}
      attachmentPreviewActiveSheet.value = Object.keys(attachmentPreviewSheets.value)[0] || ''
    } else if (previewResult.type === 'text') {
      attachmentPreviewText.value = previewResult.content || ''
      attachmentPreviewTruncated.value = Boolean(previewResult.truncated)
    }
    attachmentPreviewVisible.value = true
    return true
  } catch (error) {
    ElMessage.warning(error?.message || '附件预览失败，已为你切换到直接打开')
    return await openAttachment(attachment)
  } finally {
    attachmentPreviewLoading.value = false
  }
}

async function viewAttachments(attachments) {
  const attachmentList = parseAttachmentList(attachments)
  if (!attachmentList.length) {
    ElMessage.warning('暂无可查看附件')
    return
  }
  currentAttachmentList.value = attachmentList
  attachmentListVisible.value = true
}

async function previewAttachment(attachment) {
  if (canPreviewAttachment(attachment)) {
    await openAttachmentPreview(attachment)
    return
  }
  if (!(await openAttachment(attachment))) {
    const fallbackUrl = resolveAttachmentUrl(attachment?.url)
    if (!fallbackUrl) {
      ElMessage.warning('该附件类型暂不支持预览')
      return
    }
    window.location.href = fallbackUrl
  }
}

async function downloadAttachment(attachment) {
  try {
    if (!(await downloadAttachmentWithAuth(attachment))) {
      ElMessage.warning('附件链接无效')
    }
  } catch (error) {
    ElMessage.warning(error?.message || '附件下载失败')
  }
}

async function handleDetail(row) {
  const id = row?.id
  if (!id) {
    ElMessage.warning('请选择一条合同数据')
    return
  }
  router.push('/system/contract-detail/index/' + id)
}

function handleAdd() {
  resetForm()
  title.value = '新增合同'
  open.value = true
}

async function handleUpdate(row) {
  resetForm()
  if (row && typeof row === 'object' && row.constructor?.name === 'MouseEvent') {
    row = undefined
  }
  const id = row?.id ?? ids.value[0]
  if (!id) {
    ElMessage.warning('请选择一条合同数据')
    return
  }
  const pickedRow = row || contractList.value.find((item) => String(item.id) === String(id)) || rows.value[0]
  const rowData = normalize(pickedRow)
  const res = await getContract(id)
  const detail = normalize(dataOf(res))
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail)
  form.value.id = detail.id ?? rowData.id ?? id
  title.value = '修改合同'
  open.value = true
}

function cancel() {
  open.value = false
  resetForm()
}

function submitForm() {
  contractRef.value?.validate(async (valid) => {
    if (!valid) return
    if (form.value.id !== undefined) {
      await updateContract(form.value)
      ElMessage.success('修改成功')
    } else {
      await addContract(form.value)
      ElMessage.success('新增成功')
    }
    open.value = false
    getList()
  })
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(',')
  const label =
    row?.contractNo || rows.value.map((item) => item.contractNo || item.id).join('、') || value

  if (!value) {
    ElMessage.warning('请选择要删除的合同数据')
    return
  }

  ElMessageBox.confirm(`是否确认删除合同“${label}”？`, '系统提示', { type: 'warning' })
    .then(() => delContract(value))
    .then(() => {
      ElMessage.success('删除成功')
      getList()
    })
    .catch(() => {})
}

function handlePdfImport() {
  pdfImportVisible.value = true
}

function openExcelImportDialog() {
  excelImportVisible.value = true
}

async function clearAiWorkflowQuery() {
  const nextQuery = { ...route.query }
  delete nextQuery.workflow
  delete nextQuery.exportScope
  delete nextQuery.t
  await router.replace({ query: nextQuery })
}

async function handleAiWorkflowQuery() {
  const workflow = route.query.workflow ? String(route.query.workflow) : ''
  if (!workflow) {
    return
  }
  if (workflow === 'contractPdfImport') {
    handlePdfImport()
    await clearAiWorkflowQuery()
    return
  }
  if (workflow === 'contractExcelImport') {
    openExcelImportDialog()
    await clearAiWorkflowQuery()
    return
  }
  if (workflow === 'contractExport') {
    const exportScope = route.query.exportScope ? String(route.query.exportScope) : 'all'
    const resolvedScope = ['page', 'selected', 'all'].includes(exportScope) ? exportScope : 'all'
    await handleExportCommand(resolvedScope)
    await clearAiWorkflowQuery()
  }
}

function applyRouteQueryFilters() {
  const contractNo = route.query.contractNo ? String(route.query.contractNo) : ''
  if (contractNo) {
    queryParams.value.contractNo = contractNo
  }
}

function resetExcelImport() {
  excelImportLoading.value = false
  excelRawFile.value = null
  excelSelectedFileName.value = ''
  excelFileList.value = []
  excelUploadRef.value?.clearFiles()
}

function handleExcelFileChange(uploadFile, uploadFiles) {
  excelRawFile.value = uploadFile.raw || uploadFile
  excelSelectedFileName.value = uploadFile.name
  excelFileList.value = uploadFiles.slice(-1)
}

function handleExcelFileExceed(files) {
  excelUploadRef.value?.clearFiles()
  const file = files[0]
  excelRawFile.value = file
  excelSelectedFileName.value = file.name
  excelFileList.value = [{ name: file.name, raw: file }]
}

async function submitExcelImport() {
  if (!excelRawFile.value) {
    ElMessage.warning('请先选择Excel文件')
    return
  }

  excelImportLoading.value = true
  try {
    const uploadRes = await uploadExcel(excelRawFile.value)
    const filename = uploadRes?.data?.filename
    if (!filename) {
      throw new Error(uploadRes?.msg || '上传Excel失败')
    }

    const importRes = await importExcelData(filename, { excelFilename: filename })
    const result = importRes?.data || {}
    ElMessage.success(
      `导入成功：合同 ${result.contractNo || '-'}，项目 ${result.projectCount || 0} 条，模具 ${result.moldCount || 0} 条，零件 ${result.partCount || 0} 条`
    )
    excelImportVisible.value = false
    getList()
  } catch (error) {
    ElMessage.error(`导入失败：${error.message || '未知错误'}`)
  } finally {
    excelImportLoading.value = false
  }
}

async function handleExportCommand(command) {
  if (command === 'selected' && !ids.value.length) {
    ElMessage.warning('请先勾选需要导出的合同数据')
    return
  }

  const params = { ...queryParams.value, exportScope: command }
  if (command === 'selected') {
    params.ids = ids.value.join(',')
  }

  await exportContract(params, exportFilename(command))
}

onMounted(async () => {
  const restored = restoreViewState()
  applyRouteQueryFilters()
  const queryChangedByRoute = JSON.stringify(restored?.queryParams || {}) !== JSON.stringify(queryParams.value)
  if (!restored || queryChangedByRoute) {
    await getList()
  }
  const editId = route.query.editId ? String(route.query.editId) : undefined
  if (editId) {
    await handleUpdate({ id: editId })
  }
  await handleAiWorkflowQuery()
})

watch(
  () => [route.query.workflow, route.query.exportScope, route.query.t],
  async ([workflow]) => {
    if (!workflow) {
      return
    }
    await handleAiWorkflowQuery()
  }
)
</script>

<style scoped>
.toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.import-tip {
  margin-top: 12px;
  color: #606266;
  font-size: 14px;
}

.mb12 {
  margin-bottom: 12px;
}

.contract-attachment-preview-image {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 240px;
}

.contract-attachment-preview-image img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

.contract-attachment-preview-pdf {
  width: 100%;
  min-height: 70vh;
  border: none;
}
</style>
 

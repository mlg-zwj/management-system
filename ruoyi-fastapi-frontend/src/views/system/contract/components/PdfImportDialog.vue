<template>
  <el-dialog
    v-model="visible"
    title="PDF导入"
    width="900px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <!-- 步骤条 -->
    <el-steps :active="currentStep" finish-status="success" simple class="mb-4">
      <el-step title="上传PDF" />
      <el-step title="处理解析" />
      <el-step title="预览确认" />
    </el-steps>

    <!-- 步骤1：上传PDF -->
    <div v-show="currentStep === 0" class="step-content">
      <el-upload
        ref="uploadRef"
        class="upload-area"
        drag
        :auto-upload="false"
        :limit="1"
        :on-change="handleFileChange"
        :on-exceed="handleExceed"
        :file-list="fileList"
        accept=".pdf"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将PDF文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">只能上传PDF文件</div>
        </template>
      </el-upload>

      <!-- 已上传文件列表 -->
      <div v-if="uploadedFiles.length > 0" class="mt-4">
        <div class="text-sm text-gray-500 mb-2">已上传文件：</div>
        <el-table :data="uploadedFiles" size="small" max-height="200">
          <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
          <el-table-column prop="file_size" label="大小" width="100">
            <template #default="scope">{{ formatSize(scope.row.file_size) }}</template>
          </el-table-column>
          <el-table-column prop="upload_time" label="上传时间" width="160" />
          <el-table-column label="操作" width="120" align="center">
            <template #default="scope">
              <el-button link type="primary" @click="selectFile(scope.row)">选择</el-button>
              <el-button link type="danger" @click="removeUploadedFile(scope.row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 步骤2：处理解析 -->
    <div v-show="currentStep === 1" class="step-content">
      <div class="text-center mb-4">
        <div class="text-lg font-medium mb-2">{{ selectedFile?.filename || '未选择文件' }}</div>
      </div>

      <!-- 处理进度 -->
      <div class="process-status">
        <el-timeline>
          <el-timeline-item
            :type="stepStatus.ocr === 'success' ? 'success' : stepStatus.ocr === 'processing' ? 'primary' : 'info'"
            :hollow="stepStatus.ocr !== 'processing'"
          >
            <div class="flex items-center">
              <span>OCR提取</span>
              <el-icon v-if="stepStatus.ocr === 'processing'" class="is-loading ml-2"><loading /></el-icon>
              <el-icon v-else-if="stepStatus.ocr === 'success'" class="ml-2 text-green-500"><check /></el-icon>
              <el-icon v-else-if="stepStatus.ocr === 'error'" class="ml-2 text-red-500"><close /></el-icon>
            </div>
            <div v-if="stepStatus.ocr === 'processing'" class="text-sm text-gray-400 mt-1">正在提取PDF内容...</div>
            <div v-else-if="stepStatus.ocr === 'success'" class="text-sm text-green-500 mt-1">提取完成</div>
          </el-timeline-item>

          <el-timeline-item
            :type="stepStatus.llm === 'success' ? 'success' : stepStatus.llm === 'processing' ? 'primary' : 'info'"
            :hollow="stepStatus.llm !== 'processing'"
          >
            <div class="flex items-center">
              <span>LLM分析</span>
              <el-icon v-if="stepStatus.llm === 'processing'" class="is-loading ml-2"><loading /></el-icon>
              <el-icon v-else-if="stepStatus.llm === 'success'" class="ml-2 text-green-500"><check /></el-icon>
              <el-icon v-else-if="stepStatus.llm === 'error'" class="ml-2 text-red-500"><close /></el-icon>
            </div>
            <div v-if="stepStatus.llm === 'processing'" class="text-sm text-gray-400 mt-1">正在进行智能分析...</div>
            <div v-else-if="stepStatus.llm === 'success'" class="text-sm text-green-500 mt-1">分析完成</div>
          </el-timeline-item>

          <el-timeline-item
            :type="stepStatus.excel === 'success' ? 'success' : stepStatus.excel === 'processing' ? 'primary' : 'info'"
            :hollow="stepStatus.excel !== 'processing'"
          >
            <div class="flex items-center">
              <span>生成Excel</span>
              <el-icon v-if="stepStatus.excel === 'processing'" class="is-loading ml-2"><loading /></el-icon>
              <el-icon v-else-if="stepStatus.excel === 'success'" class="ml-2 text-green-500"><check /></el-icon>
              <el-icon v-else-if="stepStatus.excel === 'error'" class="ml-2 text-red-500"><close /></el-icon>
            </div>
            <div v-if="stepStatus.excel === 'processing'" class="text-sm text-gray-400 mt-1">正在生成Excel文件...</div>
            <div v-else-if="stepStatus.excel === 'success'" class="text-sm text-green-500 mt-1">生成完成</div>
          </el-timeline-item>
        </el-timeline>
      </div>

      <!-- 错误信息 -->
      <el-alert v-if="errorMessage" :title="errorMessage" type="error" show-icon class="mt-4" />
    </div>

    <!-- 步骤3：预览确认 -->
    <div v-show="currentStep === 2" class="step-content">
      <el-tabs v-model="activeTab" type="border-card">
        <el-tab-pane label="合同信息汇总" name="contract">
          <el-table :data="contractData" border size="small" max-height="300">
            <el-table-column v-for="col in contractColumns" :key="col.prop" :prop="col.prop" :label="col.label" min-width="120" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="付款计划" name="payment">
          <el-table :data="paymentData" border size="small" max-height="300">
            <el-table-column v-for="col in paymentColumns" :key="col.prop" :prop="col.prop" :label="col.label" min-width="100" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>

        <el-tab-pane v-if="moldData.length > 0" label="模具明细" name="mold">
          <el-table :data="moldData" border size="small" max-height="300">
            <el-table-column v-for="col in moldColumns" :key="col.prop" :prop="col.prop" :label="col.label" min-width="100" show-overflow-tooltip />
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 底部按钮 -->
    <template #footer>
      <div class="dialog-footer">
        <el-button v-if="currentStep > 0" @click="prevStep">上一步</el-button>
        <el-button v-if="currentStep === 0" :disabled="!selectedFile" type="primary" @click="startProcess">开始处理</el-button>
        <el-button v-if="currentStep === 1" :disabled="!processComplete" type="primary" @click="nextStep">下一步</el-button>
        <el-button v-if="currentStep === 2" type="primary" :loading="importLoading" @click="handleExcelImport">确认导入</el-button>
        <el-button @click="handleClose">取消</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Loading, Check, Close } from '@element-plus/icons-vue'
import { uploadPdf, listPdfFiles, processPdf, previewExcel, deletePdfFile, importExcelData } from '@/api/system/pdfImport'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  attachment: {
    type: Object,
    default: null
  },
  autoStart: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const uploadRef = ref()
const fileList = ref([])
const uploadedFiles = ref([])
const selectedFile = ref(null)
const currentStep = ref(0)
const activeTab = ref('contract')

const stepStatus = ref({
  ocr: 'pending',
  llm: 'pending',
  excel: 'pending'
})

const errorMessage = ref('')
const excelFilename = ref('')
const previewData = ref({})
const importLoading = ref(false)

const contractColumns = [
  { prop: '合同编号', label: '合同编号' },
  { prop: '客户类型', label: '客户类型' },
  { prop: '业务类型', label: '业务类型' },
  { prop: '甲方名称', label: '甲方名称' },
  { prop: '乙方名称', label: '乙方名称' },
  { prop: '签约日期', label: '签约日期' },
  { prop: '合同总金额', label: '合同总金额' },
  { prop: '增值税税率', label: '增值税税率' },
  { prop: '质保期', label: '质保期' },
  { prop: '模具产权归属', label: '模具产权归属' }
]

const paymentColumns = [
  { prop: '合同编号', label: '合同编号' },
  { prop: '付款阶段', label: '付款阶段' },
  { prop: '付款比例', label: '付款比例' },
  { prop: '付款金额', label: '付款金额' },
  { prop: '付款条件', label: '付款条件' }
]

const moldColumns = [
  { prop: '合同编号', label: '合同编号' },
  { prop: '序号', label: '序号' },
  { prop: '零件名称', label: '零件名称' },
  { prop: '零件图号', label: '零件图号' },
  { prop: '单价', label: '单价' }
]

const contractData = computed(() => previewData.value['合同信息汇总']?.data || [])
const paymentData = computed(() => previewData.value['付款计划']?.data || [])
const moldData = computed(() => previewData.value['模具明细']?.data || [])

const processComplete = computed(() => {
  return stepStatus.value.ocr === 'success' && 
         stepStatus.value.llm === 'success' && 
         stepStatus.value.excel === 'success'
})

watch(visible, async (val) => {
  if (val) {
    resetState()
    await loadUploadedFiles()
    await initializeAttachmentWorkflow()
  }
})

function resetState() {
  currentStep.value = 0
  fileList.value = []
  selectedFile.value = null
  stepStatus.value = { ocr: 'pending', llm: 'pending', excel: 'pending' }
  errorMessage.value = ''
  excelFilename.value = ''
  previewData.value = {}
  importLoading.value = false
}

async function loadUploadedFiles() {
  try {
    const res = await listPdfFiles()
    uploadedFiles.value = res.data || []
  } catch (e) {
    console.error('加载文件列表失败', e)
  }
}

function normalizeAttachmentFilename() {
  const attachmentPath = props.attachment?.localPath || props.attachment?.relativePath || ''
  if (!attachmentPath) {
    return ''
  }
  const normalizedPath = String(attachmentPath).replace(/\\/g, '/')
  return normalizedPath.split('/').pop() || ''
}

async function initializeAttachmentWorkflow() {
  const attachmentFilename = normalizeAttachmentFilename()
  if (!attachmentFilename || !attachmentFilename.toLowerCase().endsWith('.pdf')) {
    return
  }

  const matchedFile = uploadedFiles.value.find((item) => item.filename === attachmentFilename)
  selectedFile.value = matchedFile || {
    filename: attachmentFilename,
    original_filename: props.attachment?.name || attachmentFilename,
    file_size: props.attachment?.fileSize || 0,
    upload_time: new Date().toLocaleString(),
    isLocal: true
  }

  if (props.autoStart) {
    await startProcess()
  }
}

async function handleFileChange(uploadFile) {
  fileList.value = [uploadFile]
  // Element Plus 的 uploadFile.raw 是 File 对象
  const file = uploadFile.raw || uploadFile
  
  // 立即上传到服务器
  try {
    const uploadRes = await uploadPdf(file)
    if (uploadRes.code === 200 && uploadRes.data?.filename) {
      selectedFile.value = {
        filename: uploadRes.data.filename,
        original_filename: file.name,
        file_size: file.size,
        upload_time: new Date().toLocaleString(),
        isLocal: false
      }
      ElMessage.success('文件上传成功')
      // 刷新已上传文件列表
      await loadUploadedFiles()
    } else {
      ElMessage.error(uploadRes.msg || '上传失败')
    }
  } catch (e) {
    ElMessage.error('文件上传失败')
    // 清空选择
    fileList.value = []
    selectedFile.value = null
  }
}

async function handleExceed(files) {
  uploadRef.value.clearFiles()
  const file = files[0]
  fileList.value = [{ name: file.name, raw: file }]
  
  // 立即上传新选择的文件
  try {
    const uploadRes = await uploadPdf(file)
    if (uploadRes.code === 200 && uploadRes.data?.filename) {
      selectedFile.value = {
        filename: uploadRes.data.filename,
        original_filename: file.name,
        file_size: file.size,
        upload_time: new Date().toLocaleString(),
        isLocal: false
      }
      ElMessage.success('文件上传成功')
      await loadUploadedFiles()
    } else {
      ElMessage.error(uploadRes.msg || '上传失败')
    }
  } catch (e) {
    ElMessage.error('文件上传失败')
    fileList.value = []
    selectedFile.value = null
  }
}

async function selectFile(file) {
  selectedFile.value = file
  ElMessage.success(`已选择文件: ${file.filename}`)
}

async function removeUploadedFile(file) {
  try {
    await deletePdfFile(file.filename)
    ElMessage.success('删除成功')
    loadUploadedFiles()
    if (selectedFile.value?.filename === file.filename) {
      selectedFile.value = null
    }
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

async function startProcess() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择或上传PDF文件')
    return
  }

  let processFilename = selectedFile.value.filename

  currentStep.value = 1
  stepStatus.value = { ocr: 'processing', llm: 'pending', excel: 'pending' }
  errorMessage.value = ''

  try {
    const res = await processPdf(processFilename)
    
    if (res.code !== 200) {
      throw new Error(res.msg || '处理失败')
    }

    stepStatus.value.ocr = 'success'
    
    await new Promise(resolve => setTimeout(resolve, 500))
    stepStatus.value.llm = 'processing'
    
    await new Promise(resolve => setTimeout(resolve, 500))
    stepStatus.value.llm = 'success'
    
    stepStatus.value.excel = 'processing'
    
    await new Promise(resolve => setTimeout(resolve, 300))
    stepStatus.value.excel = 'success'
    
    excelFilename.value = res.data?.excel_filename
    
    if (excelFilename.value) {
      const previewRes = await previewExcel(excelFilename.value)
      previewData.value = previewRes.data || {}
    }
    
    ElMessage.success('处理完成')
    
  } catch (e) {
    errorMessage.value = e.message || '处理失败'
    stepStatus.value.ocr = stepStatus.value.ocr === 'processing' ? 'error' : stepStatus.value.ocr
    stepStatus.value.llm = stepStatus.value.llm === 'processing' ? 'error' : stepStatus.value.llm
    stepStatus.value.excel = stepStatus.value.excel === 'processing' ? 'error' : stepStatus.value.excel
  }
}

function prevStep() {
  if (currentStep.value > 0) {
    currentStep.value--
  }
}

function nextStep() {
  if (currentStep.value < 2) {
    currentStep.value++
  }
}

function handleClose() {
  visible.value = false
  resetState()
}

async function handleExcelImport() {
  if (importLoading.value) {
    return
  }
  if (!excelFilename.value) {
    ElMessage.warning('没有可导入的Excel文件')
    return
  }

  importLoading.value = true
  try {
    const res = await importExcelData(excelFilename.value, {
      pdfFilename: selectedFile.value?.filename,
      excelFilename: excelFilename.value
    })
    const result = res.data || {}
    ElMessage.success(
      `导入成功：合同 ${result.contractNo || '-'}，项目 ${result.projectCount || 0} 条，模具 ${result.moldCount || 0} 条，零件 ${result.partCount || 0} 条`
    )
    emit('success', result)
    handleClose()
  } catch (e) {
    ElMessage.error('导入失败: ' + (e.message || '未知错误'))
  } finally {
    importLoading.value = false
  }
}

function formatSize(bytes) {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}
</script>

<style scoped>
.step-content {
  min-height: 300px;
  padding: 20px 0;
}

.upload-area {
  width: 100%;
}

.upload-area :deep(.el-upload-dragger) {
  width: 100%;
}

.process-status {
  max-width: 400px;
  margin: 0 auto;
  padding: 20px;
}

.mt-4 {
  margin-top: 16px;
}

.mb-2 {
  margin-bottom: 8px;
}

.mb-4 {
  margin-bottom: 16px;
}

.ml-2 {
  margin-left: 8px;
}

.text-center {
  text-align: center;
}

.text-sm {
  font-size: 14px;
}

.text-lg {
  font-size: 18px;
}

.text-gray-400 {
  color: #9ca3af;
}

.text-gray-500 {
  color: #6b7280;
}

.text-green-500 {
  color: #22c55e;
}

.text-red-500 {
  color: #ef4444;
}

.font-medium {
  font-weight: 500;
}

.flex {
  display: flex;
}

.items-center {
  align-items: center;
}
</style>

<template>
  <el-dialog
    v-model="visible"
    title="Excel导入"
    width="720px"
    append-to-body
    :close-on-click-modal="false"
    @closed="resetState"
  >
    <el-alert
      v-if="attachment?.name"
      :title="`已接收聊天附件：${attachment.name}`"
      type="success"
      :closable="false"
      class="mb12"
    />

    <el-upload
      ref="uploadRef"
      drag
      :auto-upload="false"
      :show-file-list="true"
      :limit="1"
      accept=".xlsx,.xls"
      :on-change="handleFileChange"
      :on-exceed="handleFileExceed"
      :file-list="fileList"
    >
      <el-icon class="el-icon--upload"><upload-filled /></el-icon>
      <div class="el-upload__text">
        将Excel文件拖到这里，或<em>点击选择文件</em>
      </div>
      <template #tip>
        <div class="el-upload__tip">支持直接使用聊天附件，也支持重新选择 .xlsx / .xls 文件</div>
      </template>
    </el-upload>

    <div v-if="selectedFileName" class="import-tip">
      当前文件：{{ selectedFileName }}
    </div>

    <div v-loading="previewLoading || prepareLoading" class="preview-shell">
      <template v-if="sheetEntries.length">
        <el-tabs v-model="activeSheet">
          <el-tab-pane
            v-for="[sheetName, sheet] in sheetEntries"
            :key="sheetName"
            :label="`${sheetName} (${sheet.total || 0})`"
            :name="sheetName"
          >
            <el-table :data="sheet.data || []" border max-height="360">
              <el-table-column
                v-for="column in sheet.columns || []"
                :key="column"
                :prop="column"
                :label="column"
                min-width="140"
                show-overflow-tooltip
              />
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </template>
      <el-empty v-else description="准备好 Excel 后将在这里显示预览" />
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button type="primary" :loading="importLoading || prepareLoading" @click="handleImport">
          确认导入
        </el-button>
        <el-button @click="visible = false">取 消</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import {
  importExcelData,
  prepareChatExcelAttachment,
  previewExcel,
  uploadExcel,
} from '@/api/system/pdfImport'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  attachment: {
    type: Object,
    default: null,
  },
  autoPrepare: {
    type: Boolean,
    default: true,
  },
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const uploadRef = ref()
const fileList = ref([])
const selectedFileName = ref('')
const preparedFilename = ref('')
const previewSheets = ref({})
const activeSheet = ref('')
const previewLoading = ref(false)
const prepareLoading = ref(false)
const importLoading = ref(false)

const sheetEntries = computed(() => Object.entries(previewSheets.value || {}))

watch(
  () => props.modelValue,
  async (opened) => {
    if (!opened) {
      resetState()
      return
    }
    await initializeDialog()
  },
)

watch(
  () => props.attachment?.localPath,
  async (attachmentPath, previousPath) => {
    if (!visible.value || !attachmentPath || attachmentPath === previousPath) {
      return
    }
    if (props.autoPrepare) {
      await prepareFromAttachment()
    }
  },
)

async function initializeDialog() {
  resetState()
  if (props.attachment?.localPath && props.autoPrepare) {
    await prepareFromAttachment()
  }
}

function resetState() {
  fileList.value = []
  selectedFileName.value = ''
  preparedFilename.value = ''
  previewSheets.value = {}
  activeSheet.value = ''
  previewLoading.value = false
  prepareLoading.value = false
  importLoading.value = false
  uploadRef.value?.clearFiles()
}

async function handleFileChange(uploadFile, uploadFiles) {
  const rawFile = uploadFile?.raw || uploadFile
  fileList.value = uploadFiles.slice(-1)
  await prepareFromManualFile(rawFile, uploadFile?.name || rawFile?.name || '')
}

async function handleFileExceed(files) {
  uploadRef.value?.clearFiles()
  const file = files[0]
  fileList.value = [{ name: file.name, raw: file }]
  await prepareFromManualFile(file, file.name)
}

async function prepareFromManualFile(file, displayName) {
  if (!file) {
    return
  }
  prepareLoading.value = true
  try {
    const uploadRes = await uploadExcel(file)
    const filename = uploadRes?.data?.filename
    if (!filename) {
      throw new Error(uploadRes?.msg || '上传Excel失败')
    }
    await applyPreparedFile(filename, displayName || filename)
    ElMessage.success('Excel已准备完成')
  } catch (error) {
    resetPreviewState()
    ElMessage.error(error?.message || '准备Excel失败')
  } finally {
    prepareLoading.value = false
  }
}

async function prepareFromAttachment() {
  if (!props.attachment?.localPath) {
    return
  }
  prepareLoading.value = true
  try {
    const res = await prepareChatExcelAttachment(props.attachment.localPath)
    const filename = res?.data?.filename
    if (!filename) {
      throw new Error(res?.msg || '准备聊天附件失败')
    }
    await applyPreparedFile(filename, props.attachment?.name || filename)
    ElMessage.success('已自动载入聊天中的 Excel 附件')
  } catch (error) {
    resetPreviewState()
    ElMessage.error(error?.message || '载入聊天附件失败')
  } finally {
    prepareLoading.value = false
  }
}

async function applyPreparedFile(filename, displayName) {
  preparedFilename.value = filename
  selectedFileName.value = displayName || filename
  await loadPreview(filename)
}

async function loadPreview(filename) {
  previewLoading.value = true
  try {
    const previewRes = await previewExcel(filename)
    previewSheets.value = previewRes?.data || {}
    const [firstSheetName] = Object.keys(previewSheets.value)
    activeSheet.value = firstSheetName || ''
  } finally {
    previewLoading.value = false
  }
}

function resetPreviewState() {
  preparedFilename.value = ''
  previewSheets.value = {}
  activeSheet.value = ''
}

async function handleImport() {
  if (!preparedFilename.value) {
    ElMessage.warning('请先准备Excel文件')
    return
  }

  importLoading.value = true
  try {
    const importRes = await importExcelData(preparedFilename.value, {
      excelFilename: preparedFilename.value,
    })
    const result = importRes?.data || {}
    ElMessage.success(
      `导入成功：合同 ${result.contractNo || '-'}，项目 ${result.projectCount || 0} 条，模具 ${result.moldCount || 0} 条，零件 ${result.partCount || 0} 条`,
    )
    emit('success', result)
    visible.value = false
  } catch (error) {
    ElMessage.error(`导入失败：${error?.message || '未知错误'}`)
  } finally {
    importLoading.value = false
  }
}
</script>

<style scoped>
.mb12 {
  margin-bottom: 12px;
}

.import-tip {
  margin-top: 12px;
  color: #606266;
}

.preview-shell {
  min-height: 220px;
  margin-top: 16px;
}
</style>

<template>
  <div class="app-container production-exception">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">异常管理</div>
          <div class="page-subtitle">用于生产异常上报、处理跟进和关闭留痕。</div>
        </div>
        <div class="toolbar-actions">
          <el-button type="primary" @click="openAddDialog" v-hasPermi="['production:exception:add']">上报异常</el-button>
          <el-button @click="loadData">刷新</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">待跟进异常</div>
          <div class="stat-value primary">{{ activeCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">待处理</div>
          <div class="stat-value danger">{{ openCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">处理中</div>
          <div class="stat-value warning">{{ processingCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">紧急异常</div>
          <div class="stat-value success">{{ urgentCount }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <el-form :model="queryParams" inline class="filter-form">
        <el-form-item label="关键字">
          <el-input
            v-model="queryParams.keyword"
            placeholder="资源 / 描述 / 处理人"
            clearable
            style="width: 220px"
            @keyup.enter="loadData"
          />
        </el-form-item>
        <el-form-item label="异常类型">
          <el-select v-model="queryParams.type" clearable placeholder="全部" style="width: 160px">
            <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="严重程度">
          <el-select v-model="queryParams.level" clearable placeholder="全部" style="width: 140px">
            <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="queryParams.status" clearable placeholder="全部" style="width: 140px">
            <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-switch v-model="queryParams.activeOnly" active-text="只看未关闭" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadData">搜索</el-button>
          <el-button @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="rows" row-key="id">
        <el-table-column label="编号" prop="id" width="80" align="center" />
        <el-table-column label="异常类型" min-width="120">
          <template #default="{ row }">
            <el-tag>{{ typeLabel(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="严重程度" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="levelTagType(row.level)">{{ levelLabel(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="影响资源/工序" prop="affectedResource" min-width="160" show-overflow-tooltip />
        <el-table-column label="异常描述" prop="description" min-width="260" show-overflow-tooltip />
        <el-table-column label="预计工时(h)" width="110" align="center">
          <template #default="{ row }">{{ formatHours(row.estHours) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="处理人" prop="handler" width="120" show-overflow-tooltip />
        <el-table-column label="上报时间" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.createdAt) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="showDetail(row)">详情</el-button>
            <el-button
              v-if="row.status === 'open'"
              link
              type="warning"
              @click="openActionDialog(row, 'process')"
              v-hasPermi="['production:exception:handle']"
            >
              处理
            </el-button>
            <el-button
              v-if="row.status === 'processing'"
              link
              type="warning"
              @click="openActionDialog(row, 'progress')"
              v-hasPermi="['production:exception:handle']"
            >
              更新
            </el-button>
            <el-button
              v-if="row.status === 'processing'"
              link
              type="success"
              @click="handleClose(row)"
              v-hasPermi="['production:exception:handle']"
            >
              关闭
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="addDialogVisible" title="上报异常" width="620px" append-to-body destroy-on-close>
      <el-form ref="addFormRef" :model="addForm" :rules="addRules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="异常类型" prop="type">
              <el-select v-model="addForm.type" style="width: 100%" placeholder="请选择异常类型">
                <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="严重程度" prop="level">
              <el-select v-model="addForm.level" style="width: 100%">
                <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="影响资源">
          <el-input v-model="addForm.affectedResource" placeholder="机台、工序或资源名称" />
        </el-form-item>
        <el-form-item label="异常描述" prop="description">
          <el-input v-model="addForm.description" type="textarea" :rows="4" placeholder="请填写异常现象、背景和影响说明" />
        </el-form-item>
        <el-form-item label="预计工时">
          <el-input-number v-model="addForm.estHours" :min="0" :step="0.5" style="width: 100%" />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="addDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="submitAdd" v-hasPermi="['production:exception:add']">
            提交
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="actionDialogVisible" :title="actionDialogTitle" width="620px" append-to-body destroy-on-close>
      <el-alert
        v-if="currentRow"
        type="info"
        :closable="false"
        class="action-alert"
        :title="`${typeLabel(currentRow.type)} / ${currentRow.affectedResource || '未填写资源'} / ${statusLabel(currentRow.status)}`"
        :description="currentRow.description || '未填写异常描述'"
      />
      <el-form ref="actionFormRef" :model="actionForm" :rules="actionRules" label-width="100px" style="margin-top: 16px">
        <el-form-item label="处理人" prop="handler">
          <el-input v-model="actionForm.handler" placeholder="请输入处理人" />
        </el-form-item>
        <el-form-item :label="actionMode === 'close' ? '关闭说明' : '处理说明'" prop="resolution">
          <el-input
            v-model="actionForm.resolution"
            type="textarea"
            :rows="4"
            :placeholder="actionMode === 'close' ? '请填写关闭结果、复检结论等' : '请填写处理安排、定位结论或当前进展'"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="actionDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="submitAction" v-hasPermi="['production:exception:handle']">
            提交
          </el-button>
        </div>
      </template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="异常详情" size="520px" destroy-on-close>
      <el-descriptions v-if="detailRow" :column="1" border>
        <el-descriptions-item label="编号">{{ detailRow.id }}</el-descriptions-item>
        <el-descriptions-item label="异常类型">{{ typeLabel(detailRow.type) }}</el-descriptions-item>
        <el-descriptions-item label="严重程度">
          <el-tag :type="levelTagType(detailRow.level)">{{ levelLabel(detailRow.level) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(detailRow.status)">{{ statusLabel(detailRow.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="影响资源/工序">{{ detailRow.affectedResource || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常描述">{{ detailRow.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="预计工时">{{ formatHours(detailRow.estHours, ' h') }}</el-descriptions-item>
        <el-descriptions-item label="处理人">{{ detailRow.handler || '-' }}</el-descriptions-item>
        <el-descriptions-item label="处理说明">{{ detailRow.resolution || '-' }}</el-descriptions-item>
        <el-descriptions-item label="来源">{{ sourceLabel(detailRow.source) }}</el-descriptions-item>
        <el-descriptions-item label="上报时间">{{ formatDateTime(detailRow.createdAt) }}</el-descriptions-item>
        <el-descriptions-item label="关闭时间">{{ formatDateTime(detailRow.closedAt) }}</el-descriptions-item>
      </el-descriptions>

      <div v-if="detailRow" class="detail-timeline">
        <div class="timeline-title">处理时间线</div>
        <el-timeline>
          <el-timeline-item :timestamp="formatDateTime(detailRow.createdAt)" type="primary">上报异常</el-timeline-item>
          <el-timeline-item v-if="detailRow.status !== 'open'" :timestamp="formatDateTime(detailRow.lastmodified)" type="warning">
            {{ detailRow.status === 'closed' ? '处理完成' : '进入处理' }}
          </el-timeline-item>
          <el-timeline-item v-if="detailRow.closedAt" :timestamp="formatDateTime(detailRow.closedAt)" type="success">
            异常关闭
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup name="ProductionException">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import useUserStore from '@/store/modules/user'
import {
  addProductionException,
  getProductionException,
  listProductionException,
  updateProductionException
} from '@/api/production/exception'

const userStore = useUserStore()

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const detailRow = ref(null)
const currentRow = ref(null)
const addDialogVisible = ref(false)
const actionDialogVisible = ref(false)
const detailVisible = ref(false)
const actionMode = ref('process')
const addFormRef = ref()
const actionFormRef = ref()

const typeOptions = [
  { label: '机台故障', value: 'machine_fault' },
  { label: '刀具异常', value: 'tool_broken' },
  { label: '刀具不兼容预警', value: 'tool_incompatible' },
  { label: '物料短缺', value: 'material_short' },
  { label: '质量问题', value: 'quality_issue' },
  { label: '工序延期', value: 'delay' },
  { label: '零件报废', value: 'scrap' },
  { label: '零件返修', value: 'rework' }
]

const levelOptions = [
  { label: '紧急', value: 'urgent' },
  { label: '重要', value: 'important' },
  { label: '一般', value: 'normal' }
]

const statusOptions = [
  { label: '待处理', value: 'open' },
  { label: '处理中', value: 'processing' },
  { label: '已关闭', value: 'closed' }
]

const queryParams = reactive({
  keyword: '',
  type: '',
  level: '',
  status: '',
  activeOnly: true,
  limit: 200
})

const addForm = reactive(createEmptyAddForm())
const actionForm = reactive(createEmptyActionForm())

const addRules = {
  type: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  level: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
  description: [{ required: true, message: '请输入异常描述', trigger: 'blur' }]
}

const actionRules = {
  handler: [{ required: true, message: '请输入处理人', trigger: 'blur' }],
  resolution: [{ required: true, message: '请输入处理说明', trigger: 'blur' }]
}

function createEmptyAddForm() {
  return {
    type: '',
    level: 'normal',
    affectedResource: '',
    description: '',
    estHours: undefined
  }
}

function createEmptyActionForm() {
  return {
    handler: userStore.nickName || userStore.name || '',
    resolution: ''
  }
}

function normalizeRow(row) {
  return {
    id: row.id,
    type: row.type || '',
    level: row.level || '',
    affectedResource: row.affectedResource ?? row.affected_resource ?? '',
    description: row.description || '',
    estHours: row.estHours ?? row.est_hours,
    status: row.status || 'open',
    handler: row.handler || '',
    resolution: row.resolution || '',
    createdAt: row.createdAt ?? row.created_at,
    closedAt: row.closedAt ?? row.closed_at,
    source: row.source || '',
    lastmodified: row.lastmodified
  }
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === value)?.label || value || '-'
}

function levelLabel(value) {
  return levelOptions.find((item) => item.value === value)?.label || value || '-'
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || value || '-'
}

function sourceLabel(value) {
  return value === 'manual' ? '手工上报' : value || '-'
}

function levelTagType(value) {
  return { urgent: 'danger', important: 'warning', normal: 'primary' }[value] || 'info'
}

function statusTagType(value) {
  return { open: 'danger', processing: 'warning', closed: 'success' }[value] || 'info'
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-' : '-'
}

function formatHours(value, suffix = '') {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)}${suffix}`
}

const activeCount = computed(() => rows.value.filter((item) => item.status !== 'closed').length)
const openCount = computed(() => rows.value.filter((item) => item.status === 'open').length)
const processingCount = computed(() => rows.value.filter((item) => item.status === 'processing').length)
const urgentCount = computed(() => rows.value.filter((item) => item.level === 'urgent' && item.status !== 'closed').length)
const actionDialogTitle = computed(() => {
  if (actionMode.value === 'close') return '关闭异常'
  if (actionMode.value === 'progress') return '更新处理进度'
  return '处理异常'
})

async function loadData() {
  loading.value = true
  try {
    const response = await listProductionException({
      keyword: queryParams.keyword || undefined,
      type: queryParams.type || undefined,
      level: queryParams.level || undefined,
      status: queryParams.status || undefined,
      activeOnly: queryParams.activeOnly ? 1 : 0,
      limit: queryParams.limit
    })
    rows.value = (response.rows || []).map(normalizeRow)
  } finally {
    loading.value = false
  }
}

function resetQuery() {
  queryParams.keyword = ''
  queryParams.type = ''
  queryParams.level = ''
  queryParams.status = ''
  queryParams.activeOnly = true
  loadData()
}

function resetAddForm() {
  Object.assign(addForm, createEmptyAddForm())
  addFormRef.value?.clearValidate?.()
}

function resetActionForm(row = null) {
  Object.assign(actionForm, createEmptyActionForm())
  if (row?.handler) actionForm.handler = row.handler
  if (row?.resolution && actionMode.value !== 'close') actionForm.resolution = row.resolution
  actionFormRef.value?.clearValidate?.()
}

function openAddDialog() {
  resetAddForm()
  addDialogVisible.value = true
}

async function submitAdd() {
  const valid = await addFormRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    await addProductionException({
      type: addForm.type,
      level: addForm.level,
      affectedResource: addForm.affectedResource || undefined,
      description: addForm.description,
      estHours: addForm.estHours
    })
    ElMessage.success('异常上报成功')
    addDialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

async function showDetail(row) {
  const response = await getProductionException(row.id)
  detailRow.value = normalizeRow(response.data || {})
  detailVisible.value = true
}

function openActionDialog(row, mode) {
  currentRow.value = row
  actionMode.value = mode
  resetActionForm(row)
  actionDialogVisible.value = true
}

async function submitAction() {
  const valid = await actionFormRef.value.validate().catch(() => false)
  if (!valid || !currentRow.value) return

  saving.value = true
  try {
    await updateProductionException({
      id: currentRow.value.id,
      action: actionMode.value,
      handler: actionForm.handler,
      resolution: actionForm.resolution
    })
    ElMessage.success(actionMode.value === 'close' ? '异常已关闭' : '异常处理已更新')
    actionDialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

async function handleClose(row) {
  await ElMessageBox.confirm(`确认关闭异常 #${row.id} 吗？`, '提示', { type: 'warning' })
  currentRow.value = row
  actionMode.value = 'close'
  resetActionForm(row)
  actionForm.resolution = row.resolution || '已处理完成'
  await submitClose()
}

async function submitClose() {
  saving.value = true
  try {
    await updateProductionException({
      id: currentRow.value.id,
      action: 'close',
      handler: actionForm.handler,
      resolution: actionForm.resolution
    })
    ElMessage.success('异常已关闭')
    actionDialogVisible.value = false
    await loadData()
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.production-exception {
  .toolbar-card,
  .content-card,
  .stat-card {
    border-radius: 16px;
  }

  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }

  .page-title {
    font-size: 22px;
    font-weight: 700;
    color: #1f2a37;
  }

  .page-subtitle {
    margin-top: 6px;
    color: #6b7280;
    font-size: 13px;
  }

  .toolbar-actions {
    display: flex;
    gap: 8px;
  }

  .stat-row {
    margin-top: 12px;
  }

  .stat-card {
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  }

  .stat-label {
    color: #6b7280;
    font-size: 13px;
  }

  .stat-value {
    margin-top: 8px;
    font-size: 28px;
    font-weight: 700;
  }

  .stat-value.primary {
    color: #2563eb;
  }

  .stat-value.danger {
    color: #dc2626;
  }

  .stat-value.warning {
    color: #d97706;
  }

  .stat-value.success {
    color: #059669;
  }

  .content-card {
    margin-top: 12px;
  }

  .filter-form {
    margin-bottom: 12px;
  }

  .action-alert {
    margin-bottom: 4px;
  }

  .detail-timeline {
    margin-top: 24px;
  }

  .timeline-title {
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
  }
}
</style>

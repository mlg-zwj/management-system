<template>
  <div class="app-container abnormal-report">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <div>
            <div class="page-title">异常上报</div>
            <div class="page-subtitle">用于生产异常的上报、跟进和关闭留痕。</div>
          </div>
          <el-tag v-if="activeCount > 0" type="danger" effect="dark">{{ activeCount }} 项需跟进</el-tag>
          <el-tag v-else type="success" effect="dark">全部已处理</el-tag>
          <el-tag v-if="resourceKeyword" effect="plain" type="info" closable @close="clearResourceFilter">
            资源筛选: {{ resourceKeyword }}
          </el-tag>
        </div>
        <div class="toolbar-right">
          <el-select v-model="filterStatus" placeholder="状态" style="width: 132px">
            <el-option v-for="item in statusFilterOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select v-model="filterLevel" placeholder="严重程度" clearable style="width: 132px">
            <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select v-model="filterType" placeholder="异常类型" clearable style="width: 156px">
            <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-button @click="loadData">刷新</el-button>
          <el-button type="primary" @click="openAddDialog" v-hasPermi="['production:exception:add']">上报异常</el-button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat-card">
          <div class="stat-label">待处理总数</div>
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
      <el-table v-loading="loading" :data="filteredRows" row-key="id">
        <el-table-column label="编号" prop="displayNo" width="70" align="center" />
        <el-table-column label="异常类型" min-width="110" align="center">
          <template #default="{ row }">
            <el-tag effect="plain">{{ typeLabel(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="严重程度" min-width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="levelTagType(row.level)">{{ levelLabel(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="工单" prop="workId" min-width="160" show-overflow-tooltip align="center" />
        <el-table-column label="零件" min-width="110" show-overflow-tooltip align="center">
          <template #default="{ row }">{{ formatPartIdDisplay(row.partId) }}</template>
        </el-table-column>
        <el-table-column label="故障设备" min-width="120" show-overflow-tooltip align="center">
          <template #default="{ row }">{{ formatFaultDevice(row) }}</template>
        </el-table-column>
        <el-table-column label="处理类型" min-width="120" align="center">
          <template #default="{ row }">
            <el-tag effect="plain" type="info">{{ handleTypeLabel(row.handleType) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" min-width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="流转节点" min-width="130" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.autoProcessingSummary" :type="autoResultTagType(row.autoProcessingSummary)">
              {{ row.autoProcessingSummary.label }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="上报时间" min-width="170" align="center">
          <template #default="{ row }">{{ formatDateTime(row.createdAt) }}</template>
        </el-table-column>
        <el-table-column label="操作" min-width="170" align="center">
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
              type="success"
              @click="openActionDialog(row, 'close')"
              v-hasPermi="['production:exception:handle']"
            >
              关闭
            </el-button>
            <el-button
              link
              type="danger"
              @click="handleDelete(row)"
              v-hasPermi="['production:exception:handle']"
            >
              删除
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
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="工单">
              <el-select
                v-model="addForm.workId"
                filterable
                clearable
                :loading="workOrderLoading"
                placeholder="请选择工单"
                style="width: 100%"
                @change="handleWorkOrderChange"
              >
                <el-option v-for="item in workOrderOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件">
              <el-select
                v-model="addForm.partId"
                filterable
                clearable
                :disabled="!addForm.workId"
                placeholder="请选择零件"
                style="width: 100%"
              >
                <el-option v-for="item in partOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item v-if="addForm.type === 'machine_fault'" label="关联设备" prop="machineFaultDetail.resourceId">
          <el-select
            v-model="addForm.machineFaultDetail.resourceId"
            filterable
            clearable
            :loading="equipmentLoading"
            placeholder="请选择主资源设备"
            style="width: 100%"
            @change="handleMachineFaultEquipmentChange"
          >
            <el-option
              v-for="item in equipmentOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-row v-if="addForm.type === 'machine_fault'" :gutter="16">
          <el-col :span="12">
            <el-form-item label="故障开始" prop="machineFaultDetail.faultStartTime">
              <el-date-picker
                v-model="addForm.machineFaultDetail.faultStartTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                placeholder="请选择故障开始时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="故障结束" prop="machineFaultDetail.faultEndTime">
              <el-date-picker
                v-model="addForm.machineFaultDetail.faultEndTime"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                placeholder="请选择故障结束时间"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item v-if="addForm.type === 'machine_fault'" label="故障备注">
          <el-input v-model="addForm.machineFaultDetail.remark" placeholder="可填写停机现象、维修补充说明" />
        </el-form-item>
        <el-form-item v-else label="影响资源">
          <el-input v-model="addForm.affectedResource" placeholder="机台、工序或资源名称" />
        </el-form-item>
        <el-form-item label="异常描述" prop="description">
          <el-input
            v-model="addForm.description"
            type="textarea"
            :rows="4"
            placeholder="请填写异常现象、背景和影响说明"
          />
        </el-form-item>
        <el-form-item label="处理类型" prop="handleType">
          <el-radio-group v-model="addForm.handleType">
            <el-radio-button v-for="item in handleTypeOptions" :key="item.value" :label="item.value">
              {{ item.label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="预估工时">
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

    <el-drawer v-model="detailVisible" title="异常详情" size="760px" destroy-on-close>
      <el-descriptions v-if="detailRow" :column="1" border>
        <el-descriptions-item label="编号">{{ detailRow.displayNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常类型">{{ typeLabel(detailRow.type) }}</el-descriptions-item>
        <el-descriptions-item label="严重程度">
          <el-tag :type="levelTagType(detailRow.level)">{{ levelLabel(detailRow.level) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="工单">{{ detailRow.workId || '-' }}</el-descriptions-item>
        <el-descriptions-item label="零件">{{ formatPartIdDisplay(detailRow.partId) }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(detailRow.status)">{{ statusLabel(detailRow.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="影响资源/工序">{{ detailRow.affectedResource || '-' }}</el-descriptions-item>
        <el-descriptions-item label="异常描述">{{ detailRow.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="处理类型">{{ handleTypeLabel(detailRow.handleType) }}</el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障设备">
          {{ detailRow.machineFaultDetail.resourceName || detailRow.machineFaultDetail.resourceId || '-' }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障开始">
          {{ formatDateTime(detailRow.machineFaultDetail.faultStartTime) }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="故障结束">
          {{ formatDateTime(detailRow.machineFaultDetail.faultEndTime) }}
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail" label="停机时长">
          {{ detailRow.machineFaultDetail.downtimeMinutes ?? '-' }} 分钟
        </el-descriptions-item>
        <el-descriptions-item v-if="detailRow.machineFaultDetail?.remark" label="故障备注">
          {{ detailRow.machineFaultDetail.remark }}
        </el-descriptions-item>
        <el-descriptions-item label="预估工时">{{ formatHours(detailRow.estHours, ' h') }}</el-descriptions-item>
        <el-descriptions-item label="处理人">{{ detailRow.handler || '-' }}</el-descriptions-item>
        <el-descriptions-item label="处理说明">{{ detailRow.resolution || '-' }}</el-descriptions-item>
        <el-descriptions-item label="上报时间">{{ formatDateTime(detailRow.createdAt) }}</el-descriptions-item>
        <el-descriptions-item label="关闭时间">{{ formatDateTime(detailRow.closedAt) }}</el-descriptions-item>
      </el-descriptions>

      <div v-if="detailRow?.autoProcessingSummary" class="auto-flow-panel">
        <div class="auto-flow-title">工单重排流转节点</div>
        <div class="auto-flow-node-list">
          <div
            v-for="node in detailRow.autoFlowNodes"
            :key="node.key"
            class="auto-flow-node"
            :class="`is-${node.state}`"
          >
            <span class="auto-flow-dot" />
            <span class="auto-flow-label">{{ node.label }}</span>
          </div>
        </div>
        <el-alert
          :type="autoSummaryAlertType(detailRow.autoProcessingSummary)"
          :closable="false"
          show-icon
          :title="detailRow.autoProcessingSummary.label"
          :description="detailRow.autoProcessingSummary.summary"
          class="auto-flow-alert"
        />
        <div class="auto-flow-next">{{ detailRow.autoProcessingSummary.nextStep }}</div>
        <div class="auto-flow-actions">
          <el-button
            v-if="detailRow.workId"
            type="primary"
            plain
            @click="openWorkOrderPage(detailRow)"
          >
            查看工单
          </el-button>
        </div>
      </div>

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

<script setup name="AbnormalReport">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { parseTime } from '@/utils/ruoyi'
import useUserStore from '@/store/modules/user'
import { listEquipment } from '@/api/system/equipment'
import { listWorkOrder } from '@/api/production/workOrder'
import {
  addProductionException,
  delProductionException,
  getProductionException,
  listProductionException,
  updateProductionException
} from '@/api/production/exception'
import { buildAutoFlowNodes, buildAutoProcessingSummary, buildWorkOrderRouteTarget } from './autoProcessingSummary'
import { buildPartOptionsByWorkOrder, buildWorkOrderOptions } from './workOrderSelector'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const saving = ref(false)
const equipmentLoading = ref(false)
const workOrderLoading = ref(false)
const rows = ref([])
const workOrderRows = ref([])
const detailRow = ref(null)
const currentRow = ref(null)
const equipmentOptions = ref([])
const filterStatus = ref('all')
const filterLevel = ref('')
const filterType = ref('')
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

const handleTypeOptions = [
  { label: '人工跟进', value: 'manual_followup' },
  { label: '自动排产', value: 'auto_schedule' },
  { label: '工单重排', value: 'work_order_reschedule' }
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


const statusFilterOptions = [
  { label: '全部', value: 'all' },
  ...statusOptions
]

const statusPriority = {
  open: 0,
  processing: 1,
  closed: 2
}

const levelPriority = {
  urgent: 0,
  important: 1,
  normal: 2
}

const resourceKeyword = computed(() => {
  const value = route.query.resource
  return typeof value === 'string' ? value.trim() : ''
})
const workOrderOptions = computed(() => buildWorkOrderOptions(workOrderRows.value))
const partOptions = computed(() => buildPartOptionsByWorkOrder(workOrderRows.value, addForm.workId))

const addForm = reactive(createEmptyAddForm())
const actionForm = reactive(createEmptyActionForm())

const addRules = {
  type: [{ required: true, message: '请选择异常类型', trigger: 'change' }],
  level: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
  handleType: [{ required: true, message: '请选择处理类型', trigger: 'change' }],
  'machineFaultDetail.resourceId': [{ required: true, message: '请选择故障设备', trigger: 'change' }],
  'machineFaultDetail.faultStartTime': [{ required: true, message: '请选择故障开始时间', trigger: 'change' }],
  'machineFaultDetail.faultEndTime': [{ required: true, message: '请选择故障结束时间', trigger: 'change' }],
  description: [{ required: true, message: '请输入异常描述', trigger: 'blur' }]
}

const actionRules = {
  handler: [{ required: true, message: '请输入处理人', trigger: 'blur' }],
  resolution: [{ required: true, message: '请输入处理说明', trigger: 'blur' }]
}

const activeCount = computed(() => rows.value.filter((item) => item.status !== 'closed').length)
const openCount = computed(() => rows.value.filter((item) => item.status === 'open').length)
const processingCount = computed(() => rows.value.filter((item) => item.status === 'processing').length)
const urgentCount = computed(() => rows.value.filter((item) => item.level === 'urgent' && item.status !== 'closed').length)

const filteredRows = computed(() => {
  let list = [...rows.value]

  if (filterStatus.value && filterStatus.value !== 'all') {
    list = list.filter((item) => item.status === filterStatus.value)
  }

  if (filterLevel.value) {
    list = list.filter((item) => item.level === filterLevel.value)
  }

  if (filterType.value) {
    list = list.filter((item) => item.type === filterType.value)
  }

  if (resourceKeyword.value) {
    list = list.filter((item) => String(item.affectedResource || '').includes(resourceKeyword.value))
  }

  const sortedList = list.sort((left, right) => {
    const statusDiff = (statusPriority[left.status] ?? 99) - (statusPriority[right.status] ?? 99)
    if (statusDiff !== 0) return statusDiff

    const levelDiff = (levelPriority[left.level] ?? 99) - (levelPriority[right.level] ?? 99)
    if (levelDiff !== 0) return levelDiff

    return new Date(right.lastmodified || right.createdAt || 0) - new Date(left.lastmodified || left.createdAt || 0)
  })

  return sortedList.map((item, index) => ({
    ...item,
    displayNo: sortedList.length - index
  }))
})

const actionDialogTitle = computed(() => (actionMode.value === 'close' ? '关闭异常' : '处理异常'))

function createEmptyAddForm() {
  return {
    type: '',
    level: 'normal',
    handleType: 'manual_followup',
    workOrderId: undefined,
    workId: '',
    partId: '',
    affectedResource: resourceKeyword.value,
    machineFaultDetail: {
      resourceId: undefined,
      faultStartTime: '',
      faultEndTime: '',
      remark: ''
    },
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

function normalizeMachineFaultDetail(detail) {
  if (!detail) return null
  return {
    id: detail.id,
    exceptionId: detail.exceptionId ?? detail.exception_id,
    resourceId: detail.resourceId ?? detail.resource_id ?? '',
    resourceName: detail.resourceName ?? detail.resource_name ?? '',
    faultStartTime: detail.faultStartTime ?? detail.fault_start_time,
    faultEndTime: detail.faultEndTime ?? detail.fault_end_time,
    downtimeMinutes: detail.downtimeMinutes ?? detail.downtime_minutes,
    remark: detail.remark || '',
    createdAt: detail.createdAt ?? detail.created_at,
    updatedAt: detail.updatedAt ?? detail.updated_at
  }
}

function normalizeRow(row) {
  const normalized = {
    id: row.id,
    type: row.type || '',
    level: row.level || 'normal',
    workOrderId: row.workOrderId ?? row.work_order_id,
    workId: row.workId ?? row.work_id ?? '',
    partId: row.partId ?? row.part_id ?? '',
    affectedResource: row.affectedResource ?? row.affected_resource ?? '',
    description: row.description || '',
    estHours: row.estHours ?? row.est_hours,
    handleType: row.handleType ?? row.handle_type ?? 'manual_followup',
    status: row.status || 'open',
    handler: row.handler || '',
    resolution: row.resolution || '',
    machineFaultDetail: normalizeMachineFaultDetail(row.machineFaultDetail ?? row.machine_fault_detail),
    createdAt: row.createdAt ?? row.created_at,
    closedAt: row.closedAt ?? row.closed_at,
    lastmodified: row.lastmodified
  }
  normalized.autoProcessingSummary = buildAutoProcessingSummary(normalized)
  normalized.autoFlowNodes = buildAutoFlowNodes(normalized)
  return normalized
}

function typeLabel(value) {
  return typeOptions.find((item) => item.value === value)?.label || value || '-'
}

function levelLabel(value) {
  return levelOptions.find((item) => item.value === value)?.label || value || '-'
}

function handleTypeLabel(value) {
  return handleTypeOptions.find((item) => item.value === value)?.label || value || '-'
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || value || '-'
}

function levelTagType(value) {
  return { urgent: 'danger', important: 'warning', normal: 'primary' }[value] || 'info'
}

function statusTagType(value) {
  return { open: 'danger', processing: 'warning', closed: 'success' }[value] || 'info'
}

function autoResultTagType(summary) {
  if (!summary) return 'info'
  return {
    success: 'success',
    warning: 'warning',
    danger: 'danger',
    info: 'info'
  }[summary.tone] || 'info'
}

function autoSummaryAlertType(summary) {
  if (!summary) return 'info'
  return {
    success: 'success',
    warning: 'warning',
    danger: 'error',
    info: 'info'
  }[summary.tone] || 'info'
}

function formatDateTime(value) {
  return value ? parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-' : '-'
}

function formatHours(value, suffix = '') {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)}${suffix}`
}

function formatPartIdDisplay(value) {
  const normalized = String(value || '').trim()
  if (!normalized) return '-'
  const segments = normalized.split('-').filter(Boolean)
  if (segments.length >= 2) {
    return segments.slice(-2).join('-')
  }
  return normalized
}

function formatFaultDevice(row = {}) {
  if (row.type !== 'machine_fault') {
    return '-'
  }
  return (
    row.machineFaultDetail?.resourceName ||
    row.machineFaultDetail?.resourceId ||
    row.affectedResource ||
    '-'
  )
}

async function loadEquipmentOptions() {
  equipmentLoading.value = true
  try {
    const response = await listEquipment({
      pageNum: 1,
      pageSize: 500,
      status: 1
    })
    equipmentOptions.value = (response.rows || []).map((item) => {
      const value = String(item.id ?? item.equipmentCode ?? '')
      const equipmentCode = item.equipmentCode || value
      const equipmentName = item.equipmentName || item.equipment_name || ''
      return {
        value,
        equipmentCode,
        equipmentName,
        label: equipmentName ? `${equipmentCode} / ${equipmentName}` : equipmentCode
      }
    })
  } finally {
    equipmentLoading.value = false
  }
}

async function loadWorkOrderOptions() {
  workOrderLoading.value = true
  try {
    const response = await listWorkOrder({
      pageNum: 1,
      pageSize: 1000
    })
    workOrderRows.value = response.rows || []
  } finally {
    workOrderLoading.value = false
  }
}

function handleWorkOrderChange(value) {
  const normalized = String(value || '').trim()
  addForm.workId = normalized
  const selectedWorkOrder = workOrderOptions.value.find((item) => String(item.value || '').trim() === normalized)
  addForm.workOrderId = selectedWorkOrder?.workOrderId ?? undefined
  const matchedPartOptions = buildPartOptionsByWorkOrder(workOrderRows.value, normalized)
  if (matchedPartOptions.some((item) => item.value === addForm.partId)) {
    return
  }
  addForm.partId = matchedPartOptions.length === 1 ? matchedPartOptions[0].value : ''
}

function handleMachineFaultEquipmentChange(value) {
  const selected = equipmentOptions.value.find((item) => item.value === value)
  addForm.affectedResource = selected?.label || ''
}

async function loadData() {
  loading.value = true
  try {
    const response = await listProductionException({
      limit: 200,
      activeOnly: 0
    })
    rows.value = (response.rows || []).map(normalizeRow)
  } finally {
    loading.value = false
  }
}

function resetAddForm() {
  Object.assign(addForm, createEmptyAddForm())
  addFormRef.value?.clearValidate?.()
}

function replaceResourceQuery(resource) {
  const nextQuery = { ...route.query }
  if (resource) {
    nextQuery.resource = resource
  } else {
    delete nextQuery.resource
  }
  router.replace({ query: nextQuery })
}

function clearResourceFilter() {
  replaceResourceQuery('')
}

function resetActionForm(row = null) {
  Object.assign(actionForm, createEmptyActionForm())
  if (row?.handler) {
    actionForm.handler = row.handler
  }
  if (row?.resolution && actionMode.value !== 'close') {
    actionForm.resolution = row.resolution
  }
  actionFormRef.value?.clearValidate?.()
}

async function openAddDialog() {
  resetAddForm()
  await Promise.all([loadEquipmentOptions(), loadWorkOrderOptions()])
  addDialogVisible.value = true
}

async function submitAdd() {
  const valid = await addFormRef.value?.validate().catch(() => false)
  if (!valid) return
  if (addForm.handleType === 'work_order_reschedule' && !String(addForm.workId || '').trim()) {
    ElMessage.warning('处理类型为工单重排时必须填写工单')
    return
  }

  saving.value = true
  try {
    await addProductionException({
      type: addForm.type,
      level: addForm.level,
      handleType: addForm.handleType,
      workOrderId: addForm.workOrderId || undefined,
      workId: addForm.workId || undefined,
      partId: addForm.partId || undefined,
      affectedResource: addForm.affectedResource || undefined,
      machineFaultDetail:
        addForm.type === 'machine_fault'
          ? {
              resourceId: addForm.machineFaultDetail.resourceId,
              faultStartTime: addForm.machineFaultDetail.faultStartTime,
              faultEndTime: addForm.machineFaultDetail.faultEndTime,
              remark: addForm.machineFaultDetail.remark || undefined
            }
          : undefined,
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
  detailRow.value = {
    ...normalizeRow(response.data || {}),
    displayNo: row.displayNo
  }
  replaceResourceQuery(detailRow.value.affectedResource || '')
  detailVisible.value = true
}

function openWorkOrderPage(row) {
  const target = buildWorkOrderRouteTarget(row)
  if (!target) {
    ElMessage.warning('当前异常未关联工单')
    return
  }
  router.push(target)
}

function openActionDialog(row, mode) {
  currentRow.value = row
  actionMode.value = mode
  resetActionForm(row)

  if (mode === 'close' && !actionForm.resolution) {
    actionForm.resolution = row.resolution || '已处理完成'
  }

  actionDialogVisible.value = true
}

async function submitAction() {
  const valid = await actionFormRef.value?.validate().catch(() => false)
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

function handleDelete(row) {
  const exceptionId = row?.id
  if (!exceptionId) {
    return
  }
  ElMessageBox.confirm(`是否确认删除异常记录编号为"${exceptionId}"的数据项？`, '提示', {
    type: 'warning'
  })
    .then(async () => {
      await delProductionException(exceptionId)
      if (detailVisible.value && Number(detailRow.value?.id) === Number(exceptionId)) {
        detailVisible.value = false
        detailRow.value = null
      }
      await loadData()
      ElMessage.success('删除成功')
    })
    .catch(() => {})
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.abnormal-report {
  animation: fade-in 0.24s ease;

  :deep(.el-descriptions__label.el-descriptions__cell.is-bordered-label) {
    width: 120px;
    min-width: 120px;
    white-space: nowrap;
  }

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

  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .page-title {
    font-size: 22px;
    font-weight: 700;
    color: #172033;
  }

  .page-subtitle {
    margin-top: 6px;
    font-size: 13px;
    color: #6b7280;
  }

  .stat-row {
    margin-top: 12px;
  }

  .stat-card {
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
  }

  .stat-label {
    font-size: 13px;
    color: #6b7280;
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

  .action-alert {
    margin-bottom: 4px;
  }

  .detail-timeline {
    margin-top: 24px;
  }

  .auto-flow-panel {
    margin-top: 20px;
    padding: 16px;
    border-radius: 14px;
    background: linear-gradient(180deg, #f8fafc 0%, #ffffff 100%);
    border: 1px solid #e5e7eb;
  }

  .auto-flow-title {
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
  }

  .auto-flow-node-list {
    display: grid;
    gap: 10px;
    margin-bottom: 12px;
  }

  .auto-flow-node {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 13px;
    color: #6b7280;
  }

  .auto-flow-node.is-success,
  .auto-flow-node.is-process {
    color: #111827;
  }

  .auto-flow-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: #d1d5db;
    flex: 0 0 auto;
  }

  .auto-flow-node.is-success .auto-flow-dot {
    background: #10b981;
  }

  .auto-flow-node.is-process .auto-flow-dot {
    background: #f59e0b;
  }

  .auto-flow-alert {
    margin-bottom: 10px;
  }

  .auto-flow-next {
    font-size: 13px;
    line-height: 1.6;
    color: #4b5563;
  }

  .auto-flow-actions {
    margin-top: 12px;
  }

  .timeline-title {
    margin-bottom: 12px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
  }
}

@keyframes fade-in {
  from {
    opacity: 0;
    transform: translateY(4px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>

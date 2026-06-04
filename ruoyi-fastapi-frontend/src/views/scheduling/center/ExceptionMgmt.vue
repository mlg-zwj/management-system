<template>
  <div class="exception-page">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">异常管理</h2>
          <a-tag color="red" v-if="activeCount > 0">{{ activeCount }} 项需跟进</a-tag>
          <a-tag color="green" v-else>全部已处理</a-tag>
          <a-tag v-if="routeResourceFilter" color="blue" closable @close="clearResourceFilter">
            设备筛选: {{ routeResourceFilter }}
          </a-tag>
        </div>
        <div class="toolbar-right">
          <a-select v-model:value="filterLevel" placeholder="严重程度" style="width: 120px" allow-clear>
            <a-select-option value="urgent">紧急</a-select-option>
            <a-select-option value="important">重要</a-select-option>
            <a-select-option value="normal">一般</a-select-option>
          </a-select>
          <a-select v-model:value="filterType" placeholder="异常类型" style="width: 140px" allow-clear>
            <a-select-option value="machine_fault">机台故障</a-select-option>
            <a-select-option value="tool_broken">刀具异常</a-select-option>
            <a-select-option value="tool_incompatible">刀具不兼容预警</a-select-option>
            <a-select-option value="material_short">物料短缺</a-select-option>
            <a-select-option value="quality_issue">质量问题</a-select-option>
            <a-select-option value="delay">工序延期</a-select-option>
            <a-select-option value="scrap">零件报废</a-select-option>
            <a-select-option value="rework">零件返修</a-select-option>
          </a-select>
          <a-button :loading="backfilling" @click="handleBackfillMachineStatus">
            回填并重排
          </a-button>
          <a-button type="primary" @click="showAddModal">
            <template #icon><PlusOutlined /></template>
            上报异常
          </a-button>
        </div>
      </div>
    </a-card>

    <a-row :gutter="12" style="margin-top: 12px">
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="待处理总数" :value="activeCount" :value-style="{ color: '#1677ff' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="待处理" :value="openCount" :value-style="{ color: '#ff4d4f' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="处理中" :value="processingCount" :value-style="{ color: '#faad14' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="紧急异常" :value="urgentCount" :value-style="{ color: '#52c41a' }" />
        </a-card>
      </a-col>
    </a-row>

    <a-card :bordered="false" style="margin-top: 12px; border-radius: 10px">
      <a-table
        :columns="columns"
        :data-source="filteredList"
        size="small"
        row-key="id"
        :pagination="{ pageSize: 20, showTotal: (t) => `共 ${t} 条` }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'level'">
            <a-tag :color="levelColor(record.level)">{{ levelLabel(record.level) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'type'">
            {{ typeLabel(record.type) }}
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="excStatusColor(record.status)">{{ excStatusLabel(record.status) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'worker_name'">
            {{ record.worker_name || '-' }}
          </template>
          <template v-else-if="column.key === 'created_at'">
            {{ formatDate(record.created_at) }}
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space>
              <a-button type="link" size="small" @click="showDetail(record)">详情</a-button>
              <a-button type="link" size="small" v-if="record.status === 'open'" @click="handleProcess(record)">处理</a-button>
              <a-button type="link" size="small" v-if="record.status === 'processing'" @click="handleClose(record)">关闭</a-button>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-model:open="addVisible"
      title="上报异常"
      @ok="handleAdd"
      :confirm-loading="saving"
      width="560px"
    >
      <a-form :model="form" layout="vertical">
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="异常类型" required>
              <a-select v-model:value="form.type" placeholder="选择类型">
                <a-select-option value="machine_fault">机台故障</a-select-option>
                <a-select-option value="tool_broken">刀具异常</a-select-option>
                <a-select-option value="tool_incompatible">刀具不兼容预警</a-select-option>
                <a-select-option value="material_short">物料短缺</a-select-option>
                <a-select-option value="quality_issue">质量问题</a-select-option>
                <a-select-option value="delay">工序延期</a-select-option>
                <a-select-option value="scrap">零件报废</a-select-option>
                <a-select-option value="rework">零件返修</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="严重程度" required>
              <a-select v-model:value="form.level">
                <a-select-option value="urgent">紧急</a-select-option>
                <a-select-option value="important">重要</a-select-option>
                <a-select-option value="normal">一般</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
        </a-row>

        <a-form-item label="设备" :required="requiresDevice">
          <a-select
            v-model:value="form.affected_resource"
            show-search
            allow-clear
            placeholder="选择设备"
            :options="resourceOptions"
            :filter-option="filterResourceOption"
          />
        </a-form-item>

        <a-form-item label="人员">
          <a-input :value="selectedWorkerName" placeholder="暂无人员" readonly />
        </a-form-item>

        <a-form-item v-if="requiresWorkOrder" label="工单" required>
          <a-select
            v-model:value="form.work_id"
            show-search
            allow-clear
            placeholder="选择工单"
            :options="workOrderOptions"
            :loading="loadingPartLinks"
            :filter-option="false"
            @focus="() => loadExceptionPartLinks(buildWorkOrderLinkQuery())"
            @search="(value) => loadExceptionPartLinks(buildWorkOrderLinkQuery(value))"
          />
        </a-form-item>

        <a-form-item v-if="requiresWorkOrder" label="零件" required>
          <a-select
            v-model:value="form.part_id"
            show-search
            allow-clear
            placeholder="选择零件"
            :options="partOptions"
            :loading="loadingPartLinks"
            :filter-option="false"
            @focus="() => loadExceptionPartLinks(buildPartLinkQuery({ workId: form.work_id, partId: form.part_id }))"
            @search="(value) => loadExceptionPartLinks(buildPartLinkQuery({ search: value, workId: form.work_id }))"
          />
        </a-form-item>

        <a-form-item label="处理方式">
          <a-radio-group
            v-model:value="form.handle_type"
            button-style="solid"
            size="small"
            :disabled="requiresWorkOrder"
          >
            <a-radio-button value="manual_followup">人工跟进</a-radio-button>
            <a-radio-button value="auto_schedule">自动排产</a-radio-button>
            <a-radio-button value="work_order_reschedule">工单重排</a-radio-button>
          </a-radio-group>
        </a-form-item>

        <a-form-item label="异常描述" required>
          <a-textarea v-model:value="form.description" :rows="3" placeholder="详细描述异常情况" />
        </a-form-item>

        <a-form-item label="预估处理时间(小时)">
          <a-input-number v-model:value="form.est_hours" :min="0" style="width: 100%" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-drawer v-model:open="detailVisible" :title="'异常详情 #' + (detailRecord?.id || '')" width="500">
      <a-descriptions :column="1" bordered size="small" v-if="detailRecord">
        <a-descriptions-item label="异常类型">{{ typeLabel(detailRecord.type) }}</a-descriptions-item>
        <a-descriptions-item label="严重程度">
          <a-tag :color="levelColor(detailRecord.level)">{{ levelLabel(detailRecord.level) }}</a-tag>
        </a-descriptions-item>
        <a-descriptions-item label="状态">
          <a-tag :color="excStatusColor(detailRecord.status)">{{ excStatusLabel(detailRecord.status) }}</a-tag>
        </a-descriptions-item>
        <a-descriptions-item label="影响资源">{{ detailRecord.affected_resource || '-' }}</a-descriptions-item>
        <a-descriptions-item label="人员">{{ detailRecord.worker_name || '-' }}</a-descriptions-item>
        <a-descriptions-item label="工单">{{ detailRecord.work_id || '-' }}</a-descriptions-item>
        <a-descriptions-item label="零件">{{ detailRecord.part_id || '-' }}</a-descriptions-item>
        <a-descriptions-item label="处理方式">{{ handleTypeLabel(detailRecord.handle_type) }}</a-descriptions-item>
        <a-descriptions-item label="异常描述">{{ detailRecord.description }}</a-descriptions-item>
        <a-descriptions-item label="预估处理时间">
          {{ detailRecord.est_hours ? `${detailRecord.est_hours} 小时` : '-' }}
        </a-descriptions-item>
        <a-descriptions-item label="上报时间">{{ formatDate(detailRecord.created_at) }}</a-descriptions-item>
        <a-descriptions-item label="处理人">{{ detailRecord.handler || '-' }}</a-descriptions-item>
        <a-descriptions-item label="处理备注">{{ detailRecord.resolution || '-' }}</a-descriptions-item>
        <a-descriptions-item label="关闭时间">{{ formatDate(detailRecord.closed_at) }}</a-descriptions-item>
      </a-descriptions>

      <div style="margin-top: 16px" v-if="detailRecord">
        <h4>处理时间线</h4>
        <a-timeline>
          <a-timeline-item color="blue">上报异常 - {{ formatDate(detailRecord.created_at) }}</a-timeline-item>
          <a-timeline-item color="orange" v-if="detailRecord.status !== 'open'">
            开始处理 - {{ detailRecord.handler || '系统' }}
          </a-timeline-item>
          <a-timeline-item color="green" v-if="detailRecord.status === 'closed'">
            异常关闭 - {{ formatDate(detailRecord.closed_at) }}
          </a-timeline-item>
        </a-timeline>
      </div>
    </a-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { message, Modal } from 'ant-design-vue'
import { PlusOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { fetchDeviceWorkReportResources } from '@/api/scheduling/deviceWorkReport'
import {
  backfillExceptionMachineStatus,
  createException,
  fetchExceptionPartLinks,
  fetchExceptions,
  handleException,
  updateException,
} from '@/api/scheduling/exceptions'
import { formatBackendDateTime } from '@/utils/backendDateTime'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'
import {
  buildPartLinkQuery,
  buildPartOptions,
  buildWorkOrderLinkQuery,
  buildWorkOrderOptions,
  deriveWorkOrderFromPart,
  normalizeExceptionPartLinks,
  reconcileSelectedPart,
} from '@/views/scheduling/center/exceptionPartLinkSelection'

const exceptions = ref([])
const resourceOptions = ref([])
const exceptionPartLinks = ref([])
const loadingPartLinks = ref(false)
const filterLevel = ref(null)
const filterType = ref(null)
const addVisible = ref(false)
const saving = ref(false)
const backfilling = ref(false)
const detailVisible = ref(false)
const detailRecord = ref(null)
const route = useRoute()
const router = useRouter()
const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
  moduleName: 'exception',
  refresh: async () => {
    await loadExceptions()
  },
})

const form = ref({
  type: null,
  level: 'normal',
  affected_resource: '',
  handle_type: 'manual_followup',
  work_id: '',
  part_id: '',
  description: '',
  est_hours: null,
})

const typeLabels = {
  machine_fault: '机台故障',
  tool_broken: '刀具异常',
  tool_incompatible: '刀具不兼容预警',
  material_short: '物料短缺',
  quality: '质量问题',
  quality_issue: '质量问题',
  delay: '工序延期',
  scrap: '零件报废',
  rework: '零件返修',
}

const levelLabels = {
  urgent: '紧急',
  important: '重要',
  normal: '一般',
  high: '高',
  medium: '中',
  low: '低',
  warning: '预警',
}

const excStatusLabels = {
  open: '待处理',
  processing: '处理中',
  closed: '已关闭',
}

const handleTypeLabels = {
  manual_followup: '人工跟进',
  auto_schedule: '自动排产',
  work_order_reschedule: '工单重排',
}

const columns = [
  { title: '编号', dataIndex: 'id', key: 'id', width: 60 },
  { title: '类型', key: 'type', width: 110 },
  { title: '严重程度', key: 'level', width: 90 },
  { title: '影响资源', dataIndex: 'affected_resource', key: 'affected_resource', width: 150, ellipsis: true },
  { title: '描述', dataIndex: 'description', key: 'description', width: 220, ellipsis: true },
  { title: '状态', key: 'status', width: 90 },
  { title: '人员', dataIndex: 'worker_name', key: 'worker_name', width: 120, ellipsis: true },
  { title: '上报时间', key: 'created_at', width: 150 },
  { title: '操作', key: 'action', width: 140, fixed: 'right' },
]

const activeCount = computed(() => exceptions.value.length)
const openCount = computed(() => exceptions.value.filter((item) => item.status === 'open').length)
const processingCount = computed(() => exceptions.value.filter((item) => item.status === 'processing').length)
const urgentCount = computed(() => {
  return exceptions.value.filter((item) => ['urgent', 'high', 'warning'].includes(canonicalExceptionLevel(item.level))).length
})
const requiresWorkOrder = computed(() => isWorkOrderRequiredType(form.value.type))
const requiresDevice = computed(() => !isWorkOrderRequiredType(form.value.type))
const workOrderOptions = computed(() => buildWorkOrderOptions(exceptionPartLinks.value))
const selectedResourceMeta = computed(
  () => resourceOptions.value.find((item) => item.value === form.value.affected_resource)?.raw || null
)
const selectedWorkerName = computed(() => String(selectedResourceMeta.value?.current_worker_name || '').trim())
const partOptions = computed(() => {
  const rows = form.value.work_id
    ? exceptionPartLinks.value.filter((row) => row.work_id === form.value.work_id)
    : exceptionPartLinks.value
  return buildPartOptions(rows)
})

const statusPriority = { open: 0, processing: 1, closed: 2 }
const levelPriority = { urgent: 0, important: 1, normal: 2 }

function canonicalExceptionType(type) {
  const normalized = String(type || '').trim().toLowerCase()
  if (normalized === 'quality') return 'quality_issue'
  return normalized
}

function canonicalExceptionLevel(level) {
  const normalized = String(level || '').trim().toLowerCase()
  if (normalized === 'warning') return 'high'
  return normalized
}

const filteredList = computed(() => {
  let list = [...exceptions.value]
  if (filterLevel.value) list = list.filter((item) => canonicalExceptionLevel(item.level) === filterLevel.value)
  if (filterType.value) list = list.filter((item) => canonicalExceptionType(item.type) === filterType.value)

  const resource = routeResourceFilter.value
  if (resource) {
    list = list.filter((item) => String(item.affected_resource || '').includes(resource))
  }

  return list.sort((a, b) => {
    const statusDiff = (statusPriority[a.status] ?? 99) - (statusPriority[b.status] ?? 99)
    if (statusDiff !== 0) return statusDiff

    const levelDiff = (levelPriority[canonicalExceptionLevel(a.level)] ?? 99) - (levelPriority[canonicalExceptionLevel(b.level)] ?? 99)
    if (levelDiff !== 0) return levelDiff

    return new Date(b.lastmodified || b.created_at) - new Date(a.lastmodified || a.created_at)
  })
})

function typeLabel(type) {
  const normalized = canonicalExceptionType(type)
  return typeLabels[normalized] || type
}

function levelLabel(level) {
  const normalized = canonicalExceptionLevel(level)
  return levelLabels[level] || levelLabels[normalized] || level
}

function excStatusLabel(status) {
  return excStatusLabels[status] || status
}

function handleTypeLabel(handleType) {
  const normalized = String(handleType || '').trim() || 'manual_followup'
  return handleTypeLabels[normalized] || normalized
}

function levelColor(level) {
  const normalized = canonicalExceptionLevel(level)
  return { urgent: 'red', high: 'red', important: 'orange', medium: 'orange', normal: 'blue', low: 'blue' }[normalized] || 'default'
}

function excStatusColor(status) {
  return { open: 'red', processing: 'orange', closed: 'green' }[status] || 'default'
}

function formatDate(value) {
  return formatBackendDateTime(value, { withSeconds: false })
}

const routeResourceFilter = computed(() => normalizeQueryValue(route.query.resource))

function clearResourceFilter(event) {
  event?.preventDefault?.()
  replaceRouteQuery(router, route, { resource: null })
}

function formatResourceOptionLabel(resource) {
  const base = String(resource.resource_name || resource.resource_id || '').trim()
  const description = String(resource.description || '').trim()
  const category = String(resource.category || '').trim()
  const suffixParts = [category, resource.machine_status].filter(Boolean)

  if (description && description !== base) {
    suffixParts.unshift(description)
  }
  return suffixParts.length ? `${base} (${suffixParts.join(' / ')})` : base
}

function normalizeResources(rows = []) {
  return rows
    .map((resource) => ({
      value: resource.resource_id,
      label: formatResourceOptionLabel(resource),
      raw: resource,
    }))
    .filter((resource) => resource.value)
}

function filterResourceOption(input, option) {
  return String(option?.label || '')
    .toLowerCase()
    .includes(String(input || '').toLowerCase())
}

function isWorkOrderRequiredType(type) {
  return ['scrap', 'rework'].includes(String(type || '').trim())
}

async function loadExceptions() {
  try {
    const res = await fetchExceptions({
      active_only: 1,
    })
    exceptions.value = res.data.rows || []
  } catch (error) {
    exceptions.value = []
    console.warn('加载异常列表失败', error)
  }
}

async function loadResources() {
  try {
    const { data } = await fetchDeviceWorkReportResources()
    resourceOptions.value = normalizeResources(data.rows || [])
  } catch (error) {
    resourceOptions.value = []
    console.warn('加载设备列表失败', error)
  }
}

async function loadExceptionPartLinks({ q = '', workId = '', partId = '' } = {}) {
  loadingPartLinks.value = true
  try {
    const { data } = await fetchExceptionPartLinks({
      page: 1,
      page_size: 100,
      q: String(q || '').trim(),
      work_id: String(workId || '').trim(),
      part_id: String(partId || '').trim(),
    })
    exceptionPartLinks.value = normalizeExceptionPartLinks(data.rows || [])
  } catch (error) {
    exceptionPartLinks.value = []
    console.warn('加载异常工单零件映射失败', error)
  } finally {
    loadingPartLinks.value = false
  }
}

async function loadData() {
  await Promise.all([loadExceptions(), loadResources()])
  markSchedulingVersion()
}

function handleBackfillMachineStatus() {
  Modal.confirm({
    title: '回填设备状态并重排',
    content: '将把所有待处理/处理中机台故障回填到设备主状态，并重排这些设备上的未来工单。',
    okText: '开始回填',
    cancelText: '取消',
    async onOk() {
      backfilling.value = true
      try {
        const { data } = await backfillExceptionMachineStatus({
          reschedule: true,
        })
        ingestSchedulingLink(data?.link)
        message.success(data?.message || '回填完成')
        await loadData()
      } catch (error) {
        message.error(`回填失败: ${error.response?.data?.error || error.message}`)
      } finally {
        backfilling.value = false
      }
    },
  })
}

function showAddModal() {
  exceptionPartLinks.value = []
  form.value = {
    type: null,
    level: 'normal',
    affected_resource: normalizeQueryValue(route.query.resource) || '',
    handle_type: 'manual_followup',
    work_id: '',
    part_id: '',
    description: '',
    est_hours: null,
  }
  addVisible.value = true
}

function buildExceptionCreateSuccessMessage(payload) {
  const rescheduledCount = Number(payload?.rescheduled_count || 0)
  const machineStatusChanged = Boolean(payload?.machine_status_changed)
  const machineStatus = String(payload?.machine_status || '').trim()

  if (machineStatusChanged && machineStatus && rescheduledCount > 0) {
    return `异常已上报，设备已切换为${machineStatus}，并自动重排 ${rescheduledCount} 条任务`
  }
  if (machineStatusChanged && rescheduledCount > 0) {
    return `异常已上报，设备状态已同步，并自动重排 ${rescheduledCount} 条任务`
  }
  if (machineStatusChanged && machineStatus) {
    return `异常已上报，设备已切换为${machineStatus}`
  }
  if (machineStatusChanged) {
    return '异常已上报，设备状态已同步'
  }
  if (rescheduledCount > 0) {
    return `异常已上报，已自动重排 ${rescheduledCount} 条任务`
  }
  return '异常已上报'
}

async function handleAdd() {
  if (!form.value.type || !form.value.description || (requiresDevice.value && !form.value.affected_resource)) {
    message.warning(requiresDevice.value ? '请选择设备并填写异常类型和描述' : '请填写异常类型和描述')
    return
  }

  if (requiresWorkOrder.value && !form.value.work_id) {
    message.warning('零件报废或返修必须选择工单')
    return
  }

  if (requiresWorkOrder.value && !form.value.part_id) {
    message.warning('零件报废或返修必须选择零件')
    return
  }

  saving.value = true
  try {
    const res = await createException({
      ...form.value,
      worker_name: selectedWorkerName.value,
    })
    if (res.data.success) {
      ingestSchedulingLink(res.data?.link)
      message.success(buildExceptionCreateSuccessMessage(res.data))
      addVisible.value = false
      await loadExceptions()
    } else {
      message.error(`上报失败: ${res.data.error || ''}`)
    }
  } catch (error) {
    message.error(`上报失败: ${error.response?.data?.error || error.message}`)
  } finally {
    saving.value = false
  }
}

function showDetail(record) {
  detailRecord.value = record
  detailVisible.value = true
}

function handleProcess(record) {
  handleException({
    exception_type: record.type,
    machine_id: record.affected_resource || '',
    part_id: record.part_id || '',
    severity: record.level,
    description: record.description,
  }).then((res) => {
    const data = res.data
    let resolution = data.action_details ? data.action_details.map((item) => item.description).join('; ') : '处理中'
    if (data.rag_references && data.rag_references.length > 0) {
      resolution += ` [RAG参考: ${data.rag_references.map((item) => item.title).join(', ')}]`
    }
    updateException({
      id: record.id,
      action: 'process',
      handler: '管理员',
      resolution,
    }).then(() => {
      loadExceptions()
      const ragInfo = data.rag_references?.length ? ` (含 ${data.rag_references.length} 条知识参考)` : ''
      message.success(`已开始处理 - ${data.action_details?.[0]?.description || '按规则处理'}${ragInfo}`)
    })
  }).catch(() => {
    updateException({
      id: record.id,
      action: 'process',
      handler: '管理员',
      resolution: '处理中',
    }).then(() => {
      loadExceptions()
      message.success('已开始处理')
    })
  })
}

function handleClose(record) {
  updateException({
    id: record.id,
    action: 'close',
  }).then(() => {
    loadExceptions()
    message.success('异常已关闭')
  })
}

watch(
  () => form.value.type,
  async (type, previousType) => {
    if (isWorkOrderRequiredType(type)) {
      form.value.handle_type = 'work_order_reschedule'
      if (!exceptionPartLinks.value.length || type !== previousType) {
        await loadExceptionPartLinks({
          workId: form.value.work_id,
          partId: form.value.part_id,
        })
      }
      return
    }

    form.value.work_id = ''
    form.value.part_id = ''
    exceptionPartLinks.value = []
    if (form.value.handle_type === 'work_order_reschedule') {
      form.value.handle_type = 'manual_followup'
    }
  }
)

watch(
  () => form.value.work_id,
  (workId) => {
    if (!requiresWorkOrder.value) return
    const nextSelection = reconcileSelectedPart(
      exceptionPartLinks.value,
      workId,
      form.value.part_id,
    )
    if (form.value.part_id !== nextSelection.partId) {
      form.value.part_id = nextSelection.partId
    }
  }
)

watch(
  () => form.value.part_id,
  (partId) => {
    if (!requiresWorkOrder.value || !partId) return
    const matchedWorkId = deriveWorkOrderFromPart(exceptionPartLinks.value, partId)
    if (matchedWorkId && form.value.work_id !== matchedWorkId) {
      form.value.work_id = matchedWorkId
    }
  }
)

onMounted(loadData)
</script>

<style lang="scss" scoped>
.exception-page {
  animation: fadeIn 0.25s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

.toolbar-card {
  border-radius: 10px;

  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }

  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 12px;

    .page-title {
      font-size: 18px;
      font-weight: 600;
      margin: 0;
      color: #141414;
    }
  }

  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.stat-card {
  border-radius: 10px;
}
</style>


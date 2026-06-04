<template>
  <div class="equip-page">
    <div class="toolbar">
      <div class="toolbar-left">
        <h3 class="page-title">设备管理</h3>
        <a-tag color="blue">{{ filteredRows.length }} 台设备</a-tag>
      </div>
      <div class="toolbar-right">
        <a-select
          v-model:value="filterCategory"
          placeholder="设备类别"
          size="small"
          style="width: 140px"
          allow-clear
        >
          <a-select-option v-for="category in categories" :key="category" :value="category">
            {{ category }}
          </a-select-option>
        </a-select>
        <a-select
          v-model:value="filterStatus"
          placeholder="设备状态"
          size="small"
          style="width: 120px"
          allow-clear
        >
          <a-select-option v-for="status in MACHINE_STATUS_OPTIONS" :key="status" :value="status">
            {{ status }}
          </a-select-option>
        </a-select>
        <a-input-search
          v-model:value="searchText"
          placeholder="搜索编号/名称/品牌"
          size="small"
          style="width: 180px"
          allow-clear
        />
        <a-button type="primary" size="small" @click="openAdd">+ 新增</a-button>
        <a-button size="small" :loading="loading" @click="fetchData">
          <template #icon><ReloadOutlined /></template>
        </a-button>
      </div>
    </div>

    <div class="table-wrap">
      <a-table
        :columns="columns"
        :data-source="filteredRows"
        :loading="loading"
        :custom-row="customRow"
        row-key="name"
        size="small"
        :scroll="{ x: 1800, y: 'calc(100vh - 220px)' }"
        :pagination="{
          pageSize: 50,
          showSizeChanger: true,
          showTotal: (total) => `共 ${total} 条`,
        }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'category'">
            {{ record.category || '-' }}
          </template>
          <template v-else-if="column.key === 'capacity_text'">
            {{ formatCapacity(record) }}
          </template>
          <template v-else-if="column.key === 'supported_process_display'">
            {{ record.supported_process_display || '-' }}
          </template>
          <template v-else-if="column.key === 'machine_status'">
            <a-tag :color="machineStatusColor(record.machine_status)">
              {{ record.machine_status || '-' }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'action'">
            <a-button type="link" size="small" @click.stop="openEdit(record)">编辑</a-button>
            <a-popconfirm title="确认删除这台设备？" @confirm="doDelete(record.name)">
              <a-button type="link" size="small" danger @click.stop>删除</a-button>
            </a-popconfirm>
          </template>
        </template>
      </a-table>
    </div>

    <a-modal
      v-model:open="modalVisible"
      :title="isEdit ? '编辑设备' : '新增设备'"
      width="720px"
      :confirm-loading="saving"
      @ok="doSave"
    >
      <a-form :label-col="{ span: 6 }" :wrapper-col="{ span: 17 }" size="small">
        <a-row :gutter="12">
          <a-col :span="12">
            <a-form-item label="设备编号" required>
              <a-input v-model:value="form.name" :disabled="isEdit" placeholder="例如 CNC01" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="设备类别">
              <a-select v-model:value="form.category" placeholder="请选择" allow-clear>
                <a-select-option
                  v-for="option in DEVICE_CATEGORY_OPTIONS"
                  :key="option"
                  :value="option"
                >
                  {{ option }}
                </a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="设备名称">
              <a-input v-model:value="form.description" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="品牌">
              <a-input v-model:value="form.brand" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="控制系统">
              <a-input v-model:value="form.system_software" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="行程">
              <a-input v-model:value="form.machine_stroke" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="型号">
              <a-input v-model:value="form.equipment_model" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="车间">
              <a-input v-model:value="form.workshop" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="状态">
              <a-select v-model:value="form.machine_status">
                <a-select-option v-for="status in MACHINE_STATUS_OPTIONS" :key="status" :value="status">
                  {{ status }}
                </a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="投产时间">
              <a-input v-model:value="form.commission_date" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="保养开始">
              <a-date-picker
                v-model:value="form.maintenance_start"
                show-time
                value-format="YYYY-MM-DDTHH:mm:ss"
                style="width: 100%"
              />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="保养结束">
              <a-date-picker
                v-model:value="form.maintenance_end"
                show-time
                value-format="YYYY-MM-DDTHH:mm:ss"
                style="width: 100%"
              />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="加工精度">
              <a-input-number
                v-model:value="form.machining_precision"
                :min="0"
                :step="0.01"
                style="width: 100%"
              />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="产能">
              <a-input v-model:value="form.capacity_text" placeholder="例如 8小时/天" />
            </a-form-item>
          </a-col>
          <a-col :span="24">
            <a-form-item label="支持工序" :label-col="{ span: 3 }" :wrapper-col="{ span: 20 }">
              <a-select
                v-model:value="form.supported_process_types"
                mode="multiple"
                :options="processCatalog"
                option-filter-prop="label"
                placeholder="请选择工序"
                allow-clear
              />
            </a-form-item>
          </a-col>
          <a-col :span="24">
            <a-form-item label="加工范围" :label-col="{ span: 3 }" :wrapper-col="{ span: 20 }">
              <a-input v-model:value="form.part_size_range" />
            </a-form-item>
          </a-col>
          <a-col :span="24">
            <a-form-item label="备注" :label-col="{ span: 3 }" :wrapper-col="{ span: 20 }">
              <a-textarea v-model:value="form.remark" :rows="2" />
            </a-form-item>
          </a-col>
        </a-row>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, h, onMounted, ref, watch } from 'vue'
import { message, Modal } from 'ant-design-vue'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  deleteEquipment,
  fetchEquipment,
  rescheduleEquipmentFutureTasks,
  saveEquipment,
} from '@/api/scheduling/equipment'
import { useSchedulingLinkStore } from '@/stores/schedulingLink'
import { buildContextRoute, normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'

const STATUS_IN_USE = '在用'
const STATUS_WAIT_REPAIR = '待维修'
const STATUS_REPAIRING = '维修中'
const STATUS_FAULT_STOP = '故障停机'
const STATUS_REPAIR = '维修'
const STATUS_DISABLED = '停用'

const MACHINE_STATUS_OPTIONS = [
  STATUS_IN_USE,
  STATUS_WAIT_REPAIR,
  STATUS_REPAIRING,
  STATUS_FAULT_STOP,
  STATUS_REPAIR,
  STATUS_DISABLED,
]

const BLOCKED_STATUS_OPTIONS = [
  STATUS_WAIT_REPAIR,
  STATUS_REPAIRING,
  STATUS_FAULT_STOP,
  STATUS_REPAIR,
  STATUS_DISABLED,
]

const DEVICE_CATEGORY_OPTIONS = ['数控加工中心', '磨床', '电加工']

const DISPLAY_TEXT_MAP = new Map([
  ['璁惧绠＄悊', '设备管理'],
  ['璁惧绫诲埆', '设备类别'],
  ['鏁版帶鍔犲伐涓績', '数控加工中心'],
  ['纾ㄥ簥', '磨床'],
  ['鐢靛姞宸?', '电加工'],
  ['鍔犲伐閮?', '加工部'],
  ['鍦ㄧ敤', '在用'],
  ['寰呯淮淇?', '待维修'],
  ['缁翠慨涓?', '维修中'],
  ['鏁呴殰鍋滄満', '故障停机'],
  ['缁翠慨', '维修'],
  ['鍋滅敤', '停用'],
])

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const processCatalog = ref([])
const filterCategory = ref(null)
const filterStatus = ref(null)
const searchText = ref('')
const modalVisible = ref(false)
const isEdit = ref(false)

const route = useRoute()
const router = useRouter()
const schedulingLinkStore = useSchedulingLinkStore()

const defaultForm = () => ({
  name: '',
  description: '',
  category: '',
  brand: '',
  system_software: '',
  machine_stroke: '',
  equipment_model: '',
  workshop: '加工部',
  machine_status: STATUS_IN_USE,
  commission_date: '',
  maintenance_start: null,
  maintenance_end: null,
  machining_precision: 0.02,
  rated_capacity_hours: 8,
  capacity_text: '',
  supported_process_types: [],
  part_size_range: '',
  remark: '',
})

const form = ref(defaultForm())

function normalizeDisplayText(value) {
  const raw = String(value || '').trim()
  if (!raw) return ''

  let normalized = raw
  for (const [source, target] of DISPLAY_TEXT_MAP.entries()) {
    normalized = normalized.replaceAll(source, target)
  }
  return normalized
}

function normalizeEquipmentRow(row) {
  return {
    ...row,
    category: normalizeDisplayText(row?.category),
    description: normalizeDisplayText(row?.description),
    workshop: normalizeDisplayText(row?.workshop),
    machine_status: normalizeDisplayText(row?.machine_status),
    supported_process_display: normalizeDisplayText(row?.supported_process_display),
  }
}

const categories = computed(() => (
  [...new Set(rows.value.map((row) => row.category).filter(Boolean))].sort()
))

const filteredRows = computed(() => {
  let list = rows.value
  if (filterCategory.value) list = list.filter((row) => row.category === filterCategory.value)
  if (filterStatus.value) list = list.filter((row) => row.machine_status === filterStatus.value)
  if (searchText.value) {
    const search = searchText.value.toLowerCase()
    list = list.filter((row) =>
      String(row.name || '').toLowerCase().includes(search)
      || String(row.description || '').toLowerCase().includes(search)
      || String(row.brand || '').toLowerCase().includes(search)
      || String(row.supported_process_display || '').toLowerCase().includes(search)
      || String(row.category || '').toLowerCase().includes(search)
    )
  }
  return list
})

const columns = [
  { title: '#', key: 'index', width: 50, customRender: ({ index }) => index + 1, fixed: 'left' },
  { title: '设备编号', dataIndex: 'name', key: 'name', width: 90, fixed: 'left' },
  { title: '设备类别', dataIndex: 'category', key: 'category', width: 120 },
  { title: '设备名称', dataIndex: 'description', key: 'description', width: 180, ellipsis: true },
  { title: '品牌', dataIndex: 'brand', key: 'brand', width: 100 },
  { title: '控制系统', dataIndex: 'system_software', key: 'system_software', width: 100 },
  { title: '行程', dataIndex: 'machine_stroke', key: 'machine_stroke', width: 120 },
  { title: '型号', dataIndex: 'equipment_model', key: 'equipment_model', width: 100 },
  { title: '产能', dataIndex: 'capacity_text', key: 'capacity_text', width: 110 },
  { title: '支持工序', dataIndex: 'supported_process_display', key: 'supported_process_display', width: 260, ellipsis: true },
  { title: '车间', dataIndex: 'workshop', key: 'workshop', width: 100 },
  { title: '状态', dataIndex: 'machine_status', key: 'machine_status', width: 100 },
  { title: '投产时间', dataIndex: 'commission_date', key: 'commission_date', width: 110 },
  { title: '保养开始', dataIndex: 'maintenance_start', key: 'maintenance_start', width: 170 },
  { title: '保养结束', dataIndex: 'maintenance_end', key: 'maintenance_end', width: 170 },
  { title: '加工精度', dataIndex: 'machining_precision', key: 'machining_precision', width: 90 },
  { title: '加工范围', dataIndex: 'part_size_range', key: 'part_size_range', width: 200, ellipsis: true },
  { title: '备注', dataIndex: 'remark', key: 'remark', width: 160, ellipsis: true },
  { title: '操作', key: 'action', width: 120, fixed: 'right' },
]

function machineStatusColor(status) {
  return {
    [STATUS_IN_USE]: 'green',
    [STATUS_WAIT_REPAIR]: 'gold',
    [STATUS_REPAIRING]: 'orange',
    [STATUS_REPAIR]: 'orange',
    [STATUS_FAULT_STOP]: 'red',
    [STATUS_DISABLED]: 'default',
  }[String(status || '').trim()] || 'default'
}

function formatCapacity(record) {
  const text = String(record?.capacity_text || '').trim()
  if (text) return text

  const value = Number(record?.rated_capacity_hours)
  if (Number.isFinite(value) && value > 0) {
    const display = Number.isInteger(value) ? String(value) : value.toFixed(2).replace(/\.?0+$/, '')
    return `${display}小时/天`
  }
  return '-'
}

function customRow(record) {
  return {
    onClick: () => openEdit(record),
  }
}

function openAdd() {
  form.value = defaultForm()
  isEdit.value = false
  modalVisible.value = true
}

function openEdit(record) {
  form.value = {
    ...defaultForm(),
    ...record,
    category: normalizeDisplayText(record?.category),
    workshop: normalizeDisplayText(record?.workshop),
    machine_status: normalizeDisplayText(record?.machine_status) || STATUS_IN_USE,
  }
  isEdit.value = true
  modalVisible.value = true
  replaceRouteQuery(router, route, { resource: record.name, search: record.name })
}

async function fetchData() {
  loading.value = true
  try {
    const res = await fetchEquipment()
    rows.value = (res.data.rows || []).map((row) => normalizeEquipmentRow(row))
    processCatalog.value = (res.data.process_catalog || []).map((item) => ({
      value: item.value,
      label: `${item.value} - ${normalizeDisplayText(item.label)}`,
    }))
  } catch (error) {
    message.error(`加载失败：${error.response?.data?.error || error.message}`)
  } finally {
    loading.value = false
  }
}

async function handleRescheduleOutcome(payload, resourceName) {
  schedulingLinkStore.ingestLinkPayload(payload?.link || {})

  const normalizedResource = String(payload?.resource || resourceName || '').trim()
  const hasFailures = Number(payload?.failed_count || 0) > 0
  const hasRescheduled = Number(payload?.rescheduled_count || 0) > 0
  if (!hasRescheduled && !hasFailures) return

  const targetPath = hasRescheduled && !hasFailures ? '/scheduling/planning/machine-schedule' : '/scheduling/planning/exception'
  const targetQuery = hasRescheduled && !hasFailures
    ? {
        resource: normalizedResource || null,
        machine: normalizedResource || null,
        search: null,
        order: null,
        part: null,
        mold: null,
        project: null,
        work_id: null,
        tab: null,
      }
    : {
        resource: normalizedResource || null,
        machine: null,
        search: null,
        order: null,
        part: null,
        mold: null,
        project: null,
        work_id: null,
        tab: null,
      }

  await router.push(buildContextRoute(route, targetPath, targetQuery))
}

async function doSave() {
  if (!form.value.name) {
    message.warning('设备编号不能为空')
    return
  }

  saving.value = true
  try {
    const payload = {
      ...form.value,
      category: normalizeDisplayText(form.value.category),
      workshop: normalizeDisplayText(form.value.workshop),
      machine_status: normalizeDisplayText(form.value.machine_status),
    }
    const res = await saveEquipment(payload)
    message.success(res.data.action === 'created' ? '新增成功' : '更新成功')
    modalVisible.value = false
    await fetchData()

    if (res.data.auto_rescheduled) {
      message.success(res.data.message || '受影响工单已自动重排')
      await handleRescheduleOutcome(res.data, form.value.name)
      return
    }

    const futureTasks = Array.isArray(res.data.future_tasks) ? res.data.future_tasks : []
    if (BLOCKED_STATUS_OPTIONS.includes(form.value.machine_status) && futureTasks.length) {
      showFutureTaskRescheduleConfirm(form.value.name, futureTasks)
    }
  } catch (error) {
    message.error(error.response?.data?.error || error.message)
  } finally {
    saving.value = false
  }
}

function showFutureTaskRescheduleConfirm(resourceName, futureTasks) {
  const preview = futureTasks.slice(0, 5)
  Modal.confirm({
    title: `${resourceName} 存在未来任务`,
    width: 680,
    content: () => h('div', [
      h('div', { style: 'margin-bottom: 8px;' }, `检测到 ${futureTasks.length} 条未来任务，是否立即重排？`),
      h(
        'div',
        { style: 'display:flex; flex-direction:column; gap:6px;' },
        preview.map((task) =>
          h(
            'div',
            { style: 'padding:6px 10px; background:#fafafa; border:1px solid #f0f0f0; border-radius:6px;' },
            `${task.reference || '-'} | ${task.operation || '-'} | ${task.startdate || '-'}`
          )
        )
      ),
      futureTasks.length > preview.length
        ? h('div', { style: 'margin-top: 8px; color:#8c8c8c;' }, `其余 ${futureTasks.length - preview.length} 条任务也会一起处理。`)
        : null,
    ]),
    okText: '立即重排',
    cancelText: '稍后处理',
    onOk: () => doRescheduleFutureTasksAndNavigate(resourceName),
  })
}

async function doRescheduleFutureTasksAndNavigate(resourceName) {
  try {
    const res = await rescheduleEquipmentFutureTasks({
      name: resourceName,
      maintenance_start: form.value.maintenance_start || null,
      maintenance_end: form.value.maintenance_end || null,
    })
    message.success(res.data.message || '受影响工单已重排')
    await handleRescheduleOutcome(res.data, resourceName)
  } catch (error) {
    message.error(error.response?.data?.error || error.message)
    throw error
  }
}

async function doDelete(name) {
  try {
    await deleteEquipment({ name })
    message.success('删除成功')
    await fetchData()
  } catch (error) {
    message.error(error.response?.data?.error || error.message)
  }
}

watch(
  () => [route.query.resource, route.query.search],
  () => {
    searchText.value = normalizeQueryValue(route.query.resource) || normalizeQueryValue(route.query.search) || ''
  },
  { immediate: true }
)

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.equip-page {
  padding: 10px 14px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f0f2f5;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.page-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: #1d2129;
}

.table-wrap {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  padding: 8px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
</style>


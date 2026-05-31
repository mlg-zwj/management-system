<template>
  <div class="worker-coverage-config-page">
    <a-card :bordered="false" class="config-card">
      <template #title>
        <div class="page-head">
          <span>人员设备排班配置</span>
          <a-button type="primary" @click="refreshAll" :loading="loading">刷新</a-button>
        </div>
      </template>

      <a-tabs v-model:activeKey="activeTab">
        <a-tab-pane key="workers" tab="人员名单">
          <div class="tab-toolbar">
            <span class="tab-hint">维护人员主数据，不依赖系统登录用户。</span>
            <a-button type="primary" @click="openWorkerModal">新增人员</a-button>
          </div>
          <a-table :columns="workerColumns" :data-source="workers" row-key="worker_id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'is_active'">
                <span>{{ formatBooleanText(record.is_active) }}</span>
              </template>
              <template v-if="column.key === 'action'">
                <a-popconfirm title="确认删除这名人员？将同步删除关联排班和设备分配。" @confirm="deleteWorker(record)">
                  <a-button type="link" danger size="small">删除</a-button>
                </a-popconfirm>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="shiftTemplates" tab="班次模板">
          <div class="tab-toolbar">
            <span class="tab-hint">维护标准班次时段，供排班和责任分配复用。</span>
            <a-button type="primary" @click="openShiftTemplateModal">新增班次模板</a-button>
          </div>
          <a-table :columns="shiftTemplateColumns" :data-source="shiftTemplates" row-key="shift_template_id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'cross_day'">
                <span>{{ formatBooleanText(record.cross_day) }}</span>
              </template>
              <template v-if="column.key === 'action'">
                <a-popconfirm title="确认删除这个班次模板？将同步删除关联排班和设备分配。" @confirm="deleteShiftTemplate(record)">
                  <a-button type="link" danger size="small">删除</a-button>
                </a-popconfirm>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="workerShifts" tab="人员排班">
          <div class="tab-toolbar">
            <span class="tab-hint">按日期维护人员有效班次窗口。</span>
            <a-button type="primary" @click="openWorkerShiftModal">新增排班</a-button>
          </div>
          <a-table :columns="workerShiftColumns" :data-source="workerShifts" row-key="worker_shift_id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'shift_template_id'">
                <span>{{ formatShiftTemplateLabel(record.shift_template_id) }}</span>
              </template>
              <template v-if="column.key === 'effective_start' || column.key === 'effective_end'">
                <span>{{ formatDateTime(record[column.dataIndex]) }}</span>
              </template>
              <template v-if="column.key === 'action'">
                <a-popconfirm title="确认删除这条排班？将同步删除关联设备分配。" @confirm="deleteWorkerShift(record)">
                  <a-button type="link" danger size="small">删除</a-button>
                </a-popconfirm>
              </template>
            </template>
          </a-table>
        </a-tab-pane>

        <a-tab-pane key="assignments" tab="人员设备分配">
          <div class="tab-toolbar">
            <span class="tab-hint">按时间窗维护人员负责设备，供报工/预排产/正式排产统一分析。</span>
            <a-button type="primary" @click="openAssignmentModal">新增分配</a-button>
          </div>
          <a-table :columns="assignmentColumns" :data-source="assignments" row-key="assignment_id" size="small">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'worker_shift_id'">
                <span>{{ formatWorkerShiftLabel(record.worker_shift_id) }}</span>
              </template>
              <template v-if="column.key === 'effective_start' || column.key === 'effective_end'">
                <span>{{ formatDateTime(record[column.dataIndex]) }}</span>
              </template>
              <template v-if="column.key === 'action'">
                <a-popconfirm title="确认删除这条设备分配？" @confirm="deleteAssignment(record)">
                  <a-button type="link" danger size="small">删除</a-button>
                </a-popconfirm>
              </template>
            </template>
          </a-table>
        </a-tab-pane>
      </a-tabs>
    </a-card>

    <a-modal
      v-model:open="workerModalOpen"
      title="新增人员"
      ok-text="保存"
      cancel-text="取消"
      :confirm-loading="saving"
      @ok="saveWorker"
    >
      <a-form layout="vertical">
        <a-form-item label="人员编码">
          <a-input v-model:value="workerForm.worker_code" />
        </a-form-item>
        <a-form-item label="人员姓名">
          <a-input v-model:value="workerForm.worker_name" />
        </a-form-item>
        <a-form-item label="班组">
          <a-input v-model:value="workerForm.team_name" />
        </a-form-item>
        <a-form-item label="备注">
          <a-input v-model:value="workerForm.remark" />
        </a-form-item>
        <a-form-item label="启用">
          <a-switch v-model:checked="workerForm.is_active" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="shiftTemplateModalOpen"
      title="新增班次模板"
      ok-text="保存"
      cancel-text="取消"
      :confirm-loading="saving"
      @ok="saveShiftTemplate"
    >
      <a-form layout="vertical">
        <a-form-item label="班次编码">
          <a-input v-model:value="shiftTemplateForm.shift_code" />
        </a-form-item>
        <a-form-item label="班次名称">
          <a-input v-model:value="shiftTemplateForm.shift_name" />
        </a-form-item>
        <a-form-item label="开始时间">
          <a-time-picker v-model:value="shiftTemplateForm.start_time" value-format="HH:mm:ss" style="width: 100%" />
        </a-form-item>
        <a-form-item label="结束时间">
          <a-time-picker v-model:value="shiftTemplateForm.end_time" value-format="HH:mm:ss" style="width: 100%" />
        </a-form-item>
        <a-form-item label="跨天">
          <a-switch v-model:checked="shiftTemplateForm.cross_day" />
        </a-form-item>
        <a-form-item label="备注">
          <a-input v-model:value="shiftTemplateForm.remark" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="workerShiftModalOpen"
      title="新增人员排班"
      ok-text="保存"
      cancel-text="取消"
      :confirm-loading="saving"
      @ok="saveWorkerShift"
    >
      <a-form layout="vertical">
        <a-form-item label="人员">
          <a-select v-model:value="workerShiftForm.worker_code" :options="workerOptions" show-search />
        </a-form-item>
        <a-form-item label="班次日期">
          <a-date-picker v-model:value="workerShiftForm.shift_date" value-format="YYYY-MM-DD" style="width: 100%" />
        </a-form-item>
        <a-form-item label="班次模板">
          <a-select v-model:value="workerShiftForm.shift_template_id" :options="shiftTemplateOptions" allow-clear />
        </a-form-item>
        <a-form-item label="有效开始">
          <a-date-picker
            v-model:value="workerShiftForm.effective_start"
            show-time
            value-format="YYYY-MM-DDTHH:mm:ssZ"
            style="width: 100%"
          />
        </a-form-item>
        <a-form-item label="有效结束">
          <a-date-picker
            v-model:value="workerShiftForm.effective_end"
            show-time
            value-format="YYYY-MM-DDTHH:mm:ssZ"
            style="width: 100%"
          />
        </a-form-item>
        <a-form-item label="来源">
          <a-select
            v-model:value="workerShiftForm.source_type"
            :options="[
              { value: 'template', label: '模板班次' },
              { value: 'override', label: '手工覆盖' },
            ]"
          />
        </a-form-item>
        <a-form-item label="备注">
          <a-input v-model:value="workerShiftForm.remark" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="assignmentModalOpen"
      title="新增人员设备分配"
      ok-text="保存"
      cancel-text="取消"
      :confirm-loading="saving"
      @ok="saveAssignment"
    >
      <a-form layout="vertical">
        <a-form-item label="人员">
          <a-select v-model:value="assignmentForm.worker_code" :options="workerOptions" show-search />
        </a-form-item>
        <a-form-item label="设备">
          <a-select v-model:value="assignmentForm.resource_id" :options="resourceOptions" show-search />
        </a-form-item>
        <a-form-item label="关联排班">
          <a-select v-model:value="assignmentForm.worker_shift_id" :options="workerShiftOptions" allow-clear show-search />
        </a-form-item>
        <a-form-item label="有效开始">
          <a-date-picker
            v-model:value="assignmentForm.effective_start"
            show-time
            value-format="YYYY-MM-DDTHH:mm:ssZ"
            style="width: 100%"
          />
        </a-form-item>
        <a-form-item label="有效结束">
          <a-date-picker
            v-model:value="assignmentForm.effective_end"
            show-time
            value-format="YYYY-MM-DDTHH:mm:ssZ"
            style="width: 100%"
          />
        </a-form-item>
        <a-form-item label="优先级">
          <a-input-number v-model:value="assignmentForm.priority" :min="0" style="width: 100%" />
        </a-form-item>
        <a-form-item label="备注">
          <a-input v-model:value="assignmentForm.remark" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import dayjs from 'dayjs'
import { message } from 'ant-design-vue'
import {
  createWorkerCoverageAssignment,
  createWorkerCoverageShiftTemplate,
  createWorkerCoverageWorker,
  createWorkerCoverageWorkerShift,
  deleteWorkerCoverageAssignment,
  deleteWorkerCoverageShiftTemplate,
  deleteWorkerCoverageWorker,
  deleteWorkerCoverageWorkerShift,
  fetchWorkerCoverageAssignments,
  fetchWorkerCoverageResources,
  fetchWorkerCoverageShiftTemplates,
  fetchWorkerCoverageWorkers,
  fetchWorkerCoverageWorkerShifts,
} from '@/api/scheduling/workerCoverage'

const activeTab = ref('workers')
const loading = ref(false)
const saving = ref(false)

const workers = ref([])
const shiftTemplates = ref([])
const workerShifts = ref([])
const assignments = ref([])
const resources = ref([])

const workerModalOpen = ref(false)
const shiftTemplateModalOpen = ref(false)
const workerShiftModalOpen = ref(false)
const assignmentModalOpen = ref(false)

const workerForm = reactive(createWorkerForm())
const shiftTemplateForm = reactive(createShiftTemplateForm())
const workerShiftForm = reactive(createWorkerShiftForm())
const assignmentForm = reactive(createAssignmentForm())

const workerColumns = [
  { title: '编码', dataIndex: 'worker_code', key: 'worker_code', width: 140 },
  { title: '姓名', dataIndex: 'worker_name', key: 'worker_name', width: 140 },
  { title: '班组', dataIndex: 'team_name', key: 'team_name', width: 140 },
  { title: '启用', dataIndex: 'is_active', key: 'is_active', width: 80 },
  { title: '备注', dataIndex: 'remark', key: 'remark' },
  { title: '操作', key: 'action', width: 100 },
]

const shiftTemplateColumns = [
  { title: '编码', dataIndex: 'shift_code', key: 'shift_code', width: 120 },
  { title: '名称', dataIndex: 'shift_name', key: 'shift_name', width: 140 },
  { title: '开始', dataIndex: 'start_time', key: 'start_time', width: 120 },
  { title: '结束', dataIndex: 'end_time', key: 'end_time', width: 120 },
  { title: '跨天', dataIndex: 'cross_day', key: 'cross_day', width: 80 },
  { title: '备注', dataIndex: 'remark', key: 'remark' },
  { title: '操作', key: 'action', width: 100 },
]

const workerShiftColumns = [
  { title: '人员编码', dataIndex: 'worker_code', key: 'worker_code', width: 120 },
  { title: '人员姓名', dataIndex: 'worker_name', key: 'worker_name', width: 120 },
  { title: '班次日期', dataIndex: 'shift_date', key: 'shift_date', width: 120 },
  { title: '班次模板', dataIndex: 'shift_template_id', key: 'shift_template_id', width: 120 },
  { title: '开始', dataIndex: 'effective_start', key: 'effective_start', width: 200 },
  { title: '结束', dataIndex: 'effective_end', key: 'effective_end', width: 200 },
  { title: '来源', dataIndex: 'source_type', key: 'source_type', width: 100 },
  { title: '备注', dataIndex: 'remark', key: 'remark' },
  { title: '操作', key: 'action', width: 100 },
]

const assignmentColumns = [
  { title: '人员编码', dataIndex: 'worker_code', key: 'worker_code', width: 120 },
  { title: '人员姓名', dataIndex: 'worker_name', key: 'worker_name', width: 120 },
  { title: '设备', dataIndex: 'resource_id', key: 'resource_id', width: 140 },
  { title: '关联排班', dataIndex: 'worker_shift_id', key: 'worker_shift_id', width: 120 },
  { title: '开始', dataIndex: 'effective_start', key: 'effective_start', width: 200 },
  { title: '结束', dataIndex: 'effective_end', key: 'effective_end', width: 200 },
  { title: '优先级', dataIndex: 'priority', key: 'priority', width: 100 },
  { title: '备注', dataIndex: 'remark', key: 'remark' },
  { title: '操作', key: 'action', width: 100 },
]

const workerOptions = computed(() =>
  workers.value.map((item) => ({
    value: item.worker_code,
    label: `${item.worker_code} / ${item.worker_name}`,
  }))
)

const shiftTemplateOptions = computed(() =>
  shiftTemplates.value.map((item) => ({
    value: item.shift_template_id,
    label: `${item.shift_code} / ${item.shift_name}`,
  }))
)

const workerShiftOptions = computed(() =>
  workerShifts.value.map((item) => ({
    value: item.worker_shift_id,
    label: `${item.worker_code} / ${item.shift_date} / ${formatShiftWindow(item.effective_start, item.effective_end)}`,
  }))
)

const resourceOptions = computed(() =>
  resources.value.map((item) => ({
    value: item.resource_id,
    label: item.resource_name === item.resource_id
      ? item.resource_id
      : `${item.resource_id} / ${item.resource_name}`,
  }))
)

function createWorkerForm() {
  return {
    worker_code: '',
    worker_name: '',
    team_name: '',
    is_active: true,
    remark: '',
  }
}

function createShiftTemplateForm() {
  return {
    shift_code: '',
    shift_name: '',
    start_time: '08:00:00',
    end_time: '20:00:00',
    cross_day: false,
    is_active: true,
    remark: '',
  }
}

function createWorkerShiftForm() {
  const start = dayjs().hour(8).minute(0).second(0)
  const end = dayjs().hour(20).minute(0).second(0)
  return {
    worker_code: '',
    shift_date: dayjs().format('YYYY-MM-DD'),
    shift_template_id: undefined,
    effective_start: start.format('YYYY-MM-DDTHH:mm:ssZ'),
    effective_end: end.format('YYYY-MM-DDTHH:mm:ssZ'),
    source_type: 'template',
    is_active: true,
    remark: '',
  }
}

function createAssignmentForm() {
  const start = dayjs().hour(8).minute(0).second(0)
  const end = dayjs().hour(20).minute(0).second(0)
  return {
    worker_code: '',
    resource_id: '',
    worker_shift_id: undefined,
    effective_start: start.format('YYYY-MM-DDTHH:mm:ssZ'),
    effective_end: end.format('YYYY-MM-DDTHH:mm:ssZ'),
    priority: 0,
    is_active: true,
    remark: '',
  }
}

function resetForm(target, factory) {
  Object.assign(target, factory())
}

function formatBooleanText(value) {
  return value ? '是' : '否'
}

function formatDateTime(value) {
  if (!value) {
    return '-'
  }
  const parsed = dayjs(value)
  return parsed.isValid() ? parsed.format('YYYY-MM-DD HH:mm') : String(value)
}

function formatShiftWindow(startValue, endValue) {
  const startText = startValue ? formatDateTime(startValue).slice(5) : '-'
  const endText = endValue ? formatDateTime(endValue).slice(5) : '-'
  return `${startText} ~ ${endText}`
}

function formatShiftTemplateLabel(shiftTemplateId) {
  if (!shiftTemplateId) {
    return '-'
  }
  const matched = shiftTemplates.value.find((item) => item.shift_template_id === shiftTemplateId)
  if (!matched) {
    return String(shiftTemplateId)
  }
  return `${matched.shift_code} / ${matched.shift_name}`
}

function formatWorkerShiftLabel(workerShiftId) {
  if (!workerShiftId) {
    return '-'
  }
  const matched = workerShifts.value.find((item) => item.worker_shift_id === workerShiftId)
  if (!matched) {
    return String(workerShiftId)
  }
  return `${matched.worker_code} / ${matched.shift_date} / ${formatShiftWindow(matched.effective_start, matched.effective_end)}`
}

function showError(error, fallback) {
  message.error(error?.response?.data?.error || error?.message || fallback)
}

function buildDeleteMessage(summary, label) {
  const deleted = summary || {}
  const segments = [
    deleted.workers ? `人员 ${deleted.workers} 条` : '',
    deleted.shift_templates ? `班次模板 ${deleted.shift_templates} 条` : '',
    deleted.worker_shifts ? `排班 ${deleted.worker_shifts} 条` : '',
    deleted.assignments ? `设备分配 ${deleted.assignments} 条` : '',
  ].filter(Boolean)
  return segments.length ? `已删除${label}，同步清理：${segments.join('，')}` : `已删除${label}`
}

async function refreshAll() {
  loading.value = true
  try {
    const [workerRes, shiftTemplateRes, workerShiftRes, assignmentRes, resourceRes] = await Promise.all([
      fetchWorkerCoverageWorkers(),
      fetchWorkerCoverageShiftTemplates(),
      fetchWorkerCoverageWorkerShifts(),
      fetchWorkerCoverageAssignments(),
      fetchWorkerCoverageResources(),
    ])
    workers.value = workerRes.data.rows || []
    shiftTemplates.value = shiftTemplateRes.data.rows || []
    workerShifts.value = workerShiftRes.data.rows || []
    assignments.value = assignmentRes.data.rows || []
    resources.value = resourceRes.data.rows || []
  } catch (error) {
    showError(error, '加载人员排班配置失败')
  } finally {
    loading.value = false
  }
}

function openWorkerModal() {
  resetForm(workerForm, createWorkerForm)
  workerModalOpen.value = true
}

function openShiftTemplateModal() {
  resetForm(shiftTemplateForm, createShiftTemplateForm)
  shiftTemplateModalOpen.value = true
}

function openWorkerShiftModal() {
  resetForm(workerShiftForm, createWorkerShiftForm)
  workerShiftModalOpen.value = true
}

function openAssignmentModal() {
  resetForm(assignmentForm, createAssignmentForm)
  assignmentModalOpen.value = true
}

async function saveWorker() {
  saving.value = true
  try {
    await createWorkerCoverageWorker(workerForm)
    workerModalOpen.value = false
    message.success('人员已保存')
    await refreshAll()
  } catch (error) {
    showError(error, '保存人员失败')
  } finally {
    saving.value = false
  }
}

async function saveShiftTemplate() {
  saving.value = true
  try {
    await createWorkerCoverageShiftTemplate(shiftTemplateForm)
    shiftTemplateModalOpen.value = false
    message.success('班次模板已保存')
    await refreshAll()
  } catch (error) {
    showError(error, '保存班次模板失败')
  } finally {
    saving.value = false
  }
}

async function saveWorkerShift() {
  saving.value = true
  try {
    await createWorkerCoverageWorkerShift(workerShiftForm)
    workerShiftModalOpen.value = false
    message.success('人员排班已保存')
    await refreshAll()
  } catch (error) {
    showError(error, '保存人员排班失败')
  } finally {
    saving.value = false
  }
}

async function saveAssignment() {
  saving.value = true
  try {
    await createWorkerCoverageAssignment(assignmentForm)
    assignmentModalOpen.value = false
    message.success('人员设备分配已保存')
    await refreshAll()
  } catch (error) {
    showError(error, '保存人员设备分配失败')
  } finally {
    saving.value = false
  }
}

async function deleteWorker(record) {
  try {
    const { data } = await deleteWorkerCoverageWorker(record.worker_id)
    message.success(buildDeleteMessage(data?.deleted, '该人员'))
    await refreshAll()
  } catch (error) {
    showError(error, '删除人员失败')
  }
}

async function deleteShiftTemplate(record) {
  try {
    const { data } = await deleteWorkerCoverageShiftTemplate(record.shift_template_id)
    message.success(buildDeleteMessage(data?.deleted, '该班次模板'))
    await refreshAll()
  } catch (error) {
    showError(error, '删除班次模板失败')
  }
}

async function deleteWorkerShift(record) {
  try {
    const { data } = await deleteWorkerCoverageWorkerShift(record.worker_shift_id)
    message.success(buildDeleteMessage(data?.deleted, '该排班'))
    await refreshAll()
  } catch (error) {
    showError(error, '删除人员排班失败')
  }
}

async function deleteAssignment(record) {
  try {
    const { data } = await deleteWorkerCoverageAssignment(record.assignment_id)
    message.success(buildDeleteMessage(data?.deleted, '该设备分配'))
    await refreshAll()
  } catch (error) {
    showError(error, '删除设备分配失败')
  }
}

onMounted(refreshAll)
</script>

<style lang="scss" scoped>
.worker-coverage-config-page {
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

.config-card {
  border-radius: 12px;
}

.page-head,
.tab-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.tab-toolbar {
  margin-bottom: 12px;
}

.tab-hint {
  color: rgba(0, 0, 0, 0.45);
  font-size: 12px;
}
</style>


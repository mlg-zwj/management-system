<template>
  <div class="urgent-order-page" :style="isModalOnly ? { background: 'transparent', padding: 0, minHeight: 'auto' } : {}">
    <a-card v-show="!isModalOnly" :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">紧急插单管理</h2>
          <a-tag color="orange">{{ urgentOrders.length }} 条插单记录</a-tag>
        </div>
        <div class="toolbar-right">
          <a-button type="primary" danger @click="showAddModal">
            <template #icon><PlusOutlined /></template>
            新建插单
          </a-button>
        </div>
      </div>
    </a-card>

    <a-row v-show="!isModalOnly" :gutter="12" style="margin-top: 12px">
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="插单总数" :value="urgentOrders.length" :value-style="{ color: '#1677ff' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="待评估" :value="urgentOrders.filter((o) => o.status === 'pending').length" :value-style="{ color: '#faad14' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="已排产" :value="urgentOrders.filter((o) => o.status === 'scheduled').length" :value-style="{ color: '#52c41a' }" />
        </a-card>
      </a-col>
      <a-col :span="6">
        <a-card :bordered="false" class="stat-card">
          <a-statistic title="平均影响订单数" :value="avgImpact" :precision="1" :value-style="{ color: '#ff4d4f' }" />
        </a-card>
      </a-col>
    </a-row>

    <a-card v-show="!isModalOnly" :bordered="false" style="margin-top: 12px; border-radius: 10px">
      <a-table
        :columns="columns"
        :data-source="urgentOrders"
        size="small"
        row-key="id"
        :pagination="{ pageSize: 20, showTotal: (t) => `共 ${t} 条` }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'priority'">
            <a-tag :color="record.priority <= 1 ? 'red' : record.priority <= 3 ? 'orange' : 'blue'">
              P{{ record.priority }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'status'">
            <a-tag :color="urgentStatusColor(record.status)">{{ urgentStatusLabel(record.status) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'due'">
            {{ formatDate(record.due) }}
          </template>
          <template v-else-if="column.key === 'action'">
            <a-space>
              <a-button v-if="record.status === 'pending'" type="link" size="small" @click="showImpact(record)">影响评估</a-button>
              <a-button v-if="record.status === 'evaluated'" type="link" size="small" @click="handleSchedule(record)">确认排产</a-button>
              <a-button type="link" size="small" @click="showDetail(record)">详情</a-button>
            </a-space>
          </template>
        </template>
      </a-table>
    </a-card>

    <a-modal
      v-if="!isModalOnly"
      v-model:open="addVisible"
      title="新建紧急插单"
      @ok="handleAdd"
      :confirm-loading="saving"
      width="720px"
    >
      <a-form :model="form" layout="vertical">
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="项目号">
              <a-input v-model:value="form.project_code" placeholder="M250XXX" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="模具号">
              <a-input v-model:value="form.mold_code" placeholder="M250XXX.P1" />
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="零件/物料" required>
              <a-input v-model:value="form.item" placeholder="零件名称" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="数量" required>
              <a-input-number v-model:value="form.quantity" :min="1" style="width: 100%" />
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="交付日期" required>
              <a-date-picker v-model:value="form.due" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="优先级">
              <a-select v-model:value="form.priority">
                <a-select-option :value="1">P1 - 最高</a-select-option>
                <a-select-option :value="2">P2 - 高</a-select-option>
                <a-select-option :value="3">P3 - 中</a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="零件类型">
              <a-select v-model:value="form.part_type" @change="handlePartTypeChange">
                <a-select-option v-for="option in partTypeOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="钢料">
              <a-input v-model:value="form.steel_material" placeholder="如 S136 / 718H" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="分类">
              <a-input v-model:value="form.classification" placeholder="如 镶件 / 模仁 / 滑块" />
            </a-form-item>
          </a-col>
        </a-row>

        <a-row :gutter="16">
          <a-col :span="24">
            <a-form-item label="尺寸">
              <div class="dimension-editor">
                <a-input-number v-model:value="form.dimension_x" :min="0" :precision="3" style="width: 33%" placeholder="X" />
                <a-input-number v-model:value="form.dimension_y" :min="0" :precision="3" style="width: 33%" placeholder="Y" />
                <a-input-number v-model:value="form.dimension_z" :min="0" :precision="3" style="width: 33%" placeholder="Z" />
              </div>
            </a-form-item>
          </a-col>
        </a-row>

        <a-form-item label="插单工序" required>
          <div class="process-route-tip">切换零件类型会重置默认工序模板，可手动勾选或修改工时。</div>
          <div class="process-route-toolbar">
            <a-space>
              <a-button size="small" @click="resetProcessRouteToTemplate">重置模板</a-button>
              <a-button size="small" type="primary" ghost @click="addProcessRow()">新增工序</a-button>
            </a-space>
          </div>
          <div class="process-route-list">
            <div v-for="(item, index) in form.process_route" :key="item.uid || `${item.type}-${index}`" class="process-route-card">
              <div class="process-route-header">
                <span class="process-route-index">#{{ index + 1 }}</span>
                <a-space>
                  <a-button size="small" @click="moveProcessRow(index, -1)" :disabled="index === 0">上移</a-button>
                  <a-button size="small" @click="moveProcessRow(index, 1)" :disabled="index === (form.process_route || []).length - 1">下移</a-button>
                  <a-button size="small" danger @click="removeProcessRow(index)">删除</a-button>
                </a-space>
              </div>
              <div class="process-route-grid">
                <a-select v-model:value="item.type" :options="processOptions">
                  <template #option="{ label }">
                    {{ label }}
                  </template>
                </a-select>
                <a-input-number v-model:value="item.hours" :min="0.1" :step="0.1" :precision="2" placeholder="工时" />
                <a-input v-model:value="item.operation_name" placeholder="工序名称，如 精铣A面 / 精铣B面" />
                <a-input v-model:value="item.face_name" placeholder="面位，可填 A面 / B面" />
              </div>
            </div>
          </div>
        </a-form-item>

        <a-form-item label="插单原因" required>
          <a-textarea v-model:value="form.reason" :rows="2" />
        </a-form-item>
      </a-form>
    </a-modal>

    <div v-else class="modal-only-form-container">
      <section class="urgent-chat-card">
        <header class="urgent-chat-card__head">
          <div>
            <h2>确认紧急插单</h2>
            <p>已按当前上下文预填信息，可直接修改字段，确认后提交排产插单。</p>
          </div>
          <a-button type="text" size="small" @click="closeModalOnly">关闭</a-button>
        </header>

        <a-form :model="form" layout="vertical" class="urgent-chat-form">
          <div class="urgent-chat-grid">
            <a-form-item label="项目号">
              <a-input v-model:value="form.project_code" placeholder="M250XXX" />
            </a-form-item>
            <a-form-item label="模具号">
              <a-input v-model:value="form.mold_code" placeholder="M250XXX.P1" />
            </a-form-item>
            <a-form-item label="零件/物料" required>
              <a-input v-model:value="form.item" placeholder="零件名称" />
            </a-form-item>
            <a-form-item label="数量" required>
              <a-input-number v-model:value="form.quantity" :min="1" style="width: 100%" />
            </a-form-item>
            <a-form-item label="交付日期" required>
              <a-date-picker v-model:value="form.due" style="width: 100%" />
            </a-form-item>
            <a-form-item label="优先级">
              <a-select v-model:value="form.priority">
                <a-select-option :value="1">P1 - 最高</a-select-option>
                <a-select-option :value="2">P2 - 高</a-select-option>
                <a-select-option :value="3">P3 - 中</a-select-option>
              </a-select>
            </a-form-item>
            <a-form-item label="零件类型">
              <a-select v-model:value="form.part_type" @change="handlePartTypeChange">
                <a-select-option v-for="option in partTypeOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </a-select-option>
              </a-select>
            </a-form-item>
            <a-form-item label="钢料">
              <a-input v-model:value="form.steel_material" placeholder="如 S136 / 718H" />
            </a-form-item>
            <a-form-item label="分类">
              <a-input v-model:value="form.classification" placeholder="如 镶件 / 模仁 / 滑块" />
            </a-form-item>
          </div>

          <a-form-item label="尺寸">
            <div class="dimension-editor dimension-editor--chat">
              <a-input-number v-model:value="form.dimension_x" :min="0" :precision="3" placeholder="X" />
              <a-input-number v-model:value="form.dimension_y" :min="0" :precision="3" placeholder="Y" />
              <a-input-number v-model:value="form.dimension_z" :min="0" :precision="3" placeholder="Z" />
            </div>
          </a-form-item>

          <a-form-item label="插单工序" required>
            <div class="urgent-process-head">
              <span>切换零件类型会重置默认工序模板，可手动调整工时。</span>
              <a-space>
                <a-button size="small" @click="resetProcessRouteToTemplate">重置模板</a-button>
                <a-button size="small" type="primary" ghost @click="addProcessRow()">新增工序</a-button>
              </a-space>
            </div>
            <div class="process-route-list process-route-list--chat">
              <div v-for="(item, index) in form.process_route" :key="item.uid || `${item.type}-${index}`" class="process-route-card process-route-card--chat">
                <div class="process-route-header">
                  <span class="process-route-index">#{{ index + 1 }}</span>
                  <a-space>
                    <a-button size="small" @click="moveProcessRow(index, -1)" :disabled="index === 0">上移</a-button>
                    <a-button size="small" @click="moveProcessRow(index, 1)" :disabled="index === (form.process_route || []).length - 1">下移</a-button>
                    <a-button size="small" danger @click="removeProcessRow(index)">删除</a-button>
                  </a-space>
                </div>
                <div class="process-route-grid">
                  <a-select v-model:value="item.type" :options="processOptions" />
                  <a-input-number v-model:value="item.hours" :min="0.1" :step="0.1" :precision="2" placeholder="工时" />
                  <a-input v-model:value="item.operation_name" placeholder="工序名称，如 精铣A面" />
                  <a-input v-model:value="item.face_name" placeholder="面位，如 A面" />
                </div>
              </div>
            </div>
          </a-form-item>

          <a-form-item label="插单原因" required>
            <a-textarea v-model:value="form.reason" :rows="3" placeholder="说明为什么需要插单" />
          </a-form-item>
        </a-form>

        <footer class="urgent-chat-card__footer">
          <a-button @click="closeModalOnly">取消</a-button>
          <a-button type="primary" :loading="saving" @click="handleAdd">提交紧急插单</a-button>
        </footer>
      </section>
    </div>

    <a-modal v-model:open="impactVisible" title="插单影响评估" width="640px" :footer="null">
      <a-alert
        v-if="impactData"
        :type="impactData.severity === 'high' ? 'error' : impactData.severity === 'medium' ? 'warning' : 'info'"
        :message="impactData.summary"
        show-icon
        style="margin-bottom: 16px"
      />
      <a-descriptions :column="1" bordered size="small" v-if="impactData">
        <a-descriptions-item label="受影响订单数">{{ impactData.affected_orders }} 个</a-descriptions-item>
        <a-descriptions-item label="预计延迟订单">{{ impactData.delayed_orders }} 个</a-descriptions-item>
        <a-descriptions-item label="最大延迟天数">{{ impactData.max_delay_days }} 天</a-descriptions-item>
        <a-descriptions-item label="机台负荷变化">{{ impactData.load_change }}</a-descriptions-item>
        <a-descriptions-item label="建议方案">{{ impactData.suggestion }}</a-descriptions-item>
      </a-descriptions>
      <div style="margin-top: 16px; text-align: right">
        <a-button @click="impactVisible = false" style="margin-right: 8px">取消</a-button>
        <a-button type="primary" @click="confirmEvaluate">确认评估结果</a-button>
      </div>
    </a-modal>

    <a-drawer v-model:open="detailVisible" title="插单详情" width="480">
      <a-descriptions :column="1" bordered size="small" v-if="detailRecord">
        <a-descriptions-item label="项目号">{{ detailRecord.project_code || '-' }}</a-descriptions-item>
        <a-descriptions-item label="模具号">{{ detailRecord.mold_code || '-' }}</a-descriptions-item>
        <a-descriptions-item label="物料">{{ detailRecord.item }}</a-descriptions-item>
        <a-descriptions-item label="数量">{{ detailRecord.quantity }}</a-descriptions-item>
        <a-descriptions-item label="交付日期">{{ formatDate(detailRecord.due) }}</a-descriptions-item>
        <a-descriptions-item label="优先级">
          <a-tag :color="detailRecord.priority <= 1 ? 'red' : 'orange'">P{{ detailRecord.priority }}</a-tag>
        </a-descriptions-item>
        <a-descriptions-item label="状态">
          <a-tag :color="urgentStatusColor(detailRecord.status)">{{ urgentStatusLabel(detailRecord.status) }}</a-tag>
        </a-descriptions-item>
        <a-descriptions-item label="插单原因">{{ detailRecord.reason || '-' }}</a-descriptions-item>
        <a-descriptions-item label="钢料">{{ detailRecord.steel_material || '-' }}</a-descriptions-item>
        <a-descriptions-item label="分类">{{ detailRecord.classification || '-' }}</a-descriptions-item>
        <a-descriptions-item label="尺寸">{{ formatDimensionText(detailRecord) }}</a-descriptions-item>
        <a-descriptions-item label="创建时间">{{ formatDate(detailRecord.created_at) }}</a-descriptions-item>
        <a-descriptions-item v-if="detailRecord.db_demand" label="需求订单号">{{ detailRecord.db_demand }}</a-descriptions-item>
        <a-descriptions-item v-if="detailRecord.db_item" label="数据库物料">{{ detailRecord.db_item }}</a-descriptions-item>
      </a-descriptions>
      <div v-if="detailRecord?.process_route?.length" style="margin-top: 16px">
        <h4 style="margin-bottom: 8px">插单工序路线</h4>
        <a-table :columns="routeColumns" :data-source="detailRecord.process_route" size="small" :pagination="false" row-key="sequence">
          <template #bodyCell="{ column, record, index }">
            <template v-if="column.key === 'sequence'">
              {{ record.sequence || (index + 1) * 10 }}
            </template>
            <template v-else-if="column.key === 'type'">
              {{ processTypeLabel(record.type) }}
            </template>
            <template v-else-if="column.key === 'hours'">
              {{ Number(record.hours || 0).toFixed(2) }}
            </template>
          </template>
        </a-table>
      </div>
      <div v-if="detailRecord?.db_mos?.length" style="margin-top: 16px">
        <h4 style="margin-bottom: 8px">已创建的生产工单</h4>
        <a-table :columns="moColumns" :data-source="detailRecord.db_mos" size="small" :pagination="false" row-key="reference" />
      </div>
    </a-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import { PlusOutlined } from '@ant-design/icons-vue'
import dayjs from 'dayjs'
import { useRoute } from 'vue-router'
import { evaluateInsertionImpact, fetchUrgentOrders, scheduleUrgentOrder } from '@/api/scheduling/urgentOrder'
import { normalizeQueryValue } from '@/utils/schedulingContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'

const urgentOrders = ref([])
const addVisible = ref(false)
const saving = ref(false)
const impactVisible = ref(false)
const impactData = ref(null)
const detailVisible = ref(false)
const detailRecord = ref(null)
let currentEvalRecord = null
const route = useRoute()
const isModalOnly = computed(() => route.query.modal_only === '1')

const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
  moduleName: 'urgent-order',
  refresh: async () => {
    await loadData()
  },
})

onMounted(() => {
  if (!isModalOnly.value) {
    loadData()
  }
  if (route.query.modal === 'urgent-order') {
    showAddModal()
  }
})

const partTypeOptions = [
  { value: 'default', label: '默认' },
  { value: 'template', label: '模板' },
  { value: 'standard', label: '标准件' },
  { value: 'formed', label: '成型件' },
  { value: 'sliding', label: '滑动件' },
]

const processOptions = [
  { value: 'S', label: 'S / CNC开粗' },
  { value: 'SS', label: 'SS / CNC精铣' },
  { value: 'M', label: 'M / 大水磨' },
  { value: 'JM', label: 'JM / 精磨' },
  { value: 'CM', label: 'CM / 粗磨' },
  { value: 'YM', label: 'YM / 小磨床' },
  { value: 'WZ', label: 'WZ / 中丝' },
  { value: 'WE', label: 'WE / 慢丝' },
  { value: 'EDM', label: 'EDM / 放电加工' },
  { value: 'Z', label: 'Z / 钻床' },
  { value: 'DG', label: 'DG / 攻牙' },
  { value: 'PTR', label: 'PTR / 普通热处理' },
  { value: 'ZKR', label: 'ZKR / 真空热处理' },
]

const processTemplateMap = {
  template: [
    { type: 'S', hours: 4 },
    { type: 'M', hours: 2 },
    { type: 'SS', hours: 6 },
    { type: 'Z', hours: 0.5 },
    { type: 'DG', hours: 0.3 },
  ],
  standard: [
    { type: 'S', hours: 2 },
    { type: 'PTR', hours: 48 },
    { type: 'JM', hours: 1.5 },
  ],
  formed: [
    { type: 'S', hours: 3 },
    { type: 'SS', hours: 8 },
    { type: 'EDM', hours: 5 },
    { type: 'YM', hours: 1.5 },
  ],
  sliding: [
    { type: 'S', hours: 3 },
    { type: 'SS', hours: 5 },
    { type: 'WZ', hours: 6 },
    { type: 'M', hours: 1.5 },
  ],
  default: [
    { type: 'S', hours: 3 },
    { type: 'SS', hours: 5 },
    { type: 'M', hours: 1.5 },
  ],
}

const processOptionMap = Object.fromEntries(processOptions.map((item) => [item.value, item]))
let processRouteRowSeed = 0

function nextProcessRouteRowId() {
  processRouteRowSeed += 1
  return `route-${processRouteRowSeed}`
}

function createProcessRouteRow(item = {}) {
  return {
    uid: item.uid || nextProcessRouteRowId(),
    type: String(item.type || 'S').trim().toUpperCase(),
    hours: Number(item.hours || 1),
    operation_name: String(item.operation_name || item.name || '').trim(),
    face_name: String(item.face_name || '').trim(),
  }
}

function buildProcessRoute(partType = 'default') {
  return (processTemplateMap[partType] || processTemplateMap.default).map((item) => createProcessRouteRow(item))
}

function buildSubmittedProcessRoute(routeRows = []) {
  return (routeRows || []).map((item, index) => ({
    type: String(item.type || '').trim().toUpperCase(),
    hours: Number(item.hours || 0),
    operation_name: String(item.operation_name || '').trim() || undefined,
    face_name: String(item.face_name || '').trim() || undefined,
    sequence: (index + 1) * 10,
  }))
}

const form = ref({
  project_code: '',
  mold_code: '',
  item: '',
  quantity: 1,
  due: null,
  priority: 2,
  reason: '',
  steel_material: '',
  classification: '',
  dimension_x: null,
  dimension_y: null,
  dimension_z: null,
  part_type: 'default',
  process_route: buildProcessRoute('default'),
})

async function loadData() {
  try {
    const res = await fetchUrgentOrders()
    urgentOrders.value = res.data.orders || []
    markSchedulingVersion()
  } catch (error) {
    console.warn('加载插单列表失败', error)
  }
}

const avgImpact = computed(() => {
  const evaluated = urgentOrders.value.filter((order) => order.impact_orders != null)
  return evaluated.length
    ? evaluated.reduce((sum, order) => sum + order.impact_orders, 0) / evaluated.length
    : 0
})

function formatDate(value) {
  return value ? dayjs(value).format('YYYY-MM-DD') : '-'
}

const urgentStatusLabels = {
  pending: '待评估',
  evaluated: '已评估',
  scheduled: '已排产',
  canceled: '已取消',
}

function urgentStatusLabel(status) {
  return urgentStatusLabels[status] || status
}

function urgentStatusColor(status) {
  return {
    pending: 'orange',
    evaluated: 'cyan',
    scheduled: 'green',
    canceled: 'default',
  }[status] || 'default'
}

const columns = [
  { title: '编号', dataIndex: 'id', key: 'id', width: 60 },
  { title: '项目号', dataIndex: 'project_code', key: 'project_code', width: 110 },
  { title: '模具号', dataIndex: 'mold_code', key: 'mold_code', width: 120 },
  { title: '物料', dataIndex: 'item', key: 'item', width: 160 },
  { title: '数量', dataIndex: 'quantity', key: 'quantity', width: 70 },
  { title: '交付日期', key: 'due', width: 110 },
  { title: '优先级', key: 'priority', width: 80 },
  { title: '状态', key: 'status', width: 90 },
  { title: '操作', key: 'action', width: 180, fixed: 'right' },
]

const moColumns = [
  { title: '工单号', dataIndex: 'reference', width: 100 },
  { title: '工序', dataIndex: 'operation', ellipsis: true },
  { title: '机台', dataIndex: 'machine', width: 90 },
]

const routeColumns = [
  { title: '顺序', key: 'sequence', width: 70 },
  { title: '类型', key: 'type', width: 140 },
  { title: '工序名称', dataIndex: 'operation_name', ellipsis: true },
  { title: '面位', dataIndex: 'face_name', width: 100 },
  { title: '工时(h)', key: 'hours', width: 100 },
]

function handlePartTypeChange(value) {
  form.value.part_type = value
  form.value.process_route = buildProcessRoute(value)
}

function processTypeLabel(processType) {
  return processOptionMap[String(processType || '').trim().toUpperCase()]?.label || processType || '-'
}

function addProcessRow(processType = 'S') {
  form.value.process_route = [
    ...(form.value.process_route || []),
    createProcessRouteRow({ type: processType, hours: 1 }),
  ]
}

function removeProcessRow(index) {
  const routeRows = [...(form.value.process_route || [])]
  if (index < 0 || index >= routeRows.length) return
  routeRows.splice(index, 1)
  form.value.process_route = routeRows
}

function moveProcessRow(index, offset) {
  const routeRows = [...(form.value.process_route || [])]
  const targetIndex = index + offset
  if (index < 0 || index >= routeRows.length || targetIndex < 0 || targetIndex >= routeRows.length) {
    return
  }
  const [row] = routeRows.splice(index, 1)
  routeRows.splice(targetIndex, 0, row)
  form.value.process_route = routeRows
}

function resetProcessRouteToTemplate() {
  form.value.process_route = buildProcessRoute(form.value.part_type || 'default')
}

function formatDimensionText(record) {
  const values = [record?.dimension_x, record?.dimension_y, record?.dimension_z]
    .filter((value) => value !== null && value !== undefined && value !== '')
    .map((value) => `${value}`)
  return values.length ? values.join(' x ') : '-'
}

function showAddModal() {
  form.value = {
    project_code: normalizeQueryValue(route.query.project) || '',
    mold_code: normalizeQueryValue(route.query.mold) || '',
    item: normalizeQueryValue(route.query.part) || '',
    quantity: 1,
    due: null,
    priority: 2,
    reason: '',
    steel_material: '',
    classification: '',
    dimension_x: null,
    dimension_y: null,
    dimension_z: null,
    part_type: 'default',
    process_route: buildProcessRoute('default'),
  }
  addVisible.value = true
}

async function handleAdd() {
  if (!form.value.item || !form.value.quantity || !form.value.reason) {
    message.warning('请填写必要信息')
    return
  }
  if (!(form.value.process_route || []).length) {
    message.warning('请至少选择一道工序')
    return
  }
  if ((form.value.process_route || []).some((item) => !item.type || Number(item.hours || 0) <= 0)) {
    message.warning('所选工序工时必须大于 0')
    return
  }

  saving.value = true
  try {
    const res = await scheduleUrgentOrder({
      project_code: form.value.project_code,
      mold_code: form.value.mold_code || form.value.project_code,
      item: form.value.item,
      quantity: form.value.quantity,
      due: form.value.due ? dayjs(form.value.due).format('YYYY-MM-DD') : '',
      priority: form.value.priority,
      reason: form.value.reason,
      steel_material: form.value.steel_material,
      classification: form.value.classification,
      dimension_x: form.value.dimension_x,
      dimension_y: form.value.dimension_y,
      dimension_z: form.value.dimension_z,
      part_type: form.value.part_type,
      process_route: buildSubmittedProcessRoute(form.value.process_route),
    })
    if (res.data.success) {
      ingestSchedulingLink(res.data?.link)
      message.success(`插单已创建并排产: ${res.data.message}`)
      addVisible.value = false
      await loadData()
      if (isModalOnly.value) {
        closeModalOnly()
      }
    } else {
      message.error(`创建失败: ${res.data.error || ''}`)
    }
  } catch (error) {
    message.error(`创建失败: ${error.response?.data?.error || error.message}`)
  } finally {
    saving.value = false
  }
}

async function showImpact(record) {
  currentEvalRecord = record
  try {
    const firstProcess = record.process_route?.[0]?.type || 'S'
    const res = await evaluateInsertionImpact({
      item: record.item || '',
      process_type: firstProcess,
      quantity: record.quantity || 1,
      priority: record.priority || 2,
      part_margin: 0.5,
      material_hardness: 50,
    })
    const data = res.data
    impactData.value = {
      severity: data.severity,
      summary: data.summary,
      affected_orders: data.affected_orders,
      delayed_orders: data.delayed_orders,
      max_delay_days: data.max_delay_days,
      load_change: data.load_change,
      suggestion: data.suggestion,
    }
  } catch {
    impactData.value = {
      severity: 'low',
      summary: '后端评估服务暂不可用，无法获取影响数据',
      affected_orders: 0,
      delayed_orders: 0,
      max_delay_days: 0,
      load_change: '-',
      suggestion: '请稍后重试或联系管理员',
    }
  }
  impactVisible.value = true
}

function confirmEvaluate() {
  if (currentEvalRecord) {
    currentEvalRecord.status = 'evaluated'
    currentEvalRecord.impact_orders = impactData.value?.affected_orders || 0
  }
  impactVisible.value = false
  message.success('评估完成')
}

async function handleSchedule(record) {
  try {
    const res = await scheduleUrgentOrder({
      project_code: record.project_code || '',
      mold_code: record.mold_code || '',
      item: record.item || '',
      quantity: record.quantity || 1,
      due: record.due || '',
      priority: record.priority || 2,
      reason: record.reason || '',
      steel_material: record.steel_material || '',
      classification: record.classification || '',
      dimension_x: record.dimension_x ?? null,
      dimension_y: record.dimension_y ?? null,
      dimension_z: record.dimension_z ?? null,
      part_type: record.part_type || 'default',
      process_route: buildSubmittedProcessRoute(record.process_route || buildProcessRoute(record.part_type || 'default')),
    })
    const data = res.data
    if (data.success) {
      ingestSchedulingLink(data?.link)
      record.status = 'scheduled'
      record.db_demand = data.demand
      record.db_item = data.item
      record.db_mos = data.manufacturing_orders
      message.success(`已排产: ${data.message}`)
      await loadData()
    } else {
      message.error(`排产失败: ${data.error || '未知错误'}`)
    }
  } catch {
    record.status = 'scheduled'
    message.warning('后端暂不可用，请稍后重试')
  }
}

function showDetail(record) {
  detailRecord.value = record
  detailVisible.value = true
}

function closeModalOnly() {
  if (typeof window !== 'undefined' && window.parent && window.parent !== window) {
    window.parent.postMessage({ type: 'agent.schedulingViewClose' }, '*')
  }
}
</script>

<style lang="scss" scoped>
.urgent-order-page {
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
}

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
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
  color: #141414;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stat-card {
  border-radius: 10px;
}

.process-route-tip {
  color: #8c8c8c;
  font-size: 12px;
}

.process-route-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

.process-route-list {
  display: grid;
  gap: 12px;
}

.process-route-card {
  border: 1px solid #f0f0f0;
  border-radius: 10px;
  background: #fafafa;
  padding: 12px;
}

.process-route-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.process-route-index {
  font-size: 12px;
  color: #8c8c8c;
}

.process-route-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 12px;
}

.dimension-editor {
  display: flex;
  align-items: center;
  gap: 12px;
}

.modal-only-form-container {
  min-height: 100%;
  padding: 12px;
  background: transparent;
  box-sizing: border-box;
}

.urgent-chat-card {
  display: flex;
  flex-direction: column;
  max-height: calc(100vh - 28px);
  overflow: hidden;
  border: 1px solid #d7e2ef;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 18px 42px rgba(20, 42, 72, 0.12);
}

.urgent-chat-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 16px 10px;
  border-bottom: 1px solid #edf1f5;
  background: #fff;
}

.urgent-chat-card__head h2 {
  margin: 0;
  color: #102033;
  font-size: 15px;
  font-weight: 700;
  line-height: 1.4;
}

.urgent-chat-card__head p {
  margin: 4px 0 0;
  color: #607189;
  font-size: 12px;
  line-height: 1.5;
}

.urgent-chat-form {
  flex: 1;
  min-height: 0;
  padding: 12px 16px 4px;
  overflow: auto;
  background: #fff;
}

.urgent-chat-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 14px;
}

.urgent-chat-form :deep(.ant-form-item) {
  margin-bottom: 10px;
}

.urgent-chat-form :deep(.ant-form-item-label) {
  padding-bottom: 3px;
}

.urgent-chat-form :deep(.ant-form-item-label > label) {
  height: auto;
  color: #66758a;
  font-size: 12px;
}

.urgent-chat-form :deep(.ant-input),
.urgent-chat-form :deep(.ant-input-number),
.urgent-chat-form :deep(.ant-picker),
.urgent-chat-form :deep(.ant-select-selector) {
  min-height: 31px;
  border-color: #d8e1ec !important;
  border-radius: 7px !important;
  background: #fff !important;
}

.dimension-editor--chat > * {
  flex: 1;
  width: auto !important;
}

.urgent-process-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  color: #7a8798;
  font-size: 12px;
}

.process-route-list--chat {
  gap: 8px;
}

.process-route-card--chat {
  border-color: #d9e4ef;
  border-radius: 8px;
  background: #fff;
  padding: 10px;
}

.urgent-chat-card__footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 10px 16px 14px;
  border-top: 1px solid #edf1f5;
  background: #fff;
}

.urgent-chat-card__footer :deep(.ant-btn-primary) {
  border-color: #2f6f64;
  background: #2f6f64;
  box-shadow: none;
}

@media (max-width: 768px) {
  .urgent-chat-grid {
    grid-template-columns: 1fr;
  }

  .process-route-grid {
    grid-template-columns: 1fr;
  }

  .dimension-editor {
    flex-direction: column;
  }
}
</style>


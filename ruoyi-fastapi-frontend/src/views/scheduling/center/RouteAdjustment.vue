<template>
  <div class="route-adjust-page" :class="{ 'route-adjust-page--agent-modal': isAgentModalOnly }">
    <a-card :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <div>
            <h2 class="page-title">工艺路线调整</h2>
            <div class="page-subtitle">V1 方案按现有表结构实现，当前按 `work_id = item_id` 组织路线实例。</div>
          </div>
          <a-space :size="8" wrap>
            <a-tag color="blue">V1</a-tag>
            <a-tag color="geekblue">工单 {{ pagination.total }}</a-tag>
            <a-tag :color="needsInit ? 'orange' : 'green'">{{ needsInit ? '待初始化' : '可调整' }}</a-tag>
          </a-space>
        </div>

        <div class="toolbar-right">
          <a-input-search
            v-model:value="query"
            allow-clear
            placeholder="搜索工单 / 模号 / 订单 / 零件"
            style="width: 260px"
            @search="handleSearch"
          />
          <a-button :loading="initLoading" @click="handleInitialize">初始化路线</a-button>
          <a-button :loading="detailLoading" :disabled="!selectedWorkId" @click="refreshCurrent">
            刷新当前
          </a-button>
          <a-button :loading="listLoading" @click="loadWorkOrders()">
            <template #icon><ReloadOutlined /></template>
          </a-button>
        </div>
      </div>
    </a-card>

    <div class="content-grid">
      <a-card :bordered="false" class="list-card" title="工单列表">
        <template #extra>
          <span class="card-extra">当前页 {{ workOrders.length }} 条</span>
        </template>

        <a-empty v-if="needsInit" description="还没有可用的工艺路线镜像数据">
          <a-button type="primary" :loading="initLoading" @click="handleInitialize">初始化路线数据</a-button>
        </a-empty>

        <template v-else>
          <div v-if="workOrders.length" class="order-list">
            <button
              v-for="row in workOrders"
              :key="row.work_id"
              type="button"
              class="order-item"
              :class="{ active: row.work_id === selectedWorkId }"
              @click="selectWorkOrder(row.work_id)"
            >
              <div class="order-item__header">
                <span class="order-item__title">{{ row.work_id }}</span>
                <a-space :size="6" wrap>
                  <a-tag color="blue">{{ row.step_count || 0 }} 道</a-tag>
                  <a-tag :color="Number(row.history_count || 0) ? 'gold' : 'default'">
                    历史 {{ row.history_count || 0 }}
                  </a-tag>
                </a-space>
              </div>
              <div class="order-item__meta">订单：{{ row.order_id || '-' }}</div>
              <div class="order-item__meta">模号：{{ row.mold_code || '-' }}</div>
              <div class="order-item__meta">零件：{{ row.product_id || '-' }}</div>
              <div class="order-item__meta order-item__meta--subtle">
                最近调整：{{ row.latest_modify_time ? formatDateTime(row.latest_modify_time) : '暂无' }}
              </div>
              <div class="order-item__footer">
                <span>交期 {{ formatDate(row.required_delivery_date) }}</span>
                <span>数量 {{ formatQty(row.quantity) }}</span>
              </div>
            </button>
          </div>

          <a-empty v-else description="没有匹配到工单" />

          <div class="list-pagination">
            <a-pagination
              :current="pagination.page"
              :page-size="pagination.pageSize"
              :total="pagination.total"
              :show-size-changer="true"
              :page-size-options="pageSizeOptions"
              size="small"
              :show-total="showTotal"
              @change="handlePageChange"
              @showSizeChange="handlePageSizeChange"
            />
          </div>
        </template>
      </a-card>

      <div class="detail-column">
        <a-spin :spinning="detailLoading || previewLoading || applyLoading" class="detail-spin">
          <div class="detail-panel">
            <a-empty
              v-if="!selectedWorkId && !needsInit"
              class="detail-empty"
              description="请选择左侧工单查看并调整工艺路线"
            />

            <template v-else-if="detail">
              <a-card :bordered="false" class="summary-card">
              <div class="summary-header">
                <div>
                  <div class="summary-title">{{ detail.work_order?.work_id || selectedWorkId }}</div>
                  <div class="summary-subtitle">
                    {{ detail.item?.description || detail.item?.name || detail.work_order?.product_id || '-' }}
                  </div>
                </div>
                <a-space :size="8" wrap>
                  <a-tag color="blue">当前 {{ detail.steps?.length || 0 }} 道工序</a-tag>
                  <a-tag color="purple">备选工艺 {{ availableProcessOptions.length }}</a-tag>
                  <a-tag :color="preview ? 'orange' : 'default'">{{ preview ? '已有预览' : '未预览' }}</a-tag>
                </a-space>
              </div>

              <a-descriptions :column="4" size="small" bordered>
                <a-descriptions-item label="订单">{{ detail.work_order?.order_id || '-' }}</a-descriptions-item>
                <a-descriptions-item label="模号">{{ detail.work_order?.sub_project_id || '-' }}</a-descriptions-item>
                <a-descriptions-item label="零件">{{ detail.work_order?.product_id || '-' }}</a-descriptions-item>
                <a-descriptions-item label="数量">{{ formatQty(detail.work_order?.quantity) }}</a-descriptions-item>
                <a-descriptions-item label="计划开工">{{ formatDateTime(detail.work_order?.planned_start_time) }}</a-descriptions-item>
                <a-descriptions-item label="计划完工">{{ formatDateTime(detail.work_order?.planned_end_time) }}</a-descriptions-item>
                <a-descriptions-item label="要求交期">{{ formatDate(detail.work_order?.required_delivery_date) }}</a-descriptions-item>
                <a-descriptions-item label="优先级">{{ detail.work_order?.priority ?? '-' }}</a-descriptions-item>
                <a-descriptions-item label="精度等级">{{ detail.item?.precision_grade || '-' }}</a-descriptions-item>
                <a-descriptions-item label="材料硬度">{{ detail.item?.material_hardness ?? '-' }}</a-descriptions-item>
                <a-descriptions-item label="加工余量">{{ detail.item?.machining_allowance ?? '-' }}</a-descriptions-item>
                <a-descriptions-item label="工艺模板">{{ detail.item?.process_id || '-' }}</a-descriptions-item>
              </a-descriptions>
            </a-card>

            <a-card :bordered="false" class="steps-card" title="当前工艺路线">
              <template #extra>
                <a-space :size="8" wrap>
                  <a-tag color="processing">在制 {{ inProgressCount }}</a-tag>
                  <a-tag color="success">已完 {{ completedCount }}</a-tag>
                </a-space>
              </template>

              <a-table
                :columns="stepColumns"
                :data-source="detail.steps || []"
                :pagination="false"
                size="small"
                row-key="operation_id"
                :scroll="{ x: 1180 }"
              >
                <template #bodyCell="{ column, record }">
                  <template v-if="column.key === 'process_label'">
                    <div class="primary-cell">
                      <div>{{ record.process_label || record.display_name || '-' }}</div>
                      <div class="cell-sub">{{ record.process_type || '-' }}</div>
                    </div>
                  </template>

                  <template v-else-if="column.key === 'duration_hours'">
                    {{ formatHours(record.duration_hours) }}
                  </template>

                  <template v-else-if="column.key === 'machine_list'">
                    <span>{{ formatMachineList(record.candidate_machine_ids) }}</span>
                  </template>

                  <template v-else-if="column.key === 'status'">
                    <a-space :size="4" wrap>
                      <a-tag :color="stepStatusBusinessColor(record)">{{ stepStatusBusinessLabel(record) }}</a-tag>
                      <a-tag v-if="record.is_locked" color="red">锁定</a-tag>
                    </a-space>
                  </template>

                  <template v-else-if="column.key === 'planned_window'">
                    <div class="primary-cell">
                      <div>{{ formatDateTime(record.planned_start) }}</div>
                      <div class="cell-sub">{{ formatDateTime(record.planned_end) }}</div>
                    </div>
                  </template>
                </template>
              </a-table>
            </a-card>

            <div class="editor-grid">
              <a-card :bordered="false" class="form-card" title="调整动作">
                <a-alert
                  type="info"
                  show-icon
                  :message="actionHint"
                  class="hint-alert"
                />

                <a-form layout="vertical" class="adjust-form">
                  <a-form-item label="调整类型">
                    <a-select v-model:value="actionForm.action" @change="handleActionTypeChange">
                      <a-select-option value="replace">替换工序工艺</a-select-option>
                      <a-select-option value="insert">插入新工序</a-select-option>
                      <a-select-option value="delete">删除工序</a-select-option>
                      <a-select-option value="move">调整工序顺序</a-select-option>
                    </a-select>
                  </a-form-item>

                  <a-form-item
                    v-if="requiresOperation"
                    label="当前工序"
                  >
                    <a-select
                      v-model:value="actionForm.operation_id"
                      show-search
                      :options="stepSelectOptions"
                      :filter-option="filterSelectOption"
                      placeholder="请选择要调整的工序"
                    />
                  </a-form-item>

                  <a-form-item
                    v-if="requiresProcessType"
                    label="目标工艺"
                  >
                    <a-select
                      v-model:value="actionForm.new_process_type"
                      show-search
                      :options="availableProcessOptions"
                      :filter-option="filterSelectOption"
                      placeholder="请选择新的工艺类型"
                    />
                  </a-form-item>

                  <a-form-item
                    v-if="requiresTargetIndex"
                    label="目标序号"
                    extra="按 1 开始计数。插入和移动都会按这个序号重新排序。"
                  >
                    <a-input-number
                      v-model:value="actionForm.target_index"
                      :min="1"
                      :max="maxTargetIndex"
                      style="width: 100%"
                    />
                  </a-form-item>

                  <a-form-item label="调整原因">
                    <a-textarea
                      v-model:value="actionForm.reason"
                      :rows="3"
                      placeholder="例如：交期压缩、设备不可用、工艺切换试验"
                    />
                  </a-form-item>

                  <a-form-item label="调整人">
                    <a-input
                      v-model:value="actionForm.requested_by"
                      :placeholder="requestedByPlaceholder"
                      disabled
                    />
                  </a-form-item>

                  <div class="form-actions">
                    <a-button type="primary" :loading="previewLoading" @click="handlePreview">
                      先预览
                    </a-button>
                    <a-button
                      danger
                      :loading="applyLoading"
                      :disabled="!selectedWorkId"
                      @click="handleApply"
                    >
                      应用调整
                    </a-button>
                    <a-button @click="resetActionForm">重置表单</a-button>
                  </div>
                </a-form>
              </a-card>

              <a-card :bordered="false" class="preview-card" title="预览结果">
                <a-empty
                  v-if="!preview"
                  description="先执行一次预览，确认影响后再应用"
                />

                <template v-else>
                  <a-alert
                    v-if="preview.errors?.length"
                    type="error"
                    show-icon
                    class="preview-alert"
                    :message="preview.errors.map((item) => item.message).join('；')"
                  />

                  <div class="preview-metrics">
                    <div class="metric-box">
                      <div class="metric-label">调整前总工时</div>
                      <div class="metric-value">{{ formatHours(preview.original_total_hours) }}</div>
                    </div>
                    <div class="metric-box">
                      <div class="metric-label">预览后总工时</div>
                      <div class="metric-value">{{ formatHours(preview.preview_total_hours) }}</div>
                    </div>
                    <div class="metric-box" :class="{ danger: Number(preview.hours_diff) > 0 }">
                      <div class="metric-label">工时变化</div>
                      <div class="metric-value">{{ formatSignedHours(preview.hours_diff) }}</div>
                    </div>
                  </div>

                  <a-table
                    :columns="effectColumns"
                    :data-source="preview.effects || []"
                    :pagination="false"
                    size="small"
                    class="preview-table"
                    :row-key="effectRowKey"
                  >
                    <template #bodyCell="{ column, record }">
                      <template v-if="column.key === 'action'">
                        <a-tag color="blue">{{ actionLabel(record.action) }}</a-tag>
                      </template>
                      <template v-else-if="column.key === 'hours_diff'">
                        {{ formatSignedHours(record.hours_diff) }}
                      </template>
                      <template v-else-if="column.key === 'machine_changed'">
                        <a-tag :color="record.machine_changed ? 'orange' : 'default'">
                          {{ record.machine_changed ? '是' : '否' }}
                        </a-tag>
                      </template>
                    </template>
                  </a-table>

                  <div class="preview-subtitle">预览后的工艺顺序</div>
                  <a-table
                    :columns="previewStepColumns"
                    :data-source="preview.route_steps || []"
                    :pagination="false"
                    size="small"
                    row-key="operation_id"
                    :scroll="{ x: 900 }"
                  >
                    <template #bodyCell="{ column, record }">
                      <template v-if="column.key === 'process_label'">
                        <div class="primary-cell">
                          <div>{{ record.process_label || record.display_name || '-' }}</div>
                          <div class="cell-sub">{{ record.process_type || '-' }}</div>
                        </div>
                      </template>

                      <template v-else-if="column.key === 'duration_hours'">
                        {{ formatHours(record.duration_hours) }}
                      </template>

                      <template v-else-if="column.key === 'machine_list'">
                        {{ formatMachineList(record.candidate_machine_ids) }}
                      </template>

                      <template v-else-if="column.key === 'status'">
                        <a-tag :color="stepStatusBusinessColor(record)">{{ stepStatusBusinessLabel(record) }}</a-tag>
                      </template>
                    </template>
                  </a-table>
                </template>
              </a-card>
            </div>

            <a-card :bordered="false" class="history-card" title="当前工单调整历史">
              <template #extra>
                <a-tag :color="selectedHistoryCount ? 'gold' : 'default'">
                  历史 {{ selectedHistoryCount }}
                </a-tag>
                <a-button
                  danger
                  size="small"
                  :disabled="!selectedWorkId || !historyRows.length"
                  :loading="historyClearing"
                  @click="handleClearHistory"
                >
                  清空历史
                </a-button>
              </template>
              <a-table
                :columns="historyColumns"
                :data-source="historyRows"
                :loading="historyLoading"
                :locale="historyTableLocale"
                :pagination="{ pageSize: 10, showSizeChanger: false }"
                size="small"
                row-key="log_id"
                :scroll="{ x: 1100 }"
              >
                <template #bodyCell="{ column, record }">
                  <template v-if="column.key === 'modify_time'">
                    {{ formatDateTime(record.modify_time) }}
                  </template>

                  <template v-else-if="column.key === 'modify_type'">
                    <a-space :size="4" wrap>
                      <a-tag color="purple">{{ modifyTypeLabel(record.modify_type) }}</a-tag>
                      <a-tag v-if="isHistoryRowUndone(record)" color="default">已撤销</a-tag>
                    </a-space>
                  </template>

                  <template v-else-if="column.key === 'change'">
                    <div class="primary-cell">
                      <div>{{ emptyAsDash(record.old_value) }} -> {{ emptyAsDash(record.new_value) }}</div>
                      <div class="cell-sub">{{ emptyAsDash(record.field_name) }}</div>
                    </div>
                  </template>

                  <template v-else-if="column.key === 'action'">
                    <a-space :size="4">
                      <a-button
                        type="link"
                        size="small"
                        :disabled="isHistoryRowUndone(record)"
                        :loading="historyUndoingLogId === record.log_id"
                        @click="handleUndoHistoryRow(record)"
                      >
                        {{ isHistoryRowUndone(record) ? '已撤销' : '撤销' }}
                      </a-button>
                      <a-button
                        type="link"
                        danger
                        size="small"
                        :loading="historyDeletingLogId === record.log_id"
                        @click="handleDeleteHistoryRow(record)"
                      >
                        删除
                      </a-button>
                    </a-space>
                  </template>
                </template>
              </a-table>
            </a-card>
            </template>
          </div>
        </a-spin>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { message, Modal } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  applyRouteAdjustment,
  deleteRouteAdjustmentHistory,
  fetchRouteAdjustmentDetail,
  fetchRouteAdjustmentHistory,
  fetchRouteAdjustmentWorkOrders,
  initializeRouteAdjustment,
  previewRouteAdjustment,
  undoRouteAdjustmentHistory,
} from '@/api/scheduling/routeAdjustment'
import { formatBackendDateTime } from '@/utils/backendDateTime'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { getCurrentUsername } from '@/utils/schedulingAppPaths'

const pageSizeOptions = ['10', '20', '50']

const listLoading = ref(false)
const initLoading = ref(false)
const detailLoading = ref(false)
const historyLoading = ref(false)
const previewLoading = ref(false)
const applyLoading = ref(false)
const historyClearing = ref(false)
const historyUndoingLogId = ref(null)
const historyDeletingLogId = ref(null)
const route = useRoute()
const router = useRouter()

function resolveRequestedByDefault() {
  return getCurrentUsername('')
}

function normalizeRequestedBy(value) {
  return String(value || '').trim()
}

const requestedByDefault = ref(resolveRequestedByDefault())
const requestedByPlaceholder = computed(() =>
  requestedByDefault.value
    ? `默认记录为 ${requestedByDefault.value}`
    : '请输入调整人'
)

const query = ref('')
const needsInit = ref(false)
const workOrders = ref([])
const selectedWorkId = ref('')
const detail = ref(null)
const historyRows = ref([])
const preview = ref(null)
const requestedWorkId = computed(() => normalizeQueryValue(route.query.work_id) || '')
const requestedOrderId = computed(() => normalizeQueryValue(route.query.order) || '')
const isAgentModalOnly = computed(() => normalizeQueryValue(route.query.fromAgent) === '1' && normalizeQueryValue(route.query.modal_only) === '1')
const effectiveListQuery = computed(() => query.value || '')

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0,
})

const actionForm = reactive({
  action: 'replace',
  operation_id: undefined,
  new_process_type: undefined,
  target_index: 1,
  reason: '',
  requested_by: requestedByDefault.value,
})

const stepColumns = [
  { title: '序号', dataIndex: 'sequence', key: 'sequence', width: 70 },
  { title: '工艺', key: 'process_label', width: 180 },
  { title: '工序编码', dataIndex: 'operation_id', key: 'operation_id', width: 230 },
  { title: '工时(h)', key: 'duration_hours', width: 100 },
  { title: '候选设备', key: 'machine_list', width: 220 },
  { title: '状态', key: 'status', width: 120 },
  { title: '计划窗口', key: 'planned_window', width: 220 },
]

const previewStepColumns = [
  { title: '序号', dataIndex: 'sequence', key: 'sequence', width: 70 },
  { title: '工艺', key: 'process_label', width: 180 },
  { title: '工序编码', dataIndex: 'operation_id', key: 'operation_id', width: 240 },
  { title: '工时(h)', key: 'duration_hours', width: 100 },
  { title: '候选设备', key: 'machine_list', width: 240 },
  { title: '状态', key: 'status', width: 110 },
]

const effectColumns = [
  { title: '动作', key: 'action', width: 100 },
  { title: '工序编码', dataIndex: 'operation_id', key: 'operation_id', width: 240 },
  { title: '原工艺', dataIndex: 'old_process_type', key: 'old_process_type', width: 100 },
  { title: '新工艺', dataIndex: 'new_process_type', key: 'new_process_type', width: 100 },
  { title: '工时变化(h)', key: 'hours_diff', width: 110 },
  { title: '设备变化', key: 'machine_changed', width: 100 },
]

const historyColumns = [
  { title: '操作', key: 'action', width: 100, fixed: 'right' },
  { title: '时间', key: 'modify_time', width: 170 },
  { title: '动作类型', key: 'modify_type', width: 120 },
  { title: '工序编码', dataIndex: 'operation_id', key: 'operation_id', width: 240 },
  { title: '变更内容', key: 'change', width: 260 },
  { title: '调整原因', dataIndex: 'modify_reason', key: 'modify_reason', width: 220, ellipsis: true },
  { title: '调整人', dataIndex: 'modified_by', key: 'modified_by', width: 120 },
]

function formatStepOptionLabel(step) {
  const processLabel = step.process_label || step.display_name || step.operation_id || '-'
  const processTypeSuffix = step.process_type ? `（${step.process_type}）` : ''
  const statusSuffix = step.completed ? ' [已完成]' : step.started ? ' [在制]' : ''
  return `${step.sequence}. ${processLabel}${processTypeSuffix}${statusSuffix}`
}

function formatStepOptionDisplayLabel(step) {
  const processLabel = step.process_label || step.display_name || step.operation_id || '-'
  const processTypeSuffix = step.process_type ? ` (${step.process_type})` : ''
  const statusText = stepStatusBusinessLabel(step)
  const statusSuffix = statusText && statusText !== '-' ? ` [${statusText}]` : ''
  return `${step.sequence}. ${processLabel}${processTypeSuffix}${statusSuffix}`
}

const stepSelectOptions = computed(() =>
  (detail.value?.steps || []).map((step) => ({
    value: step.operation_id,
    label: formatStepOptionDisplayLabel(step),
    searchText: [
      step.sequence,
      step.process_label,
      step.display_name,
      step.process_type,
      step.operation_id,
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase(),
  }))
)

const availableProcessOptions = computed(() =>
  (detail.value?.available_processes || []).map((item) => ({
    value: item.value,
    label: `${item.value} - ${item.label}`,
  }))
)

const selectedWorkRow = computed(() =>
  workOrders.value.find((row) => row.work_id === selectedWorkId.value) || null
)

const selectedOrderId = computed(() =>
  (requestedWorkId.value === selectedWorkId.value ? requestedOrderId.value : '') ||
  normalizeQueryValue(detail.value?.work_order?.order_id) ||
  normalizeQueryValue(selectedWorkRow.value?.order_id) ||
  ''
)

function findExactWorkOrder(value) {
  const keyword = normalizeQueryValue(value)?.trim().toLowerCase()
  if (!keyword) return null
  return (
    workOrders.value.find((row) =>
      [row.work_id, row.product_id, row.order_id, row.mold_code]
        .map((item) => String(item || '').trim().toLowerCase())
        .includes(keyword)
    ) || null
  )
}

const selectedHistoryCount = computed(() =>
  Number(selectedWorkId.value ? historyRows.value.length || 0 : selectedWorkRow.value?.history_count || 0)
)

const historyTableLocale = computed(() => ({
  emptyText: selectedWorkId.value ? '当前工单暂无调整历史' : '请选择工单查看历史',
}))

const requiresOperation = computed(() => ['replace', 'delete', 'move'].includes(actionForm.action))
const requiresProcessType = computed(() => ['replace', 'insert'].includes(actionForm.action))
const requiresTargetIndex = computed(() => ['insert', 'move'].includes(actionForm.action))

const maxTargetIndex = computed(() => {
  const count = detail.value?.steps?.length || 0
  return actionForm.action === 'insert' ? Math.max(count + 1, 1) : Math.max(count, 1)
})

const inProgressCount = computed(
  () =>
    (detail.value?.steps || []).filter((step) =>
      ['running', 'paused', 'scheduled', 'approved'].includes(stepStatusKey(step))
    ).length
)

const completedCount = computed(
  () => (detail.value?.steps || []).filter((step) => ['completed', 'closed'].includes(stepStatusKey(step))).length
)

const stepStatusLabels = {
  pending: '待排产',
  proposed: '待排产',
  approved: '待确认',
  scheduled: '已排未开工',
  confirmed: '执行中',
  running: '执行中',
  paused: '已暂停',
  outsourced: '已外协',
  sendback: '已退回',
  canceled: '已取消',
  completed: '已完成',
  closed: '已关闭',
}

const stepStatusColors = {
  pending: 'default',
  proposed: 'default',
  approved: 'cyan',
  scheduled: 'blue',
  confirmed: 'blue',
  running: 'processing',
  paused: 'warning',
  outsourced: 'orange',
  sendback: 'gold',
  canceled: 'red',
  completed: 'success',
  closed: 'default',
}

const actionHint = computed(() => {
  switch (actionForm.action) {
    case 'replace':
      return '替换当前工序的工艺类型，不改工序编码，系统会重新预测工时和设备能力。'
    case 'insert':
      return '插入一条新工序，目标序号按 1 开始计数；默认会在该位置重新排列后续顺序。'
    case 'delete':
      return '删除所选工序，同时清理该工序对应的工艺路线边、资源和排程记录。'
    case 'move':
      return '只调整工序顺序，不替换工艺类型；目标序号会触发整条路线重新排序。'
    default:
      return ''
  }
})

watch(
  () => [
    actionForm.action,
    actionForm.operation_id,
    actionForm.new_process_type,
    actionForm.target_index,
    actionForm.reason,
    actionForm.requested_by,
  ],
  () => {
    preview.value = null
  }
)

function emptyAsDash(value) {
  return value == null || value === '' ? '-' : value
}

function isHistoryRowUndone(record) {
  return Boolean(record?.undone_at)
}

function showTotal(total) {
  return `共 ${total} 条`
}

function effectRowKey(record, index) {
  return `${record.action || 'effect'}-${record.operation_id || 'unknown'}-${index}`
}

function actionLabel(action) {
  return {
    replace: '替换',
    insert: '插入',
    delete: '删除',
    move: '移动',
  }[action] || action || '-'
}

function modifyTypeLabel(type) {
  return {
    process_change: '工艺替换',
    route_insert: '工序插入',
    route_delete: '工序删除',
    route_move: '顺序调整',
  }[type] || type || '-'
}

function stepStatusKey(step) {
  const businessStatus = String(step?.business_status || '').trim().toLowerCase()
  if (businessStatus) return businessStatus
  if (step?.completed) return 'completed'
  if (step?.started) return 'running'
  return 'pending'
}

function resolveStepStatusLabel(step) {
  const status = stepStatusKey(step)
  return stepStatusLabels[status] || status || '-'
}

function resolveStepStatusColor(step) {
  return stepStatusColors[stepStatusKey(step)] || 'default'
}

function stepStatusLabel(step) {
  if (step.completed) return '已完成'
  if (step.started) return '在制'
  return '待开始'
}

function stepStatusColor(step) {
  if (step.completed) return 'success'
  if (step.started) return 'processing'
  return 'default'
}

function stepStatusBusinessLabel(step) {
  return resolveStepStatusLabel(step)
}

function stepStatusBusinessColor(step) {
  return resolveStepStatusColor(step)
}

function formatDate(value) {
  return value ? dayjs(value).format('YYYY-MM-DD') : '-'
}

function formatDateTime(value) {
  return formatBackendDateTime(value, { withSeconds: false })
}

function formatQty(value) {
  const numberValue = Number(value)
  if (!Number.isFinite(numberValue)) return '-'
  return Number.isInteger(numberValue) ? `${numberValue}` : numberValue.toFixed(2)
}

function formatHours(value) {
  const numberValue = Number(value)
  if (!Number.isFinite(numberValue)) return '-'
  return `${numberValue.toFixed(2)}`
}

function formatSignedHours(value) {
  const numberValue = Number(value)
  if (!Number.isFinite(numberValue)) return '-'
  const prefix = numberValue > 0 ? '+' : ''
  return `${prefix}${numberValue.toFixed(2)}`
}

function formatMachineList(machineIds) {
  if (!Array.isArray(machineIds) || !machineIds.length) return '-'
  return machineIds.join('、')
}

function filterSelectOption(input, option) {
  const keyword = String(input || '').toLowerCase()
  const searchText = String(option?.searchText || option?.label || '').toLowerCase()
  return searchText.includes(keyword)
}

function defaultOperationId() {
  return detail.value?.steps?.[0]?.operation_id
}

function defaultProcessType() {
  const options = availableProcessOptions.value
  if (!options.length) return undefined

  const currentType =
    (detail.value?.steps || []).find((step) => step.operation_id === actionForm.operation_id)?.process_type

  return options.find((item) => item.value !== currentType)?.value || options[0].value
}

function normalizePreview(data) {
  return {
    ...data,
    effects: data?.effects || [],
    errors: data?.errors || [],
    route_steps: data?.route_steps || [],
  }
}

function getErrorMessage(error) {
  return error?.response?.data?.error || error?.message || '请求失败'
}

function syncHistoryRows(rows) {
  historyRows.value = Array.isArray(rows) ? rows : []
  if (detail.value) {
    detail.value = {
      ...detail.value,
      history: historyRows.value,
    }
  }
}

function handleActionTypeChange() {
  if (requiresOperation.value) {
    actionForm.operation_id = defaultOperationId()
  } else {
    actionForm.operation_id = undefined
  }

  if (requiresProcessType.value) {
    actionForm.new_process_type = defaultProcessType()
  } else {
    actionForm.new_process_type = undefined
  }

  if (actionForm.action === 'insert') {
    actionForm.target_index = (detail.value?.steps?.length || 0) + 1
  } else if (actionForm.action === 'move') {
    actionForm.target_index = 1
  } else {
    actionForm.target_index = null
  }
}

function resetActionForm() {
  const requestedBy = normalizeRequestedBy(actionForm.requested_by) || requestedByDefault.value
  actionForm.action = 'replace'
  actionForm.reason = ''
  actionForm.requested_by = requestedBy
  actionForm.operation_id = defaultOperationId()
  actionForm.new_process_type = defaultProcessType()
  actionForm.target_index = (detail.value?.steps?.length || 0) + 1
  preview.value = null
}

function buildActionPayload({ requireReason = false } = {}) {
  if (!selectedWorkId.value) {
    throw new Error('请先选择工单')
  }

  const requestedBy = normalizeRequestedBy(actionForm.requested_by) || requestedByDefault.value
  const reason = (actionForm.reason || '').trim()

  if (requireReason && !reason) {
    throw new Error('应用调整前请填写调整原因')
  }

  if (requiresOperation.value && !actionForm.operation_id) {
    throw new Error('请选择当前工序')
  }

  if (requiresProcessType.value && !actionForm.new_process_type) {
    throw new Error('请选择目标工艺')
  }

  if (requiresTargetIndex.value) {
    const targetIndex = Number(actionForm.target_index)
    if (!Number.isInteger(targetIndex) || targetIndex < 1) {
      throw new Error('目标序号必须是大于等于 1 的整数')
    }
  }

  const payload = {
    action: actionForm.action,
    reason,
  }

  if (selectedOrderId.value) {
    payload.order_id = selectedOrderId.value
  }

  if (requiresOperation.value) {
    payload.operation_id = actionForm.operation_id
  }

  if (requiresProcessType.value) {
    payload.new_process_type = actionForm.new_process_type
  }

  if (requiresTargetIndex.value) {
    payload.target_index = Number(actionForm.target_index)
  }

  return payload
}

async function loadHistory(workId) {
  if (!workId) {
    syncHistoryRows([])
    return
  }

  historyLoading.value = true
  try {
    const { data } = await fetchRouteAdjustmentHistory({ work_id: workId })
    if (workId !== selectedWorkId.value) {
      return
    }
    syncHistoryRows(data?.rows || [])
  } catch (error) {
    if (workId !== selectedWorkId.value) {
      return
    }
    syncHistoryRows(detail.value?.history || [])
    message.warning(`历史记录刷新失败：${getErrorMessage(error)}`)
  } finally {
    if (workId === selectedWorkId.value) {
      historyLoading.value = false
    }
  }
}

async function loadRouteDetail(workId, orderId = selectedOrderId.value) {
  if (!workId) {
    detail.value = null
    syncHistoryRows([])
    return
  }

  detailLoading.value = true
  try {
    const { data } = await fetchRouteAdjustmentDetail({
      work_id: workId,
      order_id: orderId || undefined,
    })
    detail.value = data
    syncHistoryRows(data?.history || [])
    resetActionForm()
    loadHistory(workId)
  } catch (error) {
    detail.value = null
    syncHistoryRows([])
    message.error(`加载工艺路线失败：${getErrorMessage(error)}`)
  } finally {
    detailLoading.value = false
  }
}

async function selectWorkOrder(workId, { syncRoute = true } = {}) {
  if (!workId) return
  selectedWorkId.value = workId
  preview.value = null
  const row = workOrders.value.find((item) => item.work_id === workId)
  const nextOrderId =
    (requestedWorkId.value === workId ? requestedOrderId.value : '') ||
    normalizeQueryValue(row?.order_id)
  await loadRouteDetail(workId, nextOrderId)
  if (syncRoute) {
    await replaceRouteQuery(router, route, {
      work_id: workId,
      order: nextOrderId || undefined,
    })
  }
}

async function loadWorkOrders({ keepSelection = true } = {}) {
  listLoading.value = true
  try {
    const { data } = await fetchRouteAdjustmentWorkOrders({
      page: pagination.page,
      page_size: pagination.pageSize,
      q: effectiveListQuery.value || undefined,
    })

    workOrders.value = data?.rows || []
    pagination.total = Number(data?.total || 0)
    needsInit.value = Boolean(data?.needs_init)

    if (needsInit.value) {
      selectedWorkId.value = ''
      detail.value = null
      syncHistoryRows([])
      preview.value = null
      return
    }

    const hasSelected = workOrders.value.some((row) => row.work_id === selectedWorkId.value)
    const hasRequested = requestedWorkId.value && workOrders.value.some((row) => row.work_id === requestedWorkId.value)
    const exactQueryMatch = findExactWorkOrder(normalizeQueryValue(route.query.q) || requestedWorkId.value || query.value)
    const nextWorkId =
      hasRequested
        ? requestedWorkId.value
        : exactQueryMatch?.work_id ||
          (keepSelection && hasSelected
            ? selectedWorkId.value
            : isAgentModalOnly.value
              ? ''
              : workOrders.value[0]?.work_id || '')

    if (nextWorkId && nextWorkId !== selectedWorkId.value) {
      await selectWorkOrder(nextWorkId, { syncRoute: false })
    } else if (nextWorkId && !detail.value) {
      await loadRouteDetail(nextWorkId)
    } else if (!nextWorkId) {
      selectedWorkId.value = ''
      detail.value = null
      syncHistoryRows([])
      preview.value = null
    }
  } catch (error) {
    message.error(`加载工单列表失败：${getErrorMessage(error)}`)
  } finally {
    listLoading.value = false
  }
}

async function handleInitialize() {
  initLoading.value = true
  try {
    const { data } = await initializeRouteAdjustment({
      batch_size: 200,
    })
    const initMessage =
      data?.message ||
      `初始化完成：工单 ${data.work_order_count || 0} 条，步骤 ${data.step_count || 0} 条`
    message.success(initMessage)
    pagination.page = 1
    await loadWorkOrders({ keepSelection: false })
  } catch (error) {
    message.error(`初始化失败：${getErrorMessage(error)}`)
  } finally {
    initLoading.value = false
  }
}

async function handlePreview() {
  try {
    const action = buildActionPayload()
    previewLoading.value = true
    const { data } = await previewRouteAdjustment({
      work_id: selectedWorkId.value,
      order_id: selectedOrderId.value || undefined,
      actions: [action],
      reason: action.reason,
      requested_by: action.requested_by,
    })
    preview.value = normalizePreview(data)
    if (!data?.success && data?.errors?.length) {
      message.warning(data.errors.map((item) => item.message).join('；'))
    }
  } catch (error) {
    preview.value = null
    message.error(`预览失败：${getErrorMessage(error)}`)
  } finally {
    previewLoading.value = false
  }
}

async function executeApply() {
  try {
    const action = buildActionPayload({ requireReason: true })
    applyLoading.value = true
    const { data } = await applyRouteAdjustment({
      work_id: selectedWorkId.value,
      order_id: selectedOrderId.value || undefined,
      actions: [action],
      reason: action.reason,
      requested_by: action.requested_by,
    })
    detail.value = data?.detail || detail.value
    syncHistoryRows(data?.detail?.history || historyRows.value)
    preview.value = normalizePreview(data?.preview || preview.value || {})
    message.success(`调整已应用，重排 ${data?.rescheduled_count || 0} 道工序`)
    await loadWorkOrders()
    await loadHistory(selectedWorkId.value)
    resetActionForm()
  } catch (error) {
    message.error(`应用失败：${getErrorMessage(error)}`)
  } finally {
    applyLoading.value = false
  }
}

async function handleApply() {
  try {
    buildActionPayload({ requireReason: true })
  } catch (error) {
    message.warning(error.message)
    return
  }

  if (!preview.value?.success) {
    await handlePreview()
    if (!preview.value?.success) {
      return
    }
  }

  Modal.confirm({
    title: '确认应用本次工艺路线调整？',
    content: '这会直接改写工序、资源和排程相关数据，请先确认预览结果。',
    okText: '确认应用',
    cancelText: '取消',
    onOk: executeApply,
  })
}

async function deleteHistory(logIds = [], { clearAll = false } = {}) {
  if (!selectedWorkId.value) {
    message.warning('请先选择一个工单')
    return
  }

  const normalizedLogIds = Array.isArray(logIds)
    ? logIds
        .map((item) => Number(item))
        .filter((item) => Number.isInteger(item) && item > 0)
    : []

  if (!clearAll && !normalizedLogIds.length) {
    return
  }

  if (clearAll) {
    historyClearing.value = true
  } else {
    historyDeletingLogId.value = normalizedLogIds[0] || null
  }

  try {
    const payload = { work_id: selectedWorkId.value }
    if (!clearAll) {
      payload.log_ids = normalizedLogIds
    }
    const { data } = await deleteRouteAdjustmentHistory(payload)
    syncHistoryRows(data?.rows || [])
    await loadWorkOrders()
    message.success(
      clearAll
        ? `已清空 ${data?.deleted_count || 0} 条历史记录`
        : `已删除 ${data?.deleted_count || 0} 条历史记录`
    )
  } catch (error) {
    message.error(`删除历史失败：${getErrorMessage(error)}`)
  } finally {
    historyClearing.value = false
    historyUndoingLogId.value = null
    historyDeletingLogId.value = null
  }
}

async function undoHistory(record) {
  const logId = Number(record?.log_id)
  if (!selectedWorkId.value || !Number.isInteger(logId) || logId <= 0 || isHistoryRowUndone(record)) {
    return
  }

  historyUndoingLogId.value = logId
  try {
    const { data } = await undoRouteAdjustmentHistory({
      work_id: selectedWorkId.value,
      log_id: logId,
    })
    detail.value = data?.detail || detail.value
    syncHistoryRows(data?.detail?.history || historyRows.value)
    preview.value = normalizePreview(data?.preview || preview.value || {})
    await loadWorkOrders()
    await loadHistory(selectedWorkId.value)
    resetActionForm()
    message.success(`已撤销该次调整，重排 ${data?.rescheduled_count || 0} 道工序`)
  } catch (error) {
    message.error(`撤销失败：${getErrorMessage(error)}`)
  } finally {
    historyUndoingLogId.value = null
  }
}

function handleUndoHistoryRow(record) {
  const logId = Number(record?.log_id)
  if (!Number.isInteger(logId) || logId <= 0 || isHistoryRowUndone(record)) {
    return
  }
  Modal.confirm({
    title: '确认撤销这次调整？',
    content: '会按这条历史所在的那一次调整批次整体回滚，并重新刷新工艺路线与排程。',
    okText: '确认撤销',
    cancelText: '取消',
    okButtonProps: { danger: true },
    onOk: () => undoHistory(record),
  })
}

function handleDeleteHistoryRow(record) {
  const logId = Number(record?.log_id)
  if (!Number.isInteger(logId) || logId <= 0) {
    return
  }
  Modal.confirm({
    title: '确认删除这条历史记录？',
    content: '这只会删除历史记录，不会撤销已经应用的工艺路线调整。',
    okText: '确认删除',
    cancelText: '取消',
    okButtonProps: { danger: true },
    onOk: () => deleteHistory([logId]),
  })
}

function handleClearHistory() {
  if (!selectedWorkId.value || !historyRows.value.length) {
    return
  }
  Modal.confirm({
    title: '确认清空当前工单历史？',
    content: '这只会清空历史记录，不会撤销已经应用的工艺路线调整。',
    okText: '确认清空',
    cancelText: '取消',
    okButtonProps: { danger: true },
    onOk: () => deleteHistory([], { clearAll: true }),
  })
}

function handleSearch() {
  pagination.page = 1
  replaceRouteQuery(router, route, {
    q: query.value || null,
    work_id: null,
  })
  loadWorkOrders({ keepSelection: false })
}

function handlePageChange(page) {
  pagination.page = page
  loadWorkOrders()
}

function handlePageSizeChange(page, pageSize) {
  pagination.page = page
  pagination.pageSize = pageSize
  loadWorkOrders({ keepSelection: false })
}

function refreshCurrent() {
  if (selectedWorkId.value) {
    loadRouteDetail(selectedWorkId.value)
  } else {
    loadWorkOrders({ keepSelection: false })
  }
}

onMounted(() => {
  requestedByDefault.value = resolveRequestedByDefault()
  if (!normalizeRequestedBy(actionForm.requested_by)) {
    actionForm.requested_by = requestedByDefault.value
  }
  query.value = normalizeQueryValue(route.query.q) || ''
  loadWorkOrders({ keepSelection: false })
})

watch(
  () => [route.query.work_id, route.query.q],
  async () => {
    const nextQuery = normalizeQueryValue(route.query.q) || ''
    if (nextQuery !== query.value) {
      query.value = nextQuery
      pagination.page = 1
    }
    if (!listLoading.value) {
      await loadWorkOrders({ keepSelection: false })
    }
  }
)
</script>

<style lang="scss" scoped>
.route-adjust-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 12px;
}

.toolbar-card,
.list-card,
.summary-card,
.steps-card,
.form-card,
.preview-card,
.history-card {
  border-radius: 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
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
  margin: 0;
  font-size: 20px;
  line-height: 1.2;
  color: #141414;
}

.page-subtitle {
  margin-top: 4px;
  color: #595959;
  font-size: 13px;
}

.card-extra {
  color: #8c8c8c;
  font-size: 12px;
}

.content-grid {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 12px;
  min-height: calc(100vh - 180px);
}

.detail-spin {
  min-width: 0;
}

.list-card {
  display: flex;
  flex-direction: column;
}

.order-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: calc(100vh - 310px);
  overflow: auto;
  padding-right: 4px;
}

.order-item {
  display: block;
  width: 100%;
  padding: 12px;
  border: 1px solid #f0f0f0;
  border-radius: 12px;
  text-align: left;
  background: #fafafa;
  cursor: pointer;
  transition: all 0.2s ease;
}

.order-item:hover {
  border-color: #91caff;
  background: #f4faff;
}

.order-item.active {
  border-color: #1677ff;
  background: #e6f4ff;
  box-shadow: 0 8px 20px rgba(22, 119, 255, 0.12);
}

.order-item__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.order-item__title {
  font-size: 14px;
  font-weight: 600;
  color: #141414;
  word-break: break-all;
}

.order-item__meta {
  color: #595959;
  font-size: 12px;
  line-height: 1.6;
  word-break: break-all;
}

.order-item__meta--subtle {
  color: #8c8c8c;
}

.order-item__footer {
  margin-top: 10px;
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: #8c8c8c;
  font-size: 12px;
}

.list-pagination {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.detail-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.detail-empty {
  min-height: 360px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border-radius: 12px;
}

.summary-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.summary-title {
  font-size: 22px;
  line-height: 1.2;
  font-weight: 700;
  color: #141414;
}

.summary-subtitle {
  margin-top: 4px;
  color: #595959;
  font-size: 13px;
}

.editor-grid {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr);
  gap: 12px;
}

.hint-alert,
.preview-alert {
  margin-bottom: 12px;
}

.adjust-form {
  margin-top: 4px;
}

.form-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.preview-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}

.metric-box {
  background: linear-gradient(135deg, #f8fbff 0%, #eef5ff 100%);
  border: 1px solid #d6e4ff;
  border-radius: 12px;
  padding: 12px 14px;
}

.metric-box.danger {
  border-color: #ffd6d9;
  background: linear-gradient(135deg, #fff8f8 0%, #fff1f0 100%);
}

.metric-label {
  color: #8c8c8c;
  font-size: 12px;
}

.metric-value {
  margin-top: 6px;
  font-size: 22px;
  font-weight: 700;
  color: #141414;
}

.preview-table {
  margin-bottom: 14px;
}

.preview-subtitle {
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #262626;
}

.primary-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cell-sub {
  color: #8c8c8c;
  font-size: 12px;
}

.route-adjust-page--agent-modal {
  height: 100vh;
  gap: 10px;
  overflow: hidden;
  padding: 12px;
  background: #fff;

  .toolbar-card,
  .list-card,
  .summary-card,
  .steps-card,
  .form-card,
  .preview-card,
  .history-card {
    border-radius: 12px;
    box-shadow: 0 14px 36px rgba(15, 23, 42, 0.12);
  }

  .toolbar-card {
    flex: 0 0 auto;
  }

  .toolbar-card :deep(.ant-card-body) {
    padding: 16px 18px;
  }

  .toolbar {
    align-items: center;
  }

  .toolbar-left {
    flex: 1 1 auto;
    min-width: 0;
  }

  .toolbar-left > div {
    min-width: 0;
  }

  .page-title {
    font-size: 18px;
  }

  .page-subtitle {
    display: none;
  }

  .toolbar-left :deep(.ant-space) {
    display: none;
  }

  .toolbar-right {
    flex: 0 0 auto;
    justify-content: flex-end;
  }

  .toolbar-right :deep(.ant-input-search) {
    width: 240px !important;
  }

  .content-grid {
    flex: 1 1 auto;
    height: 0;
    grid-template-columns: 300px minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr);
    align-items: stretch;
    min-height: 0;
    overflow: hidden;
  }

  .detail-column {
    min-width: 0;
    min-height: 0;
    height: 100%;
    overflow-x: hidden;
    overflow-y: auto;
    border-radius: 12px;
    background: #fff;
    box-shadow: 0 14px 36px rgba(15, 23, 42, 0.12);
  }

  .detail-spin {
    display: block;
    min-height: 100%;
    overflow: visible;
    border-radius: 12px;
    background: #fff;
  }

  .detail-spin :deep(.ant-spin-container) {
    display: block;
    min-height: 0;
    height: auto;
    overflow: visible;
    background: #fff;
  }

  .list-card,
  .detail-column,
  .detail-spin,
  .detail-spin :deep(.ant-spin-container),
  .detail-panel {
    min-height: 0;
  }

  .list-card,
  .detail-column {
    height: 100%;
  }

  .list-card {
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .list-card :deep(.ant-card-head) {
    flex: 0 0 auto;
    min-height: 48px;
  }

  .list-card :deep(.ant-card-body) {
    display: flex;
    flex: 1 1 auto;
    height: 0;
    min-height: 0;
    flex-direction: column;
    overflow: hidden;
    padding: 12px;
  }

  .order-list {
    flex: 1 1 auto;
    height: 0;
    min-height: 0;
    max-height: none;
    overflow-y: auto;
  }

  .list-pagination {
    flex: 0 0 auto;
    margin-top: 8px;
    justify-content: flex-start;
    overflow: hidden;
    white-space: nowrap;
  }

  .list-pagination :deep(.ant-pagination) {
    display: flex;
    width: 100%;
    align-items: center;
    flex-wrap: nowrap;
    gap: 0;
  }

  .list-pagination :deep(.ant-pagination-total-text) {
    flex: 0 0 auto;
    margin-inline-end: 4px;
  }

  .list-pagination :deep(.ant-pagination-prev),
  .list-pagination :deep(.ant-pagination-next),
  .list-pagination :deep(.ant-pagination-item) {
    min-width: 22px;
    margin-inline-end: 2px;
  }

  .list-pagination :deep(.ant-pagination-options) {
    flex: 0 0 auto;
    margin-inline-start: 4px;
  }

  .list-pagination :deep(.ant-select) {
    width: 76px;
  }

  .order-item {
    padding: 10px;
    border-radius: 10px;
  }

  .detail-panel {
    width: 100%;
    height: auto;
    min-height: 100%;
    overflow: visible;
    padding-right: 4px;
    background: #fff;
  }

  .detail-empty {
    min-height: 100%;
    border: 1px solid #eef2f7;
  }

  .summary-card :deep(.ant-card-body),
  .steps-card :deep(.ant-card-body),
  .form-card :deep(.ant-card-body),
  .preview-card :deep(.ant-card-body),
  .history-card :deep(.ant-card-body) {
    padding: 14px;
  }

  .summary-title {
    font-size: 18px;
  }

  .editor-grid {
    grid-template-columns: 320px minmax(0, 1fr);
  }
}

@media (max-width: 1280px) {
  .content-grid {
    grid-template-columns: 1fr;
  }

  .order-list {
    max-height: 320px;
  }
}

@media (max-width: 992px) {
  .editor-grid {
    grid-template-columns: 1fr;
  }

  .preview-metrics {
    grid-template-columns: 1fr;
  }
}
</style>


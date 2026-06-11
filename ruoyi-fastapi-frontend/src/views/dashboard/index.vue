<template>
  <div class="workbench app-container" v-loading="loading">
    <article class="top-card welcome-card">
      <div class="avatar-wrap">
        <img :src="userStore.avatar" alt="avatar" />
      </div>
      <div class="welcome-copy">
        <div class="welcome-title">{{ greeting }}，{{ displayName }}</div>
        <div class="welcome-meta">{{ userStore.deptName || '当前未绑定部门' }}</div>
        <div class="welcome-status">{{ todayFocusText }}</div>
      </div>
    </article>

    <article class="top-card weather-card">
      <div class="top-card__head">
        <span>天气信息</span>
        <el-icon><Sunny /></el-icon>
      </div>
      <div class="weather-main">{{ weatherText }}</div>
      <div class="weather-sub">{{ locationText }}</div>
    </article>

    <article class="top-card tools-card">
      <div class="top-card__head">
        <span>常用工具</span>
      </div>
      <div class="tool-grid">
        <button v-for="tool in toolEntries" :key="tool.key" type="button" @click="openTool(tool)">
          <el-icon><component :is="tool.icon" /></el-icon>
          <span>{{ tool.label }}</span>
        </button>
      </div>
    </article>

    <article class="top-card clock-card">
      <div class="clock-time">{{ currentTimeText }}</div>
      <div class="clock-date">{{ currentDateText }}</div>
      <div class="clock-week">{{ currentWeekText }}</div>
    </article>

    <aside class="period-panel">
      <button
        v-for="item in periodOptions"
        :key="item.value"
        type="button"
        :class="{ active: periodType === item.value }"
        @click="setPeriodType(item.value)"
      >
        {{ item.label }}
      </button>
    </aside>

    <section class="kpi-panel">
      <article v-for="item in kpiCards" :key="item.key" class="kpi-card" :class="`kpi-card--${item.tone}`">
        <div class="kpi-main">
          <div class="kpi-label">{{ item.label }}</div>
          <div class="kpi-value">{{ item.value }}</div>
          <div class="kpi-foot">{{ item.foot }}</div>
        </div>
        <div class="kpi-side">
          <span>{{ item.sideTop }}</span>
          <strong>{{ item.sideValue }}</strong>
          <span>{{ item.sideBottom }}</span>
        </div>
      </article>
    </section>

    <aside class="quick-panel">
      <div class="section-head">
        <div>
          <h2>快捷入口</h2>
          <p>高频业务快速进入</p>
        </div>
        <el-button text class="quick-custom-btn" @click="openQuickConfig">
          <el-icon><Setting /></el-icon>
          自定义
        </el-button>
      </div>
      <div class="quick-grid">
        <button
          v-for="entry in quickEntries"
          :key="entry.key"
          type="button"
          class="quick-entry"
          :class="`quick-entry--${entry.tone}`"
          @click="navigate(entry.route, entry.fallbackPath)"
        >
          <el-icon v-if="entry.iconType !== 'svg'"><component :is="entry.icon" /></el-icon>
          <span v-else class="quick-entry__svg-icon">
            <svg-icon :icon-class="entry.icon" />
          </span>
          <span>{{ entry.label }}</span>
        </button>
      </div>
    </aside>

    <article class="list-panel latest-panel">
      <div class="section-head">
        <div>
          <h2>最新操作</h2>
          <p>工单执行与审批消息动态</p>
        </div>
        <el-button text @click="navigate({ path: '/production/workOrder' })">
          更多
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>

      <div v-if="latestOperationRows.length" class="operation-list">
        <button
          v-for="item in latestOperationRows"
          :key="item.id"
          type="button"
          class="operation-item"
          @click="openOperation(item)"
        >
          <span class="operation-dot"></span>
          <div class="operation-main">
            <div class="operation-title">{{ item.title }}</div>
            <div class="operation-meta">
              <span>{{ item.operatorName || '系统' }}</span>
              <span>{{ item.objectName || item.orderNo || '--' }}</span>
              <span>{{ formatTime(item.time || item.createTime) }}</span>
            </div>
          </div>
          <el-tag size="small" effect="plain" :type="operationTagType(item)">{{ item.action || item.messageTypeLabel || '消息' }}</el-tag>
        </button>
      </div>
      <el-empty v-else description="暂无最新操作" />
    </article>

    <article class="list-panel todo-panel">
      <div class="section-head">
        <div>
          <h2>待办事项</h2>
          <p>流程审批与工单处理事项</p>
        </div>
        <el-button text @click="goToMyTodo">
          处理
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>

      <div class="todo-tabs">
        <button
          v-for="tab in todoTabs"
          :key="tab.key"
          type="button"
          :class="{ active: activeTodoTab === tab.key }"
          @click="activeTodoTab = tab.key"
        >
          {{ tab.label }}<span v-if="tab.count">({{ tab.count }})</span>
        </button>
      </div>

      <div v-if="filteredTodoRows.length" class="todo-list">
        <button v-for="item in filteredTodoRows" :key="item.id" type="button" class="todo-item" @click="openTodo(item)">
          <div class="todo-main">
            <div class="todo-title">{{ item.title }}</div>
            <div class="todo-meta">{{ item.meta }}</div>
          </div>
          <el-tag size="small" :type="item.type" effect="light">{{ item.label }}</el-tag>
        </button>
      </div>
      <el-empty v-else description="暂无待办事项" />
    </article>

    <el-dialog v-model="quickConfigOpen" title="自定义快捷入口" width="600px" class="quick-config-dialog" append-to-body>
      <div class="quick-config-hint">请选择要添加到快捷入口的菜单项。只能选择有路径的菜单项。</div>
      <el-tree
        ref="quickTreeRef"
        class="quick-config-tree"
        :data="quickMenuTree"
        node-key="key"
        show-checkbox
        default-expand-all
        :props="quickTreeProps"
      />
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="quickConfigOpen = false">取消</el-button>
          <el-button type="primary" @click="saveQuickConfig">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import {
  ArrowRight,
  Bell,
  Calendar,
  ChatDotRound,
  CircleCheck,
  DataAnalysis,
  Document,
  Finished,
  List,
  Promotion,
  RefreshRight,
  Setting,
  Sunny,
  Tickets,
  Timer,
  TrendCharts,
  Warning
} from '@element-plus/icons-vue'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getMyTodoList } from '@/api/workflow'
import { listMessage } from '@/api/system/message'
import { listPurchaseDeliveryPlan } from '@/api/purchase/deliveryPlan'
import { listPurchaseOrder } from '@/api/purchase/order'
import { getPurchaseWorkbenchSummary } from '@/api/purchase/workbench'
import { getWorkOrderBomOverview, getWorkOrderOverview } from '@/api/production/workOrder'
import useUserStore from '@/store/modules/user'
import usePermissionStore from '@/store/modules/permission'
import { parseTime } from '@/utils/ruoyi'

defineOptions({
  name: 'DashBoard'
})

const router = useRouter()
const userStore = useUserStore()
const permissionStore = usePermissionStore()

const loading = ref(false)
const now = ref(new Date())
const periodType = ref('today')
const activeTodoTab = ref('all')
const quickConfigOpen = ref(false)
const quickTreeRef = ref()
const customQuickKeys = ref([])
const messageRows = ref([])
const workflowTodoRows = ref([])
const purchaseWorkbenchSummary = ref({})
const pendingSupplierOrderRows = ref([])
const pendingDeliveryPlanRows = ref([])
const workOrderOverview = ref({})
const bomOverview = ref({})
const locationText = ref('定位中...')
const weatherText = ref('天气获取中...')
const stats = ref({
  todoCount: 0,
  unreadCount: 0,
  unreadApprovalCount: 0
})

let clockTimer = null
const CUSTOM_QUICK_KEY = 'dashboard:customQuickKeys'

const quickTreeProps = {
  label: 'label',
  children: 'children',
  disabled: 'disabled'
}

const periodOptions = [
  { label: '今天', value: 'today' },
  { label: '昨天', value: 'yesterday' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
  { label: '近7天', value: '7days' },
  { label: '近30天', value: '30days' }
]

const permissionSet = computed(() => new Set(userStore.permissions || []))
const displayName = computed(() => userStore.nickName || userStore.name || '用户')
const canViewTodo = computed(() => hasPermission('workflow:todo:list'))
const canViewMessage = computed(() => hasPermission('system:message:list'))
const canViewWorkOrder = computed(() => hasPermission('production:workOrder:list'))
const canViewPurchaseWorkbench = computed(() => hasPermission('purchase:workbench:list'))
const canViewPurchaseOrder = computed(() => hasPermission('purchase:order:list'))
const canViewDeliveryPlan = computed(() => hasPermission('purchase:deliveryPlan:list'))
const currentPeriodLabel = computed(() => periodOptions.find(item => item.value === periodType.value)?.label || '当前周期')

const greeting = computed(() => {
  const hour = now.value.getHours()
  if (hour < 6) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 19) return '下午好'
  return '晚上好'
})

const currentTimeText = computed(() => parseTime(now.value, '{h}:{i}:{s}') || '--:--:--')
const currentDateText = computed(() => parseTime(now.value, '{y}年{m}月{d}日') || '-')
const currentWeekText = computed(() => `星期${parseTime(now.value, '{a}') || '-'}`)

const todayFocusText = computed(() => {
  if (stats.value.unreadApprovalCount > 0) return `${stats.value.unreadApprovalCount} 条审批消息未读`
  if (stats.value.todoCount > 0) return `${stats.value.todoCount} 条待办待处理`
  return '当前没有紧急审批事项'
})

const summary = computed(() => workOrderOverview.value.summary || {})
const execution = computed(() => workOrderOverview.value.execution || {})
const abnormal = computed(() => workOrderOverview.value.abnormal || {})

const kpiCards = computed(() => [
  {
    key: 'total',
    label: '工单总数',
    value: formatNumber(summary.value.totalWorkOrders),
    foot: `待下工单 ${formatNumber(summary.value.pendingScheduleWorkOrders)} 单`,
    sideTop: '已完成',
    sideValue: `${formatNumber(summary.value.completedWorkOrders)} 单`,
    sideBottom: `进行中 ${formatNumber(summary.value.inProgressWorkOrders)} 单`,
    icon: DataAnalysis,
    tone: 'blue'
  },
  {
    key: 'progress',
    label: '进行中工单',
    value: formatNumber(summary.value.inProgressWorkOrders),
    foot: `已下工单 ${formatNumber(summary.value.scheduledWorkOrders)} 单`,
    sideTop: '已完成',
    sideValue: `${formatNumber(summary.value.completedWorkOrders)} 单`,
    sideBottom: `开工 ${formatNumber(execution.value.todayStartedWorkOrders)} 单`,
    icon: TrendCharts,
    tone: 'cyan'
  },
  {
    key: 'rate',
    label: '工单完成率',
    value: `${formatNumber(summary.value.completionRate)}%`,
    foot: `已完成 ${formatNumber(summary.value.completedWorkOrders)} 单`,
    sideTop: '已结工单',
    sideValue: `${formatNumber(summary.value.completedWorkOrders)} 单`,
    sideBottom: `工单总数 ${formatNumber(summary.value.totalWorkOrders)} 单`,
    icon: CircleCheck,
    tone: 'green'
  },
  {
    key: 'completed',
    label: '周期完工',
    value: formatNumber(execution.value.todayCompletedWorkOrders),
    foot: `开工 ${formatNumber(execution.value.todayStartedWorkOrders)} 单`,
    sideTop: '产能达成率',
    sideValue: `${formatNumber(summary.value.completionRate)}%`,
    sideBottom: `已结工单 ${formatNumber(summary.value.completedWorkOrders)} 单`,
    icon: Finished,
    tone: 'purple'
  },
  {
    key: 'shortage',
    label: '缺料零件',
    value: formatNumber(bomOverview.value.shortageParts),
    foot: `受阻 ${formatNumber(bomOverview.value.blockedParts)} 个`,
    sideTop: '齐套率',
    sideValue: `${formatNumber(bomOverview.value.completeRate)}%`,
    sideBottom: `库存总量 ${formatNumber(bomOverview.value.selectableParts)} 个`,
    icon: Warning,
    tone: 'orange'
  },
  {
    key: 'abnormal',
    label: '异常工单',
    value: formatNumber(abnormal.value.abnormalWorkOrders),
    foot: `待重排 ${formatNumber(abnormal.value.pendingRescheduleRequests)} 单`,
    sideTop: '未关闭异常',
    sideValue: formatNumber(abnormal.value.abnormalWorkOrders),
    sideBottom: `累计异常 ${formatNumber(abnormal.value.abnormalWorkOrders)} 单`,
    icon: Timer,
    tone: 'red'
  }
])

const toolEntries = [
  { key: 'tax', label: '价税换算', icon: DataAnalysis },
  { key: 'weight', label: '重量计算', icon: Finished },
  { key: 'exchange', label: '汇率换算', icon: TrendCharts },
  { key: 'calendar', label: '生产日历', icon: Calendar }
]

const quickEntries = computed(() => {
  const defaultEntries = [
    {
      key: 'workOrder',
      label: '工单管理',
      icon: DataAnalysis,
      tone: 'blue',
      permission: 'production:workOrder:list',
      route: { path: '/production/workOrder' }
    },
    {
      key: 'visualScreen',
      label: '运营看板',
      icon: TrendCharts,
      tone: 'cyan',
      permission: 'production:visualScreen:list',
      route: { path: '/visualScreen/index' }
    },
    {
      key: 'procurementAiConversation',
      label: '采购 AI 会话',
      icon: ChatDotRound,
      tone: 'amber',
      permission: 'ai:procurementConversation:list',
      route: { path: '/ai/procurement-conversation' }
    },
    {
      key: 'message',
      label: '审批消息',
      icon: Bell,
      tone: 'purple',
      permission: 'system:message:list',
      route: { name: 'ApprovalMessage', query: { from: 'workbench', readStatus: 'all' } },
      fallbackPath: '/workflow/approvalMessage'
    },
    {
      key: 'application',
      label: '我的申请',
      icon: Document,
      tone: 'green',
      permission: 'workflow:application:list',
      route: { name: 'MyApplication' },
      fallbackPath: '/workflow/myApplication'
    },
    {
      key: 'todo',
      label: '我的待办',
      icon: List,
      tone: 'red',
      permission: 'workflow:todo:list',
      route: { name: 'MyTodo' },
      fallbackPath: '/workflow/myTodo'
    },
    {
      key: 'purchase',
      label: '物料采购',
      icon: Promotion,
      tone: 'orange',
      permission: 'purchase:request:list',
      route: { path: '/purchase/request' }
    },
    {
      key: 'designChange',
      label: '设变申请',
      icon: Tickets,
      tone: 'teal',
      permission: 'designChange:apply:list',
      route: { path: '/designChange/apply' }
    }
  ]
  const availableDefaults = defaultEntries.filter(item => hasPermission(item.permission))
  if (!customQuickKeys.value.length) return availableDefaults

  const menuMap = new Map(quickMenuLeafEntries.value.map(item => [item.key, item]))
  const customEntries = customQuickKeys.value
    .map(key => menuMap.get(key))
    .filter(Boolean)

  return customEntries.length ? customEntries : availableDefaults
})

const quickMenuTree = computed(() => {
  return buildQuickMenuTree(permissionStore.sidebarRouters || [])
})

const quickMenuLeafEntries = computed(() => {
  const entries = []
  collectQuickLeafEntries(quickMenuTree.value, entries)
  return entries
})

const latestOperationRows = computed(() => {
  const workOrderActions = Array.isArray(workOrderOverview.value.latestActions) ? workOrderOverview.value.latestActions : []
  if (workOrderActions.length) return workOrderActions
  return messageRows.value.map(item => ({
    id: item.messageKey,
    type: 'message',
    title: item.title || '审批消息',
    action: item.messageTypeLabel || '消息',
    operatorName: '消息中心',
    objectName: item.contentPreview || item.content || '--',
    time: item.createTime,
    raw: item
  }))
})

const purchaseWorkbenchTodoRows = computed(() => {
  const summary = purchaseWorkbenchSummary.value || {}
  const groups = [
    { key: 'decisionItems', label: '待决策', type: 'warning', path: '/purchase/request' },
    { key: 'splitItems', label: '待拆单', type: 'primary', path: '/purchase/split-workbench/index' },
    { key: 'pricingItems', label: '待定价', type: 'warning', path: '/purchase/request' },
    { key: 'arrivalItems', label: '待到货', type: 'primary', path: '/purchase/arrival-confirm/index' },
    { key: 'exceptionItems', label: '异常', type: 'danger', path: '/purchase/supplierDeliveryException' },
    { key: 'enhancementItems', label: '流程增强', type: 'warning', path: '/purchase/workbench' }
  ]

  return groups.flatMap(group =>
    (summary[group.key] || []).map(item => normalizePurchaseWorkbenchTodo(item, group))
  )
})

const allTodoRows = computed(() => {
  const workflowRows = workflowTodoRows.value.map(item => ({
    id: `workflow-${item.id}`,
    source: 'workflow',
    raw: item,
    title: item.title || item.businessNo || '流程待办',
    meta: `${businessTypeLabel(item.businessType)} · ${item.nodeName || '当前节点待处理'}`,
    label: '审批',
    type: 'warning',
    category: workflowTodoCategory(item)
  }))

  const supplierConfirmRows = pendingSupplierOrderRows.value.map(item => ({
    id: `purchase-order-confirm-${fieldValue(item, 'id', 'orderId', 'order_id') || fieldValue(item, 'orderNo', 'order_no')}`,
    source: 'purchase_order',
    raw: item,
    title: fieldValue(item, 'orderNo', 'order_no') || '采购订单待接单',
    meta: compactText([
      fieldValue(item, 'partnerName', 'partner_name') || '供应商待确认',
      fieldValue(item, 'moldNo', 'mold_no'),
      formatTodoDate(fieldValue(item, 'latestExpectedDate', 'latest_expected_date', 'expectedDate', 'expected_date'))
    ]),
    label: '待接单',
    type: 'warning',
    category: 'purchase',
    route: {
      path: '/purchase/order',
      query: {
        orderNo: fieldValue(item, 'orderNo', 'order_no') || '',
        supplierConfirmStatus: 0
      }
    }
  }))

  const deliveryPlanRows = pendingDeliveryPlanRows.value.map(item => ({
    id: `purchase-delivery-plan-${fieldValue(item, 'id', 'planId', 'plan_id') || fieldValue(item, 'planNo', 'plan_no')}`,
    source: 'purchase_delivery_plan',
    raw: item,
    title: fieldValue(item, 'planNo', 'plan_no') || fieldValue(item, 'purchaseOrderNo', 'purchase_order_no') || '送货计划待发货',
    meta: compactText([
      fieldValue(item, 'supplierName', 'supplier_name') || '供应商',
      fieldValue(item, 'materialName', 'material_name'),
      formatQuantityLabel(fieldValue(item, 'plannedQuantity', 'planned_quantity'))
    ]),
    label: '待发货',
    type: 'primary',
    category: 'purchase',
    route: {
      path: '/purchase/deliveryPlan',
      query: {
        purchaseOrderNo: fieldValue(item, 'purchaseOrderNo', 'purchase_order_no') || '',
        status: 'pending_ship'
      }
    }
  }))

  const workOrderRows = (workOrderOverview.value.todoItems || []).map(item => ({
    id: `work-order-${item.id}`,
    source: 'work_order',
    raw: item,
    title: item.orderNo || item.partName || '工单待办',
    meta: `${item.moldNo || '--'} · ${item.partName || '--'}`,
    label: workOrderTodoLabel(item),
    type: workOrderTodoType(item),
    category: workOrderTodoCategory(item)
  }))

  return [
    ...workflowRows,
    ...purchaseWorkbenchTodoRows.value,
    ...supplierConfirmRows,
    ...deliveryPlanRows,
    ...workOrderRows
  ]
})

const todoTabs = computed(() => {
  const tabs = [
    { key: 'all', label: '全部' },
    { key: 'sales', label: '销售' },
    { key: 'purchase', label: '采购' },
    { key: 'work_order', label: '工单' },
    { key: 'abnormal', label: '异常' },
    { key: 'quality', label: '质检' },
    { key: 'equipment', label: '设备' },
    { key: 'warehouse', label: '仓库' },
    { key: 'outbound', label: '出库' }
  ]
  return tabs.map(tab => ({
    ...tab,
    count: tab.key === 'all'
      ? allTodoRows.value.length
      : allTodoRows.value.filter(item => item.category === tab.key).length
  }))
})

const filteredTodoRows = computed(() => {
  const rows = activeTodoTab.value === 'all'
    ? allTodoRows.value
    : allTodoRows.value.filter(item => item.category === activeTodoTab.value)
  return rows
})

function hasPermission(permission) {
  if (!permission) return true
  return permissionSet.value.has('*:*:*') || permissionSet.value.has(permission)
}

function formatNumber(value) {
  const number = Number(value ?? 0)
  if (!Number.isFinite(number)) return 0
  return Number.isInteger(number) ? number : number.toFixed(2)
}

function resolveTotal(response) {
  return Number(response?.total || response?.rows?.length || 0)
}

function responseData(response) {
  return response?.data || {}
}

function normalizePath(path = '') {
  return String(path || '').replace(/\/+/g, '/')
}

function joinRoutePath(parentPath = '', childPath = '') {
  if (!childPath) return normalizePath(parentPath)
  if (childPath.startsWith('/')) return normalizePath(childPath)
  return normalizePath(`${parentPath}/${childPath}`)
}

function buildQuickMenuTree(routes = [], parentPath = '') {
  return routes
    .filter(route => !route.hidden && route.meta?.title)
    .map(route => {
      const path = joinRoutePath(parentPath, route.path)
      const children = buildQuickMenuTree(route.children || [], path)
      const hasChildren = children.length > 0
      const selectable = Boolean(path && path !== '/dashboard' && path !== 'noRedirect' && route.redirect !== 'noRedirect' && !hasChildren)
      const key = selectable ? path : `${path || route.meta.title}-${route.meta.title}`
      return {
        key,
        label: route.meta.title,
        path,
        route: { path },
        icon: route.meta?.icon,
        disabled: !selectable,
        children
      }
    })
    .filter(node => node.children.length || !node.disabled)
}

function collectQuickLeafEntries(nodes = [], entries = []) {
  nodes.forEach(node => {
    if (node.children?.length) {
      collectQuickLeafEntries(node.children, entries)
      return
    }
    if (!node.disabled) {
      entries.push({
        key: node.key,
        label: node.label,
        ...resolveQuickIcon(node.icon),
        tone: resolveQuickTone(entries.length),
        route: node.route
      })
    }
  })
  return entries
}

function resolveQuickIcon(icon) {
  if (!icon || icon === '#') {
    return { icon: Document, iconType: 'component' }
  }
  if (ElementPlusIconsVue[icon]) {
    return { icon: ElementPlusIconsVue[icon], iconType: 'component' }
  }
  return { icon, iconType: 'svg' }
}

function resolveQuickTone(index) {
  return ['blue', 'cyan', 'amber', 'purple', 'green', 'red', 'orange', 'teal'][index % 8]
}

function loadCustomQuickKeys() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(CUSTOM_QUICK_KEY) || '[]')
    customQuickKeys.value = Array.isArray(stored) ? stored.filter(Boolean) : []
  } catch (error) {
    customQuickKeys.value = []
  }
}

function openQuickConfig() {
  quickConfigOpen.value = true
  nextTick(() => {
    quickTreeRef.value?.setCheckedKeys(customQuickKeys.value)
  })
}

function saveQuickConfig() {
  const leafKeys = new Set(quickMenuLeafEntries.value.map(item => item.key))
  const checkedKeys = (quickTreeRef.value?.getCheckedKeys(false) || []).filter(key => leafKeys.has(key))
  customQuickKeys.value = checkedKeys
  window.localStorage.setItem(CUSTOM_QUICK_KEY, JSON.stringify(checkedKeys))
  quickConfigOpen.value = false
  ElMessage.success('快捷入口已保存')
}

function normalizeMessageRow(row = {}) {
  return {
    ...row,
    messageKey: `${row.messageSource || 'notice'}-${row.messageId || 0}-${row.operationType || 'default'}`
  }
}

function formatTime(value) {
  return parseTime(value) || '-'
}

function fieldValue(source = {}, ...keys) {
  for (const key of keys) {
    const value = source?.[key]
    if (value !== undefined && value !== null && value !== '') return value
  }
  return ''
}

function compactText(parts = []) {
  return parts.filter(value => value !== undefined && value !== null && String(value).trim()).join(' · ') || '--'
}

function formatTodoDate(value) {
  const text = parseTime(value, '{m}-{d}') || ''
  return text ? `预计${text}` : ''
}

function formatQuantityLabel(value) {
  const number = Number(value ?? 0)
  if (!Number.isFinite(number) || number <= 0) return ''
  return `计划${Number.isInteger(number) ? number : number.toFixed(3)}`
}

function normalizePurchaseWorkbenchTodo(source = {}, group = {}) {
  const actionLabel = fieldValue(source, 'actionLabel', 'action_label')
  return {
    id: `purchase-workbench-${group.key}-${fieldValue(source, 'id', 'title')}`,
    source: 'purchase_workbench',
    raw: source,
    title: fieldValue(source, 'title') || '采购待办',
    meta: compactText([
      fieldValue(source, 'subtitle'),
      actionLabel ? `建议${actionLabel}` : ''
    ]),
    label: fieldValue(source, 'badge') || group.label || '待处理',
    type: group.type || 'warning',
    category: 'purchase',
    route: {
      path: fieldValue(source, 'path') || group.path || '/purchase/workbench',
      query: source.query || {}
    }
  }
}

function businessTypeLabel(value) {
  return {
    purchase_request: '采购申请',
    delivery_change: '交期变更',
    design_change: '设变申请'
  }[value] || '流程'
}

function workflowTodoCategory(item) {
  const businessType = String(item.businessType || '')
  if (businessType.includes('purchase')) return 'purchase'
  if (businessType.includes('delivery')) return 'sales'
  if (businessType.includes('quality')) return 'quality'
  if (businessType.includes('warehouse')) return 'warehouse'
  if (businessType.includes('outbound')) return 'outbound'
  return 'sales'
}

function messageTypeTag(value) {
  return {
    approval: 'warning',
    business: 'primary',
    abnormal: 'danger',
    announcement: 'success',
    system: 'info'
  }[value] || 'info'
}

function operationTagType(item) {
  if (item.type === 'message') return messageTypeTag(item.raw?.messageType)
  if (['异常', '整修', '重排'].some(keyword => String(item.action || '').includes(keyword))) return 'danger'
  if (['完工', '质检'].some(keyword => String(item.action || '').includes(keyword))) return 'success'
  if (String(item.action || '').includes('开工')) return 'primary'
  return 'info'
}

function workOrderTodoLabel(item) {
  if (Number(item.rescheduleRequestStatus) === 1) return '待重排'
  if ([1, 2, 3, 4].includes(Number(item.abnormalStatus))) return '异常'
  if (Number(item.scheduleStatus) === 0) return '待排产'
  return '工单'
}

function workOrderTodoType(item) {
  if ([1, 2, 3, 4].includes(Number(item.abnormalStatus))) return 'danger'
  if (Number(item.rescheduleRequestStatus) === 1) return 'warning'
  return 'primary'
}

function workOrderTodoCategory(item) {
  if ([1, 2, 3, 4].includes(Number(item.abnormalStatus))) return 'abnormal'
  if (Number(item.status) === 5) return 'quality'
  return 'work_order'
}

async function navigate(routeConfig, fallbackPath) {
  try {
    await router.push(routeConfig)
  } catch (error) {
    if (!fallbackPath) return
    try {
      await router.push({
        path: fallbackPath,
        query: routeConfig?.query || {}
      })
    } catch (innerError) {
      ElMessage.error('目标入口暂时无法访问')
    }
  }
}

function goToMyTodo() {
  return navigate({ name: 'MyTodo' }, '/workflow/myTodo')
}

function goToApprovalMessage(extraQuery = {}) {
  return navigate(
    {
      name: 'ApprovalMessage',
      query: {
        from: 'workbench',
        ...extraQuery,
        t: Date.now()
      }
    },
    '/workflow/approvalMessage'
  )
}

function openMessage(item) {
  goToApprovalMessage({
    autoOpen: '1',
    messageId: item.messageId,
    messageSource: item.messageSource,
    messageType: item.messageType,
    readStatus: item.readFlag ? 'all' : 'unread'
  })
}

function openOperation(item) {
  if (item.type === 'message' && item.raw) {
    openMessage(item.raw)
    return
  }
  navigate({ path: '/production/workOrder' })
}

function openTodo(item) {
  if (item.source === 'workflow') {
    goToMyTodo()
    return
  }
  if (item.route?.path) {
    navigate(item.route)
    return
  }
  navigate({ path: '/production/workOrder' })
}

function openTool(tool) {
  ElMessage.info(`${tool.label}暂未接入`)
}

function setPeriodType(value) {
  if (periodType.value === value) return
  periodType.value = value
  refreshWorkbench()
}

function weatherCodeLabel(code) {
  return {
    0: '晴',
    1: '大部晴朗',
    2: '局部多云',
    3: '阴',
    45: '雾',
    48: '冻雾',
    51: '小毛雨',
    53: '毛雨',
    55: '强毛雨',
    61: '小雨',
    63: '中雨',
    65: '大雨',
    71: '小雪',
    73: '中雪',
    75: '大雪',
    80: '阵雨',
    81: '强阵雨',
    82: '暴雨',
    95: '雷暴'
  }[Number(code)] || '天气未知'
}

function resolveLocationName(address = {}) {
  return (
    address.city ||
    address.town ||
    address.county ||
    address.state ||
    address.province ||
    address.country ||
    '未获取所在地'
  )
}

async function loadLocationWeather() {
  if (typeof window === 'undefined' || !navigator?.geolocation || !window.fetch) {
    locationText.value = '未开启定位'
    weatherText.value = '暂未获取天气'
    return
  }

  const position = await new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(resolve, reject, {
      enableHighAccuracy: false,
      timeout: 6000,
      maximumAge: 10 * 60 * 1000
    })
  }).catch(() => null)

  if (!position) {
    locationText.value = '定位不可用'
    weatherText.value = '允许定位后可查看'
    return
  }

  const latitude = Number(position.coords?.latitude)
  const longitude = Number(position.coords?.longitude)
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    locationText.value = '定位失败'
    weatherText.value = '暂未获取天气'
    return
  }

  const [geoRes, weatherRes] = await Promise.allSettled([
    fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&accept-language=zh-CN&lat=${latitude}&lon=${longitude}`),
    fetch(`https://api.open-meteo.com/v1/forecast?latitude=${latitude}&longitude=${longitude}&current=temperature_2m,weather_code,wind_speed_10m&timezone=auto`)
  ])

  if (geoRes.status === 'fulfilled' && geoRes.value.ok) {
    const geoData = await geoRes.value.json()
    locationText.value = resolveLocationName(geoData?.address || {})
  } else {
    locationText.value = '已获取当前位置'
  }

  if (weatherRes.status === 'fulfilled' && weatherRes.value.ok) {
    const weatherData = await weatherRes.value.json()
    const current = weatherData?.current || {}
    const temperature = current.temperature_2m
    const windSpeed = current.wind_speed_10m
    weatherText.value = Number.isFinite(Number(windSpeed))
      ? `${weatherCodeLabel(current.weather_code)} ${temperature ?? '-'}°C · 风速${windSpeed} km/h`
      : `${weatherCodeLabel(current.weather_code)} ${temperature ?? '-'}°C`
  } else {
    weatherText.value = '天气服务未返回'
  }
}

async function loadWorkbench() {
  loading.value = true
  try {
    const [
      todoResult,
      unreadResult,
      unreadApprovalResult,
      latestMessageResult,
      workOrderResult,
      bomResult,
      purchaseWorkbenchResult,
      pendingSupplierOrderResult,
      pendingDeliveryPlanResult
    ] = await Promise.allSettled([
      canViewTodo.value ? getMyTodoList({ pageNum: 1, pageSize: 5 }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread', messageType: 'approval' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 5, readStatus: 'all', messageType: 'approval' }) : Promise.resolve(null),
      canViewWorkOrder.value ? getWorkOrderOverview({ period_type: periodType.value }) : Promise.resolve(null),
      canViewWorkOrder.value ? getWorkOrderBomOverview() : Promise.resolve(null),
      canViewPurchaseWorkbench.value ? getPurchaseWorkbenchSummary() : Promise.resolve(null),
      canViewPurchaseOrder.value ? listPurchaseOrder({ pageNum: 1, pageSize: 5, supplierConfirmStatus: 0, status: 0 }) : Promise.resolve(null),
      canViewDeliveryPlan.value
        ? listPurchaseDeliveryPlan({ pageNum: 1, pageSize: 5, page_num: 1, page_size: 5, status: 'pending_ship' })
        : Promise.resolve(null)
    ])

    const todoRes = todoResult.status === 'fulfilled' ? todoResult.value : null
    const unreadRes = unreadResult.status === 'fulfilled' ? unreadResult.value : null
    const unreadApprovalRes = unreadApprovalResult.status === 'fulfilled' ? unreadApprovalResult.value : null
    const latestMessageRes = latestMessageResult.status === 'fulfilled' ? latestMessageResult.value : null
    const workOrderRes = workOrderResult.status === 'fulfilled' ? workOrderResult.value : null
    const bomRes = bomResult.status === 'fulfilled' ? bomResult.value : null
    const purchaseWorkbenchRes = purchaseWorkbenchResult.status === 'fulfilled' ? purchaseWorkbenchResult.value : null
    const pendingSupplierOrderRes = pendingSupplierOrderResult.status === 'fulfilled' ? pendingSupplierOrderResult.value : null
    const pendingDeliveryPlanRes = pendingDeliveryPlanResult.status === 'fulfilled' ? pendingDeliveryPlanResult.value : null

    const purchaseSummary = responseData(purchaseWorkbenchRes)
    const workOrderData = responseData(workOrderRes)
    const purchaseWorkbenchTodoCount = [
      'decisionItems',
      'splitItems',
      'pricingItems',
      'arrivalItems',
      'exceptionItems',
      'enhancementItems'
    ].reduce((count, key) => count + (Array.isArray(purchaseSummary[key]) ? purchaseSummary[key].length : 0), 0)
    const purchaseOrderTodoCount = (pendingSupplierOrderRes?.rows || responseData(pendingSupplierOrderRes).rows || []).length
    const deliveryPlanTodoCount = (pendingDeliveryPlanRes?.rows || responseData(pendingDeliveryPlanRes).rows || []).length
    const workOrderTodoCount = Array.isArray(workOrderData.todoItems) ? workOrderData.todoItems.length : 0

    workflowTodoRows.value = todoRes?.rows || []
    messageRows.value = (latestMessageRes?.rows || []).map(normalizeMessageRow)
    purchaseWorkbenchSummary.value = purchaseSummary
    pendingSupplierOrderRows.value = pendingSupplierOrderRes?.rows || responseData(pendingSupplierOrderRes).rows || []
    pendingDeliveryPlanRows.value = pendingDeliveryPlanRes?.rows || responseData(pendingDeliveryPlanRes).rows || []
    workOrderOverview.value = workOrderData
    bomOverview.value = responseData(bomRes)
    stats.value = {
      todoCount: resolveTotal(todoRes) + purchaseWorkbenchTodoCount + purchaseOrderTodoCount + deliveryPlanTodoCount + workOrderTodoCount,
      unreadCount: resolveTotal(unreadRes),
      unreadApprovalCount: resolveTotal(unreadApprovalRes)
    }
  } finally {
    loading.value = false
  }
}

async function refreshWorkbench() {
  await loadWorkbench()
}

onMounted(() => {
  loadCustomQuickKeys()
  loadWorkbench()
  loadLocationWeather()
  clockTimer = window.setInterval(() => {
    now.value = new Date()
  }, 1000)
})

onBeforeUnmount(() => {
  if (clockTimer) window.clearInterval(clockTimer)
})
</script>

<style scoped>
.workbench {
  --wb-bg: #f3f6fb;
  --wb-card: #ffffff;
  --wb-card-gradient-start: #ffffff;
  --wb-card-gradient-end: #f8fbff;
  --wb-border: #e4e9f2;
  --wb-soft-border: #edf1f6;
  --wb-divider: #e7edf5;
  --wb-text: #1f2d3d;
  --wb-muted: #718096;
  --wb-heading: #25364a;
  --wb-subtle: #f3f7fc;
  --wb-subtle-hover: #e8f1ff;
  --wb-row: #fbfcff;
  --wb-row-hover: #f4f8ff;
  --wb-row-hover-border: #c6dcff;
  --wb-primary: #1769d8;
  --wb-primary-hover: #1456c5;
  --wb-kpi-side-text: #7385a0;
  --wb-kpi-side-value: #31506f;
  --wb-panel-shadow: 0 8px 22px rgba(28, 45, 78, 0.05);
  --wb-clock-bg: #172747;
  box-sizing: border-box;
  position: absolute;
  inset: 0;
  display: grid;
  grid-template-columns: minmax(128px, 1fr) repeat(4, minmax(240px, 2fr));
  grid-template-rows: 126px repeat(2, 126px) minmax(0, 1fr);
  gap: 12px;
  width: 100%;
  height: auto;
  min-height: 0;
  padding: 12px;
  overflow: hidden;
  background: var(--wb-bg);
  color: var(--wb-text);
  font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;
}

:global(html.dark .workbench) {
  --wb-bg: #0f1117;
  --wb-card: #181b22;
  --wb-card-gradient-start: #1a1f28;
  --wb-card-gradient-end: #151922;
  --wb-border: #2d3440;
  --wb-soft-border: #2a313d;
  --wb-divider: #303846;
  --wb-text: #edf2f7;
  --wb-muted: #9aa7b6;
  --wb-heading: #f4f7fb;
  --wb-subtle: #202733;
  --wb-subtle-hover: #243149;
  --wb-row: #1b202a;
  --wb-row-hover: #222b3a;
  --wb-row-hover-border: #385784;
  --wb-primary: #4f9cff;
  --wb-primary-hover: #78b7ff;
  --wb-kpi-side-text: #a2afbf;
  --wb-kpi-side-value: #dbe7f5;
  --wb-panel-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
  --wb-clock-bg: #111f37;
}

:global(.app-main:has(.workbench)) {
  padding-bottom: 0 !important;
  overflow: hidden !important;
}

:global(.app-main:has(.workbench) .copyright) {
  display: none !important;
}

.top-card,
.kpi-card,
.quick-panel,
.period-panel,
.list-panel {
  border: 1px solid var(--wb-border);
  border-radius: 8px;
  background: var(--wb-card);
  box-shadow: var(--wb-panel-shadow);
  min-width: 0;
  min-height: 0;
}

.top-card {
  padding: 14px 16px;
  overflow: hidden;
}

.welcome-card {
  grid-column: 1 / 3;
  grid-row: 1;
  display: flex;
  align-items: center;
  gap: 14px;
  background: linear-gradient(135deg, #2468d8 0%, #1695b8 100%);
  color: #fff;
}

.weather-card {
  grid-column: 3;
  grid-row: 1;
}

.tools-card {
  grid-column: 4;
  grid-row: 1;
}

.clock-card {
  grid-column: 5;
  grid-row: 1;
}

.avatar-wrap {
  flex: 0 0 58px;
  width: 58px;
  height: 58px;
  padding: 3px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.22);
}

.avatar-wrap img {
  width: 100%;
  height: 100%;
  border-radius: 13px;
  object-fit: cover;
}

.welcome-title {
  overflow: hidden;
  font-size: 20px;
  font-weight: 700;
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.welcome-meta {
  margin-top: 6px;
  color: rgba(255, 255, 255, 0.82);
  font-size: 13px;
}

.welcome-status {
  margin-top: 10px;
  color: rgba(255, 255, 255, 0.9);
  font-size: 12px;
}

.top-card__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--wb-muted);
  font-size: 13px;
  font-weight: 700;
}

.top-card__head .el-icon {
  color: var(--wb-primary);
  font-size: 18px;
}

.weather-main {
  overflow: hidden;
  margin-top: 14px;
  font-size: 20px;
  font-weight: 700;
  color: var(--wb-text);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.weather-sub {
  margin-top: 8px;
  color: var(--wb-muted);
  font-size: 13px;
}

.tool-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
  margin-top: 12px;
}

.tool-grid button,
.period-panel button,
.quick-entry,
.operation-item,
.todo-item {
  border: 0;
  background: transparent;
  font-family: inherit;
  cursor: pointer;
}

.tool-grid button {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  height: 28px;
  padding: 0 10px;
  border-radius: 6px;
  background: var(--wb-subtle);
  color: var(--wb-heading);
  font-size: 12px;
}

.tool-grid button:hover {
  background: var(--wb-subtle-hover);
  color: var(--wb-primary-hover);
}

.clock-card {
  display: flex;
  flex-direction: column;
  justify-content: center;
  text-align: center;
  background: var(--wb-clock-bg);
  color: #fff;
}

.clock-time {
  font-size: 29px;
  font-weight: 700;
  line-height: 1;
}

.clock-date,
.clock-week {
  margin-top: 8px;
  color: rgba(255, 255, 255, 0.74);
  font-size: 12px;
}

.period-panel {
  grid-column: 1;
  grid-row: 2 / 4;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  padding: 10px;
  overflow: hidden;
  height: 100%;
}

.period-panel button {
  flex: 1 1 0;
  min-height: 0;
  border-radius: 6px;
  color: var(--wb-muted);
  font-size: 13px;
  text-align: center;
}

.period-panel button:hover,
.period-panel button.active {
  background: var(--wb-primary);
  color: #fff;
  font-weight: 700;
}

.quick-panel,
.list-panel {
  padding: 12px 14px;
  overflow: hidden;
}

.kpi-panel {
  grid-column: 2 / 5;
  grid-row: 2 / 4;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 12px;
  min-width: 0;
  min-height: 0;
}

.quick-panel {
  grid-column: 5;
  grid-row: 2 / 5;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.latest-panel {
  grid-column: 1 / 3;
  grid-row: 4;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.todo-panel {
  grid-column: 3 / 5;
  grid-row: 4;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex: 0 0 auto;
  margin-bottom: 10px;
}

.section-head h2 {
  margin: 0;
  font-size: 15px;
  line-height: 1.3;
}

.section-head p {
  margin: 4px 0 0;
  color: var(--wb-muted);
  font-size: 12px;
}

.quick-custom-btn {
  padding: 0;
  color: var(--wb-text);
  font-size: 13px;
}

.kpi-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 0;
  padding: 16px 18px;
  border: 1px solid var(--wb-divider);
  border-radius: 8px;
  background: linear-gradient(180deg, var(--wb-card-gradient-start) 0%, var(--wb-card-gradient-end) 100%);
  overflow: hidden;
}

.kpi-main {
  min-width: 0;
  flex: 1;
}

.kpi-label {
  overflow: hidden;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kpi-value {
  margin-top: 5px;
  font-size: 26px;
  line-height: 1;
  font-weight: 700;
  color: var(--wb-text);
}

.kpi-foot {
  overflow: hidden;
  margin-top: 7px;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kpi-side {
  display: grid;
  gap: 7px;
  justify-items: end;
  flex: 0 0 92px;
  min-width: 0;
  padding-left: 16px;
  border-left: 1px solid var(--wb-divider);
  color: var(--wb-kpi-side-text);
  font-size: 12px;
}

.kpi-side strong {
  color: var(--wb-kpi-side-value);
  font-size: 15px;
  line-height: 1;
}

.kpi-card--blue .kpi-value {
  color: var(--wb-primary);
}

.kpi-card--cyan .kpi-value {
  color: #0e8f9c;
}

.kpi-card--green .kpi-value {
  color: var(--wb-text);
}

.kpi-card--purple .kpi-value {
  color: #e76a18;
}

.kpi-card--orange .kpi-value {
  color: #d38313;
}

.kpi-card--red .kpi-value {
  color: #d64b4b;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-auto-rows: 92px;
  gap: 14px 16px;
  flex: 1;
  min-height: 0;
  align-content: start;
  padding-top: 8px;
}

.quick-entry {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--wb-heading);
  font-size: 13px;
}

.quick-entry .el-icon,
.quick-entry__svg-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 58px;
  height: 58px;
  border-radius: 7px;
  font-size: 22px;
  background: #eaf2ff;
}

.quick-entry__svg-icon :deep(.svg-icon) {
  width: 1em;
  height: 1em;
}

.quick-entry--blue {
  color: #1f65c8;
}

.quick-entry--blue .el-icon,
.quick-entry--blue .quick-entry__svg-icon {
  background: #2f9df4;
  color: #fff;
}

.quick-entry--cyan {
  color: #0f8794;
}

.quick-entry--cyan .el-icon,
.quick-entry--cyan .quick-entry__svg-icon {
  background: #39c9c1;
  color: #fff;
}

.quick-entry--amber,
.quick-entry--orange {
  color: #b97813;
}

.quick-entry--amber .el-icon,
.quick-entry--orange .el-icon,
.quick-entry--amber .quick-entry__svg-icon,
.quick-entry--orange .quick-entry__svg-icon {
  background: #ffb22f;
  color: #fff;
}

.quick-entry--purple {
  color: #6652c7;
}

.quick-entry--purple .el-icon,
.quick-entry--purple .quick-entry__svg-icon {
  background: #7565f1;
  color: #fff;
}

.quick-entry--green,
.quick-entry--teal {
  color: #168764;
}

.quick-entry--green .el-icon,
.quick-entry--teal .el-icon,
.quick-entry--green .quick-entry__svg-icon,
.quick-entry--teal .quick-entry__svg-icon {
  background: #34d072;
  color: #fff;
}

.quick-entry--red {
  color: #c84848;
}

.quick-entry--red .el-icon,
.quick-entry--red .quick-entry__svg-icon {
  background: #ff4972;
  color: #fff;
}

.quick-entry:hover {
  color: var(--wb-primary-hover);
}

.operation-list,
.todo-list {
  display: grid;
  gap: 8px;
  flex: 1;
  min-height: 0;
}

.operation-list {
  align-content: start;
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.operation-list::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.todo-list {
  align-content: start;
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.todo-list::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.operation-item,
.todo-item {
  display: flex;
  align-items: center;
  width: 100%;
  min-height: 0;
  padding: 7px 10px;
  border: 1px solid var(--wb-soft-border);
  border-radius: 7px;
  background: var(--wb-row);
  text-align: left;
}

.todo-item {
  min-height: 58px;
  flex: 0 0 auto;
}

.operation-item {
  min-height: 46px;
  flex: 0 0 auto;
  padding-top: 5px;
  padding-bottom: 5px;
}

.operation-item:hover,
.todo-item:hover {
  border-color: var(--wb-row-hover-border);
  background: var(--wb-row-hover);
}

.operation-dot {
  flex: 0 0 8px;
  width: 8px;
  height: 8px;
  margin-right: 12px;
  border-radius: 50%;
  background: var(--wb-primary);
}

.operation-main,
.todo-main {
  min-width: 0;
  flex: 1;
}

.operation-title,
.todo-title {
  overflow: hidden;
  color: var(--wb-heading);
  font-size: 13px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.operation-meta {
  display: flex;
  gap: 12px;
  margin-top: 4px;
  color: var(--wb-muted);
  font-size: 12px;
}

.operation-meta span {
  overflow: hidden;
  max-width: 180px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.todo-meta {
  overflow: hidden;
  margin-top: 4px;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.todo-tabs {
  display: flex;
  flex: 0 0 auto;
  justify-content: space-between;
  gap: 8px;
  min-height: 28px;
  margin: -2px 0 9px;
  padding: 0 2px;
  overflow: hidden;
  border-bottom: 1px solid var(--wb-soft-border);
}

.todo-tabs button {
  position: relative;
  flex: 0 0 auto;
  height: 28px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--wb-text);
  font-family: inherit;
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
}

.todo-tabs button.active {
  color: var(--wb-primary);
  font-weight: 700;
}

.todo-tabs button.active::after {
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: var(--wb-primary);
  content: '';
}

.workbench :deep(.el-empty) {
  padding: 18px 0;
}

:global(.quick-config-dialog .el-dialog__header) {
  padding: 20px 22px 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

:global(.quick-config-dialog .el-dialog__title) {
  position: relative;
  padding-left: 14px;
  font-size: 18px;
  font-weight: 700;
}

:global(.quick-config-dialog .el-dialog__title::before) {
  position: absolute;
  top: 50%;
  left: 0;
  width: 6px;
  height: 18px;
  border-radius: 999px;
  background: var(--el-color-primary);
  transform: translateY(-50%);
  content: '';
}

:global(.quick-config-dialog .el-dialog__body) {
  padding: 18px 22px 10px;
}

:global(.quick-config-dialog .el-dialog__footer) {
  padding: 16px 22px 20px;
  border-top: 1px solid var(--el-border-color-light);
}

.quick-config-hint {
  margin-bottom: 14px;
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.quick-config-tree {
  height: 380px;
  overflow-y: auto;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.quick-config-tree::-webkit-scrollbar {
  width: 0;
  height: 0;
}

@media (max-width: 1400px) {
  .workbench {
    grid-template-columns: minmax(110px, 1fr) repeat(4, minmax(200px, 2fr));
    gap: 10px;
  }

  .todo-tabs {
    gap: 16px;
  }
}
</style>

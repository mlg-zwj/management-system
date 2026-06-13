<template>
  <div class="workbench app-container" :class="{ 'workbench--role-scoped': !showBusinessOverview }" v-loading="loading">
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

    <aside v-if="showBusinessOverview" class="period-panel">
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

    <section
      v-if="showBusinessOverview"
      class="kpi-panel"
      :class="{ 'kpi-panel--purchase': showPurchaseWorkbench }"
    >
      <article v-for="item in businessKpiCards" :key="item.key" class="kpi-card" :class="`kpi-card--${item.tone}`">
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

    <article class="list-panel action-center-panel" :class="{ 'todo-panel--attention': relevantTodoCount > 0 }">
      <div class="section-head action-center-head">
        <div>
          <h2>
            事项中心
            <span v-if="relevantTodoCount > 0" class="todo-alert-pill">待处理 {{ relevantTodoCount }}</span>
          </h2>
          <p>{{ actionCenterSubtitle }}</p>
        </div>
        <el-button text @click="openActionCenterPrimary">
          {{ actionCenterPrimaryLabel }}
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>

      <div class="action-center-switch">
        <button
          v-for="mode in actionCenterModes"
          :key="mode.key"
          type="button"
          :class="{ active: activeActionCenterMode === mode.key }"
          @click="activeActionCenterMode = mode.key"
        >
          {{ mode.label }}<span v-if="mode.count">({{ mode.count }})</span>
        </button>
      </div>

      <template v-if="activeActionCenterMode === 'todo'">
        <div v-if="showTodoTabs" class="todo-tabs">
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

        <div v-if="filteredTodoRows.length" class="todo-list action-center-list">
          <button v-for="item in filteredTodoRows" :key="item.id" type="button" class="todo-item" @click="openTodo(item)">
            <div class="todo-main">
              <div class="todo-title">{{ item.title }}</div>
              <div class="todo-meta">{{ item.meta }}</div>
              <div v-if="item.activityText" class="todo-activity">{{ item.activityText }}</div>
            </div>
            <el-tag size="small" :type="item.type" effect="light">{{ item.label }}</el-tag>
          </button>
        </div>
        <el-empty v-else description="暂无待办事项" />
      </template>

      <template v-else>
        <div v-if="visibleActivityRows.length" class="operation-list action-center-list">
          <button
            v-for="item in visibleActivityRows"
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
              </div>
            </div>
            <span class="operation-time">{{ formatTime(item.time || item.createTime) }}</span>
            <el-tag size="small" effect="plain" :type="operationTagType(item)">{{ item.action || item.messageTypeLabel || '消息' }}</el-tag>
          </button>
        </div>
        <el-empty v-else description="暂无近期动态" />
      </template>
    </article>

    <article class="list-panel activity-summary-panel">
      <div class="section-head">
        <div>
          <h2>处理概览</h2>
          <p>按当前角色汇总待处理事项</p>
        </div>
        <el-button text @click="selectSummary({ mode: 'todo', tab: 'all' })">
          查看
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>
      <div class="summary-list">
        <button
          v-for="item in actionSummaryRows"
          :key="item.key"
          type="button"
          class="summary-item"
          @click="selectSummary(item)"
        >
          <span>{{ item.label }}</span>
          <strong>{{ item.count }}</strong>
        </button>
      </div>
    </article>

    <transition name="todo-process">
      <section v-if="todoProcessOpen" class="todo-process-panel">
        <div class="todo-process-head">
          <div>
            <h3>{{ activeProcessTodo?.title || '待办处理' }}</h3>
            <p>{{ activeProcessTodo?.meta || '在工作台内处理当前事项' }}</p>
          </div>
          <button type="button" class="todo-process-close" @click="closeTodoProcess">×</button>
        </div>

        <div v-if="activeProcessTodo" class="todo-process-body" v-loading="todoProcessLoading">
          <div class="todo-process-summary">
            <span>{{ processTodoSourceLabel(activeProcessTodo) }}</span>
            <strong>{{ activeProcessTodo.label }}</strong>
          </div>

          <template v-if="activeProcessTodo.source === 'workflow'">
            <div class="todo-process-detail">
              <div>
                <span>业务单号</span>
                <strong>{{ activeProcessTodo.raw?.businessNo || '-' }}</strong>
              </div>
              <div>
                <span>当前节点</span>
                <strong>{{ activeProcessTodo.raw?.nodeName || '-' }}</strong>
              </div>
              <div>
                <span>流程名称</span>
                <strong>{{ workflowProcessName }}</strong>
              </div>
            </div>

            <div class="todo-process-form">
              <el-radio-group v-model="todoProcessForm.action" size="small">
                <el-radio-button label="approve">通过</el-radio-button>
                <el-radio-button label="reject">驳回</el-radio-button>
              </el-radio-group>
              <el-input
                v-model="todoProcessForm.comment"
                type="textarea"
                :rows="3"
                maxlength="200"
                show-word-limit
                placeholder="可填写处理意见"
              />
            </div>
          </template>

          <template v-else>
            <div class="todo-process-blocked">
              <strong>{{ processTodoBlockedTitle(activeProcessTodo) }}</strong>
              <p>{{ processTodoBlockedText(activeProcessTodo) }}</p>
            </div>
          </template>
        </div>

        <div class="todo-process-foot">
          <el-button size="small" @click="closeTodoProcess">关闭</el-button>
          <el-button
            v-if="activeProcessTodo?.source === 'workflow'"
            size="small"
            type="primary"
            :loading="todoProcessSubmitting"
            @click="submitTodoProcess"
          >
            {{ todoProcessForm.action === 'reject' ? '确认驳回' : '确认通过' }}
          </el-button>
        </div>
      </section>
    </transition>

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

    <el-dialog v-model="partStatusDialogOpen" title="零件状态查询" width="520px" append-to-body>
      <el-form :model="partStatusQuery" label-width="82px" @submit.prevent>
        <el-form-item label="模具号" required>
          <el-input v-model.trim="partStatusQuery.moldNo" clearable placeholder="请输入模具号" @keyup.enter="submitPartStatusQuery" />
        </el-form-item>
        <el-form-item label="零件号" required>
          <el-input v-model.trim="partStatusQuery.partNo" clearable placeholder="请输入零件号" @keyup.enter="submitPartStatusQuery" />
        </el-form-item>
        <el-form-item label="项目号">
          <el-input v-model.trim="partStatusQuery.projectNo" clearable placeholder="可选" @keyup.enter="submitPartStatusQuery" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="partStatusDialogOpen = false">取消</el-button>
          <el-button type="primary" @click="submitPartStatusQuery">查询</el-button>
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
  Search,
  Setting,
  Sunny,
  Tickets,
  Timer,
  TrendCharts,
  Warning
} from '@element-plus/icons-vue'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import { ElMessage, ElNotification } from 'element-plus'
import { computed, h, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  acknowledgeWorkbenchReminderAck,
  approve,
  getMyTodoList,
  getProcessInstanceDetail,
  getWorkbenchReminderAck
} from '@/api/workflow'
import { listMessage } from '@/api/system/message'
import { getWorkOrderBomOverview, getWorkOrderOverview, listWorkOrder } from '@/api/production/workOrder'
import { listPurchaseOrder } from '@/api/purchase/order'
import { listPurchaseArrivalConfirm } from '@/api/purchase/arrivalConfirm'
import { listPurchaseSupplierDelivery, listPurchaseSupplierDeliveryException } from '@/api/purchase/supplierDelivery'
import { listMaterialInbound } from '@/api/material/inbound'
import { listInboundAllocation } from '@/api/warehouse/inboundAllocation'
import { listPartInventory } from '@/api/warehouse/partInventory'
import { listDesignOrder } from '@/api/design/order'
import { listProductionException } from '@/api/production/exception'
import { listPartCheckRecord } from '@/api/production/partCheck'
import { listMaterialCheckRecord } from '@/api/warehouse/materialCheck'
import { listSupplierPurchaseOrder } from '@/api/supplier/order'
import { listSupplierDeliveryException } from '@/api/supplier/delivery'
import { listPurchaseDeliveryPlan } from '@/api/purchase/deliveryPlan'
import { listPurchaseOrder } from '@/api/purchase/order'
import { getPurchaseWorkbenchSummary } from '@/api/purchase/workbench'
import { getWorkOrderBomOverview, getWorkOrderOverview } from '@/api/production/workOrder'
import useUserStore from '@/store/modules/user'
import useMessageStore from '@/store/modules/message'
import usePermissionStore from '@/store/modules/permission'
import { parseTime } from '@/utils/ruoyi'

defineOptions({
  name: 'DashBoard'
})

const router = useRouter()
const userStore = useUserStore()
const messageStore = useMessageStore()
const permissionStore = usePermissionStore()

const loading = ref(false)
const now = ref(new Date())
const periodType = ref('today')
const activeTodoTab = ref('all')
const activeActionCenterMode = ref('todo')
const todoProcessOpen = ref(false)
const todoProcessLoading = ref(false)
const todoProcessSubmitting = ref(false)
const activeProcessTodo = ref(null)
const workflowProcessDetail = ref({ instance: null, records: [] })
const quickConfigOpen = ref(false)
const partStatusDialogOpen = ref(false)
const quickTreeRef = ref()
const customQuickKeys = ref([])
const messageRows = ref([])
const workflowTodoRows = ref([])
const purchaseWorkbenchSummary = ref({})
const pendingSupplierOrderRows = ref([])
const pendingDeliveryPlanRows = ref([])
const workOrderOverview = ref({})
const workbenchReminderItemAckVersion = ref(0)
const workbenchActivityAckVersion = ref(0)
const bomOverview = ref({})
const purchaseFollowRows = ref([])
const purchaseInboundRows = ref([])
const purchaseShippingRows = ref([])
const purchaseArrivalRows = ref([])
const purchaseExceptionRows = ref([])
const warehouseInboundRows = ref([])
const warehouseAllocationRows = ref([])
const warehouseInventoryRows = ref([])
const warehouseSemiFinishedRows = ref([])
const warehouseFinishedRows = ref([])
const warehouseQualityRows = ref([])
const designOrderRows = ref([])
const designRepairRows = ref([])
const qualityPendingWorkOrderRows = ref([])
const qualityPendingInventoryRows = ref([])
const qualityExceptionRows = ref([])
const qualityPartCheckRows = ref([])
const qualityMaterialCheckRows = ref([])
const supplierPendingOrderRows = ref([])
const supplierAcceptedOrderRows = ref([])
const supplierDeliveryExceptionRows = ref([])
const purchaseOverviewTotals = ref({
  follow: 0,
  inbound: 0,
  shipping: 0,
  arrival: 0,
  exception: 0
})
const warehouseOverviewTotals = ref({
  inbound: 0,
  allocation: 0,
  inventory: 0,
  semiFinished: 0,
  finished: 0,
  quality: 0
})
const designOverviewTotals = ref({
  order: 0,
  repair: 0
})
const qualityOverviewTotals = ref({
  pendingWorkOrder: 0,
  pendingInventory: 0,
  exception: 0,
  partCheck: 0,
  materialCheck: 0
})
const supplierOverviewTotals = ref({
  pendingOrder: 0,
  acceptedOrder: 0,
  pendingDelivery: 0,
  processConfirm: 0,
  exception: 0
})
const locationText = ref('定位中...')
const weatherText = ref('天气获取中...')
const stats = ref({
  todoCount: 0,
  unreadCount: 0,
  unreadApprovalCount: 0
})
const partStatusQuery = reactive({
  moldNo: '',
  partNo: '',
  projectNo: ''
})
const todoProcessForm = reactive({
  action: 'approve',
  comment: ''
})

let clockTimer = null
let workbenchReminderShown = false
let suppressWorkbenchReminderCloseAck = false
const workbenchReminderAckPending = new Set()
const CUSTOM_QUICK_KEY = 'dashboard:customQuickKeys'
const WORKBENCH_REMINDER_CLOSE_KEY = '__dashboardWorkbenchReminderClose'
const WORKBENCH_REMINDER_ACK_KEY_PREFIX = 'dashboard:workbenchReminderAcknowledged'
const WORKBENCH_REMINDER_ITEM_ACK_KEY_PREFIX = 'dashboard:workbenchReminderItemAcknowledged'
const WORKBENCH_REMINDER_ITEM_ACK_LIMIT = 500
const WORKBENCH_ACTIVITY_ACK_KEY_PREFIX = 'dashboard:workbenchActivityAcknowledged'
const WORKBENCH_ACTIVITY_ACK_LIMIT = 500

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
const roleKeys = computed(() => (userStore.roles || []).map(role => String(role || '').toLowerCase()))
const workbenchIdentityText = computed(() => [
  ...roleKeys.value,
  userStore.deptName,
  userStore.nickName,
  userStore.name
].filter(Boolean).join(' ').toLowerCase())
const displayName = computed(() => userStore.nickName || userStore.name || '用户')
const canViewTodo = computed(() => hasPermission('workflow:todo:list'))
const canViewMessage = computed(() => hasPermission('system:message:list'))
const canViewWorkOrder = computed(() => hasPermission('production:workOrder:list'))
const canViewPurchaseDomain = computed(() => hasPermissionPrefix('purchase:'))
const canViewPurchaseOrder = computed(() => hasPermission('purchase:order:list'))
const canViewPurchaseSupplierDelivery = computed(() => hasPermission('purchase:supplierDelivery:list'))
const canViewMaterialInbound = computed(() => hasPermission('material:inbound:list'))
const canViewInboundAllocation = computed(() => hasPermission('inbound:allocation:list'))
const canViewPartInventory = computed(() => hasPermission('warehouse:partInventory:list'))
const canViewProductionDomain = computed(() => hasPermissionPrefix('production:') || hasPermissionPrefix('scheduling:'))
const canViewDesignOrder = computed(() => hasPermission('design:order:list'))
const canViewDesignRepairException = computed(() => (
  hasPermission('production:exception:list') ||
  hasPermission('entrust:exception:list') ||
  hasPermission('entrust:exception:our')
))
const canViewQualityException = computed(() => canViewDesignRepairException.value)
const canViewPartCheck = computed(() => hasPermission('part:check:list'))
const canViewMaterialCheck = computed(() => hasPermission('material:check:list'))
const canViewSupplierPurchaseOrder = computed(() => hasPermission('supplier:purchaseOrder:list'))
const canViewSupplierDelivery = computed(() => hasPermission('supplier:delivery:list'))
const canViewSupplierDeliveryException = computed(() => hasPermission('supplier:delivery:list'))
const isAdminRole = computed(() => permissionSet.value.has('*:*:*') || hasIdentityKeyword(['admin', 'super', '超级管理员', '系统管理员']))
const hasPurchaseResponsibility = computed(() => hasIdentityKeyword(['purchase', 'purchaser', 'procurement', 'buyer', '采购']))
const hasProductionResponsibility = computed(() => hasIdentityKeyword(['production', 'planner', 'scheduling', 'schedule', '生产', '排产']))
const hasSalesResponsibility = computed(() => hasIdentityKeyword(['sales', 'sale', 'customer', '销售']))
const hasQualityResponsibility = computed(() => hasIdentityKeyword(['quality', 'qc', '质检', '质量']))
const hasDesignResponsibility = computed(() => hasIdentityKeyword(['design', 'designer', '设计']))
const hasDesignManagerResponsibility = computed(() => (
  hasPermission('design:order:approve') ||
  hasPermission('design:order:edit') ||
  (
    hasDesignResponsibility.value &&
    hasIdentityKeyword(['manager', 'supervisor', 'director', '主管', '经理', '负责人', '总监'])
  )
))
const hasAbnormalResponsibility = computed(() => (
  hasProductionResponsibility.value ||
  hasQualityResponsibility.value ||
  hasIdentityKeyword(['abnormal', 'exception', '异常'])
))
const hasWarehouseResponsibility = computed(() => hasIdentityKeyword(['warehouse', 'storekeeper', 'inventory', '仓库', '库管']))
const hasEquipmentResponsibility = computed(() => hasIdentityKeyword(['equipment', 'device', '设备']))
const hasOutboundResponsibility = computed(() => hasIdentityKeyword(['outbound', 'shipping', 'delivery', '出库', '发货']))
const hasSupplierResponsibility = computed(() => (
  hasPermissionPrefix('supplier:') ||
  hasIdentityKeyword(['supplier', 'vendor', '供应商']) ||
  Boolean(userStore.partnerId || userStore.partner_id)
))
const hasExplicitWorkbenchResponsibility = computed(() => (
  hasPurchaseResponsibility.value ||
  hasProductionResponsibility.value ||
  hasAbnormalResponsibility.value ||
  hasSalesResponsibility.value ||
  hasQualityResponsibility.value ||
  hasDesignResponsibility.value ||
  hasWarehouseResponsibility.value ||
  hasEquipmentResponsibility.value ||
  hasOutboundResponsibility.value ||
  hasSupplierResponsibility.value
))
const showTodoTabs = computed(() => isAdminRole.value)
const canLoadProductionWorkbench = computed(() => (
  canViewWorkOrder.value &&
  (
    canViewWorkbenchDomain('production') ||
    canViewWorkbenchDomain('abnormal') ||
    canViewWorkbenchDomain('quality')
  )
))
const showProductionWorkbench = computed(() => isAdminRole.value || hasProductionResponsibility.value)
const showPurchaseWorkbench = computed(() => !isAdminRole.value && hasPurchaseResponsibility.value)
const showWarehouseWorkbench = computed(() => !isAdminRole.value && hasWarehouseResponsibility.value)
const showDesignWorkbench = computed(() => !isAdminRole.value && hasDesignResponsibility.value)
const showQualityWorkbench = computed(() => !isAdminRole.value && hasQualityResponsibility.value)
const showSupplierWorkbench = computed(() => !isAdminRole.value && hasSupplierResponsibility.value)
const showBusinessOverview = computed(() => (
  showProductionWorkbench.value ||
  showPurchaseWorkbench.value ||
  showWarehouseWorkbench.value ||
  showDesignWorkbench.value ||
  showQualityWorkbench.value ||
  showSupplierWorkbench.value
))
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
const remindableTodoRows = computed(() => visibleTodoRows.value)
const workbenchReminderGroups = computed(() => buildWorkbenchReminderGroups(remindableTodoRows.value))
const relevantTodoCount = computed(() => visibleTodoRows.value.length)
const actionCenterModes = computed(() => [
  { key: 'todo', label: '待处理', count: visibleTodoRows.value.length },
  { key: 'activity', label: '近期动态', count: visibleActivityRows.value.length }
])
const actionCenterSubtitle = computed(() => {
  if (activeActionCenterMode.value === 'activity') {
    return visibleActivityRows.value.length ? '查看最近动作，用来判断待办背景' : '暂无可查看的近期动态'
  }
  return relevantTodoCount.value > 0 ? '有事项等待处理，请及时跟进' : '当前没有需要你处理的事项'
})
const actionCenterPrimaryLabel = computed(() => (activeActionCenterMode.value === 'activity' ? '更多' : '处理'))
const workflowProcessName = computed(() => (
  workflowProcessDetail.value?.instance?.processName ||
  workflowProcessDetail.value?.instance?.process_name ||
  activeProcessTodo.value?.raw?.processName ||
  '-'
))

const todayFocusText = computed(() => {
  if (relevantTodoCount.value > 0) return `${relevantTodoCount.value} 条相关待办待处理`
  if (stats.value.unreadApprovalCount > 0) return `${stats.value.unreadApprovalCount} 条消息未读`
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

const purchaseApprovalRows = computed(() => visibleTodoRows.value.filter(item => (
  resolveReminderDomain(item) === 'purchase'
)))

const purchaseKpiCards = computed(() => {
  const approvalCount = purchaseApprovalRows.value.length
  const followCount = Number(purchaseOverviewTotals.value.follow || 0)
  const inboundCount = Number(purchaseOverviewTotals.value.inbound || 0)
  const shippingCount = Number(purchaseOverviewTotals.value.shipping || 0)
  const arrivalCount = Number(purchaseOverviewTotals.value.arrival || 0)
  const exceptionCount = Number(purchaseOverviewTotals.value.exception || 0)

  return [
    {
      key: 'purchase-approval',
      label: '采购单待审批',
      value: formatNumber(approvalCount),
      foot: purchasePreviewText(purchaseApprovalRows.value, '暂无待审批采购申请'),
      sideTop: '待处理',
      sideValue: `${formatNumber(approvalCount)} 条`,
      sideBottom: '采购申请 / 审批节点',
      icon: Tickets,
      tone: 'blue'
    },
    {
      key: 'purchase-follow',
      label: '采购单跟单中',
      value: permissionAwareValue(canViewPurchaseOrder.value, followCount),
      foot: permissionAwareText(canViewPurchaseOrder.value, purchaseFollowRows.value, '暂无跟单中采购单'),
      sideTop: '供应商已接单',
      sideValue: canViewPurchaseOrder.value ? `${formatNumber(followCount)} 单` : '-',
      sideBottom: canViewPurchaseOrder.value ? purchaseStagePreview(purchaseFollowRows.value) : '缺少采购订单查看权限',
      icon: Promotion,
      tone: 'cyan'
    },
    {
      key: 'purchase-shipping',
      label: '在途发货单',
      value: permissionAwareValue(canViewPurchaseSupplierDelivery.value, shippingCount),
      foot: permissionAwareText(canViewPurchaseSupplierDelivery.value, purchaseShippingRows.value, '暂无在途发货单'),
      sideTop: '供应商发货',
      sideValue: canViewPurchaseSupplierDelivery.value ? `${formatNumber(shippingCount)} 单` : '-',
      sideBottom: canViewPurchaseSupplierDelivery.value ? '等待到货确认' : '缺少供应商发货查看权限',
      icon: TrendCharts,
      tone: 'purple'
    },
    {
      key: 'purchase-arrival',
      label: '到货待确认',
      value: permissionAwareValue(canViewPurchaseSupplierDelivery.value, arrivalCount),
      foot: permissionAwareText(canViewPurchaseSupplierDelivery.value, purchaseArrivalRows.value, '暂无到货待确认'),
      sideTop: '到货/入库',
      sideValue: canViewPurchaseSupplierDelivery.value ? `${formatNumber(arrivalCount)} 单` : '-',
      sideBottom: canViewPurchaseSupplierDelivery.value ? purchaseArrivalPreview(purchaseArrivalRows.value) : '缺少供应商发货查看权限',
      icon: Timer,
      tone: 'orange'
    },
    {
      key: 'purchase-inbound',
      label: '已入库采购单',
      value: permissionAwareValue(canViewPurchaseOrder.value, inboundCount),
      foot: permissionAwareText(canViewPurchaseOrder.value, purchaseInboundRows.value, '暂无已入库采购单'),
      sideTop: '完成入库',
      sideValue: canViewPurchaseOrder.value ? `${formatNumber(inboundCount)} 单` : '-',
      sideBottom: canViewPurchaseOrder.value ? purchaseQuantityPreview(purchaseInboundRows.value) : '缺少采购订单查看权限',
      icon: CircleCheck,
      tone: 'green'
    },
    {
      key: 'purchase-exception',
      label: '采购异常',
      value: permissionAwareValue(canViewPurchaseSupplierDelivery.value, exceptionCount),
      foot: permissionAwareText(canViewPurchaseSupplierDelivery.value, purchaseExceptionRows.value, '暂无采购异常'),
      sideTop: '处理中',
      sideValue: canViewPurchaseSupplierDelivery.value ? `${formatNumber(exceptionCount)} 条` : '-',
      sideBottom: canViewPurchaseSupplierDelivery.value ? purchaseExceptionPreview(purchaseExceptionRows.value) : '缺少供应商发货查看权限',
      icon: Warning,
      tone: 'red'
    }
  ]
})

const warehouseKpiCards = computed(() => {
  const inboundCount = Number(warehouseOverviewTotals.value.inbound || 0)
  const allocationCount = Number(warehouseOverviewTotals.value.allocation || 0)
  const inventoryCount = Number(warehouseOverviewTotals.value.inventory || 0)
  const semiFinishedCount = Number(warehouseOverviewTotals.value.semiFinished || 0)
  const finishedCount = Number(warehouseOverviewTotals.value.finished || 0)
  const qualityCount = Number(warehouseOverviewTotals.value.quality || 0)
  const assignmentRows = canViewInboundAllocation.value
    ? warehouseAllocationRows.value
    : warehouseInboundRows.value.filter(isWarehouseInboundPendingAssignment)
  const assignmentCount = canViewInboundAllocation.value ? allocationCount : assignmentRows.length
  const canViewAssignmentCard = canViewInboundAllocation.value || canViewMaterialInbound.value

  return [
    {
      key: 'warehouse-inbound',
      label: '入库记录',
      value: permissionAwareValue(canViewMaterialInbound.value, inboundCount),
      foot: permissionAwareText(canViewMaterialInbound.value, warehouseInboundRows.value, '暂无入库记录'),
      sideTop: '入库数量',
      sideValue: canViewMaterialInbound.value ? warehouseQuantityPreview(warehouseInboundRows.value) : '-',
      sideBottom: canViewMaterialInbound.value ? warehouseInboundStatusPreview(warehouseInboundRows.value) : '缺少入库查看权限',
      icon: CircleCheck,
      tone: 'blue'
    },
    {
      key: 'warehouse-allocation',
      label: canViewInboundAllocation.value ? '待分配物料' : '入库归属',
      value: permissionAwareValue(canViewAssignmentCard, assignmentCount),
      foot: permissionAwareText(canViewAssignmentCard, assignmentRows, canViewInboundAllocation.value ? '暂无待分配物料' : '暂无待归属入库'),
      sideTop: canViewInboundAllocation.value ? '分配记录' : '归属状态',
      sideValue: canViewAssignmentCard ? `${formatNumber(assignmentCount)} 条` : '-',
      sideBottom: canViewInboundAllocation.value ? warehouseQuantityPreview(assignmentRows, '已分配') : warehouseInboundStatusPreview(assignmentRows),
      icon: Promotion,
      tone: 'cyan'
    },
    {
      key: 'warehouse-inventory',
      label: '库存零件',
      value: permissionAwareValue(canViewPartInventory.value, inventoryCount),
      foot: permissionAwareText(canViewPartInventory.value, warehouseInventoryRows.value, '暂无库存零件'),
      sideTop: '库存数量',
      sideValue: canViewPartInventory.value ? warehouseQuantityPreview(warehouseInventoryRows.value) : '-',
      sideBottom: canViewPartInventory.value ? warehouseInventoryTypePreview(warehouseInventoryRows.value) : '缺少库存查看权限',
      icon: DataAnalysis,
      tone: 'purple'
    },
    {
      key: 'warehouse-semi-finished',
      label: '半成品库存',
      value: permissionAwareValue(canViewPartInventory.value, semiFinishedCount),
      foot: permissionAwareText(canViewPartInventory.value, warehouseSemiFinishedRows.value, '暂无半成品库存'),
      sideTop: '半成品数量',
      sideValue: canViewPartInventory.value ? warehouseQuantityPreview(warehouseSemiFinishedRows.value) : '-',
      sideBottom: canViewPartInventory.value ? warehouseStatusPreview(warehouseSemiFinishedRows.value, '半成品库可用量') : '缺少库存查看权限',
      icon: Tickets,
      tone: 'orange'
    },
    {
      key: 'warehouse-finished',
      label: '成品库存',
      value: permissionAwareValue(canViewPartInventory.value, finishedCount),
      foot: permissionAwareText(canViewPartInventory.value, warehouseFinishedRows.value, '暂无成品库存'),
      sideTop: '成品数量',
      sideValue: canViewPartInventory.value ? warehouseQuantityPreview(warehouseFinishedRows.value) : '-',
      sideBottom: canViewPartInventory.value ? warehouseStatusPreview(warehouseFinishedRows.value, '成品库可用量') : '缺少库存查看权限',
      icon: Finished,
      tone: 'green'
    },
    {
      key: 'warehouse-quality',
      label: '待质检库存',
      value: permissionAwareValue(canViewPartInventory.value, qualityCount),
      foot: permissionAwareText(canViewPartInventory.value, warehouseQualityRows.value, '暂无待质检库存'),
      sideTop: '质检状态',
      sideValue: canViewPartInventory.value ? `${formatNumber(qualityCount)} 条` : '-',
      sideBottom: canViewPartInventory.value ? warehouseStatusPreview(warehouseQualityRows.value, '等待质检确认') : '缺少库存查看权限',
      icon: Warning,
      tone: 'red'
    }
  ]
})

const designHardwareRows = computed(() => designOrderRows.value.filter(item => item.typeLabel === '五金'))
const designSteelRows = computed(() => designOrderRows.value.filter(item => item.typeLabel === '钢料'))
const designChangeRows = computed(() => designOrderRows.value.filter(item => !isDesignFirstUploadRow(item)))
const designApprovalRows = computed(() => designOrderRows.value.filter(item => isDesignApprovalPendingRow(item)))
const designPendingRows = computed(() => designApprovalRows.value)
const designTrackingRows = computed(() => designOrderRows.value.filter(item => isDesignTrackingRow(item)))
const designInboundRows = computed(() => designOrderRows.value.filter(item => isDesignInboundRow(item)))

const designKpiCards = computed(() => {
  const hardwareCount = designHardwareRows.value.length
  const steelCount = designSteelRows.value.length
  const changeCount = designChangeRows.value.length
  const pendingCount = designPendingRows.value.length
  const trackingCount = designTrackingRows.value.length
  const inboundCount = designInboundRows.value.length
  const repairCount = Number(designOverviewTotals.value.repair || designRepairRows.value.length || 0)

  return [
    {
      key: 'design-hardware',
      label: '五金上传清单',
      value: permissionAwareValue(canViewDesignOrder.value, hardwareCount),
      foot: permissionAwareText(canViewDesignOrder.value, designHardwareRows.value, '暂无五金上传清单'),
      sideTop: '物料项数',
      sideValue: canViewDesignOrder.value ? `${formatNumber(sumDesignItemCount(designHardwareRows.value))} 项` : '-',
      sideBottom: canViewDesignOrder.value ? designStatusPreview(designHardwareRows.value, '按五金清单流转') : '缺少设计订单查看权限',
      icon: Tickets,
      tone: 'blue'
    },
    {
      key: 'design-steel',
      label: '钢料上传清单',
      value: permissionAwareValue(canViewDesignOrder.value, steelCount),
      foot: permissionAwareText(canViewDesignOrder.value, designSteelRows.value, '暂无钢料上传清单'),
      sideTop: '物料项数',
      sideValue: canViewDesignOrder.value ? `${formatNumber(sumDesignItemCount(designSteelRows.value))} 项` : '-',
      sideBottom: canViewDesignOrder.value ? designStatusPreview(designSteelRows.value, '按钢料清单流转') : '缺少设计订单查看权限',
      icon: DataAnalysis,
      tone: 'cyan'
    },
    {
      key: 'design-change',
      label: '变更/追加清单',
      value: permissionAwareValue(canViewDesignOrder.value, changeCount),
      foot: permissionAwareText(canViewDesignOrder.value, designChangeRows.value, '暂无变更或追加清单'),
      sideTop: '涉及模具',
      sideValue: canViewDesignOrder.value ? `${formatNumber(countDistinctDesignMolds(designChangeRows.value))} 套` : '-',
      sideBottom: canViewDesignOrder.value ? designSourcePreview(designChangeRows.value, '客户设变、过程异常、追加等') : '缺少设计订单查看权限',
      icon: RefreshRight,
      tone: 'purple'
    },
    {
      key: 'design-pending',
      label: hasDesignManagerResponsibility.value ? '设计订单待审批' : '待设计确认',
      value: permissionAwareValue(canViewDesignOrder.value, pendingCount),
      foot: permissionAwareText(canViewDesignOrder.value, designPendingRows.value, '暂无待审批设计订单'),
      sideTop: '清单总数',
      sideValue: canViewDesignOrder.value ? `${formatNumber(designOverviewTotals.value.order || designOrderRows.value.length)} 单` : '-',
      sideBottom: canViewDesignOrder.value ? '审批后进入采购流转' : '缺少设计订单查看权限',
      icon: Timer,
      tone: 'orange'
    },
    {
      key: 'design-tracking',
      label: '采购流转中',
      value: permissionAwareValue(canViewDesignOrder.value, trackingCount),
      foot: permissionAwareText(canViewDesignOrder.value, designTrackingRows.value, '暂无采购流转中清单'),
      sideTop: '已入库',
      sideValue: canViewDesignOrder.value ? `${formatNumber(inboundCount)} 单` : '-',
      sideBottom: canViewDesignOrder.value ? designStatusPreview(designTrackingRows.value, '下单、跟单、发货、收货') : '缺少设计订单查看权限',
      icon: Promotion,
      tone: 'green'
    },
    {
      key: 'design-repair',
      label: '修模改模异常',
      value: permissionAwareValue(canViewDesignRepairException.value, repairCount),
      foot: permissionAwareText(canViewDesignRepairException.value, designRepairRows.value, '暂无修模改模异常'),
      sideTop: '待跟进',
      sideValue: canViewDesignRepairException.value ? `${formatNumber(repairCount)} 条` : '-',
      sideBottom: canViewDesignRepairException.value ? designRepairPreview(designRepairRows.value) : '缺少异常列表查看权限',
      icon: Warning,
      tone: 'red'
    }
  ]
})

const qualityRepairRows = computed(() => qualityExceptionRows.value.filter(item => isQualityRepairException(item)))
const qualityUnclosedExceptionRows = computed(() => qualityExceptionRows.value.filter(item => !isClosedQualityException(item)))

const qualityKpiCards = computed(() => {
  const pendingWorkOrderCount = Number(qualityOverviewTotals.value.pendingWorkOrder || qualityPendingWorkOrderRows.value.length || 0)
  const pendingInventoryCount = Number(qualityOverviewTotals.value.pendingInventory || qualityPendingInventoryRows.value.length || 0)
  const exceptionCount = Number(qualityOverviewTotals.value.exception || qualityExceptionRows.value.length || 0)
  const repairCount = qualityRepairRows.value.length
  const partCheckCount = Number(qualityOverviewTotals.value.partCheck || qualityPartCheckRows.value.length || 0)
  const materialCheckCount = Number(qualityOverviewTotals.value.materialCheck || qualityMaterialCheckRows.value.length || 0)

  return [
    {
      key: 'quality-work-order',
      label: '待质检工单',
      value: permissionAwareValue(canViewWorkOrder.value, pendingWorkOrderCount),
      foot: permissionAwareText(canViewWorkOrder.value, qualityPendingWorkOrderRows.value, '暂无待质检工单'),
      sideTop: '待检数量',
      sideValue: canViewWorkOrder.value ? qualityWorkOrderQuantityPreview(qualityPendingWorkOrderRows.value) : '-',
      sideBottom: canViewWorkOrder.value ? qualityWorkOrderPreview(qualityPendingWorkOrderRows.value) : '缺少工单查看权限',
      icon: Finished,
      tone: 'blue'
    },
    {
      key: 'quality-inventory',
      label: '待质检库存',
      value: permissionAwareValue(canViewPartInventory.value, pendingInventoryCount),
      foot: permissionAwareText(canViewPartInventory.value, qualityPendingInventoryRows.value, '暂无待质检库存'),
      sideTop: '库存数量',
      sideValue: canViewPartInventory.value ? warehouseQuantityPreview(qualityPendingInventoryRows.value) : '-',
      sideBottom: canViewPartInventory.value ? warehouseStatusPreview(qualityPendingInventoryRows.value, '等待品质放行') : '缺少库存查看权限',
      icon: Tickets,
      tone: 'cyan'
    },
    {
      key: 'quality-exception',
      label: '质量异常',
      value: permissionAwareValue(canViewQualityException.value, exceptionCount),
      foot: permissionAwareText(canViewQualityException.value, qualityExceptionRows.value, '暂无质量异常'),
      sideTop: '未关闭',
      sideValue: canViewQualityException.value ? `${formatNumber(qualityUnclosedExceptionRows.value.length)} 条` : '-',
      sideBottom: canViewQualityException.value ? qualityExceptionPreview(qualityExceptionRows.value) : '缺少异常查看权限',
      icon: Warning,
      tone: 'red'
    },
    {
      key: 'quality-repair',
      label: '返修/修模跟进',
      value: permissionAwareValue(canViewQualityException.value, repairCount),
      foot: permissionAwareText(canViewQualityException.value, qualityRepairRows.value, '暂无返修或修模跟进'),
      sideTop: '需复检',
      sideValue: canViewQualityException.value ? `${formatNumber(repairCount)} 条` : '-',
      sideBottom: canViewQualityException.value ? qualityExceptionPreview(qualityRepairRows.value, '返修、修模、改模闭环') : '缺少异常查看权限',
      icon: RefreshRight,
      tone: 'orange'
    },
    {
      key: 'quality-part-check',
      label: '零件齐套检查',
      value: permissionAwareValue(canViewPartCheck.value, partCheckCount),
      foot: permissionAwareText(canViewPartCheck.value, qualityPartCheckRows.value, '暂无零件齐套检查'),
      sideTop: '不齐套',
      sideValue: canViewPartCheck.value ? `${formatNumber(countIncompleteCheckRows(qualityPartCheckRows.value))} 单` : '-',
      sideBottom: canViewPartCheck.value ? qualityCheckPreview(qualityPartCheckRows.value) : '缺少零件齐套权限',
      icon: DataAnalysis,
      tone: 'purple'
    },
    {
      key: 'quality-material-check',
      label: '物料齐套检查',
      value: permissionAwareValue(canViewMaterialCheck.value, materialCheckCount),
      foot: permissionAwareText(canViewMaterialCheck.value, qualityMaterialCheckRows.value, '暂无物料齐套检查'),
      sideTop: '不齐套',
      sideValue: canViewMaterialCheck.value ? `${formatNumber(countIncompleteCheckRows(qualityMaterialCheckRows.value))} 单` : '-',
      sideBottom: canViewMaterialCheck.value ? qualityCheckPreview(qualityMaterialCheckRows.value) : '缺少物料齐套权限',
      icon: CircleCheck,
      tone: 'green'
    }
  ]
})

const supplierProcessConfirmRows = computed(() => (
  [...supplierPendingOrderRows.value, ...supplierAcceptedOrderRows.value]
    .filter(item => item.hasPendingCancelConfirm)
))
const supplierPendingDeliveryRows = computed(() => supplierAcceptedOrderRows.value.filter(item => Number(item.pendingDeliveryQuantity || 0) > 0))

const supplierKpiCards = computed(() => {
  const pendingOrderCount = Number(supplierOverviewTotals.value.pendingOrder || supplierPendingOrderRows.value.length || 0)
  const acceptedOrderCount = Number(supplierOverviewTotals.value.acceptedOrder || supplierAcceptedOrderRows.value.length || 0)
  const pendingDeliveryCount = Number(supplierOverviewTotals.value.pendingDelivery || supplierPendingDeliveryRows.value.length || 0)
  const processConfirmCount = Number(supplierOverviewTotals.value.processConfirm || supplierProcessConfirmRows.value.length || 0)
  const exceptionCount = Number(supplierOverviewTotals.value.exception || supplierDeliveryExceptionRows.value.length || 0)

  return [
    {
      key: 'supplier-pending-order',
      label: '待接单采购订单',
      value: permissionAwareValue(canViewSupplierPurchaseOrder.value, pendingOrderCount),
      foot: permissionAwareText(canViewSupplierPurchaseOrder.value, supplierPendingOrderRows.value, '暂无待接单订单'),
      sideTop: '待确认',
      sideValue: canViewSupplierPurchaseOrder.value ? `${formatNumber(pendingOrderCount)} 单` : '-',
      sideBottom: canViewSupplierPurchaseOrder.value ? supplierOrderPreview(supplierPendingOrderRows.value) : '缺少供应商订单权限',
      icon: Tickets,
      tone: 'blue'
    },
    {
      key: 'supplier-pending-delivery',
      label: '待发货订单',
      value: permissionAwareValue(canViewSupplierPurchaseOrder.value, pendingDeliveryCount),
      foot: permissionAwareText(canViewSupplierPurchaseOrder.value, supplierPendingDeliveryRows.value, '暂无待发货订单'),
      sideTop: '剩余数量',
      sideValue: canViewSupplierPurchaseOrder.value ? supplierPendingDeliveryQuantityPreview(supplierPendingDeliveryRows.value) : '-',
      sideBottom: canViewSupplierPurchaseOrder.value ? supplierOrderPreview(supplierPendingDeliveryRows.value) : '缺少供应商订单权限',
      icon: Promotion,
      tone: 'orange'
    },
    {
      key: 'supplier-process-confirm',
      label: '撤单/改供确认',
      value: permissionAwareValue(canViewSupplierPurchaseOrder.value, processConfirmCount),
      foot: permissionAwareText(canViewSupplierPurchaseOrder.value, supplierProcessConfirmRows.value, '暂无需确认事项'),
      sideTop: '采购发起',
      sideValue: canViewSupplierPurchaseOrder.value ? `${formatNumber(processConfirmCount)} 条` : '-',
      sideBottom: canViewSupplierPurchaseOrder.value ? supplierOrderPreview(supplierProcessConfirmRows.value) : '缺少供应商订单权限',
      icon: Warning,
      tone: 'red'
    },
    {
      key: 'supplier-accepted-order',
      label: '已接单跟进',
      value: permissionAwareValue(canViewSupplierPurchaseOrder.value, acceptedOrderCount),
      foot: permissionAwareText(canViewSupplierPurchaseOrder.value, supplierAcceptedOrderRows.value, '暂无已接单订单'),
      sideTop: '进行中',
      sideValue: canViewSupplierPurchaseOrder.value ? `${formatNumber(acceptedOrderCount)} 单` : '-',
      sideBottom: canViewSupplierPurchaseOrder.value ? supplierOrderPreview(supplierAcceptedOrderRows.value) : '缺少供应商订单权限',
      icon: TrendCharts,
      tone: 'cyan'
    },
    {
      key: 'supplier-delivery-exception',
      label: '发货异常',
      value: permissionAwareValue(canViewSupplierDeliveryException.value, exceptionCount),
      foot: permissionAwareText(canViewSupplierDeliveryException.value, supplierDeliveryExceptionRows.value, '暂无发货异常'),
      sideTop: '待沟通',
      sideValue: canViewSupplierDeliveryException.value ? `${formatNumber(exceptionCount)} 条` : '-',
      sideBottom: canViewSupplierDeliveryException.value ? supplierExceptionPreview(supplierDeliveryExceptionRows.value) : '缺少异常查看权限',
      icon: RefreshRight,
      tone: 'purple'
    },
    {
      key: 'supplier-order-total',
      label: '供应商订单',
      value: permissionAwareValue(canViewSupplierPurchaseOrder.value, pendingOrderCount + acceptedOrderCount),
      foot: canViewSupplierPurchaseOrder.value ? '按当前供应商账号汇总' : '缺少供应商订单权限',
      sideTop: '可发货',
      sideValue: canViewSupplierPurchaseOrder.value ? `${formatNumber(pendingDeliveryCount)} 单` : '-',
      sideBottom: canViewSupplierDelivery.value ? '可进入供应商发货' : '按订单页继续处理',
      icon: DataAnalysis,
      tone: 'green'
    }
  ]
})

const businessKpiCards = computed(() => {
  if (showPurchaseWorkbench.value) return purchaseKpiCards.value
  if (showWarehouseWorkbench.value) return warehouseKpiCards.value
  if (showDesignWorkbench.value) return designKpiCards.value
  if (showQualityWorkbench.value) return qualityKpiCards.value
  if (showSupplierWorkbench.value) return supplierKpiCards.value
  return kpiCards.value
})

const toolEntries = [
  { key: 'partStatus', label: '零件状态', icon: Search },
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
      domain: 'production',
      permission: 'production:workOrder:list',
      route: { path: '/production/workOrder' }
    },
    {
      key: 'visualScreen',
      label: '运营看板',
      icon: TrendCharts,
      tone: 'cyan',
      domain: 'production',
      permission: 'production:visualScreen:list',
      route: { path: '/visualScreen/index' }
    },
    {
      key: 'procurementAiConversation',
      label: '采购 AI 会话',
      icon: ChatDotRound,
      tone: 'amber',
      domain: 'purchase',
      permission: 'ai:procurementConversation:list',
      route: { path: '/ai/procurement-conversation' }
    },
    {
      key: 'message',
      label: '消息中心',
      icon: Bell,
      tone: 'purple',
      domain: 'workflow',
      permission: 'system:message:list',
      route: { name: 'ApprovalMessage', query: { from: 'workbench', readStatus: 'all' } },
      fallbackPath: '/workflow/approvalMessage'
    },
    {
      key: 'application',
      label: '我的申请',
      icon: Document,
      tone: 'green',
      domain: 'workflow',
      permission: 'workflow:application:list',
      route: { name: 'MyApplication' },
      fallbackPath: '/workflow/myApplication'
    },
    {
      key: 'todo',
      label: '我的待办',
      icon: List,
      tone: 'red',
      domain: 'workflow',
      permission: 'workflow:todo:list',
      route: { name: 'MyTodo' },
      fallbackPath: '/workflow/myTodo'
    },
    {
      key: 'purchase',
      label: '物料采购',
      icon: Promotion,
      tone: 'orange',
      domain: 'purchase',
      permission: 'purchase:request:list',
      route: { path: '/purchase/request' }
    },
    {
      key: 'qualityWorkOrder',
      label: '待质检工单',
      icon: Finished,
      tone: 'blue',
      domain: 'quality',
      permission: 'production:workOrder:list',
      route: { path: '/production/workOrder', query: { status: 5 } }
    },
    {
      key: 'qualityExceptionCenter',
      label: '异常中心',
      icon: Warning,
      tone: 'red',
      domain: 'quality',
      permissions: ['production:exception:list', 'entrust:exception:list', 'entrust:exception:our'],
      route: { path: '/scheduling/planning/exception-center', query: { sourceType: 'quality' } }
    },
    {
      key: 'qualityInventory',
      label: '库存质检',
      icon: Tickets,
      tone: 'cyan',
      domain: 'quality',
      permission: 'warehouse:partInventory:list',
      route: { path: '/warehouse/partInventory', query: { status: 'pending_quality' } }
    },
    {
      key: 'qualityPartCheck',
      label: '零件齐套',
      icon: DataAnalysis,
      tone: 'purple',
      domain: 'quality',
      permission: 'part:check:list',
      route: { path: '/production/partCheck' }
    },
    {
      key: 'qualityMaterialCheck',
      label: '物料齐套',
      icon: CircleCheck,
      tone: 'green',
      domain: 'quality',
      permission: 'material:check:list',
      route: { path: '/warehouse/materialCheck' }
    },
    {
      key: 'designUploadHardware',
      label: '上传五金清单',
      icon: Tickets,
      tone: 'blue',
      domain: 'design',
      permissions: ['design:upload:list', 'design:upload:parse', 'design:upload:import', 'design:upload:change'],
      route: { path: '/design/upload', query: { sheetType: 'hardware' } }
    },
    {
      key: 'designUploadSteel',
      label: '上传钢料清单',
      icon: DataAnalysis,
      tone: 'cyan',
      domain: 'design',
      permissions: ['design:upload:list', 'design:upload:parse', 'design:upload:import', 'design:upload:change'],
      route: { path: '/design/upload', query: { sheetType: 'steel' } }
    },
    {
      key: 'designUploadRepair',
      label: '修模改模上传',
      icon: RefreshRight,
      tone: 'red',
      domain: 'design',
      permissions: ['design:upload:list', 'design:upload:parse', 'design:upload:import', 'design:upload:change'],
      route: { path: '/design/upload', query: { sheetType: 'mold_repair' } }
    },
    {
      key: 'designOrder',
      label: '设计订单',
      icon: Document,
      tone: 'green',
      domain: 'design',
      permission: 'design:order:list',
      route: { path: '/design/order' }
    },
    {
      key: 'designChange',
      label: '设变申请',
      icon: Tickets,
      tone: 'teal',
      domain: 'design',
      permission: 'designChange:apply:list',
      route: { path: '/designChange/apply' }
    },
    {
      key: 'supplierOrder',
      label: '采购订单',
      icon: Tickets,
      tone: 'blue',
      domain: 'supplier',
      permission: 'supplier:purchaseOrder:list',
      route: { path: '/supplier/order' }
    },
    {
      key: 'supplierDelivery',
      label: '发货管理',
      icon: Promotion,
      tone: 'green',
      domain: 'supplier',
      permission: 'supplier:delivery:list',
      route: { path: '/supplier/delivery' }
    },
    {
      key: 'supplierDeliveryException',
      label: '发货异常',
      icon: Warning,
      tone: 'red',
      domain: 'supplier',
      permission: 'supplier:delivery:list',
      route: { path: '/supplier/deliveryException' }
    }
  ]
  const availableDefaults = defaultEntries.filter(item => canViewDefaultQuickEntry(item))
  if (!customQuickKeys.value.length) return availableDefaults

  const menuMap = new Map(quickMenuLeafEntries.value.map(item => [item.key, item]))
  const customEntries = customQuickKeys.value
    .map(key => menuMap.get(key))
    .filter(item => item && canViewQuickEntry(item))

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
    title: item.title || '消息中心',
    action: item.messageTypeLabel || '消息',
    operatorName: '消息中心',
    objectName: item.contentPreview || item.content || '--',
    time: item.createTime,
    raw: item
  }))
})

const visibleActivityRows = computed(() => latestOperationRows.value.filter(item => (
  canViewOperationItem(item) && !isWorkbenchActivityAcknowledged(item)
)))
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
    activityText: workflowTodoActivityText(item),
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
    activityText: workOrderTodoActivityText(item),
    label: workOrderTodoLabel(item),
    type: workOrderTodoType(item),
    category: workOrderTodoCategory(item)
  }))

  const designApprovalTodoRows = hasDesignManagerResponsibility.value
    ? designApprovalRows.value.map(item => ({
        id: `design-order-${item.id}`,
        source: 'design_order',
        raw: item,
        title: item.title || '设计订单待审批',
        meta: [item.typeLabel || '设计清单', item.moldNo, item.sourceLabel].filter(Boolean).join(' · '),
        activityText: `待设计主管审批${item.createdAt ? ` · ${formatTime(item.createdAt)}` : ''}`,
        label: '审批',
        type: 'warning',
        category: 'design'
      }))
    : []

  const qualityTodoRows = showQualityWorkbench.value
    ? [
        ...qualityPendingWorkOrderRows.value.map(item => ({
          id: `quality-work-order-${item.id}`,
          source: 'quality_work_order',
          raw: item,
          title: item.title || '待质检工单',
          meta: item.subtitle || '工单等待质检录入',
          activityText: qualityWorkOrderActivityText(item),
          label: '待质检',
          type: 'warning',
          category: 'quality'
        })),
        ...qualityPendingInventoryRows.value.map(item => ({
          id: `quality-inventory-${item.id}`,
          source: 'quality_inventory',
          raw: item,
          title: item.title || '待质检库存',
          meta: item.subtitle || '库存等待品质放行',
          activityText: `待检数量 ${formatNumber(item.quantity || 0)}`,
          label: '库存',
          type: 'primary',
          category: 'quality'
        })),
        ...qualityUnclosedExceptionRows.value.map(item => ({
          id: `quality-exception-${item.id}`,
          source: 'quality_exception',
          raw: item,
          title: item.title || '质量异常',
          meta: item.subtitle || item.description || '异常等待闭环',
          activityText: qualityExceptionActivityText(item),
          label: '异常',
          type: 'danger',
          category: 'quality'
        }))
      ]
    : []

  const supplierTodoRows = showSupplierWorkbench.value
    ? [
        ...supplierPendingOrderRows.value.map(item => ({
          id: `supplier-order-accept-${item.id}`,
          source: 'supplier_order_accept',
          raw: item,
          title: item.orderNo || '待接单采购订单',
          meta: [item.moldNo, supplierOrderAmountText(item)].filter(Boolean).join(' · '),
          activityText: supplierOrderActivityText(item, '采购已派单，请确认接单'),
          label: '接单',
          type: 'warning',
          category: 'supplier'
        })),
        ...supplierPendingDeliveryRows.value.map(item => ({
          id: `supplier-order-delivery-${item.id}`,
          source: 'supplier_order_delivery',
          raw: item,
          title: item.orderNo || '待发货采购订单',
          meta: [item.moldNo, `待发 ${formatNumber(item.pendingDeliveryQuantity)} 件`].filter(Boolean).join(' · '),
          activityText: supplierOrderActivityText(item, '已接单，请按订单发货'),
          label: '发货',
          type: 'primary',
          category: 'supplier'
        })),
        ...supplierProcessConfirmRows.value.map(item => ({
          id: `supplier-process-confirm-${item.id}`,
          source: 'supplier_process_confirm',
          raw: item,
          title: item.orderNo || '供应商确认事项',
          meta: [item.moldNo, item.pendingProcessRequestReason || '采购发起加工状态确认'].filter(Boolean).join(' · '),
          activityText: supplierOrderActivityText(item, '请确认是否已加工'),
          label: '确认',
          type: 'danger',
          category: 'supplier'
        })),
        ...supplierDeliveryExceptionRows.value.map(item => ({
          id: `supplier-delivery-exception-${item.id}`,
          source: 'supplier_delivery_exception',
          raw: item,
          title: item.exceptionNo || item.deliveryNo || item.orderNo || '发货异常',
          meta: [item.orderNo, item.reason || item.exceptionReason || item.statusLabel].filter(Boolean).join(' · '),
          activityText: supplierExceptionActivityText(item),
          label: '异常',
          type: 'danger',
          category: 'supplier'
        }))
      ]
    : []

  return [...workflowRows, ...workOrderRows, ...designApprovalTodoRows, ...qualityTodoRows, ...supplierTodoRows]
  return [
    ...workflowRows,
    ...purchaseWorkbenchTodoRows.value,
    ...supplierConfirmRows,
    ...deliveryPlanRows,
    ...workOrderRows
  ]
})

const visibleTodoRows = computed(() => allTodoRows.value.filter(item => canShowTodoItem(item)))

const todoTabs = computed(() => {
  const tabs = [
    { key: 'all', label: '全部' },
    { key: 'sales', label: '销售' },
    { key: 'purchase', label: '采购' },
    { key: 'work_order', label: '工单' },
    { key: 'abnormal', label: '异常' },
    { key: 'quality', label: '质检' },
    { key: 'design', label: '设计' },
    { key: 'equipment', label: '设备' },
    { key: 'warehouse', label: '仓库' },
    { key: 'outbound', label: '出库' },
    { key: 'supplier', label: '供应商' },
    { key: 'workflow', label: '流程' }
  ]
  return tabs.map(tab => ({
    ...tab,
    count: tab.key === 'all'
      ? visibleTodoRows.value.length
      : visibleTodoRows.value.filter(item => item.category === tab.key).length
  }))
})

const filteredTodoRows = computed(() => {
  const rows = !showTodoTabs.value || activeTodoTab.value === 'all'
    ? visibleTodoRows.value
    : visibleTodoRows.value.filter(item => item.category === activeTodoTab.value)
  return rows
})

const actionSummaryRows = computed(() => {
  const todoCount = key => key === 'all'
    ? visibleTodoRows.value.length
    : visibleTodoRows.value.filter(item => item.category === key).length
  if (!isAdminRole.value) {
    return [
      { key: 'mine', label: '我的待处理', count: todoCount('all'), mode: 'todo', tab: 'all' },
      { key: 'activity', label: '近期动态', count: visibleActivityRows.value.length, mode: 'activity', tab: 'all' }
    ].filter(item => item.count > 0 || item.key === 'mine')
  }
  return [
    { key: 'all', label: '全部待处理', count: todoCount('all'), mode: 'todo', tab: 'all' },
    { key: 'purchase', label: '采购待办', count: todoCount('purchase'), mode: 'todo', tab: 'purchase' },
    { key: 'design', label: '设计审批', count: todoCount('design'), mode: 'todo', tab: 'design' },
    { key: 'quality', label: '品质待检', count: todoCount('quality'), mode: 'todo', tab: 'quality' },
    { key: 'supplier', label: '供应商待办', count: todoCount('supplier'), mode: 'todo', tab: 'supplier' },
    { key: 'work_order', label: '工单排产', count: todoCount('work_order'), mode: 'todo', tab: 'work_order' },
    { key: 'abnormal', label: '异常处理', count: todoCount('abnormal'), mode: 'todo', tab: 'abnormal' },
    { key: 'activity', label: '近期动态', count: visibleActivityRows.value.length, mode: 'activity', tab: 'all' }
  ].filter(item => item.count > 0 || ['all', 'activity'].includes(item.key))
})

function hasPermission(permission) {
  if (!permission) return true
  return permissionSet.value.has('*:*:*') || permissionSet.value.has(permission)
}

function hasPermissionPrefix(prefix) {
  if (!prefix) return true
  return Array.from(permissionSet.value).some(permission => (
    permission === '*:*:*' || String(permission).startsWith(prefix)
  ))
}

function hasIdentityKeyword(keywords = []) {
  return keywords.some(keyword => workbenchIdentityText.value.includes(keyword))
}

function formatNumber(value) {
  const number = Number(value ?? 0)
  if (!Number.isFinite(number)) return 0
  return Number.isInteger(number) ? number : number.toFixed(2)
}

function normalizeDesignOrderRow(source = {}) {
  const orderNo = source.orderNo ?? source.order_no ?? source.requestNo ?? source.request_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const typeLabel = source.typeLabel ?? source.type_label ?? ''
  const sourceLabel = source.sourceLabel ?? source.source_label ?? source.sourceType ?? source.source_type ?? ''
  const statusLabel = source.statusLabel ?? source.status_label ?? ''
  const itemCount = Number(source.itemCount ?? source.item_count ?? 0)
  return {
    id: source.requestId ?? source.request_id ?? source.id ?? orderNo,
    title: orderNo || moldNo || '设计清单',
    subtitle: [moldNo, sourceLabel].filter(Boolean).join(' / '),
    orderNo,
    moldNo,
    typeLabel,
    sourceLabel,
    statusLabel,
    itemCount,
    amountDisplay: source.amountDisplay ?? source.amount_display ?? '',
    createdAt: source.createdAt ?? source.created_at ?? ''
  }
}

function normalizeDesignRepairRow(source = {}) {
  const relatedDocNo = source.relatedDocNo ?? source.related_doc_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partNo = source.partNo ?? source.part_no ?? source.partId ?? source.part_id ?? ''
  const status = source.status ?? ''
  return {
    id: source.id ?? `${relatedDocNo}-${partNo}`,
    title: relatedDocNo || moldNo || '修模改模异常',
    subtitle: [moldNo, partNo].filter(Boolean).join(' / '),
    moldNo,
    partNo,
    status,
    type: source.type ?? '',
    description: source.description ?? ''
  }
}

function normalizeQualityWorkOrderRow(source = {}) {
  const orderNo = source.orderNo ?? source.order_no ?? source.workId ?? source.work_id ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partNo = source.partNo ?? source.part_no ?? ''
  const partName = source.partName ?? source.part_name ?? ''
  const operationName = source.operationName ?? source.operation_name ?? ''
  return {
    id: source.id ?? orderNo,
    title: orderNo || partNo || '待质检工单',
    subtitle: [moldNo, partNo || partName, operationName].filter(Boolean).join(' / '),
    orderNo,
    moldNo,
    partNo,
    partName,
    operationName,
    planQuantity: Number(source.planQuantity ?? source.plan_quantity ?? 0),
    completedQuantity: Number(source.completedQuantity ?? source.completed_quantity ?? 0),
    qualifiedQuantity: Number(source.qualifiedQuantity ?? source.qualified_quantity ?? 0),
    unqualifiedQuantity: Number(source.unqualifiedQuantity ?? source.unqualified_quantity ?? 0),
    createdAt: source.createdAt ?? source.created_at ?? '',
    updatedAt: source.updatedAt ?? source.updated_at ?? ''
  }
}

function normalizeQualityExceptionRow(source = {}) {
  const relatedDocNo = source.relatedDocNo ?? source.related_doc_no ?? source.workId ?? source.work_id ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partNo = source.partNo ?? source.part_no ?? source.partId ?? source.part_id ?? ''
  const type = source.type ?? ''
  const status = source.status ?? ''
  return {
    id: source.id ?? `${relatedDocNo}-${partNo}-${type}`,
    title: relatedDocNo || partNo || moldNo || '质量异常',
    subtitle: [moldNo, partNo, qualityExceptionTypeLabel(type), qualityExceptionStatusLabel(status)].filter(Boolean).join(' / '),
    moldNo,
    partNo,
    type,
    level: source.level ?? '',
    status,
    description: source.description ?? '',
    needRepair: Number(source.needRepair ?? source.need_repair ?? 0),
    needRemold: Number(source.needRemold ?? source.need_remold ?? 0),
    ownerDept: source.ownerDept ?? source.owner_dept ?? '',
    createdAt: source.createdAt ?? source.created_at ?? ''
  }
}

function normalizeQualityCheckRow(source = {}) {
  const checkNo = source.checkNo ?? source.check_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const moldName = source.moldName ?? source.mold_name ?? ''
  const checkResult = Number(source.checkResult ?? source.check_result ?? 0)
  const completeRate = Number(source.completeRate ?? source.complete_rate ?? 0)
  return {
    id: source.id ?? checkNo,
    title: checkNo || moldNo || '齐套检查',
    subtitle: [moldNo || moldName, checkResult === 1 ? '齐套' : '不齐套'].filter(Boolean).join(' / '),
    checkNo,
    moldNo,
    moldName,
    checkResult,
    completeRate,
    totalItems: Number(source.totalItems ?? source.total_items ?? 0),
    completeItems: Number(source.completeItems ?? source.complete_items ?? 0),
    checkerName: source.checkerName ?? source.checker_name ?? '',
    checkTime: source.checkTime ?? source.check_time ?? ''
  }
}

function normalizePurchaseOrderRow(source = {}) {
  const orderNo = source.orderNo ?? source.order_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partnerName = source.partnerName ?? source.partner_name ?? ''
  const currentStageLabel = source.currentStageLabel ?? source.current_stage_label ?? ''
  const inboundQuantity = Number(source.inboundQuantity ?? source.inbound_quantity ?? 0)
  const orderedQuantity = Number(source.orderedQuantity ?? source.ordered_quantity ?? 0)
  return {
    id: source.id ?? orderNo,
    title: orderNo || moldNo || partnerName || '采购单',
    subtitle: [moldNo, partnerName].filter(Boolean).join(' / '),
    stageLabel: currentStageLabel,
    inboundQuantity,
    orderedQuantity
  }
}

function normalizeSupplierOrderRow(source = {}) {
  const orderNo = source.orderNo ?? source.order_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partnerName = source.partnerName ?? source.partner_name ?? ''
  const expectedDate = source.expectedDate ?? source.expected_date ?? ''
  const supplierConfirmStatus = Number(source.supplierConfirmStatus ?? source.supplier_confirm_status ?? 0)
  const pendingDeliveryQuantity = Number(source.pendingDeliveryQuantity ?? source.pending_delivery_quantity ?? 0)
  const deliveryQuantity = Number(source.deliveryQuantity ?? source.delivery_quantity ?? 0)
  return {
    ...source,
    id: source.id ?? orderNo,
    title: orderNo || moldNo || '供应商采购订单',
    orderNo,
    moldNo,
    partnerName,
    expectedDate,
    supplierConfirmStatus,
    pendingDeliveryQuantity,
    deliveryQuantity,
    totalAmount: source.totalAmount ?? source.total_amount ?? '',
    hasPendingCancelConfirm: Boolean(source.hasPendingCancelConfirm ?? source.has_pending_cancel_confirm),
    pendingProcessRequestReason: source.pendingProcessRequestReason ?? source.pending_process_request_reason ?? ''
  }
}

function normalizePurchaseExceptionRow(source = {}) {
  const orderNo = source.purchaseOrderNo ?? source.purchase_order_no ?? ''
  const materialName = source.materialName ?? source.material_name ?? ''
  const exceptionType = source.exceptionType ?? source.exception_type ?? ''
  return {
    id: source.id ?? `${orderNo}-${materialName}`,
    title: orderNo || materialName || '采购异常',
    subtitle: [materialName, exceptionType].filter(Boolean).join(' / '),
    exceptionType
  }
}

function normalizePurchaseDeliveryRow(source = {}) {
  const deliveryNo = source.deliveryNo ?? source.delivery_no ?? ''
  const orderNo = source.purchaseOrderNo ?? source.purchase_order_no ?? ''
  const partnerName = source.partnerName ?? source.partner_name ?? ''
  return {
    id: source.id ?? deliveryNo,
    title: deliveryNo || orderNo || partnerName || '发货单',
    subtitle: [partnerName, orderNo].filter(Boolean).join(' / '),
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0)
  }
}

function normalizeSupplierDeliveryExceptionRow(source = {}) {
  const exceptionNo = source.exceptionNo ?? source.exception_no ?? ''
  const deliveryNo = source.deliveryNo ?? source.delivery_no ?? ''
  const orderNo = source.purchaseOrderNo ?? source.purchase_order_no ?? source.orderNo ?? source.order_no ?? ''
  const reason = source.reason ?? source.exceptionReason ?? source.exception_reason ?? source.description ?? ''
  return {
    ...source,
    id: source.id ?? exceptionNo ?? deliveryNo ?? orderNo,
    title: exceptionNo || deliveryNo || orderNo || '发货异常',
    exceptionNo,
    deliveryNo,
    orderNo,
    reason,
    statusLabel: source.statusLabel ?? source.status_label ?? ''
  }
}

function normalizeWarehouseInboundRow(source = {}) {
  const inboundNo = source.inboundNo ?? source.inbound_no ?? ''
  const orderNo = source.orderNo ?? source.order_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const warehouse = source.warehouse ?? source.warehouseName ?? source.warehouse_name ?? ''
  const assignmentStatusLabel = source.assignmentStatusLabel ?? source.assignment_status_label ?? ''
  return {
    id: source.id ?? inboundNo,
    title: inboundNo || orderNo || moldNo || '入库单',
    subtitle: [warehouse, orderNo || moldNo, assignmentStatusLabel].filter(Boolean).join(' / '),
    quantity: Number(source.totalQuantity ?? source.total_quantity ?? 0),
    status: source.status,
    statusLabel: inboundStatusLabel(source.status),
    assignmentStatus: source.assignmentStatus ?? source.assignment_status ?? '',
    assignmentStatusLabel
  }
}

function normalizeWarehouseAllocationRow(source = {}) {
  const inboundNo = source.inboundNo ?? source.inbound_no ?? ''
  const materialName = source.materialName ?? source.material_name ?? ''
  const materialNo = source.materialNo ?? source.material_no ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const partName = source.partName ?? source.part_name ?? ''
  return {
    id: source.id ?? `${inboundNo}-${materialNo}-${moldNo}`,
    title: materialName || materialNo || inboundNo || '分配物料',
    subtitle: [inboundNo, moldNo || partName].filter(Boolean).join(' / '),
    quantity: Number(source.allocatedQuantity ?? source.allocated_quantity ?? 0),
    status: source.status,
    statusLabel: allocationStatusLabel(source.status)
  }
}

function normalizeWarehouseInventoryRow(source = {}) {
  const inventoryNo = source.inventoryNo ?? source.inventory_no ?? ''
  const partNo = source.partNo ?? source.part_no ?? ''
  const partName = source.partName ?? source.part_name ?? ''
  const moldNo = source.moldNo ?? source.mold_no ?? ''
  const inventoryType = source.inventoryType ?? source.inventory_type ?? ''
  const inventoryTypeLabel = source.inventoryTypeLabel ?? source.inventory_type_label ?? warehouseInventoryTypeLabel(inventoryType)
  const status = source.status ?? source.qualityStatus ?? source.quality_status ?? ''
  const statusLabel = source.statusLabel ?? source.status_label ?? source.qualityStatusLabel ?? source.quality_status_label ?? warehouseQualityStatusLabel(status)
  return {
    id: source.id ?? inventoryNo,
    title: partNo || partName || inventoryNo || '库存零件',
    subtitle: [moldNo, inventoryTypeLabel, statusLabel].filter(Boolean).join(' / '),
    quantity: Number(source.quantity ?? 0),
    inventoryType,
    inventoryTypeLabel,
    status,
    statusLabel
  }
}

function purchasePreviewText(rows = [], emptyText = '暂无数据') {
  if (!rows.length) return emptyText
  const text = rows
    .slice(0, 2)
    .map(item => item.title || item.meta || item.subtitle)
    .filter(Boolean)
    .join('、')
  return `${text || emptyText}${rows.length > 2 ? ' 等' : ''}`
}

function purchaseStagePreview(rows = []) {
  const stages = [...new Set(rows.map(item => item.stageLabel).filter(Boolean))]
  return stages.length ? stages.slice(0, 2).join('、') : '供应商接单后持续跟进'
}

function purchaseQuantityPreview(rows = []) {
  const quantity = rows.reduce((total, item) => total + Number(item.inboundQuantity || 0), 0)
  return quantity > 0 ? `已入库 ${formatNumber(quantity)}` : '按采购单完成入库统计'
}

function purchaseArrivalPreview(rows = []) {
  const quantity = rows.reduce((total, item) => total + Number(item.pendingArrivalQty || 0), 0)
  return quantity > 0 ? `待确认 ${formatNumber(quantity)}` : '等待到货数量确认'
}

function purchaseExceptionPreview(rows = []) {
  const types = [...new Set(rows.map(item => item.exceptionType).filter(Boolean))]
  return types.length ? types.slice(0, 2).join('、') : '退回、少货、破损等异常'
}

function supplierOrderPreview(rows = [], fallback = '按供应商订单跟进') {
  const texts = rows
    .slice(0, 2)
    .map(item => [item.orderNo || item.title, item.moldNo].filter(Boolean).join(' / '))
    .filter(Boolean)
  return texts.length ? `${texts.join('、')}${rows.length > 2 ? ' 等' : ''}` : fallback
}

function supplierOrderAmountText(item = {}) {
  const amount = Number(item.totalAmount)
  return Number.isFinite(amount) && amount > 0 ? `金额 ${formatNumber(amount)}` : ''
}

function supplierPendingDeliveryQuantityPreview(rows = []) {
  const quantity = rows.reduce((total, item) => total + Number(item.pendingDeliveryQuantity || 0), 0)
  return quantity > 0 ? `${formatNumber(quantity)} 件` : '按订单剩余可发统计'
}

function supplierExceptionPreview(rows = []) {
  const texts = rows
    .slice(0, 2)
    .map(item => item.reason || item.statusLabel || item.title)
    .filter(Boolean)
  return texts.length ? texts.join('、') : '等待供应商确认或沟通'
}

function supplierOrderActivityText(item = {}, fallback = '请及时处理') {
  const expectedText = formatTime(item.expectedDate)
  return expectedText !== '-' ? `${fallback} · 预计到货 ${expectedText}` : fallback
}

function supplierExceptionActivityText(item = {}) {
  const time = item.createTime || item.create_time || item.updatedAt || item.updated_at
  const timeText = formatTime(time)
  return `${item.statusLabel || '异常待处理'}${timeText !== '-' ? ` · ${timeText}` : ''}`
}

function isDesignFirstUploadRow(row = {}) {
  return String(row.sourceLabel || '').trim() === '首批'
}

function isDesignApprovalPendingRow(row = {}) {
  const status = String(row.statusLabel || '').trim()
  return ['待下单', '上传导入', '待确认', '待设计确认'].some(label => status.includes(label))
}

function isDesignTrackingRow(row = {}) {
  const status = String(row.statusLabel || '').trim()
  return ['拆单分组', '供应商决策', '已下单', '跟单中', '发货物流', '收货验收'].some(label => status.includes(label))
}

function isDesignInboundRow(row = {}) {
  return String(row.statusLabel || '').includes('完工入库')
}

function sumDesignItemCount(rows = []) {
  return rows.reduce((total, item) => total + Number(item.itemCount || 0), 0)
}

function countDistinctDesignMolds(rows = []) {
  return new Set(rows.map(item => item.moldNo).filter(Boolean)).size
}

function designStatusPreview(rows = [], fallback = '按设计清单流转') {
  const statuses = [...new Set(rows.map(item => item.statusLabel).filter(Boolean))]
  return statuses.length ? statuses.slice(0, 2).join('、') : fallback
}

function designSourcePreview(rows = [], fallback = '按设计来源跟进') {
  const sources = [...new Set(rows.map(item => item.sourceLabel).filter(Boolean))]
  return sources.length ? sources.slice(0, 2).join('、') : fallback
}

function designRepairPreview(rows = []) {
  const molds = [...new Set(rows.map(item => item.moldNo || item.title).filter(Boolean))]
  return molds.length ? molds.slice(0, 2).join('、') : '修模、改模上传后自动上报'
}

function qualityWorkOrderQuantityPreview(rows = []) {
  const quantity = rows.reduce((total, item) => {
    const completed = Number(item.completedQuantity || 0)
    const qualified = Number(item.qualifiedQuantity || 0)
    const unqualified = Number(item.unqualifiedQuantity || 0)
    const pending = completed > 0 ? Math.max(completed - qualified - unqualified, 0) : Number(item.planQuantity || 0)
    return total + pending
  }, 0)
  return quantity > 0 ? `${formatNumber(quantity)} 件` : '按待检工单统计'
}

function qualityWorkOrderPreview(rows = []) {
  const texts = rows
    .slice(0, 2)
    .map(item => [item.orderNo || item.title, item.partNo || item.partName].filter(Boolean).join(' / '))
    .filter(Boolean)
  return texts.length ? `${texts.join('、')}${rows.length > 2 ? ' 等' : ''}` : '完工后等待质检'
}

function qualityWorkOrderActivityText(item = {}) {
  const quantityText = qualityWorkOrderQuantityPreview([item])
  const timeText = formatTime(item.updatedAt || item.createdAt)
  return `待检 ${quantityText}${timeText !== '-' ? ` · ${timeText}` : ''}`
}

function qualityExceptionTypeLabel(value) {
  const map = {
    quality: '质量异常',
    quality_inspection: '检验不合格',
    mold_repair_modify: '修模改模',
    material_quality: '来料质量',
    processing_error: '加工异常',
    hardware: '五金异常'
  }
  return map[value] || value || ''
}

function qualityExceptionStatusLabel(value) {
  const map = {
    open: '待处理',
    processing: '处理中',
    closed: '已关闭'
  }
  return map[value] || value || ''
}

function isClosedQualityException(item = {}) {
  return ['closed', 'done', 'resolved'].includes(String(item.status || '').toLowerCase())
}

function isQualityRepairException(item = {}) {
  const text = [
    item.type,
    item.description,
    item.subtitle,
    item.needRepair ? 'repair' : '',
    item.needRemold ? 'remold' : ''
  ].filter(Boolean).join(' ').toLowerCase()
  return ['repair', 'remold', '返修', '修模', '改模', '整修'].some(keyword => text.includes(keyword))
}

function qualityExceptionPreview(rows = [], fallback = '质量异常等待闭环') {
  const texts = rows
    .slice(0, 2)
    .map(item => item.title || item.partNo || item.moldNo)
    .filter(Boolean)
  return texts.length ? `${texts.join('、')}${rows.length > 2 ? ' 等' : ''}` : fallback
}

function qualityExceptionActivityText(item = {}) {
  const label = qualityExceptionStatusLabel(item.status) || '待处理'
  const timeText = formatTime(item.createdAt)
  return `${label}${timeText !== '-' ? ` · ${timeText}` : ''}`
}

function countIncompleteCheckRows(rows = []) {
  return rows.filter(item => Number(item.checkResult) !== 1).length
}

function qualityCheckPreview(rows = []) {
  const texts = rows
    .slice(0, 2)
    .map(item => {
      const rateText = Number.isFinite(Number(item.completeRate)) ? `${formatNumber(item.completeRate)}%` : ''
      return [item.checkNo || item.moldNo || item.title, rateText].filter(Boolean).join(' / ')
    })
    .filter(Boolean)
  return texts.length ? `${texts.join('、')}${rows.length > 2 ? ' 等' : ''}` : '按齐套结果跟进'
}

function inboundStatusLabel(status) {
  const map = {
    0: '待入库',
    1: '已入库',
    2: '已取消'
  }
  return map[Number(status)] || ''
}

function allocationStatusLabel(status) {
  const map = {
    0: '已分配',
    1: '已领料',
    2: '已消耗'
  }
  return map[Number(status)] || ''
}

function warehouseInventoryTypeLabel(value) {
  const map = {
    semi_finished: '半成品',
    finished: '成品'
  }
  return map[value] || value || ''
}

function warehouseQualityStatusLabel(value) {
  const map = {
    pending_quality: '待质检',
    qualified: '合格',
    unqualified: '不合格'
  }
  return map[value] || value || ''
}

function warehouseQuantityPreview(rows = [], prefix = '数量') {
  const quantity = rows.reduce((total, item) => total + Number(item.quantity || 0), 0)
  return quantity > 0 ? `${prefix} ${formatNumber(quantity)}` : '按当前列表统计'
}

function warehouseStatusPreview(rows = [], fallback = '按状态跟进') {
  const statuses = [...new Set(rows.map(item => item.statusLabel).filter(Boolean))]
  return statuses.length ? statuses.slice(0, 2).join('、') : fallback
}

function warehouseInboundStatusPreview(rows = []) {
  const assignments = [...new Set(rows.map(item => item.assignmentStatusLabel || item.statusLabel).filter(Boolean))]
  return assignments.length ? assignments.slice(0, 2).join('、') : '按入库单状态跟进'
}

function isWarehouseInboundPendingAssignment(row = {}) {
  const status = String(row.assignmentStatus || '').trim()
  if (['pending_allocation', 'partially_allocated', 'mixed_assignment'].includes(status)) return true
  if (['fully_allocated', 'auto_assigned'].includes(status)) return false
  const label = String(row.assignmentStatusLabel || '').trim()
  return label.includes('未分配') || label.includes('部分') || label.includes('混合')
}

function warehouseInventoryTypePreview(rows = []) {
  const types = [...new Set(rows.map(item => item.inventoryTypeLabel).filter(Boolean))]
  return types.length ? types.slice(0, 2).join('、') : '半成品 / 成品库存'
}

function permissionAwareValue(hasAccess, value) {
  return hasAccess ? formatNumber(value) : '-'
}

function permissionAwareText(hasAccess, rows = [], emptyText = '暂无数据') {
  return hasAccess ? purchasePreviewText(rows, emptyText) : '未开通对应查看权限'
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
    .filter(node => node.children.length || (!node.disabled && canViewQuickEntry(node)))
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

function hasAnyPermission(permissions = []) {
  return permissions.some(permission => hasPermission(permission))
}

function canViewDefaultQuickEntry(entry = {}) {
  const hasEntryPermission = Array.isArray(entry.permissions)
    ? hasAnyPermission(entry.permissions)
    : hasPermission(entry.permission)
  return hasEntryPermission && canViewQuickEntry(entry)
}

function canViewQuickEntry(entry = {}) {
  return canViewWorkbenchDomain(entry.domain || resolveQuickEntryDomain(entry))
}

function resolveQuickEntryDomain(entry = {}) {
  const text = [
    entry.key,
    entry.label,
    entry.path,
    entry.permission,
    entry.route?.path,
    entry.route?.name
  ].filter(Boolean).join(' ').toLowerCase()

  if (text.includes('supplier:') || text.includes('/supplier/') || ['供应商', '供应商门户'].some(keyword => text.includes(keyword))) return 'supplier'
  if (isPurchaseBusinessType(text) || ['采购', '物料'].some(keyword => text.includes(keyword))) return 'purchase'
  if (['设计', '设变'].some(keyword => text.includes(keyword)) || text.includes('design')) return 'design'
  if (
    text.includes('abnormal') ||
    text.includes('exception') ||
    ['异常', '整修', '修模', '改模'].some(keyword => text.includes(keyword))
  ) {
    return 'abnormal'
  }
  if (
    isProductionBusinessType(text) ||
    ['工单', '生产', '排产', '报工'].some(keyword => text.includes(keyword))
  ) {
    return 'production'
  }
  if (text.includes('quality') || ['质检', '质量'].some(keyword => text.includes(keyword))) return 'quality'
  if (['销售', '客户'].some(keyword => text.includes(keyword))) return 'sales'
  if (['仓库', '入库', '库存'].some(keyword => text.includes(keyword))) return 'warehouse'
  if (['出库', '发货'].some(keyword => text.includes(keyword))) return 'outbound'
  if (['设备', '机台'].some(keyword => text.includes(keyword))) return 'equipment'
  return 'workflow'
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
    design_change: '设变申请',
    material_inbound: '采购入库',
    bom_pending_purchase: '待采购物料',
    supplier_delivery: '供应商交付',
    repair_order: '整修待办',
    production_exception: '生产异常',
    work_order: '工单处理'
  }[value] || '流程'
}

function workflowTodoCategory(item) {
  const businessType = String(item.businessType || '')
  if (businessType.includes('purchase')) return 'purchase'
  if (businessType.includes('material_inbound') || businessType.includes('bom_pending_purchase')) return 'purchase'
  if (businessType.includes('repair') || businessType.includes('abnormal') || businessType.includes('exception')) return 'abnormal'
  if (businessType.includes('work_order') || businessType.includes('production') || businessType.includes('trial_mold') || businessType.includes('assembly')) return 'work_order'
  if (businessType.includes('delivery')) return 'sales'
  if (businessType.includes('quality')) return 'quality'
  if (businessType.includes('warehouse')) return 'warehouse'
  if (businessType.includes('outbound')) return 'outbound'
  return 'workflow'
}

function todoBusinessType(item = {}) {
  return String(item.raw?.businessType ?? item.raw?.business_type ?? item.businessType ?? '').trim()
}

function isPurchaseBusinessType(value) {
  const businessType = String(value || '')
  return [
    'purchase',
    'material_inbound',
    'bom_pending_purchase',
    'supplier_delivery'
  ].some(keyword => businessType.includes(keyword))
}

function isProductionBusinessType(value) {
  const businessType = String(value || '')
  return [
    'work_order',
    'production',
    'repair',
    'abnormal',
    'trial_mold',
    'assembly'
  ].some(keyword => businessType.includes(keyword))
}

function resolveReminderDomain(item) {
  const businessType = todoBusinessType(item)
  if (isPurchaseBusinessType(businessType) || item.category === 'purchase') return 'purchase'
  if (businessType.includes('design') || item.category === 'design' || item.source === 'design_order') return 'design'
  if (businessType.includes('delivery') || item.category === 'sales') return 'sales'
  if (businessType.includes('quality') || item.category === 'quality') return 'quality'
  if (businessType.includes('warehouse') || item.category === 'warehouse') return 'warehouse'
  if (businessType.includes('outbound') || item.category === 'outbound') return 'outbound'
  if (businessType.includes('equipment') || item.category === 'equipment') return 'equipment'
  if (businessType.includes('supplier') || item.category === 'supplier' || String(item.source || '').startsWith('supplier_')) return 'supplier'
  if (
    businessType.includes('abnormal') ||
    businessType.includes('exception') ||
    businessType.includes('repair') ||
    item.category === 'abnormal'
  ) {
    return 'abnormal'
  }
  if (
    item.source === 'work_order' ||
    isProductionBusinessType(businessType) ||
    item.category === 'work_order'
  ) {
    return 'production'
  }
  return 'workflow'
}

function canViewTodoItem(item) {
  return canViewReminderDomain(resolveReminderDomain(item))
}

function canShowTodoItem(item) {
  if (!canViewTodoItem(item)) return false
  if (!shouldAcknowledgeWorkbenchTodoOnView(item)) return true
  return !isWorkbenchReminderItemAcknowledged(item)
}

function operationBusinessText(item = {}) {
  const raw = item.raw || {}
  return [
    item.type,
    item.title,
    item.action,
    item.orderNo,
    item.objectName,
    raw.businessType,
    raw.business_type,
    raw.businessNo,
    raw.business_no,
    raw.messageSource,
    raw.messageType,
    raw.title,
    raw.contentPreview,
    raw.content
  ].filter(Boolean).join(' ').toLowerCase()
}

function resolveOperationDomain(item = {}) {
  const text = operationBusinessText(item)
  if (text.includes('supplier:') || text.includes('/supplier/') || ['供应商', '供应商门户'].some(keyword => text.includes(keyword))) return 'supplier'
  if (isPurchaseBusinessType(text) || ['采购', '物料'].some(keyword => text.includes(keyword))) return 'purchase'
  if (text.includes('quality') || ['质检', '质量'].some(keyword => text.includes(keyword))) return 'quality'
  if (
    text.includes('abnormal') ||
    text.includes('exception') ||
    text.includes('repair') ||
    ['异常', '整修', '修模', '改模'].some(keyword => text.includes(keyword))
  ) {
    return 'abnormal'
  }
  if (['work_order', 'work_report'].includes(item.type)) return 'production'
  if (
    isProductionBusinessType(text) ||
    ['工单', '生产', '排产', '报工'].some(keyword => text.includes(keyword))
  ) {
    return 'production'
  }
  if (['销售', '客户', '交付'].some(keyword => text.includes(keyword))) return 'sales'
  if (['仓库', '入库', '库存'].some(keyword => text.includes(keyword))) return 'warehouse'
  if (['出库', '发货'].some(keyword => text.includes(keyword))) return 'outbound'
  if (['设备', '机台'].some(keyword => text.includes(keyword))) return 'equipment'
  return 'workflow'
}

function canViewOperationItem(item) {
  const domain = resolveOperationDomain(item)
  if (domain === 'purchase') return canViewReminderDomain('purchase')
  if (domain === 'production') return canViewReminderDomain('production')
  if (domain === 'abnormal') return canViewReminderDomain('abnormal')
  if (domain === 'quality') return canViewReminderDomain('quality')
  if (domain === 'design') return canViewReminderDomain('design')
  if (domain === 'sales') return canViewReminderDomain('sales')
  if (domain === 'warehouse') return canViewReminderDomain('warehouse')
  if (domain === 'equipment') return canViewReminderDomain('equipment')
  if (domain === 'outbound') return canViewReminderDomain('outbound')
  if (domain === 'supplier') return canViewReminderDomain('supplier')
  return item.type === 'message' ? canViewMessage.value : canViewTodo.value
}

function canViewReminderDomain(domain) {
  if (isAdminRole.value) {
    if (domain === 'purchase') return canViewPurchaseDomain.value || canViewTodo.value
    if (domain === 'production') return canViewProductionDomain.value || canViewWorkOrder.value
    if (domain === 'abnormal') return canViewProductionDomain.value || canViewWorkOrder.value || canViewTodo.value
    return canViewTodo.value
  }
  return canViewWorkbenchDomain(domain)
}

function canViewWorkbenchDomain(domain) {
  if (isAdminRole.value) return true
  if (!domain || domain === 'workflow') return canViewTodo.value || canViewMessage.value
  if (domain === 'purchase') return hasPurchaseResponsibility.value
  if (domain === 'production') return hasProductionResponsibility.value
  if (domain === 'abnormal') return hasAbnormalResponsibility.value
  if (domain === 'sales') return hasSalesResponsibility.value
  if (domain === 'quality') return hasQualityResponsibility.value
  if (domain === 'design') return hasDesignResponsibility.value
  if (domain === 'warehouse') return hasWarehouseResponsibility.value
  if (domain === 'equipment') return hasEquipmentResponsibility.value
  if (domain === 'outbound') return hasOutboundResponsibility.value || hasWarehouseResponsibility.value
  if (domain === 'supplier') return hasSupplierResponsibility.value
  return !hasExplicitWorkbenchResponsibility.value
}

function reminderDomainLabel(domain) {
  return {
    purchase: '采购待办',
    production: '生产管理待办',
    abnormal: '异常待办',
    quality: '品质待办',
    sales: '销售待办',
    warehouse: '仓库待办',
    equipment: '设备待办',
    outbound: '出库待办',
    design: '设计待办',
    supplier: '供应商待办',
    workflow: '流程待办'
  }[domain] || '待办'
}

function normalizeReminderKeyPart(value) {
  return String(value ?? '')
    .trim()
    .replace(/[|,]/g, '_')
}

function buildWorkbenchReminderItemKey(item = {}, domain = resolveReminderDomain(item)) {
  const raw = item.raw || {}
  const identity = (
    raw.id ??
    raw.orderNo ??
    raw.order_no ??
    raw.businessNo ??
    raw.business_no ??
    raw.taskId ??
    raw.task_id ??
    item.id ??
    item.title
  )
  const statusParts = [
    item.label,
    raw.status,
    raw.statusLabel,
    raw.status_label,
    raw.scheduleStatus,
    raw.schedule_status,
    raw.abnormalStatus,
    raw.abnormal_status,
    raw.rescheduleRequestStatus,
    raw.reschedule_request_status,
    raw.nodeName,
    raw.node_name
  ]
  return [
    domain,
    item.source || 'todo',
    identity,
    ...statusParts
  ].map(normalizeReminderKeyPart).filter(Boolean).join(':')
}

function buildWorkbenchReminderGroups(rows = visibleTodoRows.value) {
  const groups = new Map()
  rows.forEach(item => {
    const domain = resolveReminderDomain(item)
    if (!groups.has(domain)) {
      groups.set(domain, {
        domain,
        label: reminderDomainLabel(domain),
        items: []
      })
    }
    groups.get(domain).items.push(item)
  })
  return Array.from(groups.values()).filter(group => group.items.length)
}

function workflowTodoActivityText(item = {}) {
  const time = item.createdAt || item.created_at || item.createTime || item.create_time
  const node = item.nodeName || item.node_name || '当前节点'
  return `待办节点：${node}${time ? ` · ${formatTime(time)}` : ''}`
}

function workOrderTodoActivityText(item = {}) {
  const orderNo = String(item.orderNo || '').trim()
  const latestAction = orderNo
    ? latestOperationRows.value.find(row => String(row.orderNo || '').trim() === orderNo)
    : null
  if (latestAction) {
    return `最近动态：${latestAction.action || '更新'} · ${latestAction.operatorName || '系统'} · ${formatTime(latestAction.time || latestAction.createTime)}`
  }
  if (Number(item.rescheduleRequestStatus) === 1) return '最近动态：等待排产调整'
  if ([1, 2, 3, 4].includes(Number(item.abnormalStatus))) return '最近动态：异常待处理'
  if (Number(item.scheduleStatus) === 0) return '最近动态：等待排产'
  return ''
}

function workbenchReminderStorageKey() {
  const userKey = workbenchReminderUserKey()
  if (!userKey) return ''
  return `${WORKBENCH_REMINDER_ACK_KEY_PREFIX}:${userKey}`
}

function workbenchReminderUserKey() {
  return [userStore.id, userStore.name, userStore.deptId].filter(value => value !== undefined && value !== null && value !== '').join(':')
}

function workbenchReminderSessionKey(signature) {
  const userKey = workbenchReminderUserKey()
  return userKey && signature ? `${WORKBENCH_REMINDER_ACK_KEY_PREFIX}:session:${userKey}:${signature}` : ''
}

function workbenchReminderItemStorageKey() {
  const userKey = workbenchReminderUserKey()
  if (!userKey) return ''
  return `${WORKBENCH_REMINDER_ITEM_ACK_KEY_PREFIX}:${userKey}`
}

function readLocalWorkbenchReminderItemKeys() {
  if (typeof window === 'undefined') return []
  const storageKey = workbenchReminderItemStorageKey()
  if (!storageKey) return []
  try {
    const stored = JSON.parse(window.localStorage.getItem(storageKey) || '{}')
    const itemKeys = Array.isArray(stored) ? stored : stored.itemKeys
    return Array.isArray(itemKeys) ? itemKeys.filter(Boolean) : []
  } catch {
    return []
  }
}

function mergeLocalWorkbenchReminderItemKeys(itemKeys = []) {
  if (typeof window === 'undefined') return []
  const storageKey = workbenchReminderItemStorageKey()
  if (!storageKey) return []
  const currentKeys = readLocalWorkbenchReminderItemKeys()
  const mergedKeys = [...new Set([...currentKeys, ...itemKeys].filter(Boolean))]
    .slice(-WORKBENCH_REMINDER_ITEM_ACK_LIMIT)
  if (
    mergedKeys.length !== currentKeys.length ||
    mergedKeys.some((key, index) => key !== currentKeys[index])
  ) {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify({
        itemKeys: mergedKeys,
        acknowledgedAt: new Date().toISOString()
      }))
      workbenchReminderItemAckVersion.value += 1
    } catch {}
  }
  return mergedKeys
}

function isWorkbenchReminderItemAcknowledged(item) {
  workbenchReminderItemAckVersion.value
  const itemKey = buildWorkbenchReminderItemKey(item)
  if (!itemKey) return false
  return readLocalWorkbenchReminderItemKeys().includes(itemKey)
}

function workbenchActivityStorageKey() {
  const userKey = workbenchReminderUserKey()
  if (!userKey) return ''
  return `${WORKBENCH_ACTIVITY_ACK_KEY_PREFIX}:${userKey}`
}

function buildWorkbenchActivityKey(item = {}) {
  const raw = item.raw || {}
  const identity = (
    item.id ??
    raw.messageKey ??
    raw.messageId ??
    raw.message_id ??
    raw.businessNo ??
    raw.business_no ??
    item.orderNo ??
    raw.orderNo ??
    raw.order_no ??
    item.objectName ??
    item.title
  )
  return [
    resolveOperationDomain(item),
    item.type || 'activity',
    identity,
    item.action,
    item.time || item.createTime || raw.createTime || raw.create_time
  ].map(normalizeReminderKeyPart).filter(Boolean).join(':')
}

function readLocalWorkbenchActivityKeys() {
  if (typeof window === 'undefined') return []
  const storageKey = workbenchActivityStorageKey()
  if (!storageKey) return []
  try {
    const stored = JSON.parse(window.localStorage.getItem(storageKey) || '{}')
    const itemKeys = Array.isArray(stored) ? stored : stored.itemKeys
    return Array.isArray(itemKeys) ? itemKeys.filter(Boolean) : []
  } catch {
    return []
  }
}

function mergeLocalWorkbenchActivityKeys(itemKeys = []) {
  if (typeof window === 'undefined') return []
  const storageKey = workbenchActivityStorageKey()
  if (!storageKey) return []
  const currentKeys = readLocalWorkbenchActivityKeys()
  const mergedKeys = [...new Set([...currentKeys, ...itemKeys].filter(Boolean))]
    .slice(-WORKBENCH_ACTIVITY_ACK_LIMIT)
  if (
    mergedKeys.length !== currentKeys.length ||
    mergedKeys.some((key, index) => key !== currentKeys[index])
  ) {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify({
        itemKeys: mergedKeys,
        acknowledgedAt: new Date().toISOString()
      }))
      workbenchActivityAckVersion.value += 1
    } catch {}
  }
  return mergedKeys
}

function isWorkbenchActivityAcknowledged(item) {
  workbenchActivityAckVersion.value
  const itemKey = buildWorkbenchActivityKey(item)
  if (!itemKey) return false
  return readLocalWorkbenchActivityKeys().includes(itemKey)
}

function acknowledgeWorkbenchActivity(item) {
  const itemKey = buildWorkbenchActivityKey(item)
  if (!itemKey) return
  mergeLocalWorkbenchActivityKeys([itemKey])
}

function buildWorkbenchReminderSignature(groups = buildWorkbenchReminderGroups()) {
  return buildWorkbenchReminderItemKeys(groups).join('|')
}

function buildWorkbenchReminderItemKeys(groups = buildWorkbenchReminderGroups()) {
  return groups
    .flatMap(group => group.items.map(item => buildWorkbenchReminderItemKey(item, group.domain)))
    .filter(Boolean)
    .sort()
}

function isLocalWorkbenchReminderAcknowledged(signature) {
  if (typeof window === 'undefined' || !signature) return false
  const storageKey = workbenchReminderStorageKey()
  const sessionKey = workbenchReminderSessionKey(signature)
  const currentItemKeys = buildWorkbenchReminderItemKeys()
  try {
    if (sessionKey && window.sessionStorage.getItem(sessionKey) === '1') return true
    if (!storageKey) return false
    const stored = JSON.parse(window.localStorage.getItem(storageKey) || '{}')
    if (stored.signature === signature) return true
    const storedItemKeys = Array.isArray(stored.itemKeys) ? stored.itemKeys : []
    return currentItemKeys.length > 0 && currentItemKeys.every(key => storedItemKeys.includes(key))
  } catch {
    return false
  }
}

function markLocalWorkbenchReminderAcknowledged(signature, itemKeys = buildWorkbenchReminderItemKeys()) {
  if (typeof window === 'undefined') return
  if (!signature) return
  const storageKey = workbenchReminderStorageKey()
  const sessionKey = workbenchReminderSessionKey(signature)
  mergeLocalWorkbenchReminderItemKeys(itemKeys)
  try {
    if (storageKey) {
      window.localStorage.setItem(storageKey, JSON.stringify({
        signature,
        itemKeys,
        acknowledgedAt: new Date().toISOString()
      }))
    }
    if (sessionKey) {
      window.sessionStorage.setItem(sessionKey, '1')
    }
  } catch {}
}

async function isWorkbenchReminderAcknowledged(signature) {
  if (!signature) return false
  if (isLocalWorkbenchReminderAcknowledged(signature)) return true
  const itemKeys = buildWorkbenchReminderItemKeys()
  try {
    const response = await getWorkbenchReminderAck(signature, itemKeys)
    const data = responseData(response)
    mergeLocalWorkbenchReminderItemKeys(data?.itemKeys || data?.item_keys || [])
    const acknowledged = Boolean(data?.acknowledged)
    if (acknowledged) markLocalWorkbenchReminderAcknowledged(signature, itemKeys)
    return acknowledged
  } catch {
    return false
  }
}

async function acknowledgeWorkbenchReminder(groups) {
  const signature = buildWorkbenchReminderSignature(groups)
  const itemKeys = buildWorkbenchReminderItemKeys(groups)
  if (!signature) return
  if (isLocalWorkbenchReminderAcknowledged(signature)) return
  if (workbenchReminderAckPending.has(signature)) return

  workbenchReminderAckPending.add(signature)
  markLocalWorkbenchReminderAcknowledged(signature, itemKeys)
  try {
    await acknowledgeWorkbenchReminderAck(signature, itemKeys)
  } catch {
  } finally {
    window.setTimeout(() => {
      workbenchReminderAckPending.delete(signature)
    }, 1200)
  }
}

function shouldAcknowledgeWorkbenchTodoOnView(item) {
  return [
    'work_order',
    'design_order',
    'quality_work_order',
    'quality_inventory',
    'quality_exception',
    'supplier_order_accept',
    'supplier_order_delivery',
    'supplier_process_confirm',
    'supplier_delivery_exception'
  ].includes(item?.source)
}

async function acknowledgeWorkbenchReminderItem(item) {
  if (!shouldAcknowledgeWorkbenchTodoOnView(item)) return
  const itemKey = buildWorkbenchReminderItemKey(item)
  if (!itemKey) return

  const localItemKeys = mergeLocalWorkbenchReminderItemKeys([itemKey])
  closeActiveWorkbenchReminder({ acknowledge: false })
  try {
    const response = await getWorkbenchReminderAck(itemKey, [itemKey])
    const data = responseData(response)
    const storedItemKeys = data?.itemKeys || data?.item_keys || []
    const mergedItemKeys = mergeLocalWorkbenchReminderItemKeys([...storedItemKeys, ...localItemKeys, itemKey])
    await acknowledgeWorkbenchReminderAck(itemKey, mergedItemKeys)
  } catch {}
}

function closeActiveWorkbenchReminder(options = {}) {
  if (typeof window === 'undefined') return
  const closeReminder = window[WORKBENCH_REMINDER_CLOSE_KEY]
  if (typeof closeReminder === 'function') {
    suppressWorkbenchReminderCloseAck = options.acknowledge === false
    closeReminder()
  }
  window[WORKBENCH_REMINDER_CLOSE_KEY] = null
}

async function showWorkbenchTodoReminder() {
  if (workbenchReminderShown) return

  let groups = workbenchReminderGroups.value
  if (!groups.length) return
  if (!workbenchReminderUserKey()) return
  let signature = buildWorkbenchReminderSignature(groups)
  const itemAckVersion = workbenchReminderItemAckVersion.value
  if (await isWorkbenchReminderAcknowledged(signature)) return
  if (itemAckVersion !== workbenchReminderItemAckVersion.value) {
    groups = workbenchReminderGroups.value
    if (!groups.length) return
    signature = buildWorkbenchReminderSignature(groups)
    if (await isWorkbenchReminderAcknowledged(signature)) return
  }

  workbenchReminderShown = true
  closeActiveWorkbenchReminder()
  let reminderNotification = null
  const closeReminder = () => {
    reminderNotification?.close()
    if (typeof window !== 'undefined' && window[WORKBENCH_REMINDER_CLOSE_KEY] === closeReminder) {
      window[WORKBENCH_REMINDER_CLOSE_KEY] = null
    }
  }
  reminderNotification = ElNotification({
    title: '待办提醒',
    type: 'warning',
    position: 'bottom-right',
    duration: 0,
    customClass: 'workbench-todo-notification',
    onClose: () => {
      if (suppressWorkbenchReminderCloseAck) {
        suppressWorkbenchReminderCloseAck = false
        return
      }
      void acknowledgeWorkbenchReminder(groups)
    },
    message: h('div', { class: 'workbench-reminder' }, [
      ...groups.map(group => h('div', { class: 'workbench-reminder__group' }, [
        h('strong', `${group.label} ${group.items.length} 条`),
        h(
          'span',
          `：${group.items.slice(0, 2).map(item => item.title).join('、')}${group.items.length > 2 ? ' 等' : ''}`
        )
      ])),
      h('div', { class: 'workbench-reminder__actions' }, [
        h(
          'button',
          {
            type: 'button',
            class: 'workbench-reminder__button workbench-reminder__button--plain',
            onClick: event => {
              event.stopPropagation()
              void acknowledgeWorkbenchReminder(groups)
              closeReminder()
            }
          },
          '稍后处理'
        ),
        h(
          'button',
          {
            type: 'button',
            class: 'workbench-reminder__button workbench-reminder__button--primary',
            onClick: event => {
              event.stopPropagation()
              void acknowledgeWorkbenchReminder(groups)
              closeReminder()
              openTodo(groups[0].items[0])
            }
          },
          '立刻处理'
        )
      ])
    ])
  })
  if (typeof window !== 'undefined') {
    window[WORKBENCH_REMINDER_CLOSE_KEY] = closeReminder
  }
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

function openActionCenterPrimary() {
  if (activeActionCenterMode.value === 'activity') {
    if (visibleActivityRows.value.length) {
      openOperation(visibleActivityRows.value[0])
      return
    }
    if (canViewProductionDomain.value) {
      navigate({ path: '/production/workOrder' })
      return
    }
    goToApprovalMessage()
    return
  }

  if (filteredTodoRows.value.length) {
    openTodo(filteredTodoRows.value[0])
    return
  }
  goToMyTodo()
}

function selectSummary(item) {
  activeActionCenterMode.value = item.mode || 'todo'
  if (item.mode !== 'activity') {
    activeTodoTab.value = item.tab || 'all'
  }
}

function resetTodoProcessForm() {
  todoProcessForm.action = 'approve'
  todoProcessForm.comment = ''
  workflowProcessDetail.value = { instance: null, records: [] }
}

async function openTodoProcess(item) {
  activeProcessTodo.value = item
  resetTodoProcessForm()
  todoProcessOpen.value = true
  if (item?.source !== 'workflow') return

  const instanceId = item.raw?.instanceId || item.raw?.instance_id
  if (!instanceId) return
  todoProcessLoading.value = true
  try {
    const response = await getProcessInstanceDetail(instanceId)
    workflowProcessDetail.value = response?.data || { instance: null, records: [] }
  } catch (error) {
    ElMessage.warning(error?.message || '流程详情加载失败，可直接提交处理意见')
  } finally {
    todoProcessLoading.value = false
  }
}

function closeTodoProcess() {
  todoProcessOpen.value = false
  activeProcessTodo.value = null
  resetTodoProcessForm()
}

function processTodoSourceLabel(item = {}) {
  if (item.source === 'workflow') return businessTypeLabel(item.raw?.businessType || item.raw?.business_type)
  if (item.source === 'design_order') return '设计订单'
  if (item.source === 'quality_work_order') return '待质检工单'
  if (item.source === 'quality_inventory') return '库存质检'
  if (item.source === 'quality_exception') return '质量异常'
  if (item.raw?.todoType === 'repair_order') return '整修待办'
  return '工单事项'
}

function processTodoBlockedTitle(item = {}) {
  if (item.source === 'design_order') return '设计订单等待主管审批'
  if (Number(item.raw?.rescheduleRequestStatus) === 1) return '重排需要排产确认'
  if (Number(item.raw?.scheduleStatus) === 0) return '排产需要计划参数'
  if (item.raw?.todoType === 'repair_order') return '整修需要处理记录'
  if ([1, 2, 3, 4].includes(Number(item.raw?.abnormalStatus))) return '异常需要闭环依据'
  return '该事项暂不支持一键处理'
}

function processTodoBlockedText(item = {}) {
  if (item.source === 'design_order') {
    return '该设计订单尚未转采购审批，请进入设计订单页面确认清单后再审批。'
  }
  if (Number(item.raw?.rescheduleRequestStatus) === 1) {
    return '当前重排处理需要确认后续排产安排。现有接口直接处理后仍可能被异常状态继续捞入待办，所以这里先不做假处理。'
  }
  if (Number(item.raw?.scheduleStatus) === 0) {
    return '待排产工单需要计划开始时间、结束时间、优先级等排产参数，不能只点一次就安全完成。'
  }
  if (item.raw?.todoType === 'repair_order') {
    return '整修事项需要记录处理过程、结论或责任信息，当前工作台只展示提醒，不直接改业务状态。'
  }
  if ([1, 2, 3, 4].includes(Number(item.raw?.abnormalStatus))) {
    return '异常处理需要判断原因和处置结果，缺少闭环接口前不在工作台直接更新状态。'
  }
  return '这个待办还没有明确的无参数处理接口，暂时只在工作台内展示，不自动跳转页面。'
}

async function submitTodoProcess() {
  const item = activeProcessTodo.value
  if (!item || item.source !== 'workflow') return
  const taskId = item.raw?.id
  if (!taskId) {
    ElMessage.warning('未获取到待办任务 ID')
    return
  }

  todoProcessSubmitting.value = true
  try {
    await approve({
      taskId,
      action: todoProcessForm.action,
      comment: todoProcessForm.comment
    })
    ElMessage.success('处理成功')
    closeTodoProcess()
    await loadWorkbench()
    await messageStore.fetchManagementCounts()
  } catch (error) {
    if (isStaleWorkflowTodoError(error)) {
      closeTodoProcess()
      await loadWorkbench()
      await messageStore.fetchManagementCounts()
    }
  } finally {
    todoProcessSubmitting.value = false
  }
}

function isStaleWorkflowTodoError(error) {
  const message = String(error?.message || error || '')
  return message.includes('采购申请不存在') || message.includes('已失效')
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
  acknowledgeWorkbenchActivity(item)
  if (item.type === 'message' && item.raw) {
    openMessage(item.raw)
    return
  }
  navigate({ path: '/production/workOrder' })
}

function openTodo(item) {
  void acknowledgeWorkbenchReminderItem(item)
  if (item?.source === 'design_order') {
    navigate({ path: '/design/order' })
    return
  }
  if (item?.source === 'quality_work_order') {
    navigate({ path: '/production/workOrder', query: { status: 5 } })
    return
  }
  if (item?.source === 'quality_inventory') {
    navigate({ path: '/warehouse/partInventory', query: { status: 'pending_quality' } })
    return
  }
  if (item?.source === 'quality_exception') {
    navigate({ path: '/scheduling/planning/exception-center', query: { sourceType: 'quality', exceptionId: item.raw?.id } })
    return
  }
  if (['supplier_order_accept', 'supplier_order_delivery', 'supplier_process_confirm'].includes(item?.source)) {
    navigate({ path: '/supplier/order', query: { orderNo: item.raw?.orderNo || item.title } })
    return
  }
  if (item?.source === 'supplier_delivery_exception') {
    navigate({ path: '/supplier/deliveryException' })
    return
  }
  openTodoProcess(item)
  if (item.route?.path) {
    navigate(item.route)
    return
  }
  navigate({ path: '/production/workOrder' })
}

function openTool(tool) {
  if (tool.key === 'partStatus') {
    openPartStatusDialog()
    return
  }
  ElMessage.info(`${tool.label}暂未接入`)
}

function openPartStatusDialog() {
  partStatusDialogOpen.value = true
}

function submitPartStatusQuery() {
  if (!partStatusQuery.moldNo || !partStatusQuery.partNo) {
    ElMessage.warning('请先填写模具号和零件号')
    return
  }
  const query = {
    moldNo: partStatusQuery.moldNo,
    partNo: partStatusQuery.partNo
  }
  if (partStatusQuery.projectNo) {
    query.projectNo = partStatusQuery.projectNo
  }
  partStatusDialogOpen.value = false
  navigate({ path: '/part-status/query', query })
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

async function loadWorkbench(options = {}) {
  const { showReminder = false } = options
  loading.value = true
  try {
    const [
      todoResult,
      unreadResult,
      unreadApprovalResult,
      latestMessageResult,
      workOrderResult,
      bomResult,
      purchaseFollowResult,
      purchaseInboundResult,
      purchaseShippingResult,
      purchaseArrivalResult,
      purchaseExceptionResult,
      warehouseInboundResult,
      warehouseAllocationResult,
      warehouseInventoryResult,
      warehouseSemiFinishedResult,
      warehouseFinishedResult,
      warehouseQualityResult,
      designOrderResult,
      designRepairResult,
      qualityWorkOrderResult,
      qualityInventoryResult,
      qualityExceptionResult,
      qualityPartCheckResult,
      qualityMaterialCheckResult,
      supplierPendingOrderResult,
      supplierAcceptedOrderResult,
      supplierDeliveryExceptionResult
      purchaseWorkbenchResult,
      pendingSupplierOrderResult,
      pendingDeliveryPlanResult
    ] = await Promise.allSettled([
      canViewTodo.value ? getMyTodoList({ pageNum: 1, pageSize: 50 }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread', messageType: 'approval' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 5, readStatus: 'all', messageType: 'approval' }) : Promise.resolve(null),
      canLoadProductionWorkbench.value ? getWorkOrderOverview({ period_type: periodType.value }) : Promise.resolve(null),
      showProductionWorkbench.value ? getWorkOrderBomOverview() : Promise.resolve(null),
      showPurchaseWorkbench.value && canViewPurchaseOrder.value
        ? listPurchaseOrder({ pageNum: 1, pageSize: 5, supplierConfirmStatus: 1 })
        : Promise.resolve(null),
      showPurchaseWorkbench.value && canViewPurchaseOrder.value
        ? listPurchaseOrder({ pageNum: 1, pageSize: 5, status: 3 })
        : Promise.resolve(null),
      showPurchaseWorkbench.value && canViewPurchaseSupplierDelivery.value
        ? listPurchaseSupplierDelivery({ pageNum: 1, pageSize: 5, status: 'shipping' })
        : Promise.resolve(null),
      showPurchaseWorkbench.value && canViewPurchaseSupplierDelivery.value
        ? listPurchaseArrivalConfirm({ pageNum: 1, pageSize: 5, arrivalStatus: 'pending_arrival_confirm' })
        : Promise.resolve(null),
      showPurchaseWorkbench.value && canViewPurchaseSupplierDelivery.value
        ? listPurchaseSupplierDeliveryException({ pageNum: 1, pageSize: 5, processStatus: 'processing' })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewMaterialInbound.value
        ? listMaterialInbound({ pageNum: 1, pageSize: 5 })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewInboundAllocation.value
        ? listInboundAllocation({ pageNum: 1, pageSize: 5, status: 0 })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewPartInventory.value
        ? listPartInventory({ pageNum: 1, pageSize: 5 })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewPartInventory.value
        ? listPartInventory({ pageNum: 1, pageSize: 5, inventoryType: 'semi_finished' })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewPartInventory.value
        ? listPartInventory({ pageNum: 1, pageSize: 5, inventoryType: 'finished' })
        : Promise.resolve(null),
      showWarehouseWorkbench.value && canViewPartInventory.value
        ? listPartInventory({ pageNum: 1, pageSize: 5, status: 'pending_quality' })
        : Promise.resolve(null),
      showDesignWorkbench.value && canViewDesignOrder.value
        ? listDesignOrder({ pageNum: 1, pageSize: 80 })
        : Promise.resolve(null),
      showDesignWorkbench.value && canViewDesignRepairException.value
        ? listProductionException({ type: 'mold_repair_modify', sourceType: 'design', activeOnly: 1, limit: 80 })
        : Promise.resolve(null),
      showQualityWorkbench.value && canViewWorkOrder.value
        ? listWorkOrder({ pageNum: 1, pageSize: 50, status: 5 })
        : Promise.resolve(null),
      showQualityWorkbench.value && canViewPartInventory.value
        ? listPartInventory({ pageNum: 1, pageSize: 50, status: 'pending_quality' })
        : Promise.resolve(null),
      showQualityWorkbench.value && canViewQualityException.value
        ? listProductionException({ sourceType: 'quality', activeOnly: 1, limit: 80 })
        : Promise.resolve(null),
      showQualityWorkbench.value && canViewPartCheck.value
        ? listPartCheckRecord({ pageNum: 1, pageSize: 20 })
        : Promise.resolve(null),
      showQualityWorkbench.value && canViewMaterialCheck.value
        ? listMaterialCheckRecord({ pageNum: 1, pageSize: 20 })
        : Promise.resolve(null),
      showSupplierWorkbench.value && canViewSupplierPurchaseOrder.value
        ? listSupplierPurchaseOrder({ pageNum: 1, pageSize: 20, supplierConfirmStatus: 0 })
        : Promise.resolve(null),
      showSupplierWorkbench.value && canViewSupplierPurchaseOrder.value
        ? listSupplierPurchaseOrder({ pageNum: 1, pageSize: 20, supplierConfirmStatus: 1 })
        : Promise.resolve(null),
      showSupplierWorkbench.value && canViewSupplierDeliveryException.value
        ? listSupplierDeliveryException({ pageNum: 1, pageSize: 20 })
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
    const purchaseFollowRes = purchaseFollowResult.status === 'fulfilled' ? purchaseFollowResult.value : null
    const purchaseInboundRes = purchaseInboundResult.status === 'fulfilled' ? purchaseInboundResult.value : null
    const purchaseShippingRes = purchaseShippingResult.status === 'fulfilled' ? purchaseShippingResult.value : null
    const purchaseArrivalRes = purchaseArrivalResult.status === 'fulfilled' ? purchaseArrivalResult.value : null
    const purchaseExceptionRes = purchaseExceptionResult.status === 'fulfilled' ? purchaseExceptionResult.value : null
    const warehouseInboundRes = warehouseInboundResult.status === 'fulfilled' ? warehouseInboundResult.value : null
    const warehouseAllocationRes = warehouseAllocationResult.status === 'fulfilled' ? warehouseAllocationResult.value : null
    const warehouseInventoryRes = warehouseInventoryResult.status === 'fulfilled' ? warehouseInventoryResult.value : null
    const warehouseSemiFinishedRes = warehouseSemiFinishedResult.status === 'fulfilled' ? warehouseSemiFinishedResult.value : null
    const warehouseFinishedRes = warehouseFinishedResult.status === 'fulfilled' ? warehouseFinishedResult.value : null
    const warehouseQualityRes = warehouseQualityResult.status === 'fulfilled' ? warehouseQualityResult.value : null
    const designOrderRes = designOrderResult.status === 'fulfilled' ? designOrderResult.value : null
    const designRepairRes = designRepairResult.status === 'fulfilled' ? designRepairResult.value : null
    const qualityWorkOrderRes = qualityWorkOrderResult.status === 'fulfilled' ? qualityWorkOrderResult.value : null
    const qualityInventoryRes = qualityInventoryResult.status === 'fulfilled' ? qualityInventoryResult.value : null
    const qualityExceptionRes = qualityExceptionResult.status === 'fulfilled' ? qualityExceptionResult.value : null
    const qualityPartCheckRes = qualityPartCheckResult.status === 'fulfilled' ? qualityPartCheckResult.value : null
    const qualityMaterialCheckRes = qualityMaterialCheckResult.status === 'fulfilled' ? qualityMaterialCheckResult.value : null
    const supplierPendingOrderRes = supplierPendingOrderResult.status === 'fulfilled' ? supplierPendingOrderResult.value : null
    const supplierAcceptedOrderRes = supplierAcceptedOrderResult.status === 'fulfilled' ? supplierAcceptedOrderResult.value : null
    const supplierDeliveryExceptionRes = supplierDeliveryExceptionResult.status === 'fulfilled' ? supplierDeliveryExceptionResult.value : null

    const workflowTodoCount = resolveTotal(todoRes)
    const unreadCount = resolveTotal(unreadRes)
    const unreadApprovalCount = resolveTotal(unreadApprovalRes)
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
    purchaseFollowRows.value = (purchaseFollowRes?.rows || []).map(normalizePurchaseOrderRow)
    purchaseInboundRows.value = (purchaseInboundRes?.rows || []).map(normalizePurchaseOrderRow)
    purchaseShippingRows.value = (purchaseShippingRes?.rows || []).map(normalizePurchaseDeliveryRow)
    purchaseArrivalRows.value = (purchaseArrivalRes?.rows || []).map(normalizePurchaseDeliveryRow)
    purchaseExceptionRows.value = (purchaseExceptionRes?.rows || []).map(normalizePurchaseExceptionRow)
    warehouseInboundRows.value = (warehouseInboundRes?.rows || []).map(normalizeWarehouseInboundRow)
    warehouseAllocationRows.value = (warehouseAllocationRes?.rows || []).map(normalizeWarehouseAllocationRow)
    warehouseInventoryRows.value = (warehouseInventoryRes?.rows || []).map(normalizeWarehouseInventoryRow)
    warehouseSemiFinishedRows.value = (warehouseSemiFinishedRes?.rows || []).map(normalizeWarehouseInventoryRow)
    warehouseFinishedRows.value = (warehouseFinishedRes?.rows || []).map(normalizeWarehouseInventoryRow)
    warehouseQualityRows.value = (warehouseQualityRes?.rows || []).map(normalizeWarehouseInventoryRow)
    designOrderRows.value = (designOrderRes?.rows || []).map(normalizeDesignOrderRow)
    designRepairRows.value = (designRepairRes?.rows || []).map(normalizeDesignRepairRow)
    qualityPendingWorkOrderRows.value = (qualityWorkOrderRes?.rows || []).map(normalizeQualityWorkOrderRow)
    qualityPendingInventoryRows.value = (qualityInventoryRes?.rows || []).map(normalizeWarehouseInventoryRow)
    qualityExceptionRows.value = (qualityExceptionRes?.rows || []).map(normalizeQualityExceptionRow)
    qualityPartCheckRows.value = (qualityPartCheckRes?.rows || []).map(normalizeQualityCheckRow)
    qualityMaterialCheckRows.value = (qualityMaterialCheckRes?.rows || []).map(normalizeQualityCheckRow)
    supplierPendingOrderRows.value = (supplierPendingOrderRes?.rows || []).map(normalizeSupplierOrderRow)
    supplierAcceptedOrderRows.value = (supplierAcceptedOrderRes?.rows || []).map(normalizeSupplierOrderRow)
    supplierDeliveryExceptionRows.value = (supplierDeliveryExceptionRes?.rows || []).map(normalizeSupplierDeliveryExceptionRow)
    purchaseOverviewTotals.value = {
      follow: resolveTotal(purchaseFollowRes),
      inbound: resolveTotal(purchaseInboundRes),
      shipping: resolveTotal(purchaseShippingRes),
      arrival: resolveTotal(purchaseArrivalRes),
      exception: resolveTotal(purchaseExceptionRes)
    }
    warehouseOverviewTotals.value = {
      inbound: resolveTotal(warehouseInboundRes),
      allocation: resolveTotal(warehouseAllocationRes),
      inventory: resolveTotal(warehouseInventoryRes),
      semiFinished: resolveTotal(warehouseSemiFinishedRes),
      finished: resolveTotal(warehouseFinishedRes),
      quality: resolveTotal(warehouseQualityRes)
    }
    designOverviewTotals.value = {
      order: resolveTotal(designOrderRes),
      repair: resolveTotal(designRepairRes)
    }
    qualityOverviewTotals.value = {
      pendingWorkOrder: resolveTotal(qualityWorkOrderRes),
      pendingInventory: resolveTotal(qualityInventoryRes),
      exception: resolveTotal(qualityExceptionRes),
      partCheck: resolveTotal(qualityPartCheckRes),
      materialCheck: resolveTotal(qualityMaterialCheckRes)
    }
    supplierOverviewTotals.value = {
      pendingOrder: resolveTotal(supplierPendingOrderRes),
      acceptedOrder: resolveTotal(supplierAcceptedOrderRes),
      pendingDelivery: supplierPendingDeliveryRows.value.length,
      processConfirm: supplierProcessConfirmRows.value.length,
      exception: resolveTotal(supplierDeliveryExceptionRes)
    }
    stats.value = {
      todoCount: workflowTodoCount,
      unreadCount,
      unreadApprovalCount
    }

    if (canViewTodo.value && todoRes) {
      messageStore.setTodoPending(workflowTodoCount)
    }
    if (canViewMessage.value && unreadRes) {
      messageStore.setMessageUnread(unreadCount)
    }
    if (canViewMessage.value && unreadApprovalRes) {
      messageStore.setApprovalUnread(unreadApprovalCount)
    }

    if (showReminder) {
      await showWorkbenchTodoReminder()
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
  loadWorkbench({ showReminder: true })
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

.workbench--role-scoped {
  grid-template-rows: 126px minmax(0, 1fr);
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

:global(.workbench-todo-notification .el-notification__content) {
  margin-top: 4px;
  line-height: 1.35;
}

:global(.workbench-todo-notification) {
  width: 420px;
  padding: 10px 12px 10px 12px;
}

:global(.workbench-todo-notification .el-notification__group) {
  margin-left: 8px;
}

:global(.workbench-todo-notification .el-notification__title) {
  font-size: 14px;
  line-height: 20px;
}

:global(.workbench-todo-notification .el-notification__icon) {
  width: 18px;
  height: 18px;
  margin-top: 1px;
  font-size: 18px;
}

:global(.workbench-todo-notification .el-notification__closeBtn) {
  top: 12px;
  right: 10px;
}

:global(.workbench-reminder__group) {
  display: -webkit-box;
  overflow: hidden;
  max-width: 370px;
  margin-top: 0;
  line-height: 19px;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  text-overflow: ellipsis;
  white-space: normal;
}

:global(.workbench-reminder__actions) {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 6px;
}

:global(.workbench-reminder__button) {
  height: 24px;
  padding: 0 10px;
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  background: var(--el-fill-color-blank);
  color: var(--el-text-color-regular);
  font-size: 12px;
  line-height: 22px;
  cursor: pointer;
}

:global(.workbench-reminder__button--plain:hover) {
  border-color: var(--el-color-primary-light-5);
  color: var(--el-color-primary);
}

:global(.workbench-reminder__button--primary) {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary);
  color: #fff;
}

:global(.workbench-reminder__button--primary:hover) {
  border-color: var(--el-color-primary-light-3);
  background: var(--el-color-primary-light-3);
}

.todo-process-enter-active,
.todo-process-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.todo-process-enter-from,
.todo-process-leave-to {
  opacity: 0;
  transform: translate(10px, 10px);
}

.todo-process-panel {
  position: fixed;
  right: 22px;
  bottom: 22px;
  z-index: 2100;
  display: flex;
  flex-direction: column;
  width: 430px;
  max-width: calc(100vw - 44px);
  max-height: min(520px, calc(100vh - 72px));
  border: 1px solid rgba(47, 114, 209, 0.22);
  border-radius: 8px;
  background: var(--wb-card);
  box-shadow: 0 18px 46px rgba(24, 39, 75, 0.2);
  overflow: hidden;
}

.todo-process-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px 10px;
  border-bottom: 1px solid var(--wb-soft-border);
}

.todo-process-head h3 {
  margin: 0;
  color: var(--wb-heading);
  font-size: 15px;
  line-height: 1.35;
}

.todo-process-head p {
  overflow: hidden;
  margin: 4px 0 0;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.todo-process-close {
  flex: 0 0 28px;
  width: 28px;
  height: 28px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--wb-muted);
  font-size: 20px;
  line-height: 26px;
  cursor: pointer;
}

.todo-process-close:hover {
  background: var(--wb-subtle);
  color: var(--wb-heading);
}

.todo-process-body {
  flex: 1;
  min-height: 0;
  padding: 12px 16px;
  overflow-y: auto;
}

.todo-process-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 32px;
  padding: 0 10px;
  border-radius: 6px;
  background: var(--wb-subtle);
  color: var(--wb-muted);
  font-size: 12px;
}

.todo-process-summary strong {
  color: var(--wb-primary);
}

.todo-process-detail {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.todo-process-detail div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 32px;
  padding: 0 10px;
  border: 1px solid var(--wb-soft-border);
  border-radius: 6px;
  background: var(--wb-row);
}

.todo-process-detail span {
  color: var(--wb-muted);
  font-size: 12px;
}

.todo-process-detail strong {
  overflow: hidden;
  color: var(--wb-heading);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.todo-process-form {
  display: grid;
  gap: 10px;
  margin-top: 12px;
}

.todo-process-blocked {
  margin-top: 12px;
  padding: 12px;
  border: 1px solid rgba(245, 158, 11, 0.32);
  border-radius: 7px;
  background: rgba(255, 251, 235, 0.72);
}

.todo-process-blocked strong {
  color: #9a3412;
  font-size: 13px;
}

.todo-process-blocked p {
  margin: 8px 0 0;
  color: #6b4f1d;
  font-size: 12px;
  line-height: 1.55;
}

.todo-process-foot {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 10px 16px 14px;
  border-top: 1px solid var(--wb-soft-border);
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
.action-center-switch button,
.operation-item,
.todo-item,
.summary-item {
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

.workbench--role-scoped .quick-panel {
  grid-row: 2;
}

.action-center-panel {
  grid-column: 1 / 4;
  grid-row: 4;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.kpi-panel--purchase {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
}

.workbench--role-scoped .action-center-panel {
  grid-row: 2;
}

.activity-summary-panel {
  grid-column: 4;
  grid-row: 4;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.workbench--role-scoped .activity-summary-panel {
  grid-row: 2;
}

.todo-panel--attention {
  border-color: #f59e0b;
  background:
    linear-gradient(180deg, rgba(255, 247, 237, 0.96) 0%, rgba(255, 251, 235, 0.72) 42%, var(--wb-card) 100%);
  box-shadow: 0 18px 36px rgba(217, 119, 6, 0.18);
}

.todo-panel--attention .section-head h2 {
  color: #9a3412;
}

.todo-alert-pill {
  display: inline-flex;
  align-items: center;
  height: 20px;
  margin-left: 8px;
  padding: 0 8px;
  border-radius: 10px;
  background: #f97316;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  vertical-align: 1px;
}

.todo-panel--attention .todo-tabs {
  border-bottom-color: rgba(245, 158, 11, 0.35);
}

.todo-panel--attention .todo-tabs button.active {
  color: #c2410c;
}

.todo-panel--attention .todo-tabs button.active::after {
  background: #f97316;
}

.todo-panel--attention .todo-item {
  border-color: rgba(245, 158, 11, 0.32);
  background: rgba(255, 251, 235, 0.78);
}

.todo-panel--attention .todo-item:hover {
  border-color: rgba(249, 115, 22, 0.72);
  background: rgba(255, 247, 237, 0.96);
}

.action-center-head {
  margin-bottom: 8px;
}

.action-center-switch {
  display: flex;
  flex: 0 0 auto;
  gap: 8px;
  min-height: 30px;
  margin: -2px 0 8px;
  padding-bottom: 7px;
  border-bottom: 1px solid var(--wb-soft-border);
}

.action-center-switch button {
  height: 28px;
  padding: 0 12px;
  border-radius: 6px;
  color: var(--wb-text);
  font-size: 12px;
}

.action-center-switch button:hover {
  background: var(--wb-subtle);
  color: var(--wb-primary);
}

.action-center-switch button.active {
  background: var(--wb-primary);
  color: #fff;
  font-weight: 700;
}

.action-center-list {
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
.todo-list,
.summary-list {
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

.summary-list {
  align-content: start;
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.summary-list::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.operation-item,
.todo-item,
.summary-item {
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

.summary-item {
  justify-content: space-between;
  min-height: 42px;
  flex: 0 0 auto;
  padding: 0 10px;
}

.summary-item span {
  overflow: hidden;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.summary-item strong {
  color: var(--wb-heading);
  font-size: 18px;
  line-height: 1;
}

.operation-item:hover,
.todo-item:hover,
.summary-item:hover {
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
  min-width: 0;
  gap: 12px;
  margin-top: 4px;
  color: var(--wb-muted);
  font-size: 12px;
}

.operation-meta span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.operation-meta span:first-child {
  flex: 0 0 auto;
}

.operation-meta span:nth-child(2) {
  min-width: 0;
  flex: 1;
}

.operation-time {
  flex: 0 0 132px;
  margin-left: 12px;
  color: var(--wb-muted);
  font-size: 12px;
  text-align: right;
  white-space: nowrap;
}

.operation-item :deep(.el-tag) {
  flex: 0 0 auto;
  margin-left: 12px;
}

.todo-meta {
  overflow: hidden;
  margin-top: 4px;
  color: var(--wb-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.todo-activity {
  overflow: hidden;
  margin-top: 4px;
  color: #8a5a10;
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

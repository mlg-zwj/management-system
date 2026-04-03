<template>
  <div class="workbench app-container" v-loading="loading">
    <section class="hero">
      <div class="hero-main">
        <div class="hero-title-row">
          <div>
            <div class="hero-eyebrow">工作台</div>
            <h1 class="hero-title">早上好，{{ displayName }}</h1>
          </div>
          <div class="hero-period">
            <el-radio-group v-model="periodType" size="small" @change="loadWorkbench">
              <el-radio-button label="today">今天</el-radio-button>
              <el-radio-button label="week">本周</el-radio-button>
              <el-radio-button label="month">本月</el-radio-button>
              <el-radio-button label="7days">近7天</el-radio-button>
              <el-radio-button label="30days">近30天</el-radio-button>
            </el-radio-group>
          </div>
        </div>
        <div class="hero-subtitle">{{ workbenchSubtitle }}</div>
        <div class="hero-tags">
          <el-tag type="warning" effect="dark">{{ workbenchProfile.label }}</el-tag>
          <el-tag v-for="item in roleTags" :key="item" type="primary" effect="dark">{{ item }}</el-tag>
          <el-tag v-if="deptName" type="info" effect="plain">{{ deptName }}</el-tag>
        </div>
      </div>
      <div class="hero-stats">
        <div v-for="item in heroStats" :key="item.label" class="hero-stat">
          <div class="hero-stat-label">{{ item.label }}</div>
          <div class="hero-stat-value">{{ item.value }}</div>
        </div>
      </div>
    </section>

    <section class="summary-grid">
      <article v-for="item in summaryCards" :key="item.label" class="summary-card" :class="item.tone">
        <div class="summary-label">{{ item.label }}</div>
        <div class="summary-value">{{ item.value }}</div>
        <div class="summary-foot">{{ item.foot }}</div>
      </article>
    </section>

    <section class="priority-grid">
      <button
        v-for="item in priorityActionCards"
        :key="item.key"
        type="button"
        class="priority-card"
        :class="item.tone"
        @click="handlePriorityAction(item)"
      >
        <div class="priority-card__label">{{ item.label }}</div>
        <div class="priority-card__value">{{ item.count }}</div>
        <div class="priority-card__desc">{{ item.description }}</div>
        <div class="priority-card__foot">{{ item.foot }}</div>
      </button>
    </section>

    <section class="content-grid">
      <el-card class="panel panel-wide" shadow="hover">
        <template #header>
          <div class="panel-header">
            <div class="panel-heading">
              <span>快捷入口</span>
              <div class="panel-subtitle">{{ quickLinkSummaryText }}</div>
            </div>
            <div class="panel-actions">
              <el-button link type="primary" @click="quickLinkDrawerVisible = true">自定义入口</el-button>
              <el-button link type="primary" @click="handleQuickLink(displayQuickLinks[0])" v-if="displayQuickLinks.length">进入首项</el-button>
            </div>
          </div>
        </template>
        <el-empty v-if="!displayQuickLinks.length" class="quick-link-empty" description="当前视角没有可见的快捷入口">
          <el-button type="primary" plain @click="quickLinkDrawerVisible = true">恢复或调整入口</el-button>
        </el-empty>
        <template v-else>
          <EditableLinkGroup :links="displayQuickLinks" @select="handleQuickLink" />
          <div class="quick-focus">
            <div class="quick-focus__header">
              <span>当前推荐位</span>
              <span>{{ quickLinkCustomizationFootnote }}</span>
            </div>
            <div class="quick-focus__cards">
              <button
                v-for="(item, index) in spotlightQuickLinks"
                :key="item.key"
                type="button"
                class="quick-focus__card"
                @click="handleQuickLink(item)"
              >
                <span class="quick-focus__rank">TOP {{ index + 1 }}</span>
                <span class="quick-focus__title">{{ item.title }}</span>
                <strong v-if="item.badge !== undefined && item.badge !== null" class="quick-focus__badge">{{ item.badge }}</strong>
              </button>
            </div>
          </div>
        </template>
        <div class="route-lane">
          <div class="route-lane-header">
            <span>闭环入口</span>
            <span>把审批、确认、整修集中到一屏处理</span>
          </div>
          <div class="route-lane-grid">
            <button
              v-for="item in actionLanes"
              :key="item.key"
              type="button"
              class="route-lane-item"
              @click="handleActionLane(item)"
            >
              <div class="route-lane-item__head">
                <span class="route-lane-item__label">{{ item.label }}</span>
                <strong class="route-lane-item__value">{{ item.count }}</strong>
              </div>
              <div class="route-lane-item__desc">{{ item.description }}</div>
            </button>
          </div>
        </div>
      </el-card>

      <el-card class="panel" shadow="hover">
        <template #header>
          <div class="panel-header">
            <span>待办事项</span>
            <el-button link type="primary" @click="router.push('/workbench/todo')">查看全部</el-button>
          </div>
        </template>
        <el-empty v-if="!todoPreview.length" description="暂无待办事项" />
        <div v-else class="list-stack">
          <button
            v-for="item in todoPreview"
            :key="item.id"
            type="button"
            class="list-item todo-item"
            @click="openTodo(item)"
          >
            <div class="list-head">
              <span class="list-title">{{ item.title }}</span>
              <el-tag :type="item.tagType" size="small">{{ item.actionLabel }}</el-tag>
            </div>
            <div class="list-meta">
              <span>{{ item.businessTypeLabel }}</span>
              <span>{{ item.businessNo || '-' }}</span>
              <span>{{ item.nodeName || item.statusLabel || '-' }}</span>
            </div>
            <div class="list-time">{{ formatDateTime(item.createdAt) }}</div>
          </button>
        </div>
      </el-card>

      <el-card class="panel" shadow="hover">
        <template #header>
          <div class="panel-header">
            <span>消息通知</span>
            <el-button link type="primary" @click="router.push('/workbench/message')">查看全部</el-button>
          </div>
        </template>
        <el-empty v-if="!messagePreview.length" description="暂无通知消息" />
        <div v-else class="list-stack">
          <button
            v-for="item in messagePreview"
            :key="`${item.messageSource}-${item.messageId}`"
            type="button"
            class="list-item notice-item"
            @click="openNotice(item)"
          >
            <div class="list-head">
              <span class="list-title">{{ item.title }}</span>
              <el-tag v-if="!item.readFlag" type="danger" size="small">未读</el-tag>
            </div>
            <div class="notice-content">{{ item.contentPreview || item.content || '暂无内容摘要' }}</div>
            <div class="list-time">{{ formatDateTime(item.createTime) }}</div>
          </button>
        </div>
      </el-card>

      <el-card class="panel panel-wide" shadow="hover">
        <template #header>
          <div class="panel-header">
            <span>关键业务概览</span>
            <el-button link type="primary" @click="router.push('/production/dashboard')">生产驾驶舱</el-button>
          </div>
        </template>
        <div class="insight-grid">
          <div class="insight-card">
            <div class="insight-title">生产执行</div>
            <div class="insight-value">{{ workOrderSummary.inProgressWorkOrders || 0 }}</div>
            <div class="insight-meta">进行中工单 / 待排产 {{ workOrderSummary.pendingScheduleWorkOrders || 0 }}</div>
          </div>
          <div class="insight-card">
            <div class="insight-title">BOM 缺料</div>
            <div class="insight-value">{{ bomSummary.shortageMolds || 0 }}</div>
            <div class="insight-meta">缺料模具 / 阻塞零件 {{ bomSummary.blockedParts || 0 }}</div>
          </div>
          <div class="insight-card">
            <div class="insight-title">采购推进</div>
            <div class="insight-value">{{ pendingPurchaseCount }}</div>
            <div class="insight-meta">待采购条目 / 待审批申请 {{ pendingApprovalCount }}</div>
          </div>
          <div class="insight-card">
            <div class="insight-title">整修闭环</div>
            <div class="insight-value">{{ repairAcceptanceCount }}</div>
            <div class="insight-meta">待验收整修 / 待审批整修 {{ repairApprovalCount }}</div>
          </div>
        </div>
        <div class="trend-list">
          <div v-for="item in latestActions" :key="item.id" class="trend-item">
            <div class="trend-title">{{ item.title }}</div>
            <div class="trend-time">{{ formatDateTime(item.time) }}</div>
          </div>
        </div>
      </el-card>
    </section>

    <el-drawer v-model="quickLinkDrawerVisible" title="自定义快捷入口" size="480px">
      <div class="quick-config">
        <div class="quick-config__summary">
          <div>
            <div class="quick-config__summary-title">当前视角：{{ workbenchProfile.label }}</div>
            <div class="quick-config__caption">{{ quickLinkCustomizationFootnote }}</div>
          </div>
          <el-button text type="primary" @click="resetQuickLinkPreferences">恢复默认</el-button>
        </div>

        <div class="quick-config__meta">
          <span>可见入口 {{ displayQuickLinks.length }}</span>
          <span>已隐藏 {{ hiddenQuickLinks.length }}</span>
          <span>拖动式排序暂未启用，当前支持一键上移/下移</span>
        </div>

        <div class="quick-config__list">
          <div
            v-for="item in quickLinkManagerRows"
            :key="item.key"
            class="quick-config__item"
            :class="{ 'is-hidden': item.hidden }"
          >
            <div class="quick-config__main">
              <div class="quick-config__icon" :style="{ background: item.color }">
                <component :is="item.icon" v-if="item.icon" />
                <span v-else>{{ item.title?.slice(0, 1) || '?' }}</span>
              </div>
              <div class="quick-config__body">
                <div class="quick-config__title-row">
                  <span class="quick-config__title">{{ item.title }}</span>
                  <span class="quick-config__order">#{{ item.rowIndex + 1 }}</span>
                  <el-tag size="small" effect="plain">{{ item.group }}</el-tag>
                  <el-tag v-if="item.hidden" size="small" type="danger" effect="light">已隐藏</el-tag>
                  <el-tag v-else-if="item.rowIndex < 3" size="small" type="success" effect="light">推荐位</el-tag>
                </div>
                <div class="quick-config__desc">{{ item.description }}</div>
              </div>
            </div>
            <div class="quick-config__actions">
              <el-button text @click="moveQuickLink(item.key, -1)" :disabled="item.rowIndex === 0">上移</el-button>
              <el-button text @click="moveQuickLink(item.key, 1)" :disabled="item.rowIndex === quickLinkManagerRows.length - 1">下移</el-button>
              <el-button text type="primary" @click="toggleQuickLinkHidden(item.key)">
                {{ item.hidden ? '显示' : '隐藏' }}
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import {
  Bell,
  Box,
  CollectionTag,
  DataAnalysis,
  DocumentChecked,
  FolderOpened,
  ShoppingCart,
  WarningFilled,
} from '@element-plus/icons-vue'
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import EditableLinkGroup from './editable-link-group.vue'
import cache from '@/plugins/cache'
import useUserStore from '@/store/modules/user'
import { parseTime } from '@/utils/ruoyi'
import { getProductionDashboardBomOverview, getProductionDashboardOverview } from '@/api/production/dashboard'
import { getMyTodoList } from '@/api/workflow'
import { listRepair } from '@/api/system/repair'
import { listProject } from '@/api/system/project'
import { listMold } from '@/api/system/mold'
import { getBomPendingPurchaseReport } from '@/api/system/bom'
import { listMessage } from '@/api/system/message'
import { listPurchaseRequest } from '@/api/purchase/request'
import { listPurchaseOrder } from '@/api/purchase/order'
import { listMaterialInbound } from '@/api/material/inbound'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const periodType = ref('month')
const projectCount = ref(0)
const moldRows = ref([])
const pendingPurchaseRows = ref([])
const workOrderSummary = ref({})
const bomSummary = ref({})
const latestActions = ref([])
const workflowTodos = ref([])
const repairRows = ref([])
const messageRows = ref([])
const unreadMessageTotal = ref(0)
const purchaseRequestRows = ref([])
const purchaseOrderRows = ref([])
const inboundRows = ref([])
const quickLinkDrawerVisible = ref(false)
const quickLinkPreferences = ref({
  orderedKeys: [],
  hiddenKeys: [],
})
const quickLinkPreferenceReady = ref(false)

const QUICK_LINK_PREFERENCE_CACHE_KEY = 'workbench:quick-links'

const quickLinks = [
  {
    key: 'project',
    title: '项目管理',
    description: '查看项目、节点和交付主线',
    color: 'linear-gradient(135deg, #1677ff 0%, #59a8ff 100%)',
    icon: FolderOpened,
    path: '/data/project',
    group: '业务总览',
    groupDescription: '先确定项目、模具和缺料主线',
    sort: 1,
    visibleProfiles: ['admin', 'project', 'production', 'repair', 'general'],
  },
  {
    key: 'mold',
    title: '模具管理',
    description: '进入模具台账和详情跟踪',
    color: 'linear-gradient(135deg, #00a870 0%, #56d39c 100%)',
    icon: Box,
    path: '/data/mold',
    group: '业务总览',
    sort: 2,
    visibleProfiles: ['admin', 'project', 'production', 'repair', 'general'],
  },
  {
    key: 'bom',
    title: 'BOM 管理',
    description: '按缺料和采购进度跟踪 BOM',
    color: 'linear-gradient(135deg, #ff8f1f 0%, #ffbf47 100%)',
    icon: CollectionTag,
    path: '/data/bom',
    group: '业务总览',
    sort: 3,
    visibleProfiles: ['admin', 'project', 'procurement', 'production', 'repair', 'general'],
  },
  {
    key: 'purchase',
    title: '采购申请',
    description: '处理 BOM 驱动和手动采购申请',
    color: 'linear-gradient(135deg, #7b61ff 0%, #a78bfa 100%)',
    icon: ShoppingCart,
    path: '/purchase/request',
    group: '采购仓储',
    groupDescription: '把请购、下单、入库集中推进',
    sort: 4,
    visibleProfiles: ['admin', 'procurement', 'project', 'general'],
  },
  {
    key: 'purchaseOrder',
    title: '采购订单',
    description: '确认订单并推进入库闭环',
    color: 'linear-gradient(135deg, #2563eb 0%, #60a5fa 100%)',
    icon: ShoppingCart,
    path: '/purchase/order',
    group: '采购仓储',
    sort: 5,
    visibleProfiles: ['admin', 'procurement', 'general'],
  },
  {
    key: 'inbound',
    title: '物料入库',
    description: '处理待入库和入库确认',
    color: 'linear-gradient(135deg, #059669 0%, #34d399 100%)',
    icon: Box,
    path: '/warehouse/inbound',
    group: '采购仓储',
    sort: 6,
    visibleProfiles: ['admin', 'procurement', 'production', 'general'],
  },
  {
    key: 'workflow',
    title: '审批中心',
    description: '统一查看审批待办和流程任务',
    color: 'linear-gradient(135deg, #ec4899 0%, #fb7185 100%)',
    icon: DocumentChecked,
    path: '/approval-center',
    group: '处理中心',
    groupDescription: '优先处理需要确认、审批和异常闭环的动作',
    sort: 7,
    visibleProfiles: ['admin', 'project', 'procurement', 'production', 'repair', 'general'],
  },
  {
    key: 'repair',
    title: '整修单',
    description: '处理异常、审批、验收和闭环',
    color: 'linear-gradient(135deg, #f43f5e 0%, #fb7185 100%)',
    icon: WarningFilled,
    path: '/abnormal/repair',
    group: '处理中心',
    sort: 8,
    visibleProfiles: ['admin', 'repair', 'production', 'project', 'general'],
  },
  {
    key: 'notice',
    title: '消息中心',
    description: '查看业务提醒和系统通知',
    color: 'linear-gradient(135deg, #0ea5e9 0%, #38bdf8 100%)',
    icon: Bell,
    path: '/message',
    query: { from: 'workbench' },
    group: '处理中心',
    sort: 9,
    visibleProfiles: ['admin', 'project', 'procurement', 'production', 'repair', 'general'],
  },
  {
    key: 'production',
    title: '生产驾驶舱',
    description: '查看工单执行、缺料和异常概况',
    color: 'linear-gradient(135deg, #14b8a6 0%, #2dd4bf 100%)',
    icon: DataAnalysis,
    path: '/production/dashboard',
    group: '业务总览',
    sort: 10,
    visibleProfiles: ['admin', 'production', 'repair', 'general'],
  },
]

const displayName = computed(() => userStore.nickName || userStore.name || '用户')
const deptName = computed(() => userStore.deptName || '')
const permissionSet = computed(() => new Set((userStore.permissions || []).map(item => String(item))))
const roleLabelMap = {
  admin: '超级管理员',
  common: '通用角色',
  repair_initiator: '整修发起',
  repair_approver: '整修审批',
  repair_handler: '整修整改',
  repair_acceptor: '整修验收',
  repair_admin: '整修管理员',
}
const roleTags = computed(() => {
  return (userStore.roles || [])
    .slice(0, 3)
    .map((item) => roleLabelMap[item] || item)
})
const roleSet = computed(() => new Set((userStore.roles || []).map(item => String(item))))
const workbenchProfile = computed(() => {
  if (roleSet.value.has('admin')) {
    return { key: 'admin', label: '全局协同视角', subtitle: '聚合待办、消息、BOM 缺料、采购和整修状态，优先处理全局卡点和跨部门闭环。' }
  }
  if ([...roleSet.value].some((item) => item.startsWith('repair_'))) {
    return { key: 'repair', label: '整修闭环视角', subtitle: '优先处理整修审批、整改进展和验收退回，减少异常在详情页里来回确认。' }
  }
  if ([...permissionSet.value].some((item) => item.startsWith('purchase:') || item.startsWith('warehouse:'))) {
    return { key: 'procurement', label: '采购仓储视角', subtitle: '把请购、下单、到货和入库确认串成一条线，先清理影响 BOM 齐套的采购卡点。' }
  }
  if ([...permissionSet.value].some((item) => item.startsWith('production:') || item.startsWith('system:repair:') || item.startsWith('system:workReport:'))) {
    return { key: 'production', label: '生产执行视角', subtitle: '聚焦工单执行、异常处理、整修闭环和消息承接，减少生产现场重复跳转。' }
  }
  if ([...permissionSet.value].some((item) => item.startsWith('system:project:') || item.startsWith('system:mold:') || item.startsWith('system:bom:') || item.startsWith('system:part:'))) {
    return { key: 'project', label: '项目资料视角', subtitle: '先看项目、模具和 BOM 进度，再把采购和整修链路从对象视角顺下来。' }
  }
  return { key: 'general', label: '通用工作视角', subtitle: '优先处理待办、消息和关键业务卡点，保持常用入口尽量贴近当前工作内容。' }
})
const workbenchSubtitle = computed(() => workbenchProfile.value.subtitle)

const filteredQuickLinks = computed(() => {
  return quickLinks
    .filter((item) => !Array.isArray(item.visibleProfiles) || !item.visibleProfiles.length || item.visibleProfiles.includes(workbenchProfile.value.key))
    .map((item) => ({
      ...item,
      badge: quickLinkBadge(item.key),
    }))
    .sort((a, b) => Number(a.sort || 0) - Number(b.sort || 0))
})
const quickLinkKeySignature = computed(() => filteredQuickLinks.value.map((item) => item.key).join('|'))
const hiddenQuickLinkSet = computed(() => new Set(quickLinkPreferences.value.hiddenKeys || []))
const orderedQuickLinks = computed(() => sortQuickLinksByPreference(filteredQuickLinks.value))
const displayQuickLinks = computed(() => {
  return orderedQuickLinks.value
    .filter((item) => !hiddenQuickLinkSet.value.has(item.key))
    .map((item, index) => ({
      ...item,
      recommendLabel: index < 3 ? `TOP ${index + 1}` : '',
    }))
})
const hiddenQuickLinks = computed(() => orderedQuickLinks.value.filter((item) => hiddenQuickLinkSet.value.has(item.key)))
const quickLinkManagerRows = computed(() => {
  return orderedQuickLinks.value.map((item, index) => ({
    ...item,
    rowIndex: index,
    hidden: hiddenQuickLinkSet.value.has(item.key),
  }))
})
const spotlightQuickLinks = computed(() => displayQuickLinks.value.slice(0, 3))
const quickLinkSummaryText = computed(() => {
  if (!displayQuickLinks.value.length && hiddenQuickLinks.value.length) {
    return '当前视角的入口已全部隐藏，可以在右侧恢复。'
  }
  const parts = [`当前展示 ${displayQuickLinks.value.length} 个入口`]
  if (spotlightQuickLinks.value.length) {
    parts.push(`首位推荐：${spotlightQuickLinks.value[0].title}`)
  }
  if (hiddenQuickLinks.value.length) {
    parts.push(`已隐藏 ${hiddenQuickLinks.value.length} 个`)
  }
  return parts.join('，')
})
const quickLinkCustomizationFootnote = computed(() => {
  return `排序和隐藏设置仅对当前账号的“${workbenchProfile.value.label}”视角生效。`
})

const repairTodoRows = computed(() => {
  return repairRows.value
    .filter((item) => [2, 3, 4, 7].includes(Number(item.status)))
    .map((item) => ({
      id: `repair-${item.id}`,
      sourceType: 'repair',
      businessType: 'repair_order',
      businessTypeLabel: '整修单',
      businessId: item.id,
      businessNo: item.repairNo,
      title: `${item.repairNo || '整修单'} / ${item.abnormalDesc || item.partDisplay || '待处理异常'}`,
      nodeName: currentRepairNodeLabel(item),
      statusLabel: repairStatusLabel(item.status),
      actionLabel: repairActionLabel(item.status),
      tagType: repairActionTag(item.status),
      createdAt: item.createdAt,
    }))
})

const purchaseRequestTodoRows = computed(() => {
  return purchaseRequestRows.value
    .filter((item) => Number(item.status) === 0)
    .map((item) => ({
      id: `pr-${item.id}`,
      sourceType: 'business',
      businessType: 'purchase_request',
      businessTypeLabel: '采购申请',
      businessId: item.id,
      businessNo: item.requestNo,
      title: `${item.requestNo || '采购申请'} / ${item.title || '待审批采购申请'}`,
      nodeName: '申请审批',
      statusLabel: '待审批',
      actionLabel: '去审批',
      tagType: 'warning',
      createdAt: item.createdAt,
    }))
})

const purchaseOrderTodoRows = computed(() => {
  return purchaseOrderRows.value
    .filter((item) => Number(item.status) === 0)
    .map((item) => ({
      id: `po-${item.id}`,
      sourceType: 'business',
      businessType: 'purchase_order',
      businessTypeLabel: '采购订单',
      businessId: item.id,
      businessNo: item.orderNo,
      title: `${item.orderNo || '采购订单'} / ${item.partnerName || '待确认订单'}`,
      nodeName: '订单确认',
      statusLabel: '待确认',
      actionLabel: '去确认',
      tagType: 'primary',
      createdAt: item.createdAt,
    }))
})

const inboundTodoRows = computed(() => {
  return inboundRows.value
    .filter((item) => Number(item.status) === 0)
    .map((item) => ({
      id: `inbound-${item.id}`,
      sourceType: 'business',
      businessType: 'material_inbound',
      businessTypeLabel: '物料入库',
      businessId: item.id,
      businessNo: item.inboundNo,
      title: `${item.inboundNo || '入库单'} / ${item.orderNo || item.partnerName || '待确认入库'}`,
      nodeName: Number(item.inspectResult) === 1 ? '确认入库' : '待检验',
      statusLabel: Number(item.inspectResult) === 1 ? '可确认' : '待检验',
      actionLabel: Number(item.inspectResult) === 1 ? '去入库' : '去处理',
      tagType: Number(item.inspectResult) === 1 ? 'success' : 'info',
      createdAt: item.createdAt,
    }))
})

const mergedTodos = computed(() => {
  const workflowRows = workflowTodos.value.map((item) => ({
    id: `wf-${item.id}`,
    sourceType: 'workflow',
    businessType: item.businessType,
    businessTypeLabel: workflowTypeLabel(item.businessType),
    businessId: item.businessId,
    businessNo: item.businessNo,
    instanceId: item.instanceId,
    taskId: item.id,
    title: item.title || item.businessNo || '待处理审批',
    nodeName: item.nodeName,
    statusLabel: '待审批',
    actionLabel: '去审批',
    tagType: 'warning',
    createdAt: item.createdAt,
  }))

  return [
    ...repairTodoRows.value,
    ...purchaseRequestTodoRows.value,
    ...purchaseOrderTodoRows.value,
    ...inboundTodoRows.value,
    ...workflowRows,
  ]
    .sort((a, b) => new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime())
})

const todoPreview = computed(() => mergedTodos.value.slice(0, 6))
const messagePreview = computed(() => messageRows.value.slice(0, 6))
const unreadMessageCount = computed(() => unreadMessageTotal.value)

const pendingPurchaseCount = computed(() => pendingPurchaseRows.value.length)
const pendingRequestApprovalCount = computed(() => purchaseRequestRows.value.filter((item) => Number(item.status) === 0).length)
const pendingOrderConfirmCount = computed(() => purchaseOrderRows.value.filter((item) => Number(item.status) === 0).length)
const pendingInboundConfirmCount = computed(() => inboundRows.value.filter((item) => Number(item.status) === 0).length)
const pendingApprovalCount = computed(() => mergedTodos.value.length)
const repairApprovalCount = computed(() => repairRows.value.filter((item) => Number(item.status) === 2).length)
const repairAcceptanceCount = computed(() => repairRows.value.filter((item) => Number(item.status) === 4).length)

const heroStats = computed(() => [
  { label: '待办', value: pendingApprovalCount.value },
  { label: '未读通知', value: unreadMessageCount.value },
  { label: '待批采购', value: pendingRequestApprovalCount.value },
  { label: '待确认订单', value: pendingOrderConfirmCount.value },
  { label: '待审批整修', value: repairApprovalCount.value },
  { label: '待入库单', value: pendingInboundConfirmCount.value },
])

const summaryCards = computed(() => [
  {
    label: '项目总数',
    value: projectCount.value,
    foot: '当前项目主档总量',
    tone: 'tone-blue',
  },
  {
    label: '进行中模具',
    value: moldRows.value.filter((item) => ['designing', 'machining', 'assembling'].includes(item.status)).length,
    foot: '设计、加工、装配中的模具',
    tone: 'tone-cyan',
  },
  {
    label: '缺料模具',
    value: bomSummary.value.shortageMolds || 0,
    foot: '存在 BOM 缺料阻塞',
    tone: 'tone-orange',
  },
  {
    label: '待批采购申请',
    value: pendingRequestApprovalCount.value,
    foot: '需要尽快进入审批或驳回',
    tone: 'tone-red',
  },
  {
    label: '待确认订单',
    value: pendingOrderConfirmCount.value,
    foot: '确认后才能继续创建入库单',
    tone: 'tone-green',
  },
  {
    label: '待入库单',
    value: pendingInboundConfirmCount.value,
    foot: '检验合格后需要及时确认入库',
    tone: 'tone-purple',
  },
])

const priorityActionCards = computed(() => [
  {
    key: 'approval',
    label: '先处理审批中心',
    count: pendingApprovalCount.value,
    description: '统一查看流程审批、业务确认和整修待办',
    foot: '减少“知道有事但不知道去哪处理”的情况',
    tone: 'priority-blue',
    path: '/approval-center',
    query: { taskScope: 'all' },
    visibleProfiles: ['admin', 'project', 'repair', 'general'],
  },
  {
    key: 'purchase',
    label: '再推采购闭环',
    count: pendingRequestApprovalCount.value + pendingOrderConfirmCount.value,
    description: '从采购申请审批到订单确认，优先清理卡点',
    foot: '直接进入采购域待处理任务',
    tone: 'priority-orange',
    path: '/approval-center',
    query: { taskScope: 'business' },
    visibleProfiles: ['admin', 'procurement', 'project', 'general'],
  },
  {
    key: 'inbound',
    label: '确认到货入库',
    count: pendingInboundConfirmCount.value,
    description: '检验完成后尽快确认入库，避免 BOM 状态滞后',
    foot: '同步打通后续分配动作',
    tone: 'priority-green',
    path: '/approval-center',
    query: { taskScope: 'business', businessType: 'material_inbound' },
    visibleProfiles: ['admin', 'procurement', 'production', 'general'],
  },
  {
    key: 'repair',
    label: '处理整修闭环',
    count: repairApprovalCount.value + repairAcceptanceCount.value,
    description: '聚焦待审批、待验收和退回整修任务',
    foot: '优先消化异常影响',
    tone: 'priority-red',
    path: '/approval-center',
    query: { taskScope: 'repair', businessType: 'repair_order' },
    visibleProfiles: ['admin', 'repair', 'production', 'general'],
  },
].filter((item) => item.visibleProfiles.includes(workbenchProfile.value.key)))

const actionLanes = computed(() => [
  {
    key: 'allTodo',
    label: '统一待办',
    count: pendingApprovalCount.value,
    description: '查看全部流程审批、业务确认和整修任务',
    query: { taskScope: 'all' },
    visibleProfiles: ['admin', 'project', 'repair', 'general'],
  },
  {
    key: 'purchaseRequest',
    label: '采购申请审批',
    count: pendingRequestApprovalCount.value,
    description: '集中处理 BOM 驱动和手动采购申请',
    query: { taskScope: 'business', businessType: 'purchase_request' },
    visibleProfiles: ['admin', 'procurement', 'project', 'general'],
  },
  {
    key: 'purchaseOrder',
    label: '采购订单确认',
    count: pendingOrderConfirmCount.value,
    description: '确认订单后推进后续入库闭环',
    query: { taskScope: 'business', businessType: 'purchase_order' },
    visibleProfiles: ['admin', 'procurement', 'general'],
  },
  {
    key: 'inbound',
    label: '物料入库确认',
    count: pendingInboundConfirmCount.value,
    description: '检验完成后及时确认入库单',
    query: { taskScope: 'business', businessType: 'material_inbound' },
    visibleProfiles: ['admin', 'procurement', 'production', 'general'],
  },
  {
    key: 'repair',
    label: '整修闭环',
    count: repairApprovalCount.value + repairAcceptanceCount.value,
    description: '处理整修审批、整改上报和验收评审',
    query: { taskScope: 'repair' },
    visibleProfiles: ['admin', 'repair', 'production', 'general'],
  },
].filter((item) => item.visibleProfiles.includes(workbenchProfile.value.key)))

function uniqueStringList(list) {
  return [...new Set((Array.isArray(list) ? list : []).map((item) => String(item || '').trim()).filter(Boolean))]
}

function buildQuickLinkStorageKey() {
  return [QUICK_LINK_PREFERENCE_CACHE_KEY, userStore.id || 'anonymous', workbenchProfile.value.key].join(':')
}

function normalizeQuickLinkPreferences(value) {
  return {
    orderedKeys: uniqueStringList(value?.orderedKeys),
    hiddenKeys: uniqueStringList(value?.hiddenKeys),
  }
}

function buildQuickLinkOrder(sourceKeys, preferredKeys) {
  const orderedKeys = []
  uniqueStringList(preferredKeys).forEach((key) => {
    if (sourceKeys.includes(key) && !orderedKeys.includes(key)) {
      orderedKeys.push(key)
    }
  })
  sourceKeys.forEach((key) => {
    if (!orderedKeys.includes(key)) {
      orderedKeys.push(key)
    }
  })
  return orderedKeys
}

function syncQuickLinkPreferences(value, options = {}) {
  const normalized = normalizeQuickLinkPreferences(value)
  const sourceKeys = filteredQuickLinks.value.map((item) => item.key)
  const sourceKeySet = new Set(sourceKeys)
  const nextPreferences = {
    orderedKeys: buildQuickLinkOrder(sourceKeys, normalized.orderedKeys),
    hiddenKeys: normalized.hiddenKeys.filter((key) => sourceKeySet.has(key)),
  }
  quickLinkPreferences.value = nextPreferences
  if (options.persist && quickLinkPreferenceReady.value) {
    cache.local.setJSON(buildQuickLinkStorageKey(), nextPreferences)
  }
}

function loadQuickLinkPreferences() {
  quickLinkPreferenceReady.value = false
  let cachedPreferences = null
  try {
    cachedPreferences = cache.local.getJSON(buildQuickLinkStorageKey())
  } catch (error) {
    cachedPreferences = null
  }
  syncQuickLinkPreferences(cachedPreferences || {})
  quickLinkPreferenceReady.value = true
}

function sortQuickLinksByPreference(links) {
  const orderMap = new Map((quickLinkPreferences.value.orderedKeys || []).map((key, index) => [key, index]))
  return [...links].sort((left, right) => {
    const leftOrder = orderMap.has(left.key) ? orderMap.get(left.key) : Number.MAX_SAFE_INTEGER
    const rightOrder = orderMap.has(right.key) ? orderMap.get(right.key) : Number.MAX_SAFE_INTEGER
    if (leftOrder !== rightOrder) {
      return leftOrder - rightOrder
    }
    return Number(left.sort || 0) - Number(right.sort || 0)
  })
}

function updateQuickLinkPreferences(mutator) {
  const draft = {
    orderedKeys: [...quickLinkPreferences.value.orderedKeys],
    hiddenKeys: [...quickLinkPreferences.value.hiddenKeys],
  }
  mutator(draft)
  syncQuickLinkPreferences(draft, { persist: true })
}

function moveQuickLink(key, step) {
  updateQuickLinkPreferences((draft) => {
    const currentIndex = draft.orderedKeys.indexOf(key)
    const targetIndex = currentIndex + step
    if (currentIndex < 0 || targetIndex < 0 || targetIndex >= draft.orderedKeys.length) {
      return
    }
    const [movedKey] = draft.orderedKeys.splice(currentIndex, 1)
    draft.orderedKeys.splice(targetIndex, 0, movedKey)
  })
}

function toggleQuickLinkHidden(key) {
  updateQuickLinkPreferences((draft) => {
    if (draft.hiddenKeys.includes(key)) {
      draft.hiddenKeys = draft.hiddenKeys.filter((item) => item !== key)
      return
    }
    draft.hiddenKeys = [...draft.hiddenKeys, key]
  })
}

function resetQuickLinkPreferences() {
  cache.local.remove(buildQuickLinkStorageKey())
  syncQuickLinkPreferences({})
}

async function loadWorkbench() {
  loading.value = true
  try {
    const results = await Promise.allSettled([
      getProductionDashboardOverview({ periodType: periodType.value }),
      getProductionDashboardBomOverview(),
      getMyTodoList({ pageNum: 1, pageSize: 50 }),
      listRepair({ pageNum: 1, pageSize: 100 }),
      listProject({ pageNum: 1, pageSize: 1 }),
      listMold({ pageNum: 1, pageSize: 200 }),
      getBomPendingPurchaseReport({}),
      listMessage({ pageNum: 1, pageSize: 8, readStatus: 'unread' }),
      listPurchaseRequest({ pageNum: 1, pageSize: 50, status: 0 }),
      listPurchaseOrder({ pageNum: 1, pageSize: 50, status: 0 }),
      listMaterialInbound({ pageNum: 1, pageSize: 50, status: 0 }),
    ])

    const [
      overviewResult,
      bomResult,
      workflowResult,
      repairResult,
      projectResult,
      moldResult,
      pendingPurchaseResult,
      messageResult,
      purchaseRequestResult,
      purchaseOrderResult,
      inboundResult,
    ] = results

    if (overviewResult.status === 'fulfilled') {
      const data = overviewResult.value?.data || {}
      workOrderSummary.value = data.summary || {}
      latestActions.value = data.latestActions || []
    }

    if (bomResult.status === 'fulfilled') {
      bomSummary.value = bomResult.value?.data || {}
    }

    if (workflowResult.status === 'fulfilled') {
      workflowTodos.value = workflowResult.value?.rows || []
    } else {
      workflowTodos.value = []
    }

    if (repairResult.status === 'fulfilled') {
      repairRows.value = repairResult.value?.rows || []
    } else {
      repairRows.value = []
    }

    if (projectResult.status === 'fulfilled') {
      projectCount.value = Number(projectResult.value?.total || 0)
    }

    if (moldResult.status === 'fulfilled') {
      moldRows.value = moldResult.value?.rows || []
    } else {
      moldRows.value = []
    }

    if (pendingPurchaseResult.status === 'fulfilled') {
      pendingPurchaseRows.value = Array.isArray(pendingPurchaseResult.value?.data) ? pendingPurchaseResult.value.data : []
    } else {
      pendingPurchaseRows.value = []
    }

    if (messageResult.status === 'fulfilled') {
      messageRows.value = messageResult.value?.rows || []
      unreadMessageTotal.value = Number(messageResult.value?.total || 0)
    } else {
      messageRows.value = []
      unreadMessageTotal.value = 0
    }

    purchaseRequestRows.value = purchaseRequestResult.status === 'fulfilled' ? purchaseRequestResult.value?.rows || [] : []
    purchaseOrderRows.value = purchaseOrderResult.status === 'fulfilled' ? purchaseOrderResult.value?.rows || [] : []
    inboundRows.value = inboundResult.status === 'fulfilled' ? inboundResult.value?.rows || [] : []
  } finally {
    loading.value = false
  }
}

function handleQuickLink(item) {
  if (!item?.path) return
  router.push({
    path: normalizeLegacyEntryPath(item.path),
    query: item.query || undefined,
  })
}

function handlePriorityAction(item) {
  if (!item?.path) {
    return
  }
  router.push({
    path: normalizeLegacyEntryPath(item.path),
    query: {
      ...(item.query || {}),
      t: String(Date.now()),
    },
  })
}

function handleActionLane(item) {
  router.push({
    path: normalizeLegacyEntryPath('/approval-center'),
    query: {
      ...item.query,
      t: String(Date.now()),
    },
  })
}

function normalizeLegacyEntryPath(path) {
  const currentPath = String(path || '').trim()
  if (!currentPath) {
    return '/index'
  }
  const routeMap = {
    '/dashboard/index': '/index',
    '/home/index': '/index',
    '/workbench/index': '/workbench/overview',
    '/workbench/home': '/workbench/overview',
    '/approval-center/index': '/approval-center',
    '/workbench/todo/index': '/workbench/todo',
    '/message/index': '/message',
    '/workbench/message/index': '/workbench/message',
    '/workbench/messages': '/message',
  }
  return routeMap[currentPath] || currentPath
}

function openTodo(item) {
  if (item.sourceType === 'repair') {
    router.push({
      path: '/abnormal/repair',
      query: {
        from: 'workbench',
        repairNo: item.businessNo,
        openDetail: '1',
        t: String(Date.now()),
      },
    })
    return
  }

  if (item.sourceType === 'business') {
    if (item.businessType === 'purchase_request') {
      router.push({
        path: '/purchase/request',
        query: {
          requestId: String(item.businessId),
          autoOpen: '1',
          t: String(Date.now()),
        },
      })
      return
    }
    if (item.businessType === 'purchase_order') {
      router.push({
        path: '/purchase/order',
        query: {
          orderId: String(item.businessId),
          autoOpen: '1',
          t: String(Date.now()),
        },
      })
      return
    }
    if (item.businessType === 'material_inbound') {
      router.push({
        path: '/warehouse/inbound',
        query: {
          inboundId: String(item.businessId),
          autoOpen: '1',
          t: String(Date.now()),
        },
      })
      return
    }
  }

  const routeMap = {
    purchase_request: '/purchase/request',
    purchase_order: '/purchase/order',
    material_inbound: '/warehouse/inbound',
    delivery_change: '/data/deliveryChange',
    design_change: '/designChange/apply',
  }
  router.push(routeMap[item.businessType] || '/approval-center')
}

function openNotice(item) {
  router.push({
    path: '/message',
    query: item?.messageId
      ? {
          from: 'workbench',
          messageSource: String(item.messageSource || 'notice'),
          messageId: String(item.messageId),
          autoOpen: '1',
          t: String(Date.now()),
        }
      : {
          from: 'workbench',
          t: String(Date.now()),
        }
  })
}

function workflowTypeLabel(value) {
  return {
    purchase_request: '采购申请',
    purchase_order: '采购订单',
    material_inbound: '物料入库',
    delivery_change: '交期变更',
    design_change: '设变申请',
    repair_order: '整修单',
  }[value] || value || '流程任务'
}

function repairStatusLabel(value) {
  return {
    1: '草稿',
    2: '待审批',
    3: '整改中',
    4: '待验收',
    5: '已完成',
    6: '已关闭',
    7: '验收退回',
  }[Number(value)] || '-'
}

function currentRepairNodeLabel(row) {
  return {
    1: '单据审批',
    2: '方案评审',
    3: '整改执行',
    4: '验收评审',
  }[Number(row?.currentNode)] || repairStatusLabel(row?.status)
}

function repairActionLabel(status) {
  return {
    2: '去审批',
    3: '上报进展',
    4: '去验收',
    7: '去处理',
  }[Number(status)] || '查看详情'
}

function repairActionTag(status) {
  return {
    2: 'warning',
    3: 'primary',
    4: 'success',
    7: 'danger',
  }[Number(status)] || 'info'
}

function formatDateTime(value) {
  return parseTime(value) || '-'
}

function quickLinkBadge(key) {
  return {
    workflow: pendingApprovalCount.value,
    repair: repairApprovalCount.value + repairAcceptanceCount.value,
    purchase: pendingRequestApprovalCount.value,
    purchaseOrder: pendingOrderConfirmCount.value,
    inbound: pendingInboundConfirmCount.value,
    notice: unreadMessageCount.value,
    bom: bomSummary.value.shortageMolds || 0,
  }[key]
}

watch(
  () => `${userStore.id || 'anonymous'}:${workbenchProfile.value.key}`,
  () => {
    loadQuickLinkPreferences()
  },
  { immediate: true }
)

watch(quickLinkKeySignature, () => {
  if (!quickLinkPreferenceReady.value) {
    return
  }
  syncQuickLinkPreferences(quickLinkPreferences.value, { persist: true })
})

onMounted(() => {
  loadWorkbench()
})
</script>

<style scoped>
.workbench {
  min-height: calc(100vh - 84px);
  background:
    radial-gradient(circle at top right, rgba(30, 122, 255, 0.12), transparent 32%),
    linear-gradient(180deg, #f4f8ff 0%, #eef4fb 100%);
}

.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.8fr) minmax(320px, 1fr);
  gap: 18px;
  margin-bottom: 18px;
}

.hero-main,
.hero-stats {
  border-radius: 24px;
  box-shadow: 0 18px 40px rgba(21, 76, 158, 0.08);
}

.hero-main {
  padding: 28px;
  background: linear-gradient(135deg, #0d63df 0%, #3fb0ff 100%);
  color: #fff;
}

.hero-title-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.hero-eyebrow {
  margin-bottom: 10px;
  opacity: 0.86;
  font-size: 13px;
  letter-spacing: 0.08em;
}

.hero-title {
  margin: 0;
  font-size: 34px;
  line-height: 1.15;
}

.hero-subtitle {
  max-width: 760px;
  margin-top: 16px;
  line-height: 1.75;
  opacity: 0.94;
}

.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.55);
}

.hero-stat {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 120px;
  padding: 24px;
  background: rgba(255, 255, 255, 0.96);
}

.hero-stat-label {
  color: #61748c;
  font-size: 13px;
}

.hero-stat-value {
  margin-top: 10px;
  color: #101828;
  font-size: 36px;
  font-weight: 700;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}

.priority-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}

.priority-card {
  padding: 18px 20px;
  border: none;
  border-radius: 22px;
  text-align: left;
  color: #101828;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
  box-shadow: 0 14px 30px rgba(15, 63, 124, 0.07);
}

.priority-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 18px 36px rgba(15, 63, 124, 0.12);
}

.priority-card__label {
  color: #475467;
  font-size: 13px;
  font-weight: 600;
}

.priority-card__value {
  margin-top: 10px;
  font-size: 32px;
  font-weight: 700;
}

.priority-card__desc {
  margin-top: 8px;
  color: #1d2939;
  font-size: 14px;
  line-height: 1.6;
}

.priority-card__foot {
  margin-top: 8px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.priority-blue {
  background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%);
}

.priority-orange {
  background: linear-gradient(180deg, #fff7ed 0%, #ffffff 100%);
}

.priority-green {
  background: linear-gradient(180deg, #ecfdf3 0%, #ffffff 100%);
}

.priority-red {
  background: linear-gradient(180deg, #fff1f2 0%, #ffffff 100%);
}

.summary-card {
  padding: 18px;
  border-radius: 20px;
  background: #fff;
  box-shadow: 0 14px 30px rgba(15, 63, 124, 0.07);
}

.route-lane {
  margin-top: 18px;
  padding-top: 18px;
  border-top: 1px solid #edf2f7;
}

.route-lane-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
  color: #667085;
  font-size: 13px;
}

.route-lane-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.route-lane-item {
  padding: 14px 16px;
  border: 1px solid #d9e8ff;
  border-radius: 18px;
  background: linear-gradient(180deg, #ffffff 0%, #f6faff 100%);
  text-align: left;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.route-lane-item:hover {
  transform: translateY(-1px);
  border-color: #9bc2ff;
  box-shadow: 0 12px 24px rgba(32, 97, 183, 0.1);
}

.route-lane-item__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.route-lane-item__label {
  color: #1d2939;
  font-size: 14px;
  font-weight: 600;
}

.route-lane-item__value {
  color: #0d63df;
  font-size: 24px;
  font-weight: 700;
}

.route-lane-item__desc {
  margin-top: 8px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.summary-label {
  color: #667085;
  font-size: 13px;
}

.summary-value {
  margin-top: 12px;
  color: #101828;
  font-size: 30px;
  font-weight: 700;
}

.summary-foot {
  margin-top: 8px;
  color: #98a2b3;
  font-size: 12px;
  line-height: 1.6;
}

.tone-blue {
  background: linear-gradient(180deg, #ffffff 0%, #f2f7ff 100%);
}

.tone-cyan {
  background: linear-gradient(180deg, #ffffff 0%, #effbff 100%);
}

.tone-orange {
  background: linear-gradient(180deg, #ffffff 0%, #fff6ec 100%);
}

.tone-red {
  background: linear-gradient(180deg, #ffffff 0%, #fff1f2 100%);
}

.tone-green {
  background: linear-gradient(180deg, #ffffff 0%, #effcf4 100%);
}

.tone-purple {
  background: linear-gradient(180deg, #ffffff 0%, #f6f2ff 100%);
}

.content-grid {
  display: grid;
  grid-template-columns: 1.35fr 1fr 1fr;
  gap: 16px;
}

.panel {
  border: none;
  border-radius: 22px;
}

.panel-wide {
  grid-column: span 1;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 700;
}

.panel-heading {
  display: grid;
  gap: 4px;
}

.panel-subtitle {
  color: #667085;
  font-size: 12px;
  font-weight: 500;
}

.panel-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.quick-link-empty {
  min-height: 220px;
}

.quick-focus {
  margin-top: 18px;
  padding: 16px 18px;
  border-radius: 18px;
  background: linear-gradient(135deg, rgba(13, 99, 223, 0.06) 0%, rgba(63, 176, 255, 0.12) 100%);
}

.quick-focus__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  color: #667085;
  font-size: 12px;
}

.quick-focus__cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.quick-focus__card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border: 1px solid rgba(13, 99, 223, 0.12);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.86);
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.quick-focus__card:hover {
  transform: translateY(-1px);
  border-color: rgba(13, 99, 223, 0.24);
  box-shadow: 0 12px 24px rgba(13, 99, 223, 0.12);
}

.quick-focus__rank {
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(13, 99, 223, 0.1);
  color: #0d63df;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}

.quick-focus__title {
  flex: 1;
  color: #1d2939;
  font-size: 13px;
  font-weight: 700;
}

.quick-focus__badge {
  color: #0d63df;
  font-size: 18px;
  font-weight: 700;
}

.list-stack {
  display: grid;
  gap: 12px;
}

.list-item {
  width: 100%;
  padding: 14px 16px;
  border: 1px solid #edf2f7;
  border-radius: 16px;
  background: #f8fbff;
  text-align: left;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.list-item:hover {
  transform: translateY(-1px);
  border-color: #b8d4ff;
  box-shadow: 0 10px 24px rgba(32, 97, 183, 0.1);
}

.list-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}

.list-title {
  color: #101828;
  font-weight: 700;
  line-height: 1.5;
}

.list-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 8px;
  color: #667085;
  font-size: 12px;
}

.list-time {
  margin-top: 8px;
  color: #98a2b3;
  font-size: 12px;
}

.notice-content {
  margin-top: 8px;
  color: #667085;
  font-size: 13px;
  line-height: 1.6;
}

.insight-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.insight-card {
  padding: 16px;
  border: 1px solid #ecf0f5;
  border-radius: 18px;
  background: linear-gradient(180deg, #ffffff 0%, #f9fbff 100%);
}

.insight-title {
  color: #667085;
  font-size: 13px;
}

.insight-value {
  margin-top: 10px;
  color: #101828;
  font-size: 28px;
  font-weight: 700;
}

.insight-meta {
  margin-top: 8px;
  color: #98a2b3;
  font-size: 12px;
  line-height: 1.5;
}

.trend-list {
  display: grid;
  gap: 10px;
}

.trend-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px dashed #e4ebf3;
}

.trend-item:first-child {
  border-top: none;
}

.trend-title {
  color: #344054;
}

.trend-time {
  color: #98a2b3;
  font-size: 12px;
  white-space: nowrap;
}

.quick-config {
  display: grid;
  gap: 16px;
}

.quick-config__summary {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.quick-config__summary-title {
  color: #101828;
  font-size: 15px;
  font-weight: 700;
}

.quick-config__caption {
  margin-top: 6px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.quick-config__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-config__meta span {
  padding: 6px 10px;
  border-radius: 999px;
  background: #f2f6fb;
  color: #475467;
  font-size: 12px;
}

.quick-config__list {
  display: grid;
  gap: 12px;
}

.quick-config__item {
  display: grid;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid #e4ebf3;
  border-radius: 18px;
  background: linear-gradient(180deg, #ffffff 0%, #f9fbff 100%);
}

.quick-config__item.is-hidden {
  opacity: 0.72;
  background: linear-gradient(180deg, #fbfcfe 0%, #f5f7fa 100%);
}

.quick-config__main {
  display: flex;
  gap: 12px;
}

.quick-config__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  color: #fff;
  font-size: 18px;
  flex-shrink: 0;
}

.quick-config__body {
  min-width: 0;
  flex: 1;
}

.quick-config__title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-config__title {
  color: #1d2939;
  font-size: 14px;
  font-weight: 700;
}

.quick-config__order {
  color: #0d63df;
  font-size: 12px;
  font-weight: 700;
}

.quick-config__desc {
  margin-top: 8px;
  color: #667085;
  font-size: 12px;
  line-height: 1.6;
}

.quick-config__actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
}

@media (max-width: 1440px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .priority-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .content-grid {
    grid-template-columns: 1fr 1fr;
  }

  .insight-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .route-lane-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .quick-focus__cards {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 992px) {
  .hero {
    grid-template-columns: 1fr;
  }

  .content-grid {
    grid-template-columns: 1fr;
  }

  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .priority-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .hero-title-row {
    flex-direction: column;
  }

  .route-lane-header {
    flex-direction: column;
  }

  .route-lane-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .panel-header,
  .quick-focus__header,
  .quick-config__summary {
    flex-direction: column;
    align-items: flex-start;
  }

  .panel-actions,
  .quick-config__actions {
    flex-wrap: wrap;
  }
}

@media (max-width: 640px) {
  .summary-grid,
  .priority-grid,
  .insight-grid,
  .route-lane-grid {
    grid-template-columns: 1fr;
  }

  .hero-title {
    font-size: 28px;
  }

  .hero-stats {
    grid-template-columns: 1fr 1fr;
  }
}
</style>

<template>
  <div class="workbench app-container" v-loading="loading">
    <section class="hero-panel">
      <div class="hero-panel__backdrop hero-panel__backdrop--left"></div>
      <div class="hero-panel__backdrop hero-panel__backdrop--right"></div>

      <div class="hero-main">
        <div class="hero-badge">WORKBENCH</div>
        <div class="hero-title-row">
          <div class="hero-avatar">
            <img :src="userStore.avatar" alt="avatar" />
          </div>
          <div class="hero-copy">
            <h1>{{ greeting }}，{{ displayName }}</h1>
            <p>
              {{ userStore.deptName || '当前未绑定部门' }}
            </p>
            <div class="hero-inline-meta">
              <span>{{ todayFocusText }}</span>
              <span v-if="stats.todoCount">待办 {{ stats.todoCount }} 条</span>
              <span v-if="stats.unreadApprovalCount">审批消息未读 {{ stats.unreadApprovalCount }} 条</span>
            </div>
          </div>
        </div>

        <div class="hero-actions">
          <el-button type="primary" class="hero-action hero-action--primary" @click="goToApprovalMessage()">
            <el-icon><Bell /></el-icon>
            查看审批消息
          </el-button>
          <el-button plain class="hero-action" @click="goToMyTodo()">
            <el-icon><List /></el-icon>
            处理我的待办
          </el-button>
          <el-button text class="hero-link" @click="refreshWorkbench">
            <el-icon><RefreshRight /></el-icon>
            刷新工作台
          </el-button>
        </div>
      </div>

      <div class="hero-side">
        <div class="hero-info-card">
          <div class="hero-info-card__time">{{ currentTimeText }}</div>
          <div class="hero-info-card__date">{{ currentDateText }} {{ currentWeekText }}</div>
          <div class="hero-info-card__meta">
            <span class="hero-info-card__label">所在地</span>
            <strong>{{ locationText }}</strong>
          </div>
          <div class="hero-info-card__meta">
            <span class="hero-info-card__label">天气</span>
            <strong class="hero-info-card__value">{{ weatherText }}</strong>
          </div>
        </div>
      </div>
    </section>

    <section class="content-grid">
      <article class="panel panel--entry">
        <div class="panel__header">
          <div>
            <div class="panel__eyebrow">Fast Access</div>
            <h2>常用入口</h2>
          </div>
          <div class="panel__caption"></div>
        </div>

        <div class="entry-grid">
          <button
            v-for="entry in quickEntries"
            :key="entry.key"
            type="button"
            class="entry-card"
            :class="`entry-card--${entry.tone}`"
            @click="navigate(entry.route, entry.fallbackPath)"
          >
            <div class="entry-card__icon">
              <el-icon><component :is="entry.icon" /></el-icon>
            </div>
            <div class="entry-card__name">{{ entry.label }}</div>
            <div class="entry-card__desc">{{ entry.desc }}</div>
          </button>
        </div>
      </article>

      <article v-if="canViewMessage" class="panel">
        <div class="panel__header">
          <div>
            <div class="panel__eyebrow">Message Trace</div>
            <h2>审批消息</h2>
          </div>
          <el-button text @click="goToApprovalMessage">
            进入消息中心
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>

        <div v-if="messageRows.length" class="message-list">
          <button
            v-for="item in messageRows"
            :key="item.messageKey"
            type="button"
            class="message-item"
            @click="openMessage(item)"
          >
            <div class="message-item__title">{{ item.title || '审批消息' }}</div>
            <div class="message-item__content">{{ item.contentPreview || item.content || '暂无摘要' }}</div>
            <div class="message-item__foot">
              <el-tag size="small" :type="messageTypeTag(item.messageType)" effect="plain">
                {{ item.messageTypeLabel || '消息' }}
              </el-tag>
              <span>{{ formatTime(item.createTime) }}</span>
            </div>
          </button>
        </div>
        <el-empty v-else description="当前没有可展示的审批消息" />
      </article>

      <article class="panel">
        <div class="panel__header">
          <div>
            <div class="panel__eyebrow">Node Viewer</div>
            <h2>节点查看</h2>
          </div>
          <div class="panel__caption">预留项目节点、工单节点和关键审批节点的统一查看位。</div>
        </div>

        <div class="node-list">
          <div class="node-item">
            <div class="node-item__title">项目节点</div>
            <div class="node-item__desc">后续可接项目当前阶段、责任人和计划节点。</div>
          </div>
          <div class="node-item">
            <div class="node-item__title">工单节点</div>
            <div class="node-item__desc">后续可接工单执行工序、异常节点和回跳入口。</div>
          </div>
          <div class="node-item">
            <div class="node-item__title">审批节点</div>
            <div class="node-item__desc">后续可接审批链路节点、处理状态和关联业务单据。</div>
          </div>
        </div>
      </article>
    </section>
  </div>
</template>

<script setup>
import { ArrowRight, Bell, ChatDotRound, DataAnalysis, Document, List, Promotion, RefreshRight, Tickets } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getMyTodoList } from '@/api/workflow'
import { listMessage } from '@/api/system/message'
import useUserStore from '@/store/modules/user'
import { parseTime } from '@/utils/ruoyi'

defineOptions({
  name: 'DashBoard'
})

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)
const now = ref(new Date())
const messageRows = ref([])
const locationText = ref('定位中...')
const weatherText = ref('天气获取中...')
const stats = ref({
  todoCount: 0,
  unreadCount: 0,
  unreadApprovalCount: 0
})

let clockTimer = null

const permissionSet = computed(() => new Set(userStore.permissions || []))
const displayName = computed(() => userStore.nickName || userStore.name || '用户')
const canViewTodo = computed(() => hasPermission('workflow:todo:list'))
const canViewMessage = computed(() => hasPermission('system:message:list'))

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
  return '首页入口已接入审批与消息能力'
})

const quickEntries = computed(() => {
  const entries = [
    {
      key: 'aiChat',
      label: 'AI 对话',
      desc: '进入 AI 对话入口直接发起业务查询和处理',
      icon: ChatDotRound,
      tone: 'amber',
      permission: 'ai:chat:list',
      route: { path: '/ai/chat' }
    },
    {
      key: 'message',
      label: '审批消息',
      desc: '统一查看审批留痕、结果和回跳入口',
      icon: Bell,
      tone: 'blue',
      permission: 'system:message:list',
      route: { name: 'ApprovalMessage', query: { from: 'workbench', readStatus: 'all' } },
      fallbackPath: '/workflow/approvalMessage'
    },
    {
      key: 'application',
      label: '我的申请',
      desc: '跟进我发起的流程，当前走到哪一步',
      icon: Document,
      tone: 'teal',
      permission: 'workflow:application:list',
      route: { name: 'MyApplication' },
      fallbackPath: '/workflow/myApplication'
    },
    {
      key: 'productionDashboard',
      label: '生产驾驶舱',
      desc: '看生产域指标、异常和执行情况',
      icon: DataAnalysis,
      tone: 'navy',
      permission: 'production:workOrder:list',
      route: { name: 'ProductionDashboard' },
      fallbackPath: '/production/dashboard'
    },
    {
      key: 'purchase',
      label: '采购申请',
      desc: '进入采购申请列表继续跟进审批后的业务动作',
      icon: Promotion,
      tone: 'purple',
      permission: 'purchase:request:list',
      route: { path: '/purchase/request' }
    },
    {
      key: 'designChange',
      label: '设变申请',
      desc: '发起或跟进设变流程和执行动作',
      icon: Tickets,
      tone: 'emerald',
      permission: 'designChange:apply:list',
      route: { path: '/designChange/apply' }
    }
  ]
  return entries.filter(item => hasPermission(item.permission))
})

function hasPermission(permission) {
  if (!permission) return true
  return permissionSet.value.has('*:*:*') || permissionSet.value.has(permission)
}

function resolveTotal(response) {
  return Number(response?.total || response?.rows?.length || 0)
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

function messageTypeTag(value) {
  return {
    approval: 'warning',
    business: 'primary',
    abnormal: 'danger',
    announcement: 'success',
    system: 'info'
  }[value] || 'info'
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

function goToMyApplication() {
  return navigate({ name: 'MyApplication' }, '/workflow/myApplication')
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
    weatherText.value = '请允许浏览器定位后查看'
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
      ? `${weatherCodeLabel(current.weather_code)} ${temperature ?? '-'}°C · 风速 ${windSpeed} km/h`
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
      latestMessageResult
    ] = await Promise.allSettled([
      canViewTodo.value ? getMyTodoList({ pageNum: 1, pageSize: 4 }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread', messageType: 'approval' }) : Promise.resolve(null),
      canViewMessage.value ? listMessage({ pageNum: 1, pageSize: 4, readStatus: 'all', messageType: 'approval' }) : Promise.resolve(null)
    ])

    const todoRes = todoResult.status === 'fulfilled' ? todoResult.value : null
    const unreadRes = unreadResult.status === 'fulfilled' ? unreadResult.value : null
    const unreadApprovalRes = unreadApprovalResult.status === 'fulfilled' ? unreadApprovalResult.value : null
    const latestMessageRes = latestMessageResult.status === 'fulfilled' ? latestMessageResult.value : null

    messageRows.value = (latestMessageRes?.rows || []).map(normalizeMessageRow)
    stats.value = {
      todoCount: resolveTotal(todoRes),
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
  --wb-bg: #f4f7fb;
  --wb-panel: rgba(255, 255, 255, 0.88);
  --wb-text: #10233d;
  --wb-muted: #61758f;
  --wb-border: rgba(133, 156, 192, 0.18);
  --wb-shadow: 0 18px 40px rgba(30, 64, 124, 0.08);
  --wb-primary: #1456c5;
  --wb-teal: #0e8f8f;
  --wb-amber: #c27a00;
  --wb-rose: #c04d73;
  --wb-navy: #203a80;
  min-height: calc(100vh - 84px);
  padding-bottom: 24px;
  background:
    radial-gradient(circle at top left, rgba(56, 132, 255, 0.16), transparent 26%),
    radial-gradient(circle at top right, rgba(14, 143, 143, 0.14), transparent 24%),
    linear-gradient(180deg, #f9fbff 0%, var(--wb-bg) 100%);
  color: var(--wb-text);
  font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;
}

.hero-panel {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) 280px;
  gap: 18px;
  padding: 18px 20px;
  overflow: hidden;
  border: 1px solid rgba(85, 134, 218, 0.15);
  border-radius: 22px;
  background:
    linear-gradient(135deg, rgba(16, 58, 126, 0.98) 0%, rgba(17, 89, 197, 0.95) 52%, rgba(45, 162, 180, 0.88) 100%);
  box-shadow: none;
  color: #fff;
}

.hero-panel__backdrop {
  position: absolute;
  border-radius: 999px;
  opacity: 0.22;
  pointer-events: none;
}

.hero-panel__backdrop--left {
  top: -80px;
  left: -40px;
  width: 220px;
  height: 220px;
  background: linear-gradient(135deg, #fff, transparent);
}

.hero-panel__backdrop--right {
  right: -30px;
  bottom: -60px;
  width: 240px;
  height: 240px;
  background: linear-gradient(135deg, #7df3ff, transparent);
}

.hero-main,
.hero-side {
  position: relative;
  z-index: 1;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  padding: 6px 12px;
  margin-bottom: 12px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  letter-spacing: 0.18em;
  font-size: 11px;
  font-weight: 700;
}

.hero-title-row {
  display: flex;
  gap: 14px;
  align-items: center;
}

.hero-avatar {
  flex: 0 0 64px;
  width: 64px;
  height: 64px;
  padding: 3px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.12);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.16);
}

.hero-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  border-radius: 17px;
  object-fit: cover;
}

.hero-copy h1 {
  margin: 0;
  font-size: 26px;
  line-height: 1.15;
  font-weight: 700;
}

.hero-copy p {
  margin: 6px 0 0;
  max-width: 860px;
  color: rgba(255, 255, 255, 0.82);
  font-size: 13px;
  line-height: 1.6;
}

.hero-inline-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin-top: 10px;
  color: rgba(255, 255, 255, 0.76);
  font-size: 12px;
}

.hero-inline-meta span {
  position: relative;
}

.hero-inline-meta span:not(:last-child)::after {
  position: absolute;
  top: 50%;
  right: -8px;
  width: 3px;
  height: 3px;
  margin-top: -1px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.45);
  content: '';
}

.hero-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 14px;
}

.hero-action {
  height: 34px;
  padding: 0 14px;
  border-radius: 12px;
}

.hero-action--primary {
  background: #ffffff;
  border-color: #ffffff;
  color: #123a82;
}

.hero-link {
  color: rgba(255, 255, 255, 0.88);
}

.hero-side {
  display: flex;
  align-items: stretch;
}

.hero-info-card {
  width: 100%;
  padding: 14px 16px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 18px;
  background: rgba(8, 29, 71, 0.22);
  backdrop-filter: blur(10px);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.04);
}

.hero-info-card__time {
  font-size: 32px;
  font-weight: 700;
  line-height: 1;
  color: #fff;
}

.hero-info-card__date {
  margin-top: 8px;
  color: rgba(255, 255, 255, 0.74);
  font-size: 12px;
}

.hero-info-card__meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  min-height: 34px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.92);
  font-size: 12px;
  line-height: 1.2;
}

.hero-info-card__label {
  color: rgba(255, 255, 255, 0.62);
  font-size: 12px;
  line-height: 1.2;
}

.hero-info-card__value {
  text-align: right;
  line-height: 1.2;
  font-size: 13px;
  font-weight: 600;
}

.content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(300px, 0.9fr) minmax(280px, 0.9fr);
  gap: 10px;
  margin-top: 12px;
}

.panel {
  padding: 14px;
  border: 1px solid var(--wb-border);
  border-radius: 18px;
  background: var(--wb-panel);
  box-shadow: var(--wb-shadow);
}

.panel__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}

.panel__eyebrow {
  color: #7790b0;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.panel__header h2 {
  margin: 4px 0 0;
  font-size: 18px;
  line-height: 1.2;
}

.panel__caption {
  max-width: 360px;
  color: var(--wb-muted);
  font-size: 12px;
  line-height: 1.6;
  text-align: right;
}

.message-list {
  display: grid;
  gap: 12px;
}

.node-list {
  display: grid;
  gap: 10px;
}

.node-item {
  padding: 12px 13px;
  border: 1px solid rgba(116, 139, 175, 0.14);
  border-radius: 14px;
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
}

.node-item__title {
  color: var(--wb-text);
  font-size: 14px;
  font-weight: 700;
}

.node-item__desc {
  margin-top: 6px;
  color: var(--wb-muted);
  font-size: 12px;
  line-height: 1.6;
}

.message-item {
  width: 100%;
  padding: 12px 13px;
  border: 1px solid rgba(116, 139, 175, 0.16);
  border-radius: 14px;
  background: linear-gradient(180deg, #ffffff 0%, #f7fbff 100%);
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}

.message-item:hover,
.entry-card:hover {
  transform: translateY(-2px);
  border-color: rgba(20, 86, 197, 0.28);
  box-shadow: 0 16px 30px rgba(27, 71, 143, 0.1);
}

.message-item__foot {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: center;
}

.message-item__title {
  font-weight: 700;
  color: var(--wb-text);
  font-size: 14px;
}

.message-item__content,
.message-item__foot span {
  color: var(--wb-muted);
  font-size: 12px;
  line-height: 1.55;
}

.message-item__content {
  display: -webkit-box;
  margin-top: 8px;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.message-item__foot {
  margin-top: 8px;
}

.entry-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.entry-card {
  padding: 14px;
  border: 1px solid rgba(116, 139, 175, 0.16);
  border-radius: 16px;
  background: #fff;
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}

.entry-card__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 12px;
  font-size: 17px;
  margin-bottom: 12px;
}

.entry-card__name {
  font-size: 15px;
  font-weight: 700;
  color: var(--wb-text);
}

.entry-card__desc {
  margin-top: 6px;
  color: var(--wb-muted);
  font-size: 12px;
  line-height: 1.6;
}

.entry-card--amber .entry-card__icon {
  background: rgba(194, 122, 0, 0.1);
  color: var(--wb-amber);
}

.entry-card--blue .entry-card__icon {
  background: rgba(20, 86, 197, 0.1);
  color: var(--wb-primary);
}

.entry-card--teal .entry-card__icon {
  background: rgba(14, 143, 143, 0.1);
  color: var(--wb-teal);
}

.entry-card--navy .entry-card__icon {
  background: rgba(32, 58, 128, 0.1);
  color: var(--wb-navy);
}

.entry-card--purple .entry-card__icon {
  background: rgba(110, 88, 204, 0.1);
  color: #6e58cc;
}

.entry-card--emerald .entry-card__icon {
  background: rgba(19, 148, 115, 0.1);
  color: #139473;
}

@media (max-width: 1440px) {
  .content-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1100px) {
  .hero-panel,
  .content-grid {
    grid-template-columns: 1fr;
  }

  .entry-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .workbench {
    padding-right: 0;
    padding-left: 0;
  }

  .hero-panel,
  .panel {
    border-radius: 16px;
  }

  .hero-panel {
    padding: 16px;
  }

  .hero-title-row,
  .panel__header {
    flex-direction: column;
    align-items: flex-start;
  }

  .content-grid,
  .entry-grid {
    grid-template-columns: 1fr;
  }

  .panel__caption {
    text-align: left;
  }

  .message-item__foot,
  .hero-inline-meta {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-info-card__meta {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

<template>
  <div class="production-dashboard app-container">
    <div class="hero">
      <div class="hero-main">
        <div class="hero-title">生产驾驶舱</div>
        <div class="hero-subtitle">聚焦生产域执行、缺料、异常与整修闭环。首页工作台看全局，生产驾驶舱看现场推进细节。</div>
      </div>
      <div class="hero-side">
        <el-radio-group v-model="periodType" @change="loadOverview">
          <el-radio-button label="today">今天</el-radio-button>
          <el-radio-button label="week">本周</el-radio-button>
          <el-radio-button label="month">本月</el-radio-button>
          <el-radio-button label="7days">近7天</el-radio-button>
          <el-radio-button label="30days">近30天</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <div class="entry-grid">
      <button
        v-for="item in productionEntryCards"
        :key="item.key"
        type="button"
        class="entry-card"
        @click="handleEntryAction(item)"
      >
        <div class="entry-card__label">{{ item.label }}</div>
        <div class="entry-card__value">{{ item.value }}</div>
        <div class="entry-card__desc">{{ item.description }}</div>
      </button>
    </div>

    <el-row :gutter="16" v-loading="loading">
      <el-col :xl="6" :lg="8" :md="12" :sm="24" v-for="card in summaryCards" :key="card.key">
        <div class="metric-card">
          <div class="metric-label">{{ card.label }}</div>
          <div class="metric-value">{{ card.value }}</div>
          <div class="metric-foot">{{ card.foot }}</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="section-row" v-loading="loading">
      <el-col :xl="8" :lg="12" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>执行看板</span>
          </div>
          <div class="kv-list">
            <div class="kv-item"><span>今日开工</span><strong>{{ execution.todayStartedWorkOrders || 0 }}</strong></div>
            <div class="kv-item"><span>今日完工</span><strong>{{ execution.todayCompletedWorkOrders || 0 }}</strong></div>
            <div class="kv-item"><span>报工工时</span><strong>{{ execution.reportHours || 0 }}</strong></div>
          </div>
        </div>
      </el-col>
      <el-col :xl="8" :lg="12" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>异常与返工</span>
          </div>
          <div class="kv-list">
            <div class="kv-item"><span>异常挂起</span><strong>{{ abnormal.abnormalWorkOrders || 0 }}</strong></div>
            <div class="kv-item"><span>返工工单</span><strong>{{ abnormal.reworkWorkOrders || 0 }}</strong></div>
            <div class="kv-item"><span>待处理重排</span><strong>{{ abnormal.pendingRescheduleRequests || 0 }}</strong></div>
            <div class="kv-item"><span>设变影响</span><strong>{{ abnormal.designImpactWorkOrders || 0 }}</strong></div>
          </div>
        </div>
      </el-col>
      <el-col :xl="8" :lg="12" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>齐套与缺料</span>
          </div>
          <div class="kv-list">
            <div class="kv-item"><span>齐套模具</span><strong>{{ bomOverview.materialCompleteMolds || 0 }}</strong></div>
            <div class="kv-item"><span>缺料模具</span><strong>{{ bomOverview.shortageMolds || 0 }}</strong></div>
            <div class="kv-item"><span>缺料零件</span><strong>{{ bomOverview.shortageParts || 0 }}</strong></div>
            <div class="kv-item"><span>阻塞零件</span><strong>{{ bomOverview.blockedParts || bomOverview.blockedWorkOrders || 0 }}</strong></div>
          </div>
          <div class="placeholder-note">
            <el-alert
              :title="bomOverview.message || '已接入真实 BOM 数据'"
              :type="bomOverview.connected ? 'success' : 'info'"
              :closable="false"
              show-icon
            />
          </div>
          <div v-if="(bomOverview.blockReasonSummary || []).length" class="reason-note">
            <div class="reason-title">当前阻塞原因</div>
            <div class="reason-tags">
              <el-tag v-for="item in bomOverview.blockReasonSummary" :key="item.reason" type="danger" effect="plain">
                {{ item.reason }} {{ item.count }}
              </el-tag>
            </div>
          </div>
        </div>
      </el-col>
      <el-col :xl="8" :lg="24" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>工单完成率</span>
          </div>
          <div class="rate-wrap">
            <el-progress :percentage="summary.completionRate || 0" :stroke-width="18" status="success" />
            <div class="rate-note">已完成 {{ summary.completedWorkOrders || 0 }} / 总数 {{ summary.totalWorkOrders || 0 }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="section-row" v-loading="loading">
      <el-col :xl="10" :lg="24" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>待办事项</span>
            <el-button link type="primary" @click="router.push('/approval-center')">统一审批中心</el-button>
          </div>
          <el-empty v-if="!todoItems.length" description="暂无待办事项" />
          <div v-else class="list-stack">
            <div class="todo-item clickable" v-for="item in todoItems" :key="item.id" @click="openTodo(item)">
              <div class="todo-top">
                <span class="todo-no">{{ item.orderNo }}</span>
                <el-tag v-if="item.todoType === 'repair_order'" type="danger">整修待办</el-tag>
                <el-tag v-else-if="item.scheduleStatus === 0" type="warning">待排产</el-tag>
                <el-tag v-else-if="item.abnormalStatus === 1" type="danger">异常</el-tag>
                <el-tag v-else-if="item.rescheduleRequestStatus === 1" type="info">重排待处理</el-tag>
                <el-tag v-else type="success">处理中</el-tag>
              </div>
              <div class="todo-bottom">{{ item.moldNo || '-' }} / {{ item.partName || '-' }}</div>
            </div>
          </div>
        </div>
      </el-col>
      <el-col :xl="7" :lg="12" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>最新动态</span>
          </div>
          <el-empty v-if="!latestActions.length" description="暂无动态" />
          <div v-else class="list-stack">
            <div class="activity-item" v-for="item in latestActions" :key="item.id">
              <div class="activity-title">{{ item.title }}</div>
              <div class="activity-time">{{ formatTime(item.time) }}</div>
            </div>
          </div>
        </div>
      </el-col>
      <el-col :xl="7" :lg="12" :md="24">
        <div class="panel">
          <div class="panel-header">
            <span>消息通知</span>
            <el-button link type="primary" @click="openMessageCenter()">消息中心</el-button>
          </div>
          <el-empty v-if="!notices.length" description="暂无通知" />
          <div v-else class="list-stack">
            <div class="notice-item clickable" v-for="item in notices" :key="item.id" @click="openNotice(item)">
              <div class="notice-title">{{ item.title }}</div>
              <div class="notice-content">{{ item.content }}</div>
              <div class="notice-time">{{ formatTime(item.createTime) }}</div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup name="ProductionDashboard">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getProductionDashboardBomOverview, getProductionDashboardOverview } from '@/api/production/dashboard'
import { parseTime } from '@/utils/ruoyi'

const router = useRouter()
const loading = ref(false)
const periodType = ref('month')
const summary = ref({})
const execution = ref({})
const abnormal = ref({})
const bomOverview = ref({})
const todoItems = ref([])
const latestActions = ref([])
const notices = ref([])

const summaryCards = computed(() => [
  { key: 'total', label: '工单总数', value: summary.value.totalWorkOrders || 0, foot: '当前周期内全部工单' },
  { key: 'pending', label: '待排产工单', value: summary.value.pendingScheduleWorkOrders || 0, foot: '等待排产组处理' },
  { key: 'scheduled', label: '已排产工单', value: summary.value.scheduledWorkOrders || 0, foot: '已完成排产回写' },
  { key: 'running', label: '进行中工单', value: summary.value.inProgressWorkOrders || 0, foot: '现场正在执行' },
  { key: 'completed', label: '已完成工单', value: summary.value.completedWorkOrders || 0, foot: '已完工闭环' },
  { key: 'rate', label: '工单完成率', value: `${summary.value.completionRate || 0}%`, foot: '按工单数量统计' },
])

const repairTodoCount = computed(() => todoItems.value.filter((item) => item.todoType === 'repair_order').length)
const workOrderTodoCount = computed(() => todoItems.value.filter((item) => item.todoType !== 'repair_order').length)
const productionEntryCards = computed(() => [
  {
    key: 'approval',
    label: '生产待办',
    value: todoItems.value.length,
    description: '进入统一审批中心，先处理审批、确认和整修卡点',
    path: '/approval-center',
    query: { taskScope: 'all' }
  },
  {
    key: 'workOrder',
    label: '工单执行',
    value: workOrderTodoCount.value,
    description: '聚焦待排产、异常、重排和现场执行工单',
    path: '/production/workOrder',
    query: { dashboardEntry: '1', filterPreset: 'pendingSchedule', scheduleStatus: '0' }
  },
  {
    key: 'bom',
    label: '缺料跟进',
    value: bomOverview.value.shortageMolds || 0,
    description: '直达 BOM 缺料与采购推进链路',
    path: '/system/bom',
    query: { activeTab: 'pendingPurchase' }
  },
  {
    key: 'repair',
    label: '整修闭环',
    value: repairTodoCount.value,
    description: '处理整修审批、整改进展和验收任务',
    path: '/approval-center',
    query: { taskScope: 'repair', businessType: 'repair_order' }
  },
  {
    key: 'message',
    label: '生产消息',
    value: notices.value.length,
    description: '查看来自生产域的通知和系统公告',
    path: '/message',
    query: { from: 'productionDashboard' }
  }
])

function loadOverview() {
  loading.value = true
  Promise.all([
    getProductionDashboardOverview({ periodType: periodType.value }),
    getProductionDashboardBomOverview(),
  ]).then(([overviewResponse, bomResponse]) => {
    const data = overviewResponse.data || {}
    summary.value = data.summary || {}
    execution.value = data.execution || {}
    abnormal.value = data.abnormal || {}
    todoItems.value = data.todoItems || []
    latestActions.value = data.latestActions || []
    notices.value = data.notices || []
    bomOverview.value = bomResponse.data || {}
    loading.value = false
  }).catch(() => {
    loading.value = false
  })
}

function formatTime(value) {
  return parseTime(value) || '-'
}

function cleanQuery(query = {}) {
  return Object.fromEntries(
    Object.entries(query).filter(([, value]) => value !== undefined && value !== null && value !== '')
  )
}

function handleEntryAction(item) {
  if (!item?.path) {
    return
  }
  router.push({
    path: item.path,
    query: cleanQuery({
      ...(item.query || {}),
      t: String(Date.now())
    })
  })
}

function openTodo(item) {
  if (item.todoType === 'repair_order' && item.businessId) {
    router.push({
      path: '/abnormal/repair',
      query: {
        from: 'productionDashboard',
        repairNo: item.orderNo,
        openDetail: '1',
        t: Date.now()
      }
    })
    return
  }
  const workOrderQuery = {
    dashboardEntry: '1',
    id: item.businessId ? String(item.businessId) : undefined,
    orderNo: item.orderNo ? String(item.orderNo) : undefined,
    moldNo: item.moldNo ? String(item.moldNo) : undefined,
    t: String(Date.now())
  }

  if (Number(item.scheduleStatus) === 0) {
    workOrderQuery.filterPreset = 'pendingSchedule'
    workOrderQuery.scheduleStatus = '0'
  } else if (Number(item.rescheduleRequestStatus) === 1) {
    workOrderQuery.filterPreset = 'reschedulePending'
    workOrderQuery.rescheduleRequestStatus = '1'
  } else if (Number(item.designChangeImpactFlag) === 1 || Number(item.abnormalStatus) === 3) {
    workOrderQuery.filterPreset = 'designChange'
    workOrderQuery.designChangeImpactFlag = '1'
  } else if (Number(item.abnormalStatus) === 1) {
    workOrderQuery.filterPreset = 'abnormal'
    workOrderQuery.abnormalStatus = '1'
  } else if (item.status !== undefined && item.status !== null) {
    workOrderQuery.filterPreset = 'running'
    workOrderQuery.status = String(item.status)
  }

  router.push({
    path: '/production/workOrder',
    query: cleanQuery(workOrderQuery)
  })
}

function openMessageCenter(query = {}) {
  router.push({
    path: '/message',
    query: cleanQuery({
      from: 'productionDashboard',
      ...query,
      t: String(Date.now())
    })
  })
}

function openNotice(item) {
  openMessageCenter(
    item?.id
      ? {
          noticeId: String(item.id),
          autoOpen: '1'
        }
      : {}
  )
}

loadOverview()
</script>

<style scoped>
.production-dashboard {
  background: linear-gradient(180deg, #f6f9ff 0%, #eef4f8 100%);
  min-height: calc(100vh - 84px);
}

.hero {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px;
  margin-bottom: 16px;
  background: linear-gradient(135deg, #0f5fd6 0%, #32a3ff 100%);
  border-radius: 18px;
  color: #fff;
}

.hero-title {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 8px;
}

.hero-subtitle {
  max-width: 760px;
  line-height: 1.6;
  opacity: 0.92;
}

.metric-card {
  background: #fff;
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: 0 8px 24px rgba(28, 61, 120, 0.08);
  min-height: 132px;
}

.entry-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}

.entry-card {
  padding: 18px;
  border: 1px solid #d9e8ff;
  border-radius: 16px;
  background: linear-gradient(180deg, #ffffff 0%, #f7fbff 100%);
  text-align: left;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.entry-card:hover {
  transform: translateY(-2px);
  border-color: #9bc2ff;
  box-shadow: 0 12px 24px rgba(32, 97, 183, 0.1);
}

.entry-card__label {
  color: #667085;
  font-size: 13px;
}

.entry-card__value {
  margin-top: 10px;
  color: #101828;
  font-size: 30px;
  font-weight: 700;
}

.entry-card__desc {
  margin-top: 8px;
  color: #475467;
  font-size: 12px;
  line-height: 1.6;
}

.metric-label {
  color: #5c6a7a;
  font-size: 14px;
  margin-bottom: 12px;
}

.metric-value {
  font-size: 32px;
  font-weight: 700;
  color: #101828;
  margin-bottom: 10px;
}

.metric-foot {
  color: #8b97a8;
  font-size: 12px;
}

.section-row {
  margin-top: 4px;
}

.panel {
  background: #fff;
  border-radius: 16px;
  padding: 20px;
  min-height: 320px;
  box-shadow: 0 8px 24px rgba(28, 61, 120, 0.08);
  margin-bottom: 16px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 18px;
  font-weight: 700;
  color: #111827;
  margin-bottom: 16px;
}

.kv-list {
  display: grid;
  gap: 14px;
}

.kv-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 0;
  border-bottom: 1px dashed #e5e7eb;
  color: #475467;
}

.kv-item strong {
  font-size: 22px;
  color: #111827;
}

.rate-wrap {
  padding-top: 12px;
}

.placeholder-note {
  margin-top: 16px;
}

.reason-note {
  margin-top: 12px;
}

.reason-title {
  margin-bottom: 8px;
  color: #5c6a7a;
  font-size: 12px;
}

.reason-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.rate-note {
  margin-top: 14px;
  color: #667085;
  font-size: 13px;
}

.list-stack {
  display: grid;
  gap: 12px;
}

.todo-item,
.activity-item,
.notice-item {
  padding: 14px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #edf2f7;
}

.clickable {
  cursor: pointer;
}

.clickable:hover {
  border-color: #b7d7ff;
  box-shadow: 0 6px 18px rgba(30, 111, 255, 0.12);
}

.todo-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.todo-no,
.activity-title,
.notice-title {
  font-weight: 600;
  color: #111827;
}

.todo-bottom,
.notice-content {
  color: #667085;
  font-size: 13px;
}

.activity-time,
.notice-time {
  margin-top: 6px;
  color: #98a2b3;
  font-size: 12px;
}

@media (max-width: 992px) {
  .hero {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .entry-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .entry-grid {
    grid-template-columns: 1fr;
  }
}
</style>

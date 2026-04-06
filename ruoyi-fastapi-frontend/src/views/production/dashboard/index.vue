<template>
  <div class="production-dashboard app-container">
    <div class="hero">
      <div class="hero-main">
        <div class="hero-title">生产驾驶舱</div>
        <div class="hero-subtitle">第一阶段仅接工单项目可控数据，用于生产主管总览工单执行、异常、返工和重排情况。</div>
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
          </div>
          <el-empty v-if="!notices.length" description="暂无通知" />
          <div v-else class="list-stack">
            <div class="notice-item clickable" v-for="item in notices" :key="item.id" @click="openNotices">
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

function openTodo(item) {
  if (item.todoType === 'repair_order' && item.businessId) {
    router.push({
      path: '/abnormal/repair',
      query: {
        repairNo: item.orderNo,
        t: Date.now()
      }
    })
    return
  }
  if (item.businessId) {
    router.push({
      path: '/production/workOrder',
      query: {
        orderId: item.businessId,
        t: Date.now()
      }
    })
  }
}

function openNotices() {
  router.push('/system/notice')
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
}
</style>

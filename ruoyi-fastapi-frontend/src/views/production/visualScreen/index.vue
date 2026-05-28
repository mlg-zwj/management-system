<template>
  <div class="app-container visual-screen-page">
    <main id="screen" class="screen show-mode">
      <section class="hero">
        <article class="card hero-main">
          <div class="eyebrow">生产可视化大屏</div>
          <div class="hero-top">
            <div class="hero-title">
              <div class="hero-terms">
                <span v-for="term in heroTerms" :key="term" class="hero-term">{{ term }}</span>
              </div>
              <h1>工单运营看板</h1>
              <p>视觉风格对齐业务后台，按第一阶段范围聚焦工单总览、执行态势、齐套与异常、重点风险工单与固定下钻入口，不做典型蓝屏指挥中心的强展示化风格。</p>
            </div>
            <div class="header-actions">
              <div class="period-switch" aria-label="工单运营看板时间范围">
                <button
                  v-for="item in periodOptions"
                  :key="item.value"
                  :class="['period-btn', { active: selectedPeriodType === item.value }]"
                  type="button"
                  @click="handlePeriodChange(item.value)"
                >
                  {{ item.label }}
                </button>
              </div>
              <button class="ghost-btn" type="button" @click="showPhasePlanComingSoon">查看阶段方案</button>
              <button class="ghost-btn" type="button" @click="exportCurrentSnapshot">导出当前快照</button>
            </div>
          </div>
          <div class="hero-overview">
            <div class="hero-kpis">
              <div class="hero-kpi" v-for="item in heroKpiItems" :key="item.key">
                <div class="label">{{ item.label }}</div>
                <div :class="['value', item.valueClass]">{{ item.value }}</div>
                <div class="sub">{{ item.sub }}</div>
              </div>
            </div>
            <div class="hero-focus">
              <div class="hero-focus-head">
                <strong>重点工单提醒</strong>
                <span class="hero-focus-tag">{{ heroFocusTag }}</span>
              </div>
              <div class="hero-focus-list">
                <div class="hero-focus-item" v-for="(item, index) in heroFocusItems" :key="`${item.time}-${index}`">
                  <span class="time">{{ item.time }}</span>
                  <span class="text">{{ item.text }}</span>
                </div>
              </div>
            </div>
          </div>
          <div class="funnel-row">
            <div :class="['funnel-step', item.stepClass]" v-for="item in funnelSteps" :key="item.key">
              <div class="label">{{ item.label }}</div>
              <div :class="['value', item.valueClass]">{{ item.value }}</div>
              <div class="desc">{{ item.desc }}</div>
            </div>
          </div>
          <div class="phase-row">
            <div class="phase-card active">
              <strong>阶段 1</strong>
              <span>工单总览、执行态势、风险暴露</span>
            </div>
            <div class="phase-card">
              <strong>阶段 2</strong>
              <span>工序报工、延期预警、执行联动</span>
            </div>
            <div class="phase-card">
              <strong>阶段 3</strong>
              <span>排产、委外、试模、交付协同</span>
            </div>
            <div class="phase-card">
              <strong>阶段 4</strong>
              <span>全屏展示、轮播、实时刷新优化</span>
            </div>
          </div>
        </article>

        <aside class="card hero-side">
          <div class="time-box">
            <div>
              <strong>{{ currentTimeText }}</strong>
              <span>{{ currentDateText }}</span>
            </div>
            <div class="mode-box">
              <button class="mode-btn active" type="button">展示模式</button>
              <button class="mode-btn" type="button" @click="goDriveMode">驾驶模式</button>
            </div>
          </div>
          <div class="hero-side-grid">
            <div class="meta-card meta-card--stat" v-for="item in sideKpiItems" :key="item.key">
              <div class="label">{{ item.label }}</div>
              <div :class="['value', item.valueClass]">{{ item.value }}</div>
              <div :class="['sub', item.subClass]">{{ item.sub }}</div>
            </div>
            <div class="meta-card meta-card--alert">
              <div class="muted">{{ sideAlert.label }}</div>
              <strong>{{ sideAlert.value }}</strong>
            </div>
          </div>
        </aside>
      </section>

      <section class="show-layout show-only">
        <section class="show-section show-mosaic-grid">
          <article class="card panel show-tile show-tile--trend show-tile--status tile-status">
            <div class="chart-shell">
              <div class="chart-canvas">
                <div id="showStatusDistribution" class="echart-box" aria-label="工单状态分布图"></div>
              </div>
            </div>
          </article>

          <article class="card panel show-tile show-tile--trend tile-trend">
            <div class="chart-shell">
              <div class="chart-canvas">
                <div id="showTrendExecution" class="echart-box" aria-label="执行态势趋势图"></div>
              </div>
            </div>
          </article>

          <article class="card panel show-tile show-tile--stream tile-stream">
            <div class="section-head">
              <div>
                <h2>生产实时播报</h2>
              </div>
            </div>
            <div class="stream-ticker-viewport" id="streamBroadcastViewport">
              <div class="broadcast-list stream-ticker" id="streamBroadcastList" :style="streamTickerStyle">
                <div class="broadcast-item" v-for="item in streamBroadcastItems" :key="item.renderKey">
                  <i class="broadcast-dot" :style="{ background: item.color }"></i>
                  <span class="stream-time">{{ item.time }}</span>
                  <div class="stream-line">
                    <strong>{{ item.operator }}</strong>
                    <span>{{ item.action }} {{ item.text }}</span>
                  </div>
                  <span>{{ item.meta }}</span>
                </div>
              </div>
            </div>
          </article>

          <article class="card panel show-tile tile-risk">
            <div class="risk-matrix-head">
              <div class="legend legend--matrix" aria-label="风险等级说明">
                <span><i style="background:#f56c6c"></i>高风险</span>
                <span><i style="background:#e6a23c"></i>中风险</span>
                <span><i style="background:#409eff"></i>低风险</span>
              </div>
              <h2>风险分级矩阵</h2>
              <div class="chart-tools" aria-label="矩阵工具">
                <button class="chart-tool" id="riskMatrixDataBtn" type="button" title="数据视图" aria-label="数据视图">
                  <svg viewBox="0 0 64 64" aria-hidden="true">
                    <path d="M17.5,17.3H33 M17.5,17.3H33 M45.4,29.5h-28 M11.5,2v56H51V14.8L38.4,2H11.5z M38.4,2.2v12.7H51 M45.4,41.7h-28"></path>
                  </svg>
                </button>
                <button class="chart-tool" id="riskMatrixRefreshBtn" type="button" title="刷新" aria-label="刷新">
                  <svg viewBox="0 0 64 64" aria-hidden="true">
                    <path d="M3.8,33.4 M47,18.9h9.8V8.7 M56.3,20.1 C52.1,9,40.5,0.6,26.8,2.1C12.6,3.7,1.6,16.2,2.1,30.6 M13,41.1H3.1v10.2 M3.7,39.9c4.2,11.1,15.8,19.5,29.5,18 c14.2-1.6,25.2-14.1,24.7-28.5"></path>
                  </svg>
                </button>
                <button class="chart-tool" id="riskMatrixSaveBtn" type="button" title="下载图片" aria-label="下载图片">
                  <svg viewBox="0 0 64 64" aria-hidden="true">
                    <path d="M4.7,22.9L29.3,45.5L54.7,23.4M4.6,43.6L4.6,58L53.8,58L53.8,43.6M29.2,45.1L29.2,0"></path>
                  </svg>
                </button>
              </div>
            </div>
            <div class="chart-canvas">
              <div id="showRiskMatrixChart" class="echart-box" aria-label="风险分级矩阵图"></div>
            </div>
            <div class="risk-matrix-popover" id="riskMatrixPopover" hidden></div>
          </article>

          <article class="card panel show-tile show-tile--donut tile-donut">
            <div class="donut-shell">
              <div class="chart-canvas">
                <div id="showBlockSourcePie" class="echart-box" aria-label="零件齐套检查图"></div>
              </div>
            </div>
          </article>
        </section>
      </section>
    </main>
  </div>
</template>

<script setup name="ProductionVisualScreen">
import { computed, nextTick, onActivated, onBeforeUnmount, onDeactivated, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getVisualScreenOverview, getVisualScreenRiskList } from '@/api/production/visualScreen'
import useAppStore from '@/store/modules/app'

const router = useRouter()
const appStore = useAppStore()
const ECHARTS_CDN = 'https://cdn.jsdelivr.net/npm/echarts@6/dist/echarts.min.js'
const LAYOUT_TRANSITION_MS = 280
const SNAPSHOT_PIXEL_RATIO_LIMIT = 2
const heroTerms = ['工单总览', '执行态势', '报工进度', '完工跟进', '质检处理', '整修闭环', '延期预警', '风险工单']
const periodOptions = [
  { label: '今日', value: 'today' },
  { label: '近7天', value: '7days' },
  { label: '本月', value: 'month' }
]
const fallbackRiskMatrixRows = [
  [
    { title: '受设变影响', count: 0, desc: '图纸/BOM 变更待同步', level: 'is-mid' },
    { title: '齐套阻塞', count: 0, desc: '待排产/齐套前置阻塞', level: 'is-warn' },
    { title: '异常挂起', count: 0, desc: '设备 / 工艺 / 质量异常', level: 'is-high' }
  ],
  [
    { title: '返工工单', count: 0, desc: '整修闭环待完成', level: 'is-low' },
    { title: '即将延期', count: 0, desc: '已超期或交期风险工单', level: 'is-warn' },
    { title: '待处理重排', count: 0, desc: '计划调整待确认', level: 'is-low' }
  ],
  [
    { title: '排产待确认', count: 0, desc: '资源窗口待锁定', level: 'is-low' },
    { title: '质检排队', count: 0, desc: '待检工单排队中', level: 'is-low' },
    { title: '外协待回厂', count: 0, desc: '外协件到厂节拍波动', level: 'is-low' }
  ]
]

const selectedPeriodType = ref('month')
const periodLabelMap = {
  today: '今日',
  '7days': '近7天',
  month: '本月'
}
const heroKpiItems = ref([
  { key: 'todayStarted', label: '今日开工', value: '0', valueClass: 'blue', sub: '今日实际开工' },
  { key: 'todayCompleted', label: '今日完工', value: '0', valueClass: 'green', sub: '今日实际完工' },
  { key: 'pendingQuality', label: '待质检', value: '0', valueClass: 'amber', sub: '检验队列排队' },
  { key: 'rework', label: '整修中', value: '0', valueClass: 'red', sub: '返工工单待复判' },
  { key: 'overdue', label: '延期新增', value: '0', valueClass: 'red', sub: '重点工单需跟踪' }
])
const heroFocusTag = ref('0 条待跟进')
const heroFocusItems = ref([])
const funnelSteps = ref([
  { key: 'issued', label: '下达', value: '0', desc: '业务起点', stepClass: 'is-blue', valueClass: 'blue' },
  { key: 'material', label: '领料', value: '0', desc: '进入备料', stepClass: 'is-blue', valueClass: 'blue' },
  { key: 'started', label: '开工', value: '0', desc: '现场开工', stepClass: 'is-green', valueClass: 'green' },
  { key: 'reported', label: '报工', value: '0', desc: '执行确认', stepClass: 'is-amber', valueClass: 'amber' },
  { key: 'completed', label: '完工', value: '0', desc: '完工闭环', stepClass: 'is-green', valueClass: 'green' },
  { key: 'quality', label: '质检', value: '0', desc: '质量放行', stepClass: 'is-amber', valueClass: 'amber' },
  { key: 'rework', label: '整修', value: '0', desc: '返工处理', stepClass: 'is-red', valueClass: 'red' },
  { key: 'archived', label: '归档', value: '0', desc: '流程闭环', stepClass: 'is-blue', valueClass: 'blue' }
])
const currentTimeText = ref('--:--:--')
const currentDateText = ref('--')
const sideSummary = ref({})
const sideAbnormal = ref({})
const streamBroadcastSourceItems = ref([])
const streamBroadcastItems = ref([
  { key: 'empty', renderKey: 'empty-0', time: '--', operator: '系统', action: '暂无播报', text: '工单 --', meta: '--', color: '#409eff' }
])
const streamTickerOffset = ref(0)
const streamTickerTransition = ref(false)
const streamTickerStyle = computed(() => ({
  transform: `translateY(-${streamTickerOffset.value}px)`,
  transition: streamTickerTransition.value ? 'transform 420ms ease' : 'none'
}))

const sideKpiItems = computed(() => {
  const summary = sideSummary.value || {}
  const total = Number(summary.totalWorkOrders || 0)
  const inProgress = Number(summary.inProgressWorkOrders || 0)
  const inProgressRate = total ? Math.round((inProgress / total) * 100) : 0
  return [
    { key: 'total', label: '工单总数', value: numberText(summary.totalWorkOrders), valueClass: 'blue', sub: `待排产 ${numberText(summary.pendingScheduleWorkOrders)}`, subClass: 'green' },
    { key: 'inProgress', label: '执行中', value: numberText(summary.inProgressWorkOrders), valueClass: 'blue', sub: `在制工单占比 ${inProgressRate}%`, subClass: 'green' },
    { key: 'overdue', label: '已延期', value: numberText(summary.overdueWorkOrders), valueClass: 'red', sub: '重点工单需跟踪', subClass: 'red' },
    { key: 'completionRate', label: '工单完成率', value: percentText(summary.completionRate), valueClass: 'green', sub: `已完工 ${numberText(summary.completedWorkOrders)}`, subClass: 'green' }
  ]
})

const sideAlert = computed(() => ({ label: '异常挂起', value: `${numberText(sideAbnormal.value?.abnormalWorkOrders)} 单` }))

let latestOverview = {}
let latestRisk = {}
let clockTimer = 0
let streamTickerTimer = 0
let streamTickerResetTimer = 0
let themeObserver = null
let chartResizeObserver = null
let chartResizeTimers = []
const chartInstances = []
const chartRegistry = {}

onMounted(async () => {
  setProductionVisualScreenPageClass(true)
  await nextTick()
  startClock()
  await ensureEcharts()
  await loadStageOneData()
  initShowCharts()
  applyShowSectionData(latestOverview, latestRisk, { animation: false })
  bindRiskMatrixTools()
  startThemeWatcher()
  startChartResizeObserver()
  window.addEventListener('resize', handleResize)
})

onActivated(() => {
  setProductionVisualScreenPageClass(true)
  scheduleChartResizeAfterLayoutChange()
  nextTick(refreshVisualThemeCharts)
})

onDeactivated(() => {
  setProductionVisualScreenPageClass(false)
})

onBeforeUnmount(() => {
  setProductionVisualScreenPageClass(false)
  if (clockTimer) {
    window.clearInterval(clockTimer)
    clockTimer = 0
  }
  stopStreamTicker()
  stopThemeWatcher()
  stopChartResizeObserver()
  clearChartResizeTimers()
  window.removeEventListener('resize', handleResize)
  chartInstances.splice(0).forEach((chart) => chart.dispose())
})

function setProductionVisualScreenPageClass(enabled) {
  document.querySelector('.main-container')?.classList.toggle('production-visual-screen-main', enabled)
  document.querySelector('.app-main')?.classList.toggle('production-visual-screen-app-main', enabled)
}

async function loadStageOneData() {
  try {
    const periodType = selectedPeriodType.value || 'month'
    const [overviewResponse, riskResponse] = await Promise.all([
      getVisualScreenOverview({ period_type: periodType }),
      getVisualScreenRiskList({ limit: 30, period_type: periodType })
    ])
    latestOverview = responseData(overviewResponse)
    latestRisk = responseData(riskResponse)
    applyStageOneData(latestOverview, latestRisk)
  } catch (error) {
    console.error('加载生产可视化看板 V2 数据失败', error)
  }
}

async function handlePeriodChange(periodType) {
  if (!periodType || selectedPeriodType.value === periodType) return
  selectedPeriodType.value = periodType
  await loadStageOneData()
}

function applyStageOneData(overview, riskData) {
  const summary = overview.summary || {}
  const execution = overview.execution || {}
  const abnormal = overview.abnormal || {}
  const riskRows = riskData.rows || []
  const periodLabel = periodLabelMap[selectedPeriodType.value] || '本月'

  sideSummary.value = { ...summary }
  sideAbnormal.value = { ...abnormal }
  heroKpiItems.value = [
    { key: 'todayStarted', label: `${periodLabel}开工`, value: numberText(execution.todayStartedWorkOrders), valueClass: 'blue', sub: `${periodLabel}实际开工` },
    { key: 'todayCompleted', label: `${periodLabel}完工`, value: numberText(execution.todayCompletedWorkOrders), valueClass: 'green', sub: `${periodLabel}实际完工` },
    { key: 'pendingQuality', label: '待质检', value: numberText(summary.pendingQualityWorkOrders), valueClass: 'amber', sub: '检验队列排队' },
    { key: 'rework', label: '整修中', value: numberText(abnormal.reworkWorkOrders), valueClass: 'red', sub: '返工工单待复判' },
    { key: 'overdue', label: '延期新增', value: numberText(summary.overdueWorkOrders), valueClass: 'red', sub: '重点工单需跟踪' }
  ]
  heroFocusTag.value = `${numberText(riskRows.length)} 条待跟进`
  heroFocusItems.value = buildHeroFocusItems(riskRows)
  funnelSteps.value = [
    { key: 'issued', label: '下达', value: numberText(summary.totalWorkOrders), desc: '业务起点', stepClass: 'is-blue', valueClass: 'blue' },
    { key: 'material', label: '领料', value: numberText(summary.scheduledWorkOrders), desc: '进入备料', stepClass: 'is-blue', valueClass: 'blue' },
    { key: 'started', label: '开工', value: numberText(summary.inProgressWorkOrders), desc: '现场开工', stepClass: 'is-green', valueClass: 'green' },
    { key: 'reported', label: '报工', value: numberText(execution.reportHours), desc: '执行确认', stepClass: 'is-amber', valueClass: 'amber' },
    { key: 'completed', label: '完工', value: numberText(summary.completedWorkOrders), desc: '完工闭环', stepClass: 'is-green', valueClass: 'green' },
    { key: 'quality', label: '质检', value: numberText(summary.pendingQualityWorkOrders), desc: '质量放行', stepClass: 'is-amber', valueClass: 'amber' },
    { key: 'rework', label: '整修', value: numberText(abnormal.reworkWorkOrders), desc: '返工处理', stepClass: 'is-red', valueClass: 'red' },
    { key: 'archived', label: '归档', value: numberText(summary.closedWorkOrders), desc: '流程闭环', stepClass: 'is-blue', valueClass: 'blue' }
  ]
  applyShowSectionData(overview, riskData)
}

function applyShowSectionData(overview, riskData, options = {}) {
  updateStatusChart(overview.statusDistribution || [], options)
  updateTrendChart(overview.trend || {}, options)
  updateRiskMatrixChart(riskData.riskMatrix || [], options)
  updateBlockSourceChart(riskData.blockSource || {}, options)
  updateStreamBroadcast(overview.broadcast || {})
}

function goDriveMode() {
  if (router.hasRoute('ProductionDrive')) {
    router.push({ name: 'ProductionDrive' })
    return
  }
  router.push('/production/drive/index')
}

function showPhasePlanComingSoon() {
  ElMessage.info('阶段方案功能暂未开发')
}

async function exportCurrentSnapshot() {
  const target = document.getElementById('screen')
  if (!target) {
    ElMessage.warning('未找到可导出的看板区域')
    return
  }

  try {
    ElMessage.info('正在生成当前看板快照...')
    await nextTick()
    resizeVisualCharts()
    await document.fonts?.ready
    const blob = await renderElementToPngBlob(target)
    downloadBlob(blob, `工单运营看板快照-${formatSnapshotTimestamp(new Date())}.png`)
    ElMessage.success('当前看板快照已导出')
  } catch (error) {
    console.error('导出当前看板快照失败', error)
    ElMessage.error(error?.message || '导出当前看板快照失败')
  }
}

function handleResize() {
  resizeVisualCharts()
}

function resizeVisualCharts() {
  chartInstances.forEach((chart) => chart.resize())
}

function queueChartResize(delay = 0) {
  const timer = window.setTimeout(() => {
    chartResizeTimers = chartResizeTimers.filter((item) => item !== timer)
    window.requestAnimationFrame(resizeVisualCharts)
  }, delay)
  chartResizeTimers.push(timer)
}

function clearChartResizeTimers() {
  chartResizeTimers.forEach((timer) => window.clearTimeout(timer))
  chartResizeTimers = []
}

function scheduleChartResizeAfterLayoutChange() {
  queueChartResize(0)
  queueChartResize(Math.round(LAYOUT_TRANSITION_MS / 2))
  queueChartResize(LAYOUT_TRANSITION_MS + 40)
}

function startChartResizeObserver() {
  stopChartResizeObserver()
  if (!window.ResizeObserver) return
  const target = document.querySelector('.visual-screen-page')
  if (!target) return
  chartResizeObserver = new ResizeObserver(() => {
    window.requestAnimationFrame(resizeVisualCharts)
  })
  chartResizeObserver.observe(target)
}

function stopChartResizeObserver() {
  if (!chartResizeObserver) return
  chartResizeObserver.disconnect()
  chartResizeObserver = null
}

function startThemeWatcher() {
  stopThemeWatcher()
  themeObserver = new MutationObserver(refreshVisualThemeCharts)
  themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] })
}

function stopThemeWatcher() {
  if (!themeObserver) return
  themeObserver.disconnect()
  themeObserver = null
}

function refreshVisualThemeCharts() {
  window.requestAnimationFrame(() => {
    Object.keys(chartRegistry).forEach(refreshChartById)
  })
}

watch(
  () => [appStore.sidebar.opened, appStore.sidebar.hide],
  scheduleChartResizeAfterLayoutChange
)

function renderElementToPngBlob(target) {
  const rect = target.getBoundingClientRect()
  const width = Math.ceil(Math.max(target.scrollWidth, rect.width))
  const height = Math.ceil(Math.max(target.scrollHeight, rect.height))
  if (!width || !height) {
    return Promise.reject(new Error('看板区域尺寸异常，无法导出图片'))
  }

  const background = window.getComputedStyle(target).backgroundColor || '#ffffff'
  const clone = cloneNodeForSnapshot(target)
  clone.style.width = `${width}px`
  clone.style.height = `${height}px`
  clone.style.margin = '0'
  clone.style.transform = 'none'

  const wrapper = document.createElement('div')
  wrapper.setAttribute('xmlns', 'http://www.w3.org/1999/xhtml')
  wrapper.style.width = `${width}px`
  wrapper.style.height = `${height}px`
  wrapper.style.margin = '0'
  wrapper.style.background = background
  wrapper.style.overflow = 'hidden'
  wrapper.appendChild(clone)

  const serialized = new XMLSerializer().serializeToString(wrapper)
  const svg = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`,
    `<foreignObject width="100%" height="100%">${serialized}</foreignObject>`,
    '</svg>'
  ].join('')
  const svgUrl = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }))
  const pixelRatio = Math.min(window.devicePixelRatio || 1, SNAPSHOT_PIXEL_RATIO_LIMIT)

  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => {
      URL.revokeObjectURL(svgUrl)
      const canvas = document.createElement('canvas')
      canvas.width = Math.ceil(width * pixelRatio)
      canvas.height = Math.ceil(height * pixelRatio)
      canvas.style.width = `${width}px`
      canvas.style.height = `${height}px`
      const context = canvas.getContext('2d')
      context.scale(pixelRatio, pixelRatio)
      context.fillStyle = background
      context.fillRect(0, 0, width, height)
      context.drawImage(image, 0, 0, width, height)
      canvas.toBlob((blob) => {
        if (blob) {
          resolve(blob)
        } else {
          reject(new Error('生成图片失败'))
        }
      }, 'image/png')
    }
    image.onerror = () => {
      URL.revokeObjectURL(svgUrl)
      reject(new Error('渲染看板快照失败'))
    }
    image.src = svgUrl
  })
}

function cloneNodeForSnapshot(target) {
  const clone = target.cloneNode(true)
  const sourceElements = [target, ...target.querySelectorAll('*')]
  const cloneElements = [clone, ...clone.querySelectorAll('*')]

  sourceElements.forEach((sourceElement, index) => {
    const cloneElement = cloneElements[index]
    if (!cloneElement || !(sourceElement instanceof Element) || !(cloneElement instanceof Element)) return

    copyComputedStyle(sourceElement, cloneElement)
    if (sourceElement instanceof HTMLCanvasElement) {
      replaceCanvasWithImage(sourceElement, cloneElement)
    }
  })

  return clone
}

function copyComputedStyle(sourceElement, targetElement) {
  const computedStyle = window.getComputedStyle(sourceElement)
  const styleText = []
  for (let index = 0; index < computedStyle.length; index += 1) {
    const propertyName = computedStyle[index]
    styleText.push(`${propertyName}:${computedStyle.getPropertyValue(propertyName)};`)
  }
  targetElement.setAttribute('style', styleText.join(''))
}

function replaceCanvasWithImage(sourceCanvas, targetElement) {
  const image = document.createElement('img')
  image.src = sourceCanvas.toDataURL('image/png')
  image.width = sourceCanvas.width
  image.height = sourceCanvas.height
  image.setAttribute('style', targetElement.getAttribute('style') || '')
  targetElement.replaceWith(image)
}

function downloadBlob(blob, fileName) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

function formatSnapshotTimestamp(date) {
  const pad = (value) => String(value).padStart(2, '0')
  return [
    date.getFullYear(),
    pad(date.getMonth() + 1),
    pad(date.getDate()),
    '-',
    pad(date.getHours()),
    pad(date.getMinutes()),
    pad(date.getSeconds())
  ].join('')
}

function visualThemeColor(name, fallback) {
  const target = document.querySelector('.visual-screen-page') || document.documentElement
  const value = window.getComputedStyle(target).getPropertyValue(name).trim()
  return value || fallback
}

function visualTheme() {
  return {
    card: visualThemeColor('--card', '#ffffff'),
    text: visualThemeColor('--text', '#163253'),
    muted: visualThemeColor('--muted', '#6e86a3'),
    line: visualThemeColor('--line', '#dbe5f2'),
    lineSoft: visualThemeColor('--line-soft', '#eaf1f8'),
    chartTrack: visualThemeColor('--chart-track', '#edf3f9'),
    chartTool: visualThemeColor('--chart-tool', '#7f9fc9'),
    blue: visualThemeColor('--blue', '#409eff'),
    green: visualThemeColor('--green', '#2bb673'),
    amber: visualThemeColor('--amber', '#e6a23c'),
    red: visualThemeColor('--red', '#f56c6c'),
    riskHigh: visualThemeColor('--risk-high-bg', '#fbe3e3'),
    riskWarn: visualThemeColor('--risk-warn-bg', '#fff0cf'),
    riskLow: visualThemeColor('--risk-low-bg', '#e8f0ff'),
    riskCellBorder: visualThemeColor('--risk-cell-border', '#d9e3f1'),
    shadow: visualThemeColor('--chart-shadow', 'rgba(22,50,83,0.12)')
  }
}

function startClock() {
  updateClockText()
  if (clockTimer) window.clearInterval(clockTimer)
  clockTimer = window.setInterval(updateClockText, 1000)
}

function updateClockText() {
  const formatted = formatClockDate(new Date())
  currentTimeText.value = formatted.time
  currentDateText.value = formatted.date
}

function formatClockDate(date) {
  const pad = (value) => String(value).padStart(2, '0')
  const week = ['日', '一', '二', '三', '四', '五', '六'][date.getDay()]
  return {
    time: [pad(date.getHours()), pad(date.getMinutes()), pad(date.getSeconds())].join(':'),
    date: `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} 星期${week}`
  }
}

function ensureEcharts() {
  if (window.echarts?.init) return Promise.resolve(window.echarts)
  return new Promise((resolve, reject) => {
    const existing = document.querySelector('script[data-production-visual-screen-echarts]')
    if (existing) {
      existing.addEventListener('load', () => resolve(window.echarts), { once: true })
      existing.addEventListener('error', reject, { once: true })
      return
    }
    const script = document.createElement('script')
    script.src = ECHARTS_CDN
    script.async = true
    script.dataset.productionVisualScreenEcharts = '1'
    script.onload = () => resolve(window.echarts)
    script.onerror = reject
    document.head.appendChild(script)
  })
}

function readChartTypeMemory() {
  try {
    return JSON.parse(localStorage.getItem('production-visual-screen-chart-types') || '{}')
  } catch {
    return {}
  }
}

function saveChartTypeMemory(memory) {
  try {
    localStorage.setItem('production-visual-screen-chart-types', JSON.stringify(memory))
  } catch {
  }
}

function getStoredChartType(id) {
  const memory = readChartTypeMemory()
  return memory[id] === 'bar' ? 'bar' : 'line'
}

function setStoredChartType(id, type) {
  const memory = readChartTypeMemory()
  memory[id] = type === 'bar' ? 'bar' : 'line'
  saveChartTypeMemory(memory)
}

function cloneOption(option) {
  if (Array.isArray(option)) return option.map((item) => cloneOption(item))
  if (option && typeof option === 'object') {
    const next = {}
    Object.keys(option).forEach((key) => {
      next[key] = cloneOption(option[key])
    })
    return next
  }
  return option
}

function applyStoredSeriesType(option, type) {
  const nextOption = cloneOption(option)
  const seriesType = type === 'bar' ? 'bar' : 'line'
  nextOption.xAxis.boundaryGap = seriesType === 'bar'
  nextOption.series = nextOption.series.map((item) => {
    const nextSeries = { ...item, type: seriesType }
    if (seriesType === 'bar') {
      nextSeries.symbol = 'none'
      nextSeries.barMaxWidth = 26
      nextSeries.itemStyle = {
        ...(nextSeries.itemStyle || {}),
        borderRadius: [4, 4, 0, 0]
      }
      delete nextSeries.areaStyle
    } else {
      nextSeries.symbol = item.symbol || 'circle'
      delete nextSeries.barMaxWidth
      delete nextSeries.itemStyle
      if (item.areaStyle) nextSeries.areaStyle = item.areaStyle
    }
    return nextSeries
  })
  return nextOption
}

function getChartSeriesType(chart) {
  const option = chart.getOption()
  return option?.series?.[0]?.type === 'bar' ? 'bar' : 'line'
}

function trendExecutionOption(trend = {}) {
  return baseLineOption({
    title: '开工与完工趋势',
    subtext: '',
    noSubtext: true,
    boundaryGap: false,
    labels: trend.labels || [],
    legend: ['开工数量', '完工数量'],
    colors: ['#58b7ff', '#2bb673'],
    series: [
      {
        name: '开工数量',
        type: 'line',
        smooth: false,
        symbol: 'circle',
        symbolSize: 7,
        data: (trend.started || []).map((value) => Number(value || 0)),
        areaStyle: { color: 'rgba(88,183,255,0.10)' },
        lineStyle: { width: 3 }
      },
      {
        name: '完工数量',
        type: 'line',
        smooth: false,
        symbol: 'circle',
        symbolSize: 7,
        data: (trend.completed || []).map((value) => Number(value || 0)),
        lineStyle: { width: 3 }
      }
    ]
  })
}

function rebuildTrendOption(chartId) {
  return applyStoredSeriesType(trendExecutionOption(latestOverview.trend || {}), getStoredChartType(chartId))
}

function rebuildStatusOption() {
  return statusBarOption(latestOverview.statusDistribution || [])
}

function rebuildBlockSourcePieOption() {
  return blockSourcePieOption(latestRisk.blockSource || {})
}

function riskCellColor(level) {
  const theme = visualTheme()
  if (level === 'is-high') return theme.riskHigh
  if (level === 'is-warn') return theme.riskWarn
  return theme.riskLow
}

function riskMatrixOption(rows = []) {
  const theme = visualTheme()
  const matrixRows = rows.length ? rows : fallbackRiskMatrixRows
  const xData = ['低紧急', '中紧急', '高紧急'].map((value) => ({ value }))
  const yData = ['高影响', '中影响', '低影响'].map((value) => ({ value }))
  const cells = matrixRows.flatMap((row, rowIndex) =>
    row.map((item, colIndex) => ({
      value: [xData[colIndex].value, yData[rowIndex].value, item.count],
      title: item.title,
      count: item.count,
      desc: item.desc,
      level: item.level,
      animationDelay: (rowIndex * 3 + colIndex) * 60,
      itemStyle: {
        color: riskCellColor(item.level),
        borderColor: theme.riskCellBorder,
        borderWidth: 1
      }
    }))
  )

  return {
    animation: true,
    animationDuration: 700,
    animationDurationUpdate: 500,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        const data = params.data || {}
        return `${data.title || '--'}<br/>${data.count || '--'} 单<br/>${data.desc || '--'}`
      }
    },
    matrix: {
      x: {
        data: xData,
        levels: [{ levelSize: 32 }],
        label: { color: theme.text, fontSize: 12, fontWeight: 600 },
        itemStyle: { borderColor: theme.riskCellBorder }
      },
      y: {
        data: yData,
        levels: [{ levelSize: 56 }],
        label: { color: theme.text, fontSize: 12, fontWeight: 600 },
        itemStyle: { borderColor: theme.riskCellBorder }
      },
      corner: {
        itemStyle: { borderColor: theme.riskCellBorder }
      },
      body: {
        itemStyle: { borderColor: theme.riskCellBorder }
      },
      left: 6,
      right: 6,
      top: 4,
      bottom: 4
    },
    series: {
      type: 'heatmap',
      coordinateSystem: 'matrix',
      data: cells,
      animationDelay: (idx) => idx * 60,
      animationDuration: 650,
      label: {
        show: true,
        align: 'center',
        verticalAlign: 'middle',
        formatter: (params) => {
          const data = params.data || {}
          return `{title|${data.title || '--'} ${data.count || '--'}}\n{desc|${data.desc || '--'}}`
        },
        rich: {
          title: { color: theme.text, fontSize: 15, fontWeight: 700, lineHeight: 17, align: 'center' },
          desc: { color: theme.muted, fontSize: 12, lineHeight: 17, align: 'center' }
        }
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: theme.shadow
        }
      }
    }
  }
}

function refreshChartById(chartId) {
  const chart = chartRegistry[chartId]
  if (!chart) return
  if (chartId === 'showRiskMatrixChart') {
    chart.clear()
    chart.setOption(riskMatrixOption(latestRisk.riskMatrix || []), true)
    return
  }
  if (chartId === 'showStatusDistribution') {
    chart.clear()
    chart.setOption(rebuildStatusOption(), true)
    return
  }
  if (chartId === 'showTrendExecution') {
    chart.clear()
    chart.setOption(rebuildTrendOption(chartId), true)
    return
  }
  if (chartId === 'showBlockSourcePie') {
    chart.clear()
    chart.setOption(rebuildBlockSourcePieOption(), true)
  }
}

function closeRiskMatrixPopover() {
  const popover = document.getElementById('riskMatrixPopover')
  if (!popover) return
  popover.hidden = true
  popover.classList.remove('is-open')
}

function toggleRiskMatrixPopover() {
  const popover = document.getElementById('riskMatrixPopover')
  if (!popover) return
  const willOpen = popover.hidden
  popover.textContent = willOpen ? JSON.stringify(latestRisk.riskMatrix || [], null, 2) : ''
  popover.hidden = !willOpen
  popover.classList.toggle('is-open', willOpen)
}

function downloadRiskMatrixImage() {
  const chart = chartRegistry.showRiskMatrixChart
  if (!chart) return
  const link = document.createElement('a')
  link.href = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: visualTheme().card })
  link.download = 'risk-matrix.png'
  link.click()
}

function bindRiskMatrixTools() {
  const dataBtn = document.getElementById('riskMatrixDataBtn')
  const refreshBtn = document.getElementById('riskMatrixRefreshBtn')
  const saveBtn = document.getElementById('riskMatrixSaveBtn')

  if (dataBtn && !dataBtn.dataset.bound) {
    dataBtn.dataset.bound = '1'
    dataBtn.addEventListener('click', (event) => {
      event.stopPropagation()
      toggleRiskMatrixPopover()
    })
  }
  if (refreshBtn && !refreshBtn.dataset.bound) {
    refreshBtn.dataset.bound = '1'
    refreshBtn.addEventListener('click', () => refreshChartById('showRiskMatrixChart'))
  }
  if (saveBtn && !saveBtn.dataset.bound) {
    saveBtn.dataset.bound = '1'
    saveBtn.addEventListener('click', downloadRiskMatrixImage)
  }
  if (!document.body.dataset.riskMatrixToolsBound) {
    document.body.dataset.riskMatrixToolsBound = '1'
    document.addEventListener('click', closeRiskMatrixPopover)
  }
}

function baseLineOption({
  title,
  subtext,
  legend,
  colors,
  series,
  labels = [],
  yFormatter = '{value}',
  yMax = null,
  noSubtext = false,
  boundaryGap = false
}) {
  const theme = visualTheme()
  return {
    color: colors,
    animation: true,
    animationDuration: 700,
    animationDurationUpdate: 500,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    title: {
      text: title,
      subtext,
      left: 'center',
      top: 0,
      textStyle: { color: theme.text, fontSize: 16, fontWeight: 700 },
      subtextStyle: { color: theme.muted, fontSize: 10, lineHeight: noSubtext ? 0 : 14 }
    },
    tooltip: { trigger: 'axis' },
    toolbox: {
      show: true,
      top: -10,
      right: 6,
      itemSize: 14,
      itemGap: 10,
      iconStyle: { borderColor: theme.chartTool },
      emphasis: { iconStyle: { borderColor: theme.blue } },
      feature: {
        magicType: { type: ['line', 'bar'] },
        dataView: { readOnly: true },
        myRefresh: {
          show: true,
          title: '刷新',
          icon: 'path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6',
          onclick: () => refreshChartById('showTrendExecution')
        },
        saveAsImage: {}
      }
    },
    legend: {
      data: legend,
      top: 2,
      left: 8,
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: theme.text, fontSize: 11 }
    },
    grid: {
      containLabel: true,
      left: 8,
      right: 16,
      top: noSubtext ? 38 : 52,
      bottom: 16
    },
    xAxis: {
      type: 'category',
      boundaryGap,
      data: labels,
      axisLine: { lineStyle: { color: theme.line } },
      axisTick: { show: false },
      axisLabel: {
        color: theme.text,
        fontSize: 11,
        margin: 6,
        interval: 0,
        hideOverlap: false,
        showMinLabel: true,
        showMaxLabel: true
      }
    },
    yAxis: {
      type: 'value',
      max: yMax,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: theme.lineSoft } },
      axisLabel: { color: theme.text, fontSize: 11, margin: 8, formatter: yFormatter }
    },
    series
  }
}

function statusBarOption(rows = []) {
  const theme = visualTheme()
  const statusRows = rows.map((item) => ({
    label: item.label || '--',
    value: Number(item.value || 0),
    color: toneColor(item.tone)
  }))
  return {
    animation: true,
    animationDuration: 700,
    animationDurationUpdate: 500,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    title: {
      text: '工单状态分布',
      left: 'center',
      top: 0,
      textStyle: { color: theme.text, fontSize: 16, fontWeight: 700 }
    },
    graphic: [
      {
        type: 'group',
        left: 8,
        top: 8,
        children: [
          { type: 'circle', shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#4a98f0' } },
          { type: 'text', left: 14, top: 0, style: { text: '计划执行', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } },
          { type: 'circle', left: 64, shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#eba73a' } },
          { type: 'text', left: 78, top: 0, style: { text: '待处理', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } },
          { type: 'circle', left: 128, shape: { cx: 5, cy: 6, r: 4 }, style: { fill: '#f56c6c' } },
          { type: 'text', left: 142, top: 0, style: { text: '异常阻塞', fill: theme.text, fontSize: 11, textVerticalAlign: 'middle' } }
        ]
      }
    ],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    toolbox: {
      show: true,
      top: -10,
      right: 6,
      itemSize: 14,
      itemGap: 10,
      iconStyle: { borderColor: theme.chartTool },
      emphasis: { iconStyle: { borderColor: theme.blue } },
      feature: {
        dataView: { readOnly: true },
        myRefresh: {
          show: true,
          title: '刷新',
          icon: 'path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6',
          onclick: () => refreshChartById('showStatusDistribution')
        },
        saveAsImage: {}
      }
    },
    grid: { containLabel: true, left: 8, right: 34, top: 30, bottom: 12 },
    xAxis: {
      type: 'value',
      max: 100,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { show: false },
      splitLine: { show: false }
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: statusRows.map((item) => item.label),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: theme.text, fontSize: 11, fontWeight: 500, margin: 18 }
    },
    series: [
      {
        name: '工单数量',
        type: 'bar',
        clip: false,
        data: statusRows.map((item) => ({ value: item.value, itemStyle: { color: item.color } })),
        barWidth: 10,
        showBackground: true,
        backgroundStyle: { color: theme.chartTrack, borderRadius: 999 },
        itemStyle: { borderRadius: 999 },
        label: {
          show: true,
          position: 'right',
          color: theme.text,
          fontSize: 11,
          fontWeight: 600,
          distance: 12
        }
      }
    ]
  }
}

function blockSourcePieOption(source = {}) {
  const theme = visualTheme()
  const items = source.items || [
    { value: 0, name: '齐套零件' },
    { value: 0, name: '缺少物料' },
    { value: 0, name: '缺少NC程序' }
  ]
  const data = items.map((item) => ({ value: Number(item.value || 0), name: item.name || '--' }))
  const partTotal = source.partTotal ?? source.total ?? data.reduce((sum, item) => sum + Number(item.value || 0), 0)
  const blockedParts = Number(source.blockedParts || 0)
  return {
    color: ['#67c23a', '#eba73a', '#4a7df0'],
    tooltip: { trigger: 'item', formatter: '{b}<br/>{c} 单 ({d}%)' },
    legend: {
      orient: 'vertical',
      right: 8,
      top: 'middle',
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 10,
      icon: 'circle',
      textStyle: { color: theme.text, fontSize: 13 },
      data: data.map((item) => item.name)
    },
    title: {
      text: '零件齐套检查',
      left: 'center',
      top: 4,
      textStyle: { color: theme.text, fontSize: 16, fontWeight: 700 }
    },
    toolbox: {
      show: true,
      top: -10,
      right: 6,
      itemSize: 14,
      itemGap: 10,
      iconStyle: { borderColor: theme.chartTool },
      emphasis: { iconStyle: { borderColor: theme.blue } },
      feature: {
        dataView: { readOnly: true },
        myRefresh: {
          show: true,
          title: '刷新',
          icon: 'path://M20 12a8 8 0 1 1-2.34-5.66M20 4v6h-6',
          onclick: () => refreshChartById('showBlockSourcePie')
        },
        saveAsImage: {}
      }
    },
    series: [
      {
        name: '阻塞来源',
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['50%', '46%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: theme.card,
          borderWidth: 2
        },
        label: { show: false, position: 'center' },
        labelLine: { show: false },
        emphasis: {
          label: { show: false },
          itemStyle: {
            shadowBlur: 12,
            shadowOffsetX: 0,
            shadowColor: theme.shadow
          }
        },
        data
      }
    ],
    graphic: [
      { type: 'text', left: 'center', top: '48%', style: { text: String(partTotal), fill: theme.text, fontSize: 22, fontWeight: 700, textAlign: 'center' } },
      { type: 'text', left: 'center', top: '41%', style: { text: '零件总数', fill: theme.muted, fontSize: 13, textAlign: 'center' } },
      { type: 'text', left: 'center', top: '86%', style: { text: `阻塞零件 ${blockedParts}`, fill: theme.muted, fontSize: 12, textAlign: 'center' } }
    ]
  }
}

function initShowCharts() {
  if (!window.echarts) return
  const echarts = window.echarts

  const riskMatrixEl = document.getElementById('showRiskMatrixChart')
  if (riskMatrixEl) {
    const riskMatrixChart = echarts.init(riskMatrixEl, null, { renderer: 'canvas' })
    riskMatrixChart.setOption(riskMatrixOption(latestRisk.riskMatrix || []))
    chartRegistry.showRiskMatrixChart = riskMatrixChart
    chartInstances.push(riskMatrixChart)
  }

  const statusEl = document.getElementById('showStatusDistribution')
  if (statusEl) {
    const statusChart = echarts.init(statusEl, null, { renderer: 'canvas' })
    statusChart.setOption(statusBarOption(latestOverview.statusDistribution || []))
    chartRegistry.showStatusDistribution = statusChart
    chartInstances.push(statusChart)
  }

  const blockSourceEl = document.getElementById('showBlockSourcePie')
  if (blockSourceEl) {
    const blockSourceChart = echarts.init(blockSourceEl, null, { renderer: 'canvas' })
    blockSourceChart.setOption(blockSourcePieOption(latestRisk.blockSource || {}))
    chartRegistry.showBlockSourcePie = blockSourceChart
    chartInstances.push(blockSourceChart)
  }

  const trendEl = document.getElementById('showTrendExecution')
  if (trendEl) {
    const trendChart = echarts.init(trendEl, null, { renderer: 'canvas' })
    const initialType = getStoredChartType('showTrendExecution')
    trendChart.setOption(applyStoredSeriesType(trendExecutionOption(latestOverview.trend || {}), initialType))
    trendChart.on('magictypechanged', () => {
      window.setTimeout(() => {
        setStoredChartType('showTrendExecution', getChartSeriesType(trendChart))
      }, 0)
    })
    chartRegistry.showTrendExecution = trendChart
    chartInstances.push(trendChart)
  }
}

function updateStreamBroadcast(broadcast = {}) {
  streamBroadcastSourceItems.value = buildStreamBroadcastItems(broadcast.latestActions || [])
  streamBroadcastItems.value = circularStreamBroadcastItems()
  streamTickerTransition.value = false
  streamTickerOffset.value = 0
  restartStreamTicker()
}

function buildStreamBroadcastItems(actions = []) {
  const items = actions.slice(0, 8).map((item, index) => {
    const action = item.action || resolveBroadcastAction(item)
    const orderNo = item.orderNo || resolveBroadcastOrderNo(item.title) || '--'
    const objectName = item.objectName && item.objectName !== '--' ? ` / ${item.objectName}` : ''
    return {
      key: item.id || `${item.type || 'broadcast'}-${item.time || index}`,
      time: formatTime(item.time),
      operator: item.operatorName || item.workerName || '系统',
      action,
      text: `工单 ${orderNo}${objectName}`,
      meta: item.metric || resolveBroadcastMetric(item) || '--',
      color: broadcastActionColor(action, item.type)
    }
  })
  return items.length
    ? items
    : [{ key: 'empty', time: '--', operator: '系统', action: '暂无播报', text: '工单 --', meta: '--', color: '#409eff' }]
}

function restartStreamTicker() {
  stopStreamTicker()
  if (streamBroadcastSourceItems.value.length <= 1) return
  streamTickerTimer = window.setInterval(rollStreamOnce, 2600)
}

function rollStreamOnce() {
  if (streamTickerTransition.value || streamBroadcastSourceItems.value.length <= 1) return
  const list = document.getElementById('streamBroadcastList')
  const firstItem = list?.firstElementChild
  if (!list || !firstItem) return
  const styles = window.getComputedStyle(list)
  const gap = parseFloat(styles.rowGap || styles.gap || '0') || 0
  streamTickerTransition.value = true
  streamTickerOffset.value = firstItem.getBoundingClientRect().height + gap
  streamTickerResetTimer = window.setTimeout(() => {
    const [first, ...rest] = streamBroadcastSourceItems.value
    streamBroadcastSourceItems.value = [...rest, first]
    streamBroadcastItems.value = circularStreamBroadcastItems()
    streamTickerTransition.value = false
    streamTickerOffset.value = 0
  }, 460)
}

function circularStreamBroadcastItems() {
  const items = streamBroadcastSourceItems.value
  return (items.length > 1 ? [...items, ...items] : [...items]).map((item, index) => ({
    ...item,
    renderKey: `${item.key}-${index}`
  }))
}

function stopStreamTicker() {
  if (streamTickerTimer) {
    window.clearInterval(streamTickerTimer)
    streamTickerTimer = 0
  }
  if (streamTickerResetTimer) {
    window.clearTimeout(streamTickerResetTimer)
    streamTickerResetTimer = 0
  }
  streamTickerTransition.value = false
  streamTickerOffset.value = 0
}

function resolveBroadcastAction(item = {}) {
  const reportTypeMap = { 1: '开工', 2: '报工', 3: '完工', 4: '关闭', 5: '质检' }
  const reportType = Number(item.meta?.reportType)
  if (reportTypeMap[reportType]) return reportTypeMap[reportType]
  if (item.type === 'work_order') return '状态更新'
  return '执行'
}

function resolveBroadcastOrderNo(title = '') {
  const match = String(title || '').match(/工单\s*([^\s]+)/)
  return match?.[1] || ''
}

function resolveBroadcastMetric(item = {}) {
  const meta = item.meta || {}
  if (meta.workHours) return `${meta.workHours}h`
  if (meta.reportQuantity) return `${meta.reportQuantity}件`
  return ''
}

function broadcastActionColor(action, type) {
  if (action === '完工' || action === '质检') return '#2bb673'
  if (action === '报工' || action === '开工') return '#409eff'
  if (action === '暂停' || action === '待质检') return '#e6a23c'
  if (type === 'work_order') return '#4a7df0'
  return '#409eff'
}

function updateStatusChart(rows, options = {}) {
  const el = document.getElementById('showStatusDistribution')
  const chart = el && window.echarts ? window.echarts.getInstanceByDom(el) : null
  if (!chart) return
  chart.setOption({
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    yAxis: { data: rows.map((item) => item.label) },
    series: [{ data: rows.map((item) => ({ value: Number(item.value || 0), itemStyle: { color: toneColor(item.tone) } })) }]
  })
}

function updateTrendChart(trend, options = {}) {
  const el = document.getElementById('showTrendExecution')
  const chart = el && window.echarts ? window.echarts.getInstanceByDom(el) : null
  if (!chart) return
  const currentType = getChartSeriesType(chart)
  const nextOption = {
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    xAxis: { data: trend.labels || [] },
    series: [
      { name: '开工数量', data: (trend.started || []).map((value) => Number(value || 0)) },
      { name: '完工数量', data: (trend.completed || []).map((value) => Number(value || 0)) }
    ]
  }
  chart.setOption(currentType === 'bar' ? toBarTrendUpdateOption(nextOption) : nextOption)
}

function toBarTrendUpdateOption(option) {
  return {
    ...option,
    xAxis: { ...(option.xAxis || {}), boundaryGap: true },
    series: (option.series || []).map((item) => ({
      ...item,
      type: 'bar',
      symbol: 'none',
      barMaxWidth: 26,
      itemStyle: { borderRadius: [4, 4, 0, 0] },
      areaStyle: undefined
    }))
  }
}

function updateRiskMatrixChart(rows, options = {}) {
  const el = document.getElementById('showRiskMatrixChart')
  const chart = el && window.echarts ? window.echarts.getInstanceByDom(el) : null
  if (!chart) return
  const theme = visualTheme()
  const xLabels = ['低紧急', '中紧急', '高紧急']
  const yLabels = ['高影响', '中影响', '低影响']
  const cells = (rows.length ? rows : fallbackRiskMatrixRows).flatMap((row, rowIndex) =>
    row.map((item, colIndex) => ({
      value: [xLabels[colIndex], yLabels[rowIndex], Number(item.count || 0)],
      title: item.title || '--',
      count: Number(item.count || 0),
      desc: item.desc || '--',
      level: item.level || 'is-low',
      itemStyle: {
        color: riskCellColor(item.level),
        borderColor: theme.riskCellBorder,
        borderWidth: 1
      }
    }))
  )
  chart.setOption({
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    series: { data: cells }
  })
}

function updateBlockSourceChart(source = {}, options = {}) {
  const el = document.getElementById('showBlockSourcePie')
  const chart = el && window.echarts ? window.echarts.getInstanceByDom(el) : null
  if (!chart) return
  const items = source.items || []
  const data = items.map((item) => ({ value: Number(item.value || 0), name: item.name || '--' }))
  const partTotal = source.partTotal ?? source.total ?? data.reduce((sum, item) => sum + Number(item.value || 0), 0)
  const blockedParts = Number(source.blockedParts || 0)
  chart.setOption({
    animation: options.animation !== false,
    animationDurationUpdate: options.animation === false ? 0 : 500,
    legend: { data: data.map((item) => item.name) },
    series: [{ data }],
    graphic: [
      { style: { text: String(partTotal) } },
      { style: { text: '零件总数' } },
      { style: { text: `阻塞零件 ${blockedParts}` } }
    ]
  })
}

function responseData(response) {
  return response?.data ?? response?.result ?? response ?? {}
}

function buildHeroFocusItems(rows = []) {
  const items = rows.slice(0, 8).map((row) => ({ time: row.orderNo || '--', text: row.reason || row.riskLabel || '--' }))
  return items.length ? items : [{ time: '--', text: '当前周期暂无重点工单' }]
}

function numberText(value) {
  const number = Number(value || 0)
  return Number.isFinite(number) ? String(number) : '0'
}

function percentText(value) {
  const number = Number(value || 0)
  return `${Number.isFinite(number) ? number.toFixed(0) : '0'}%`
}

function formatTime(value) {
  if (!value) return '--'
  const date = new Date(String(value).replace(/-/g, '/').replace('T', ' '))
  if (Number.isNaN(date.getTime())) return '--'
  const pad = (item) => String(item).padStart(2, '0')
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function toneColor(tone) {
  const map = { primary: '#4a98f0', success: '#2bb673', warning: '#eba73a', danger: '#f56c6c', info: '#4a98f0' }
  return map[tone] || '#4a98f0'
}
</script>

<style>
.main-container.production-visual-screen-main {
  height: auto !important;
  min-height: 0 !important;
  overflow: visible !important;
  background: var(--visual-screen-shell-bg, #f5f7fb) !important;
}

.app-main.production-visual-screen-app-main {
  height: auto !important;
  min-height: 0 !important;
  padding-bottom: 0 !important;
  overflow: visible !important;
  background: var(--visual-screen-shell-bg, #f5f7fb) !important;
}

html.dark {
  --visual-screen-shell-bg: #0f1117;
}

.app-main.production-visual-screen-app-main .copyright,
.main-container.production-visual-screen-main .copyright {
  display: none !important;
}
</style>

<style scoped>
.visual-screen-page {
  --bg: #f5f7fb;
  --bg-soft: #f9fbff;
  --card: #ffffff;
  --line: #dbe5f2;
  --line-soft: #eaf1f8;
  --line-strong: #cfdced;
  --text: #163253;
  --muted: #6e86a3;
  --heading: #0f2745;
  --blue: #409eff;
  --blue-soft: #edf5ff;
  --green: #2bb673;
  --green-soft: #ecfbf4;
  --amber: #e6a23c;
  --amber-soft: #fff6e8;
  --red: #f56c6c;
  --red-soft: #fff1f1;
  --hero-card: linear-gradient(135deg, #ffffff 0%, #f6faff 100%);
  --inner-card: #fbfdff;
  --inner-card-gradient: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  --control-bg: #ffffff;
  --control-hover-bg: #f5faff;
  --control-hover-border: #b9d3f5;
  --chip-bg: #f7fbff;
  --chip-border: #d7e4f5;
  --chip-text: #335b8c;
  --active-control-bg: #ffffff;
  --active-control-border: #9bc4fa;
  --active-control-shadow: 0 2px 8px rgba(64, 158, 255, 0.12);
  --funnel-blue-bg: linear-gradient(180deg, #f8fbff 0%, #eef5ff 100%);
  --funnel-blue-border: #cfe1fb;
  --funnel-green-bg: linear-gradient(180deg, #f7fdf9 0%, #effaf4 100%);
  --funnel-green-border: #ccefdc;
  --funnel-amber-bg: linear-gradient(180deg, #fffdf7 0%, #fff8eb 100%);
  --funnel-amber-border: #f3dfbf;
  --funnel-red-bg: linear-gradient(180deg, #fffafa 0%, #fff2f2 100%);
  --funnel-red-border: #f4d0d0;
  --alert-bg: linear-gradient(180deg, #fff8f8 0%, #fff3f3 100%);
  --alert-border: #f4c9c9;
  --popover-bg: #ffffff;
  --popover-text: #324a66;
  --popover-shadow: 0 14px 40px rgba(20, 43, 75, 0.12);
  --chart-track: #edf3f9;
  --chart-tool: #7f9fc9;
  --chart-shadow: rgba(22,50,83,0.12);
  --clock-text: #163253;
  --clock-subtext: #516f91;
  --risk-high-bg: #fbe3e3;
  --risk-warn-bg: #fff0cf;
  --risk-low-bg: #e8f0ff;
  --risk-cell-border: #d9e3f1;
  --shadow: 0 10px 28px rgba(18, 51, 92, 0.06);
  min-height: 100%;
  padding: 13px;
  background: var(--bg);
  color: var(--text);
  box-sizing: border-box;
}

:global(html.dark .visual-screen-page) {
  --bg: #0f1117;
  --bg-soft: #141922;
  --card: #181d26;
  --line: #2f3a49;
  --line-soft: #263140;
  --line-strong: #3b485b;
  --text: #eaf1f8;
  --muted: #99a9bc;
  --heading: #f5f8fc;
  --blue: #5aa9ff;
  --blue-soft: rgba(64, 158, 255, 0.16);
  --green: #4fd08a;
  --green-soft: rgba(43, 182, 115, 0.14);
  --amber: #f0b75a;
  --amber-soft: rgba(230, 162, 60, 0.16);
  --red: #ff7f7f;
  --red-soft: rgba(245, 108, 108, 0.16);
  --hero-card: linear-gradient(135deg, #1b222d 0%, #161c25 100%);
  --inner-card: #1c2430;
  --inner-card-gradient: linear-gradient(180deg, #1e2632 0%, #19202b 100%);
  --control-bg: #1b2330;
  --control-hover-bg: #233044;
  --control-hover-border: #4b6f9d;
  --chip-bg: #1b2a3c;
  --chip-border: #355779;
  --chip-text: #b7d7ff;
  --active-control-bg: #17263a;
  --active-control-border: #5aa9ff;
  --active-control-shadow: 0 2px 10px rgba(64, 158, 255, 0.2);
  --funnel-blue-bg: linear-gradient(180deg, rgba(64, 158, 255, 0.14) 0%, rgba(64, 158, 255, 0.08) 100%);
  --funnel-blue-border: rgba(90, 169, 255, 0.42);
  --funnel-green-bg: linear-gradient(180deg, rgba(43, 182, 115, 0.16) 0%, rgba(43, 182, 115, 0.08) 100%);
  --funnel-green-border: rgba(79, 208, 138, 0.42);
  --funnel-amber-bg: linear-gradient(180deg, rgba(230, 162, 60, 0.16) 0%, rgba(230, 162, 60, 0.08) 100%);
  --funnel-amber-border: rgba(240, 183, 90, 0.42);
  --funnel-red-bg: linear-gradient(180deg, rgba(245, 108, 108, 0.16) 0%, rgba(245, 108, 108, 0.08) 100%);
  --funnel-red-border: rgba(255, 127, 127, 0.42);
  --alert-bg: linear-gradient(180deg, rgba(245, 108, 108, 0.14) 0%, rgba(245, 108, 108, 0.08) 100%);
  --alert-border: rgba(255, 127, 127, 0.42);
  --popover-bg: #1c2430;
  --popover-text: #dce8f5;
  --popover-shadow: 0 18px 42px rgba(0, 0, 0, 0.32);
  --chart-track: #263140;
  --chart-tool: #8ca4c0;
  --chart-shadow: rgba(0, 0, 0, 0.28);
  --clock-text: #d9ecff;
  --clock-subtext: #c5d8ed;
  --risk-high-bg: rgba(245, 108, 108, 0.22);
  --risk-warn-bg: rgba(230, 162, 60, 0.22);
  --risk-low-bg: rgba(64, 158, 255, 0.16);
  --risk-cell-border: rgba(130, 154, 184, 0.28);
  --shadow: 0 16px 36px rgba(0, 0, 0, 0.28);
}

.screen {
  width: 100%;
  min-height: auto;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  line-height: normal;
}

.card {
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--card);
  box-shadow: var(--shadow);
}

.hero {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  align-items: stretch;
  margin-bottom: 14px;
}

.hero-main,
.hero-side {
  padding: 16px 18px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.hero-main {
  grid-column: 1 / span 2;
  background: var(--hero-card);
  padding-bottom: 8px;
}

.hero-side {
  grid-column: 3;
  padding-bottom: 8px;
}

.eyebrow {
  display: none;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: var(--blue-soft);
  color: var(--blue);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.hero-top {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: flex-start;
  margin-top: 0;
}

.hero-title {
  display: flex;
  flex-direction: column;
}

.hero-title h1 {
  font-size: 34px;
  line-height: 1.12;
  font-weight: 700;
  order: 1;
  margin: 0;
  color: var(--heading);
}

.hero-title p {
  display: none;
}

.hero-terms {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
  order: 2;
}

.hero-term {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border: 1px solid var(--chip-border);
  border-radius: 999px;
  background: var(--chip-bg);
  color: var(--chip-text);
  font-size: 12px;
  line-height: 1;
  white-space: nowrap;
}

.ghost-btn,
.mode-btn,
.period-btn {
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  background: var(--control-bg);
  color: var(--text);
  cursor: pointer;
  transition: 0.2s ease;
  font-size: 13px;
}

.ghost-btn,
.mode-btn,
.period-btn {
  padding: 10px 14px;
}

.ghost-btn:hover,
.mode-btn:hover,
.period-btn:hover {
  border-color: var(--control-hover-border);
  background: var(--control-hover-bg);
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.period-switch {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--bg-soft);
}

.period-btn {
  height: 32px;
  padding: 0 12px;
  border-radius: 9px;
  background: transparent;
  color: var(--muted);
}

.period-btn.active {
  border-color: var(--active-control-border);
  background: var(--active-control-bg);
  color: var(--blue);
  box-shadow: var(--active-control-shadow);
}

.hero-overview {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 14px;
  align-items: stretch;
}

.hero-kpis {
  display: grid;
  grid-column: 1 / span 3;
  grid-row: 1 / span 2;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  grid-template-rows: repeat(2, minmax(0, 1fr));
  gap: 16px;
  align-content: stretch;
  height: 100%;
}

.hero-kpi {
  grid-column: span 2;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--inner-card);
}

.hero-kpi:nth-child(4),
.hero-kpi:nth-child(5) {
  grid-column: span 3;
}

.hero-kpi .label {
  color: var(--muted);
  font-size: 12px;
}

.hero-kpi .value {
  margin-top: 8px;
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
}

.hero-kpi .sub {
  display: none;
}

.hero-focus {
  grid-column: 4 / span 5;
  grid-row: 1 / span 2;
  align-self: stretch;
  height: 100%;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--inner-card-gradient);
}

.hero-focus-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.hero-focus-head strong {
  font-size: 15px;
}

.hero-focus-tag {
  display: inline-flex;
  align-items: center;
  padding: 4px 8px;
  border-radius: 999px;
  background: var(--amber-soft);
  color: var(--amber);
  font-size: 11px;
  white-space: nowrap;
}

.hero-focus-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px 12px;
}

.hero-focus-item {
  display: grid;
  grid-template-columns: 132px minmax(0, 1fr);
  gap: 8px;
  align-items: start;
  font-size: 14px;
  line-height: 1.5;
}

.hero-focus-item .time {
  color: var(--muted);
  white-space: nowrap;
}

.hero-focus-item .text {
  min-width: 0;
  color: var(--text);
}

.funnel-row {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  gap: 16px;
  margin-top: 10px;
  align-items: stretch;
}

.funnel-step {
  position: relative;
  padding: 9px 56px 9px 12px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--inner-card-gradient);
  overflow: visible;
}

.funnel-step::after {
  content: "";
  position: absolute;
  right: -11px;
  top: 50%;
  width: 7px;
  height: 7px;
  border-top: 2px solid var(--text);
  border-right: 2px solid var(--text);
  transform: translateY(-50%) rotate(45deg);
  opacity: 0.9;
}

.funnel-step:last-child::after {
  display: none;
}

.funnel-step .label {
  color: var(--text);
  font-size: 13px;
  font-weight: 700;
}

.funnel-step .value {
  position: absolute;
  right: 8px;
  top: 50%;
  margin-top: 0;
  font-size: 14px;
  line-height: 1;
  font-weight: 700;
  text-align: right;
  color: var(--text);
  transform: translateY(-50%);
}

.funnel-step .desc {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text);
  line-height: 1.25;
}

.funnel-step.is-blue {
  border-color: var(--funnel-blue-border);
  background: var(--funnel-blue-bg);
}

.funnel-step.is-green {
  border-color: var(--funnel-green-border);
  background: var(--funnel-green-bg);
}

.funnel-step.is-amber {
  border-color: var(--funnel-amber-border);
  background: var(--funnel-amber-bg);
}

.funnel-step.is-red {
  border-color: var(--funnel-red-border);
  background: var(--funnel-red-bg);
}

.phase-row {
  display: none;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.phase-card {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--inner-card);
}

.phase-card strong {
  display: block;
  font-size: 14px;
}

.phase-card span {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.4;
}

.phase-card.active {
  border-color: var(--active-control-border);
  background: var(--blue-soft);
}

.time-box {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: flex-start;
}

.time-box strong {
  display: block;
  font-size: 28px;
  line-height: 1;
  font-weight: 700;
  color: var(--clock-text);
  text-shadow: 0 1px 10px rgba(64, 158, 255, 0.18);
}

.time-box span {
  display: block;
  margin-top: 2px;
  line-height: 1.1;
  color: var(--clock-subtext);
  font-weight: 500;
}

.mode-box {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.hero-side .mode-box {
  align-items: flex-start;
}

.hero-side .mode-btn {
  height: 38px;
  padding: 0 13px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}

.mode-btn.active {
  border-color: #9bc4fa;
  background: var(--blue-soft);
  color: var(--blue);
}

.hero-side-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 4px;
}

.meta-card {
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--inner-card);
}

.hero-side .meta-card--stat {
  height: 92px;
}

.meta-card strong {
  display: block;
  margin-top: 6px;
  font-size: 15px;
}

.meta-card--stat .label {
  color: var(--muted);
  font-size: 12px;
  line-height: normal;
}

.meta-card--stat .value {
  margin-top: 8px;
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
}

.meta-card--stat .sub {
  margin-top: 8px;
  font-size: 11px;
  line-height: normal;
}

.meta-card--alert {
  grid-column: 1 / -1;
  height: 72px;
  padding-top: 10px;
  padding-bottom: 10px;
  background: var(--alert-bg);
  border-color: var(--alert-border);
}

.meta-card--alert .muted {
  color: var(--muted);
  line-height: 1;
}

.meta-card--alert strong {
  display: block;
  margin-top: 6px;
  font-size: 15px;
  line-height: 18px;
  color: var(--red);
}

.blue {
  color: var(--blue);
}

.green {
  color: var(--green);
}

.amber {
  color: var(--amber);
}

.red {
  color: var(--red);
}

.show-layout {
  display: block;
}

.show-section + .show-section {
  margin-top: 14px;
}

.panel {
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.section-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  margin-bottom: 12px;
}

.section-head h2 {
  margin: 0;
  font-size: 18px;
  line-height: 1.2;
}

.show-mosaic-grid {
  display: grid;
  gap: 14px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: 232px 232px;
  grid-template-areas:
    "status trend stream"
    "risk donut stream";
}

.show-mosaic-grid .tile-status {
  grid-area: status;
}

.show-mosaic-grid .tile-trend {
  grid-area: trend;
}

.show-mosaic-grid .tile-stream {
  grid-area: stream;
}

.show-mosaic-grid .tile-risk {
  grid-area: risk;
}

.show-mosaic-grid .tile-donut {
  grid-area: donut;
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 10px;
  color: var(--muted);
  font-size: 11px;
}

.legend i {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}

.legend--matrix {
  margin-top: 8px;
  justify-content: flex-start;
  gap: 10px;
}

.legend--matrix span {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--text);
  text-align: center;
  white-space: nowrap;
}

.risk-matrix-head {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 12px;
  min-height: 24px;
  margin-bottom: 10px;
}

.risk-matrix-head > .legend--matrix {
  justify-self: start;
  margin-top: 0;
}

.risk-matrix-head > h2 {
  justify-self: center;
  margin: 0;
  font-size: 18px;
  line-height: 1.2;
  font-weight: 700;
  color: var(--text);
}

.risk-matrix-head > .chart-tools {
  justify-self: end;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--chart-tool);
  transform: translateX(-26px);
}

.risk-matrix-head .chart-tool {
  width: 16px;
  height: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: inherit;
  line-height: 1;
}

.risk-matrix-head button.chart-tool {
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.risk-matrix-head button.chart-tool:hover {
  color: var(--blue);
}

.risk-matrix-head .chart-tool svg {
  width: 16px;
  height: 16px;
  stroke: currentColor;
  fill: none;
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.risk-matrix-popover {
  position: absolute;
  top: 50px;
  right: 14px;
  z-index: 8;
  display: none;
  width: min(360px, calc(100% - 28px));
  max-height: 220px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--popover-bg);
  box-shadow: var(--popover-shadow);
  color: var(--popover-text);
  font-size: 12px;
  line-height: 1.6;
  overflow: auto;
  white-space: pre-wrap;
  pointer-events: auto;
}

.risk-matrix-popover.is-open {
  display: block;
}

.tile-risk.panel {
  padding: 8px;
  position: relative;
}

.tile-risk .chart-canvas,
.show-tile--donut .chart-canvas {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.tile-risk .echart-box {
  min-height: 0;
}

.chart-shell {
  padding: 8px 8px 4px;
  border-radius: 14px;
  background: transparent;
  flex: 1;
  display: flex;
  min-height: 0;
}

.chart-canvas {
  width: 100%;
  flex: 1;
  min-height: 0;
}

.echart-box {
  width: 100%;
  height: 100%;
  min-height: 220px;
  display: block;
}

.donut-shell {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
  min-height: 0;
}

.tile-donut.panel {
  padding-top: 10px;
}

.show-only {
  display: none;
}

.show-mode .show-only {
  display: block;
}

.show-only .show-tile--trend {
  padding: 0;
  overflow: hidden;
  min-height: 232px;
}

.show-only .show-tile--trend .section-head {
  display: none;
}

.show-only .show-tile--trend .chart-shell {
  padding: 8px 8px 2px;
  height: 100%;
}

.show-only .show-tile--donut {
  min-height: 232px;
}

.broadcast-list {
  display: grid;
  gap: 10px;
}

.broadcast-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.show-only .show-tile--stream {
  overflow: hidden;
  min-height: 0;
}

.show-only .show-tile--stream .stream-ticker-viewport {
  flex: 1;
  height: 100%;
  min-height: 0;
  max-height: 100%;
  overflow: hidden;
  position: relative;
}

.show-only .show-tile--stream .broadcast-list {
  gap: 8px;
  align-content: start;
  min-width: 0;
}

.show-only .show-tile--stream .broadcast-item {
  display: grid;
  grid-template-columns: auto 88px minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  padding: 8px 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  border-bottom: 1px solid var(--line-soft);
}

.show-only .show-tile--stream .broadcast-item .stream-line {
  display: inline-flex;
  min-width: 0;
  align-items: baseline;
  gap: 8px;
  white-space: nowrap;
  overflow: hidden;
}

.show-only .show-tile--stream .broadcast-item:last-child {
  border-bottom: 0;
}

.show-only .show-tile--stream .broadcast-item .stream-time {
  color: var(--muted);
  font-size: 12px;
  white-space: nowrap;
}

.show-only .show-tile--stream .broadcast-item strong {
  flex: 0 0 auto;
  font-size: 14px;
  font-weight: 700;
  line-height: 1.5;
}

.show-only .show-tile--stream .broadcast-item span {
  font-size: 12px;
  line-height: 1.5;
}

.show-only .show-tile--stream .broadcast-item .stream-line span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.show-only .show-tile--stream .broadcast-item > span:last-child {
  color: var(--text);
  font-weight: 700;
  white-space: nowrap;
}

@media (min-height: 900px) and (min-width: 1281px) {
  .hero-overview {
    grid-auto-rows: minmax(88px, auto);
  }

  .hero-kpi,
  .hero-focus,
  .meta-card {
    padding-top: 14px;
    padding-bottom: 14px;
  }

  .hero-side .meta-card--stat {
    height: 100px;
  }

  .funnel-step {
    padding-top: 11px;
    padding-bottom: 11px;
  }
}

@media (max-width: 1600px) {
  .hero {
    grid-template-columns: 1fr;
  }

  .hero-main,
  .hero-side {
    grid-column: auto;
  }

  .hero-top,
  .time-box {
    flex-direction: column;
  }
}

@media (max-width: 1280px) {
  .show-mosaic-grid {
    grid-template-columns: 1fr;
    grid-template-rows: none;
    grid-template-areas:
      "status"
      "trend"
      "risk"
      "donut"
      "stream";
  }

  .hero-overview,
  .hero-focus-list {
    grid-template-columns: 1fr;
  }

  .hero-kpis,
  .hero-focus {
    grid-column: 1 / -1;
  }

  .hero-kpis,
  .funnel-row,
  .hero-side-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .hero-kpi,
  .hero-kpi:nth-child(4),
  .hero-kpi:nth-child(5) {
    grid-column: auto;
  }
}
</style>

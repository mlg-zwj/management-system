<template>
  <div ref="wrapperRef" :style="wrapperStyle">
    <div :style="innerStyle">
      <MonitorScreen
        :data="screenData"
        :last-updated="lastUpdated"
        :is-refreshing="isRefreshing"
        :is-fullscreen="isFullscreen"
        :error-message="errorMessage"
        @refresh="refresh"
        @toggle-fullscreen="toggleFullscreen"
        @dismiss-error="dismissError"
      />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, provide, reactive, ref, watch } from 'vue'
import { useElementSize } from '@vueuse/core'
import dayjs from 'dayjs'
import { message } from 'ant-design-vue'
import MonitorScreen from './production-monitor/MonitorScreen.vue'
import { fetchProductionMonitorData } from '@/api/scheduling/productionMonitor'
import { usePolling } from '@/composables/usePolling.js'
import { BASE_HEIGHT, BASE_WIDTH, DARK_TOKENS, REFRESH_INTERVAL_MS, STAGE_MAP } from './production-monitor/constants.js'

const isFullscreen = ref(false)
const errorDismissed = ref(false)
const wrapperRef = ref(null)

const screenData = reactive({
  kpi: {
    orderCount: 0,
    opPlanCount: 0,
    taskPlanCount: 0,
    taskCount: 0,
    todayStart: 0,
    todayOutput: 0,
    todayDone: 0,
    todayBad: 0,
  },
  outputTrend: { dates: [], values: [] },
  performanceRows: [],
  recentLogs: [],
  defectTrend: { dates: [], bad: [], good: [] },
  defectPie: [],
  defectOrders: [],
  orders: [],
})

const { width: wrapperWidth, height: wrapperHeight } = useElementSize(wrapperRef)
const scale = computed(() => {
  const widthRatio = (wrapperWidth.value || BASE_WIDTH) / BASE_WIDTH
  const heightRatio = (wrapperHeight.value || BASE_HEIGHT) / BASE_HEIGHT
  return Math.min(widthRatio, heightRatio)
})
const wrapperStyle = computed(() => ({
  width: '100%',
  height: '100%',
  minHeight: '0',
  overflow: 'hidden',
  background: DARK_TOKENS.bgScreen,
  position: 'relative',
}))
const innerStyle = computed(() => {
  const currentScale = scale.value || 1
  const width = wrapperWidth.value || BASE_WIDTH
  const height = wrapperHeight.value || BASE_HEIGHT
  const scaledWidth = BASE_WIDTH * currentScale
  const scaledHeight = BASE_HEIGHT * currentScale
  const offsetX = Math.max((width - scaledWidth) / 2, 0)
  const offsetY = Math.max((height - scaledHeight) / 2, 0)
  return {
    width: `${BASE_WIDTH}px`,
    height: `${BASE_HEIGHT}px`,
    transformOrigin: 'top left',
    transform: `scale(${currentScale})`,
    position: 'absolute',
    top: `${offsetY}px`,
    left: `${offsetX}px`,
  }
})
// 通过 provide 让深层 EChart 实例感知 scale 变化并调用 resize
provide('screenScale', scale)

async function fetchData() {
  const res = await fetchProductionMonitorData()
  const data = res.data || {}

  if (data.kpi) {
    Object.assign(screenData.kpi, data.kpi)
  }

  screenData.recentLogs = (data.recentLogs || []).slice(0, 6).map((row, index) => ({
    key: `log-${index}-${row.time || '-'}`,
    time: row.time && row.time !== '-'
      ? dayjs(row.time).format('MM/DD HH:mm:ss')
      : '-',
    worker: row.worker || '-',
    process: row.process || '-',
    product: row.product || '-',
    good: row.good || 0,
    bad: row.bad || 0,
  }))

  screenData.orders = (data.orders || []).map((row) => ({
    reference: row.reference,
    statusText: row.statusText || '未开始',
    statusClass: row.statusClass || 'tag-wait',
    dotClass: row.dotClass || 'dot-wait',
    stages: (row.stages || []).map((stage) => ({
      code: stage.code,
      label: STAGE_MAP[stage.code] || stage.code,
      pct: stage.pct || 0,
      cls: stage.pct >= 100 ? 'c-done' : stage.pct > 0 ? 'c-running' : 'c-wait',
    })),
    itemCode: row.itemCode || '-',
    itemName: row.itemName || '-',
    spec: row.spec || '-',
    planQty: row.planQty || 1,
    actualQty: row.actualQty || 0,
  }))

  screenData.outputTrend = {
    dates: data.outputTrend?.dates || [],
    values: data.outputTrend?.values || [],
  }

  screenData.performanceRows = Array.isArray(data.performanceTop)
    ? data.performanceTop.map((row) => ({
        worker_code: row.worker_code || '',
        worker_name: row.worker_name || '-',
        resources: Array.isArray(row.resources) ? row.resources : [],
        good_qty: Number(row.good_qty || 0),
        bad_qty: Number(row.bad_qty || 0),
        total_qty: Number(row.total_qty || 0),
      }))
    : []

  screenData.defectTrend = {
    dates: data.defectTrend?.dates || [],
    bad: data.defectTrend?.bad || [],
    good: data.defectTrend?.good || [],
  }

  screenData.defectPie = Array.isArray(data.defectPie)
    ? data.defectPie.map((item) => ({
        name: item.name || '-',
        value: Number(item.value || 0),
      }))
    : []

  screenData.defectOrders = Array.isArray(data.defectOrders)
    ? data.defectOrders.slice(0, 8).map((row, index) => ({
        key: `${row.operationRef || row.orderRef || 'defect'}-${index}`,
        orderRef: row.orderRef || '-',
        operationRef: row.operationRef || '-',
        partCode: row.partCode || '-',
        itemName: row.itemName || '-',
        process: row.process || '-',
        badQty: Number(row.badQty || 0),
        reason: row.reason || '未填写',
        disposition: row.disposition || '-',
        checkedAt: row.checkedAt ? dayjs(row.checkedAt).format('MM/DD HH:mm') : '-',
      }))
    : []
}

const {
  start,
  stop,
  refresh: pollRefresh,
  lastUpdated,
  isRefreshing,
  error,
  hasSuccess,
} = usePolling(fetchData, REFRESH_INTERVAL_MS)

const errorMessage = computed(() => {
  if (!error.value || errorDismissed.value) return ''
  if (error.value?.message) return error.value.message
  return '请检查网络或后端服务'
})

// 首次失败弹一次提示，后续轮询失败不重复
watch(error, (val) => {
  if (val && !hasSuccess.value) {
    message.error('生产监控数据加载失败')
  }
  if (val) {
    errorDismissed.value = false
  }
})

async function refresh() {
  errorDismissed.value = false
  await pollRefresh()
}

function dismissError() {
  errorDismissed.value = true
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
    isFullscreen.value = true
  } else {
    document.exitFullscreen()
    isFullscreen.value = false
  }
}

function handleFullscreenChange() {
  isFullscreen.value = !!document.fullscreenElement
}

onMounted(() => {
  document.addEventListener('fullscreenchange', handleFullscreenChange)
  start()
})

onUnmounted(() => {
  document.removeEventListener('fullscreenchange', handleFullscreenChange)
  stop()
})
</script>


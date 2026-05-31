<template>
  <div ref="rootRef" class="echart-wrapper">
    <div ref="chartRef" class="echart-canvas"></div>
    <ChartEmptyState v-if="empty" :text="emptyText" />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref, watch, inject, nextTick } from 'vue'
import * as echarts from 'echarts'
import ChartEmptyState from './ChartEmptyState.vue'
import { withDarkTheme } from '../theme/dark-theme.js'

const props = defineProps({
  option: { type: Object, default: () => ({}) },
  empty: { type: Boolean, default: false },
  emptyText: { type: String, default: '暂无数据' },
})

const rootRef = ref(null)
const chartRef = ref(null)
let chart = null
let resizeObserver = null
const scale = inject('screenScale', ref(1))

function applyOption() {
  if (!chart) return
  chart.setOption(withDarkTheme(props.option || {}), { notMerge: true })
}

function resize() {
  if (chart) chart.resize()
}

onMounted(async () => {
  await nextTick()
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  applyOption()

  if (typeof ResizeObserver !== 'undefined' && rootRef.value) {
    resizeObserver = new ResizeObserver(() => resize())
    resizeObserver.observe(rootRef.value)
  } else {
    window.addEventListener('resize', resize)
  }
})

watch(() => props.option, applyOption, { deep: true })
watch(scale, () => nextTick(resize))

onUnmounted(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  } else {
    window.removeEventListener('resize', resize)
  }
  if (chart) {
    chart.dispose()
    chart = null
  }
})

defineExpose({ resize })
</script>

<style lang="scss" scoped>
.echart-wrapper {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 120px;
}

.echart-canvas {
  width: 100%;
  height: 100%;
}
</style>


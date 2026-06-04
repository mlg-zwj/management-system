<template>
  <PanelCard title="工单产出分析" description="近 7 日产出趋势与员工绩效 Top5" tag="OUTPUT">
    <div class="output-perf">
      <div class="output-perf__chart">
        <div class="output-perf__chart-title">工单产出趋势</div>
        <div class="output-perf__chart-area">
          <EChart :option="trendOption" :empty="!hasTrend" />
        </div>
      </div>

      <div class="output-perf__list">
        <div class="output-perf__list-title">员工绩效 Top5</div>
        <div v-if="performanceRows.length" class="perf-list">
          <div
            v-for="(row, index) in performanceRows"
            :key="`${row.worker_code || 'row'}-${index}`"
            class="perf-item"
          >
            <div class="perf-item__rank" :class="`perf-item__rank--${rankTone(index)}`">
              {{ index + 1 }}
            </div>
            <div class="perf-item__body">
              <div class="perf-item__header">
                <span class="perf-item__name">{{ row.worker_name || '-' }}</span>
                <span class="perf-item__total">总数 {{ formatPerfQty(row.total_qty) }}</span>
              </div>
              <div class="perf-item__devices">设备：{{ formatPerfResources(row.resources) }}</div>
              <div class="perf-item__metrics">
                <span class="perf-item__good">良品 {{ formatPerfQty(row.good_qty) }}</span>
                <span class="perf-item__bad">不良 {{ formatPerfQty(row.bad_qty) }}</span>
              </div>
              <div class="perf-item__bar-track">
                <div
                  class="perf-item__bar-fill"
                  :style="{ width: `${performanceBarWidth(row.total_qty)}%` }"
                ></div>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="perf-empty">暂无员工绩效数据</div>
      </div>
    </div>
  </PanelCard>
</template>

<script setup>
import { computed } from 'vue'
import EChart from './EChart.vue'
import PanelCard from './PanelCard.vue'
import { DARK_TOKENS } from '../constants.js'

const props = defineProps({
  outputTrend: { type: Object, default: () => ({ dates: [], values: [] }) },
  performanceRows: { type: Array, default: () => [] },
})

const hasTrend = computed(() => {
  const values = props.outputTrend?.values || []
  return values.length > 0 && values.some((v) => Number(v) > 0)
})

const trendOption = computed(() => ({
  grid: { left: 44, right: 24, top: 28, bottom: 32 },
  tooltip: { trigger: 'axis' },
  xAxis: {
    type: 'category',
    data: props.outputTrend?.dates || [],
    boundaryGap: false,
  },
  yAxis: { type: 'value' },
  series: [
    {
      name: '产出',
      type: 'line',
      data: props.outputTrend?.values || [],
      smooth: true,
      symbolSize: 8,
      symbol: 'circle',
      lineStyle: { color: DARK_TOKENS.accent, width: 3 },
      itemStyle: { color: DARK_TOKENS.accent, borderColor: '#fff', borderWidth: 2 },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(0, 212, 255, 0.36)' },
            { offset: 1, color: 'rgba(0, 212, 255, 0.02)' },
          ],
        },
      },
    },
  ],
}))

function formatPerfQty(value) {
  const numeric = Number(value || 0)
  return Number.isInteger(numeric) ? `${numeric}` : numeric.toFixed(2)
}

function formatPerfResources(resources) {
  const rows = Array.isArray(resources) ? resources.filter(Boolean) : []
  return rows.length ? rows.join('、') : '-'
}

function performanceBarWidth(value) {
  const maxValue = Math.max(
    ...props.performanceRows.map((row) => Number(row.total_qty || 0)),
    0,
  )
  if (!maxValue) return 0
  return Math.max(8, Math.round((Number(value || 0) / maxValue) * 100))
}

function rankTone(index) {
  if (index === 0) return 'gold'
  if (index === 1) return 'silver'
  if (index === 2) return 'bronze'
  return 'default'
}
</script>

<style lang="scss" scoped>
.output-perf {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
}

.output-perf__chart,
.output-perf__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.output-perf__chart-title,
.output-perf__list-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 1px;
}

.output-perf__chart-area {
  flex: 0 0 auto;
  height: 200px;
}

.output-perf__list {
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.perf-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.perf-item {
  display: flex;
  gap: 12px;
  padding: 8px 10px;
  background: rgba(20, 40, 78, 0.4);
  border: 1px solid var(--panel-border);
  border-radius: 8px;
}

.perf-item__rank {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  flex-shrink: 0;
}

.perf-item__rank--gold { background: rgba(255, 181, 71, 0.2); color: #ffb547; }
.perf-item__rank--silver { background: rgba(159, 179, 216, 0.2); color: #9fb3d8; }
.perf-item__rank--bronze { background: rgba(255, 130, 80, 0.2); color: #ff8250; }
.perf-item__rank--default { background: rgba(64, 158, 255, 0.16); color: #4096ff; }

.perf-item__body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.perf-item__header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.perf-item__name {
  font-weight: 600;
  color: var(--text-primary);
  font-size: 14px;
}

.perf-item__total {
  font-size: 12px;
  font-weight: 600;
  color: var(--accent);
}

.perf-item__devices {
  font-size: 11px;
  color: var(--text-tertiary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.35;
}

.perf-item__metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 11px;
  line-height: 1.35;
}

.perf-item__good { color: var(--success); }
.perf-item__bad { color: var(--danger); }

.perf-item__bar-track {
  height: 4px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  overflow: hidden;
}

.perf-item__bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent) 0%, #4096ff 100%);
}

.perf-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 13px;
}
</style>


<template>
  <PanelCard title="不良品分析" description="近 7 日趋势与当前分类分布" tag="DEFECT">
    <div class="defect">
      <div class="defect__charts">
        <div class="defect__chart">
          <div class="defect__chart-title">不良品趋势图</div>
          <div class="defect__chart-area">
            <EChart :option="trendOption" :empty="!hasTrend" />
          </div>
        </div>
        <div class="defect__chart">
          <div class="defect__chart-title">不良品分布图</div>
          <div class="defect__chart-area">
            <EChart :option="pieOption" :empty="!hasPie" />
          </div>
        </div>
      </div>
      <div class="defect__history">
        <div class="defect__history-head">
          <span>历史不良工单</span>
          <span class="defect__history-count">{{ defectOrders.length }} 条</span>
        </div>
        <div v-if="defectOrders.length" class="defect__history-list">
          <div
            v-for="item in defectOrders"
            :key="item.key || item.operationRef"
            class="defect__history-row"
          >
            <div class="defect__history-main">
              <span class="defect__order">{{ item.orderRef }}</span>
              <span class="defect__part" :title="item.partCode">{{ item.partCode }}</span>
              <span class="defect__process">{{ item.process }}</span>
              <span class="defect__qty">不良 {{ item.badQty }}</span>
            </div>
            <div class="defect__history-meta">
              <span class="defect__reason" :title="item.reason">{{ item.reason }}</span>
              <span class="defect__disposition">{{ item.disposition }}</span>
              <span>{{ item.checkedAt }}</span>
            </div>
          </div>
        </div>
        <div v-else class="defect__history-empty">暂无不良工单记录</div>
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
  defectTrend: {
    type: Object,
    default: () => ({ dates: [], bad: [], good: [] }),
  },
  defectPie: { type: Array, default: () => [] },
  defectOrders: { type: Array, default: () => [] },
})

const hasTrend = computed(() => {
  const bad = props.defectTrend?.bad || []
  const good = props.defectTrend?.good || []
  return (bad.length > 0 && bad.some((value) => Number(value) > 0))
    || (good.length > 0 && good.some((value) => Number(value) > 0))
})

const hasPie = computed(() => {
  const list = props.defectPie || []
  return list.length > 0 && list.some((item) => Number(item.value) > 0)
})

const trendOption = computed(() => ({
  grid: { left: 40, right: 18, top: 30, bottom: 26 },
  tooltip: { trigger: 'axis' },
  legend: {
    data: ['不良品数', '良品数'],
    top: 0,
    right: 0,
    itemWidth: 10,
    itemHeight: 10,
    textStyle: { fontSize: 11 },
  },
  xAxis: {
    type: 'category',
    data: props.defectTrend?.dates || [],
  },
  yAxis: [
    { type: 'value', name: '不良' },
    { type: 'value', name: '良品', splitLine: { show: false } },
  ],
  series: [
    {
      name: '不良品数',
      type: 'bar',
      data: props.defectTrend?.bad || [],
      barWidth: 14,
      itemStyle: { color: DARK_TOKENS.danger, borderRadius: [4, 4, 0, 0] },
    },
    {
      name: '良品数',
      type: 'line',
      yAxisIndex: 1,
      data: props.defectTrend?.good || [],
      smooth: true,
      symbolSize: 6,
      lineStyle: { color: DARK_TOKENS.success, width: 3 },
      itemStyle: { color: DARK_TOKENS.success },
    },
  ],
}))

const pieColors = [
  DARK_TOKENS.danger,
  DARK_TOKENS.warning,
  '#ff8250',
  DARK_TOKENS.accent,
  '#9b6bff',
  '#4096ff',
]

const pieOption = computed(() => ({
  tooltip: { trigger: 'item' },
  legend: {
    bottom: 0,
    left: 'center',
    itemWidth: 8,
    itemHeight: 8,
    itemGap: 12,
    textStyle: {
      fontSize: 11,
      overflow: 'truncate',
      width: 72,
    },
  },
  series: [
    {
      type: 'pie',
      radius: ['42%', '66%'],
      center: ['50%', '42%'],
      avoidLabelOverlap: true,
      minAngle: 6,
      label: {
        color: DARK_TOKENS.textSecondary,
        fontSize: 11,
        formatter: '{b|{b}}\n{c}',
        rich: {
          b: {
            width: 72,
            overflow: 'truncate',
            lineHeight: 16,
          },
        },
      },
      labelLine: {
        length: 10,
        length2: 8,
        lineStyle: { color: DARK_TOKENS.panelBorder },
      },
      data: (props.defectPie || []).map((item, index) => ({
        value: Number(item.value || 0),
        name: item.name,
        itemStyle: {
          color: pieColors[index % pieColors.length],
          borderColor: DARK_TOKENS.bgScreen,
          borderWidth: 2,
        },
      })),
    },
  ],
}))
</script>

<style lang="scss" scoped>
.defect {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  min-height: 0;
}

.defect__charts {
  flex: 1 1 0;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
  gap: 14px;
}

.defect__chart {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  min-height: 0;
}

.defect__chart-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 1px;
}

.defect__chart-area {
  flex: 1;
  min-height: 0;
}

.defect__history {
  flex: 0 0 122px;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.defect__history-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 1px;
}

.defect__history-count {
  color: var(--danger);
  font-weight: 700;
}

.defect__history-list {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.defect__history-row {
  min-height: 36px;
  padding: 5px 8px;
  border: 1px solid rgba(255, 84, 112, 0.24);
  background: rgba(255, 84, 112, 0.06);
  border-radius: 6px;
}

.defect__history-main,
.defect__history-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  white-space: nowrap;
}

.defect__history-main {
  color: var(--text-primary);
  font-size: 12px;
}

.defect__history-meta {
  margin-top: 3px;
  color: var(--text-tertiary);
  font-size: 11px;
}

.defect__order {
  color: var(--danger);
  font-weight: 700;
}

.defect__part,
.defect__reason {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.defect__part {
  max-width: 96px;
}

.defect__reason {
  flex: 1;
  color: var(--text-secondary);
}

.defect__process,
.defect__qty,
.defect__disposition {
  flex: 0 0 auto;
}

.defect__qty {
  color: var(--danger);
}

.defect__history-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 12px;
  border: 1px dashed var(--panel-border);
  border-radius: 6px;
}

@media (max-width: 1360px) {
  .defect__charts {
    grid-template-columns: 1fr;
  }
}
</style>


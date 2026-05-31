<template>
  <PanelCard title="生产概览" description="今日投产、产出、完成与不良汇总" tag="OVERVIEW">
    <div class="overview">
      <div class="overview__summary">
        <div class="summary-item summary-item--green">
          <span class="summary-item__label">今日投产工单数</span>
          <span class="summary-item__value">{{ formatNumber(kpi.todayStart) }}</span>
          <span class="summary-item__hint">START</span>
        </div>
        <div class="summary-item summary-item--blue">
          <span class="summary-item__label">今日工单产出数</span>
          <span class="summary-item__value">{{ formatNumber(kpi.todayOutput) }}</span>
          <span class="summary-item__hint">OUTPUT</span>
        </div>
        <div class="summary-item summary-item--cyan">
          <span class="summary-item__label">今日完成任务数</span>
          <span class="summary-item__value">{{ formatNumber(kpi.todayDone) }}</span>
          <span class="summary-item__hint">DONE</span>
        </div>
        <div class="summary-item summary-item--red">
          <span class="summary-item__label">今日不良品数</span>
          <span class="summary-item__value">{{ formatNumber(kpi.todayBad) }}</span>
          <span class="summary-item__hint">DEFECT</span>
        </div>
      </div>

      <div class="overview__subtitle">最新报工记录</div>
      <div class="overview__table">
        <a-table
          :columns="logColumns"
          :data-source="recentLogs"
          size="small"
          row-key="key"
          :pagination="false"
          :scroll="{ x: 720 }"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'good'">
              <span class="table-number table-number--good">{{ record.good }}</span>
            </template>
            <template v-else-if="column.key === 'bad'">
              <span class="table-number table-number--bad">{{ record.bad }}</span>
            </template>
          </template>

          <template #emptyText>
            <div class="overview__empty">暂无报工记录</div>
          </template>
        </a-table>
      </div>
    </div>
  </PanelCard>
</template>

<script setup>
import PanelCard from './PanelCard.vue'

defineProps({
  kpi: { type: Object, default: () => ({}) },
  recentLogs: { type: Array, default: () => [] },
})

const logColumns = [
  { title: '报工创建时间', dataIndex: 'time', key: 'time', width: 160 },
  { title: '生产人员', dataIndex: 'worker', key: 'worker', width: 90 },
  { title: '工序', dataIndex: 'process', key: 'process', width: 110 },
  { title: '产品名称', dataIndex: 'product', key: 'product', ellipsis: true },
  { title: '良品', dataIndex: 'good', key: 'good', width: 70, align: 'center' },
  { title: '不良', dataIndex: 'bad', key: 'bad', width: 70, align: 'center' },
]

function formatNumber(value) {
  const n = Number(value || 0)
  if (Number.isInteger(n)) return n.toLocaleString('zh-CN')
  return n.toFixed(2)
}
</script>

<style lang="scss" scoped>
.overview {
  display: flex;
  flex-direction: column;
  gap: 14px;
  height: 100%;
}

.overview__summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.summary-item {
  position: relative;
  padding: 12px 14px;
  background: rgba(20, 40, 78, 0.4);
  border: 1px solid var(--panel-border);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    left: 0;
    top: 12px;
    bottom: 12px;
    width: 3px;
    border-radius: 2px;
  }
}

.summary-item--green::before { background: var(--success); box-shadow: 0 0 8px var(--success); }
.summary-item--blue::before { background: #4096ff; box-shadow: 0 0 8px #4096ff; }
.summary-item--cyan::before { background: var(--accent); box-shadow: 0 0 8px var(--accent); }
.summary-item--red::before { background: var(--danger); box-shadow: 0 0 8px var(--danger); }

.summary-item__label {
  font-size: 12px;
  color: var(--text-tertiary);
  letter-spacing: 0.5px;
}

.summary-item__value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}

.summary-item--green .summary-item__value { color: var(--success); }
.summary-item--blue .summary-item__value { color: #4096ff; }
.summary-item--cyan .summary-item__value { color: var(--accent); }
.summary-item--red .summary-item__value { color: var(--danger); }

.summary-item__hint {
  position: absolute;
  right: 10px;
  bottom: 6px;
  font-size: 9px;
  letter-spacing: 2px;
  color: var(--text-tertiary);
  opacity: 0.5;
}

.overview__subtitle {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 1px;
  margin-top: 4px;
}

.overview__table {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.overview__empty {
  padding: 24px 0;
  color: var(--text-tertiary);
  font-size: 13px;
  text-align: center;
}

.table-number {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.table-number--good { color: var(--success); }
.table-number--bad { color: var(--danger); }
</style>


<template>
  <div class="kpi-row">
    <div
      v-for="card in cards"
      :key="card.key"
      class="kpi-card"
      :class="`kpi-card--${card.tone}`"
    >
      <div class="kpi-card__top">
        <div class="kpi-card__label">{{ card.label }}</div>
        <div class="kpi-card__badge" :class="`kpi-card__badge--${card.tone}`">{{ card.badge }}</div>
      </div>
      <div class="kpi-card__value">
        <span class="kpi-card__number">{{ formatNumber(card.value) }}</span>
        <span class="kpi-card__unit">{{ card.unit }}</span>
      </div>
      <div class="kpi-card__bar">
        <div class="kpi-card__bar-fill" :class="`kpi-card__bar-fill--${card.tone}`"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  kpi: { type: Object, default: () => ({}) },
})

function formatNumber(value) {
  const n = Number(value || 0)
  if (Number.isInteger(n)) return n.toLocaleString('zh-CN')
  return n.toFixed(2)
}

const cards = computed(() => [
  {
    key: 'order',
    label: '在制工单数',
    value: props.kpi.orderCount,
    unit: '单',
    badge: 'MO',
    tone: 'cyan',
  },
  {
    key: 'opPlan',
    label: '在制工序计划数',
    value: props.kpi.opPlanCount,
    unit: '项',
    badge: 'OP',
    tone: 'blue',
  },
  {
    key: 'taskPlan',
    label: '在制任务计划数',
    value: props.kpi.taskPlanCount,
    unit: '项',
    badge: 'TP',
    tone: 'green',
  },
  {
    key: 'task',
    label: '在制任务数',
    value: props.kpi.taskCount,
    unit: '项',
    badge: 'TASK',
    tone: 'orange',
  },
])
</script>

<style lang="scss" scoped>
.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.kpi-card {
  position: relative;
  padding: 18px 22px;
  background: var(--bg-panel);
  border: 1px solid var(--panel-border);
  border-radius: 10px;
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
    opacity: 0.6;
  }
}

.kpi-card--cyan { box-shadow: inset 0 0 30px rgba(0, 212, 255, 0.06); }
.kpi-card--blue { box-shadow: inset 0 0 30px rgba(64, 158, 255, 0.06); }
.kpi-card--green { box-shadow: inset 0 0 30px rgba(42, 217, 127, 0.06); }
.kpi-card--orange { box-shadow: inset 0 0 30px rgba(255, 181, 71, 0.06); }

.kpi-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.kpi-card__label {
  font-size: 14px;
  color: var(--text-secondary);
  letter-spacing: 1px;
}

.kpi-card__badge {
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 4px;
  letter-spacing: 1px;
  font-weight: 600;
}

.kpi-card__badge--cyan { background: rgba(0, 212, 255, 0.16); color: #00d4ff; }
.kpi-card__badge--blue { background: rgba(64, 158, 255, 0.16); color: #4096ff; }
.kpi-card__badge--green { background: rgba(42, 217, 127, 0.16); color: #2ad97f; }
.kpi-card__badge--orange { background: rgba(255, 181, 71, 0.16); color: #ffb547; }

.kpi-card__value {
  margin-top: 12px;
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.kpi-card__number {
  font-size: 38px;
  font-weight: 700;
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: var(--text-primary);
  text-shadow: 0 0 14px rgba(0, 212, 255, 0.3);
}

.kpi-card__unit {
  font-size: 13px;
  color: var(--text-tertiary);
}

.kpi-card__bar {
  margin-top: 14px;
  height: 4px;
  border-radius: 2px;
  background: rgba(255, 255, 255, 0.06);
  overflow: hidden;
}

.kpi-card__bar-fill {
  height: 100%;
  width: 70%;
  border-radius: 2px;
  animation: bar-shimmer 2.4s ease-in-out infinite;
}

.kpi-card__bar-fill--cyan { background: linear-gradient(90deg, transparent, #00d4ff, transparent); }
.kpi-card__bar-fill--blue { background: linear-gradient(90deg, transparent, #4096ff, transparent); }
.kpi-card__bar-fill--green { background: linear-gradient(90deg, transparent, #2ad97f, transparent); }
.kpi-card__bar-fill--orange { background: linear-gradient(90deg, transparent, #ffb547, transparent); }

@keyframes bar-shimmer {
  0% { transform: translateX(-30%); }
  100% { transform: translateX(60%); }
}
</style>


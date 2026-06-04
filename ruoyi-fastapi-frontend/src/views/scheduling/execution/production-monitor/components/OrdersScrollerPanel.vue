<template>
  <PanelCard title="工单概览" description="当前在制工单的状态与工序进度" tag="ORDERS">
    <div class="orders">
      <div class="orders__head" :style="gridTemplate">
        <div v-for="col in columns" :key="col.key" class="orders__head-cell" :class="col.align && `is-${col.align}`">
          {{ col.title }}
        </div>
      </div>

      <SeamlessScroller
        v-if="orders.length"
        :items="orders"
        :row-height="rowHeight"
        :visible-rows="visibleRows"
        :speed="36"
        class="orders__scroller"
      >
        <template #default="{ item }">
          <div class="orders__row" :style="gridTemplate">
            <div class="orders__cell is-reference">
              <span class="status-dot" :class="item.dotClass"></span>
              <span class="orders__reference">{{ item.reference }}</span>
            </div>
            <div class="orders__cell is-center">
              <span class="status-tag" :class="`status-tag--${item.statusClass}`">{{ item.statusText }}</span>
            </div>
            <div class="orders__cell is-stages">
              <div class="stage-pills">
                <div
                  v-for="(stage, sIndex) in item.stages"
                  :key="`${item.reference}-${stage.code}-${sIndex}`"
                  class="stage-pill"
                  :class="`stage-pill--${stage.cls}`"
                >
                  <span class="stage-pill__code">{{ stage.code }}</span>
                  <span class="stage-pill__value">{{ stage.cls === 'c-done' ? '完成' : `${stage.pct}%` }}</span>
                </div>
              </div>
            </div>
            <div class="orders__cell" :title="item.itemCode">{{ item.itemCode || '-' }}</div>
            <div class="orders__cell" :title="item.itemName">{{ item.itemName || '-' }}</div>
            <div class="orders__cell is-center qty">{{ item.planQty }}</div>
            <div class="orders__cell is-center qty">{{ item.actualQty }}</div>
          </div>
        </template>
      </SeamlessScroller>

      <div v-else class="orders__empty">暂无工单概览数据</div>
    </div>
  </PanelCard>
</template>

<script setup>
import { computed } from 'vue'
import PanelCard from './PanelCard.vue'
import SeamlessScroller from './SeamlessScroller.vue'

defineProps({
  orders: { type: Array, default: () => [] },
  rowHeight: { type: Number, default: 50 },
  visibleRows: { type: Number, default: 6 },
})

const columns = [
  { key: 'reference', title: '工单编号' },
  { key: 'status', title: '状态', align: 'center' },
  { key: 'stages', title: '生产进度' },
  { key: 'itemCode', title: '产品编号' },
  { key: 'itemName', title: '产品名称' },
  { key: 'planQty', title: '计划数', align: 'center' },
  { key: 'actualQty', title: '实际数', align: 'center' },
]

const gridTemplate = computed(() => ({
  gridTemplateColumns: '200px 100px 1fr 160px 200px 90px 90px',
}))
</script>

<style lang="scss" scoped>
.orders {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.orders__head,
.orders__row {
  display: grid;
  gap: 12px;
  padding: 0 14px;
  align-items: center;
}

.orders__head {
  height: 36px;
  background: rgba(20, 40, 78, 0.55);
  border: 1px solid var(--panel-border);
  border-radius: 6px;
  color: var(--text-secondary);
  font-size: 12px;
  letter-spacing: 1px;
}

.orders__head-cell.is-center { text-align: center; }

.orders__scroller {
  flex: 1;
  margin-top: 6px;
}

.orders__row {
  height: 100%;
  width: 100%;
  font-size: 12px;
  color: var(--text-primary);
  border-bottom: 1px dashed var(--panel-border);
  transition: background 0.15s ease;
}

.orders__row:hover {
  background: var(--accent-soft);
}

.orders__cell {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.orders__cell.is-reference {
  display: flex;
  align-items: center;
  gap: 8px;
}

.orders__cell.is-center { text-align: center; }
.orders__cell.is-stages { white-space: normal; }
.orders__cell.qty { font-variant-numeric: tabular-nums; font-weight: 600; color: var(--accent); }

.orders__reference {
  font-weight: 600;
  color: var(--text-primary);
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  box-shadow: 0 0 6px currentColor;
}

.status-dot.dot-running { background: var(--success); color: var(--success); }
.status-dot.dot-wait { background: var(--warning); color: var(--warning); }
.status-dot.dot-done { background: #4096ff; color: #4096ff; }

.status-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  letter-spacing: 0.5px;
  border: 1px solid currentColor;
}

.status-tag--tag-running { color: var(--success); background: rgba(42, 217, 127, 0.1); }
.status-tag--tag-done { color: #4096ff; background: rgba(64, 158, 255, 0.1); }
.status-tag--tag-wait { color: var(--warning); background: rgba(255, 181, 71, 0.1); }

.stage-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.stage-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  border-radius: 999px;
  font-size: 10px;
  line-height: 1;
  border: 1px solid;
}

.stage-pill__code { font-weight: 600; }

.stage-pill--c-done {
  color: var(--success);
  border-color: rgba(42, 217, 127, 0.4);
  background: rgba(42, 217, 127, 0.08);
}

.stage-pill--c-running {
  color: var(--accent);
  border-color: rgba(0, 212, 255, 0.4);
  background: rgba(0, 212, 255, 0.08);
}

.stage-pill--c-wait {
  color: var(--text-tertiary);
  border-color: var(--panel-border);
  background: transparent;
}

.orders__empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 13px;
}
</style>


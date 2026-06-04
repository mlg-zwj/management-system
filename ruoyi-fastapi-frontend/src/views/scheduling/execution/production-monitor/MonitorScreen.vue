<template>
  <div class="monitor-screen monitor-screen-dark">
    <HeaderBar
      :last-updated="lastUpdated"
      :is-refreshing="isRefreshing"
      :is-fullscreen="isFullscreen"
      :error-message="errorMessage"
      @refresh="$emit('refresh')"
      @toggle-fullscreen="$emit('toggle-fullscreen')"
      @dismiss-error="$emit('dismiss-error')"
    />

    <div class="monitor-screen__body">
      <KpiRow :kpi="data.kpi" class="monitor-screen__kpi" />

      <div class="monitor-screen__main" :class="{ 'monitor-screen__main--quality-hidden': !showQualityUi }">
        <div class="monitor-screen__col">
          <OutputAndPerformancePanel
            :output-trend="data.outputTrend"
            :performance-rows="data.performanceRows"
          />
        </div>
        <div class="monitor-screen__col">
          <ProductionOverviewPanel :kpi="data.kpi" :recent-logs="data.recentLogs" />
        </div>
        <div v-if="showQualityUi" class="monitor-screen__col">
          <DefectAnalysisPanel
            :defect-trend="data.defectTrend"
            :defect-pie="data.defectPie"
            :defect-orders="data.defectOrders"
          />
        </div>
      </div>

      <OrdersScrollerPanel :orders="data.orders" class="monitor-screen__orders" />
    </div>
  </div>
</template>

<script setup>
import HeaderBar from './components/HeaderBar.vue'
import KpiRow from './components/KpiRow.vue'
import OutputAndPerformancePanel from './components/OutputAndPerformancePanel.vue'
import ProductionOverviewPanel from './components/ProductionOverviewPanel.vue'
import DefectAnalysisPanel from './components/DefectAnalysisPanel.vue'
import OrdersScrollerPanel from './components/OrdersScrollerPanel.vue'

defineProps({
  data: {
    type: Object,
    default: () => ({
      kpi: {},
      outputTrend: { dates: [], values: [] },
      performanceRows: [],
      recentLogs: [],
      defectTrend: { dates: [], bad: [], good: [] },
      defectPie: [],
      defectOrders: [],
      orders: [],
    }),
  },
  lastUpdated: { type: Number, default: null },
  isRefreshing: { type: Boolean, default: false },
  isFullscreen: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
})

const showQualityUi = false

defineEmits(['refresh', 'toggle-fullscreen', 'dismiss-error'])
</script>

<style lang="scss">
@import './theme/dark.scss';
</style>

<style lang="scss" scoped>
.monitor-screen {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(ellipse at 20% 0%, rgba(0, 212, 255, 0.10), transparent 60%),
    radial-gradient(ellipse at 80% 100%, rgba(64, 158, 255, 0.08), transparent 60%),
    var(--bg-screen);
}

.monitor-screen__body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 24px 28px 28px;
  min-height: 0;
  overflow: hidden;
}

.monitor-screen__kpi {
  flex: 0 0 auto;
}

.monitor-screen__main {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  flex: 1 1 0;
  min-height: 360px;
}

.monitor-screen__main--quality-hidden {
  grid-template-columns: repeat(2, 1fr);
}

.monitor-screen__col {
  display: flex;
  min-height: 0;
}

.monitor-screen__col > * {
  width: 100%;
}

.monitor-screen__orders {
  flex: 0 0 250px;
  min-height: 0;
}
</style>


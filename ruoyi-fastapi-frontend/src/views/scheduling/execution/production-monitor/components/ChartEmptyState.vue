<template>
  <div class="chart-empty-state">
    <div class="chart-empty-state__icon">
      <svg viewBox="0 0 64 64" width="40" height="40" fill="none" aria-hidden="true">
        <rect x="8" y="36" width="8" height="20" rx="2" stroke="currentColor" stroke-width="1.5" />
        <rect x="22" y="28" width="8" height="28" rx="2" stroke="currentColor" stroke-width="1.5" />
        <rect x="36" y="20" width="8" height="36" rx="2" stroke="currentColor" stroke-width="1.5" />
        <rect x="50" y="12" width="8" height="44" rx="2" stroke="currentColor" stroke-width="1.5" />
      </svg>
    </div>
    <div class="chart-empty-state__text">{{ text }}</div>
  </div>
</template>

<script setup>
defineProps({
  text: { type: String, default: '暂无数据' },
})
</script>

<style lang="scss" scoped>
.chart-empty-state {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--text-tertiary, #6c84a8);
  pointer-events: none;
  user-select: none;
}

.chart-empty-state__icon {
  opacity: 0.5;
}

.chart-empty-state__text {
  font-size: 13px;
  letter-spacing: 0.5px;
}
</style>


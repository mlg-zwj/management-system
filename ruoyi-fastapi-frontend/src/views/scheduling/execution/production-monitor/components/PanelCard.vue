<template>
  <div class="panel-card">
    <div class="panel-card__header">
      <div class="panel-card__title-block">
        <span class="panel-card__title">{{ title }}</span>
        <span v-if="description" class="panel-card__description">{{ description }}</span>
      </div>
      <span v-if="tag" class="panel-card__tag">{{ tag }}</span>
    </div>
    <div class="panel-card__body">
      <slot />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  tag: { type: String, default: '' },
})
</script>

<style lang="scss" scoped>
.panel-card {
  position: relative;
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 18px 20px 20px;
  background: var(--bg-panel);
  border: 1px solid var(--panel-border);
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 0 24px rgba(0, 212, 255, 0.04);

  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 14px;
    right: 14px;
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
    opacity: 0.5;
  }
}

.panel-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px dashed var(--panel-border);
}

.panel-card__title-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.panel-card__title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 1px;
  position: relative;
  padding-left: 12px;

  &::before {
    content: '';
    position: absolute;
    left: 0;
    top: 4px;
    bottom: 4px;
    width: 3px;
    border-radius: 2px;
    background: var(--accent);
    box-shadow: 0 0 6px var(--accent);
  }
}

.panel-card__description {
  font-size: 11px;
  color: var(--text-tertiary);
  padding-left: 12px;
  letter-spacing: 0.5px;
}

.panel-card__tag {
  font-size: 10px;
  letter-spacing: 2px;
  font-weight: 600;
  color: var(--accent);
  padding: 2px 8px;
  border: 1px solid var(--accent);
  border-radius: 4px;
  opacity: 0.7;
}

.panel-card__body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
</style>


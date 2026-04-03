<template>
  <div class="quick-section-list">
    <section v-for="section in groupedLinks" :key="section.key" class="quick-section">
      <div v-if="section.title" class="quick-section__header">
        <div class="quick-section__header-main">
          <div class="quick-section__title">{{ section.title }}</div>
          <div v-if="section.description" class="quick-section__desc">{{ section.description }}</div>
        </div>
        <span class="quick-section__count">{{ section.items.length }} 个入口</span>
      </div>
      <div class="quick-grid">
        <button
          v-for="item in section.items"
          :key="item.key || item.title"
          class="quick-card"
          :class="{ 'is-recommended': !!item.recommendLabel }"
          type="button"
          @click="$emit('select', item)"
        >
          <div class="quick-card__top">
            <div class="quick-icon" :style="{ background: item.color || defaultColor }">
              <component :is="item.icon" v-if="item.icon" />
              <span v-else>{{ item.title?.slice(0, 1) || '?' }}</span>
            </div>
            <div class="quick-card__flags">
              <span v-if="item.recommendLabel" class="quick-rank">{{ item.recommendLabel }}</span>
              <span v-if="item.badge !== undefined && item.badge !== null" class="quick-badge">{{ item.badge }}</span>
            </div>
          </div>
          <div class="quick-title">{{ item.title }}</div>
          <div class="quick-desc">{{ item.description || '进入对应业务页面' }}</div>
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  links: {
    type: Array,
    default: () => []
  }
})

defineEmits(['select'])

const defaultColor = 'linear-gradient(135deg, #1677ff 0%, #5bb8ff 100%)'
const groupedLinks = computed(() => {
  const source = Array.isArray(props.links) ? props.links : []
  const groups = new Map()

  source.forEach((item, index) => {
    const groupKey = item.groupKey || item.group || 'default'
    const section = groups.get(groupKey) || {
      key: groupKey,
      title: item.groupTitle || item.group || '',
      description: item.groupDescription || '',
      items: []
    }
    section.items.push({ ...item, _sort: Number(item.sort ?? item.priority ?? index) })
    groups.set(groupKey, section)
  })

  return Array.from(groups.values()).map(section => ({
    ...section,
    items: section.items.sort((a, b) => a._sort - b._sort)
  }))
})
</script>

<style scoped>
.quick-section-list {
  display: grid;
  gap: 18px;
}

.quick-section {
  display: grid;
  gap: 12px;
}

.quick-section__header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.quick-section__header-main {
  display: grid;
  gap: 4px;
}

.quick-section__title {
  color: var(--el-text-color-primary);
  font-size: 14px;
  font-weight: 700;
}

.quick-section__desc {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.quick-section__count {
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(13, 99, 223, 0.08);
  color: #0d63df;
  font-size: 12px;
  font-weight: 700;
  line-height: 1;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
  gap: 14px;
}

.quick-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  min-height: 142px;
  padding: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 18px;
  background: linear-gradient(180deg, #ffffff 0%, #f7fbff 100%);
  color: var(--el-text-color-primary);
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.quick-card:hover {
  transform: translateY(-2px);
  border-color: #9fcbff;
  box-shadow: 0 12px 30px rgba(29, 104, 196, 0.12);
}

.quick-card.is-recommended {
  border-color: rgba(13, 99, 223, 0.18);
  box-shadow: 0 16px 32px rgba(29, 104, 196, 0.14);
}

.quick-card__top {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.quick-card__flags {
  display: flex;
  align-items: center;
  gap: 8px;
}

.quick-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  color: #fff;
  font-size: 18px;
}

.quick-rank {
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.06);
  color: #475467;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
}

.quick-badge {
  min-width: 26px;
  height: 26px;
  padding: 0 8px;
  border-radius: 999px;
  background: rgba(22, 119, 255, 0.12);
  color: #1677ff;
  font-size: 12px;
  font-weight: 700;
  line-height: 26px;
  text-align: center;
}

.quick-title {
  font-size: 15px;
  font-weight: 700;
}

.quick-desc {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.5;
}

@media (max-width: 768px) {
  .quick-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>

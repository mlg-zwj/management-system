<template>
  <div ref="rootRef" class="seamless-scroller" :style="viewportStyle">
    <div
      :key="resetKey"
      class="seamless-scroller__list"
      :class="{ 'is-running': enabled, 'is-paused': enabled && isHovered }"
      :style="listStyle"
    >
      <div
        v-for="(item, index) in renderedItems"
        :key="`row-${index}`"
        class="seamless-scroller__row"
        :style="{ height: `${rowHeight}px` }"
      >
        <slot :item="item" :index="index % items.length" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useElementHover } from '@vueuse/core'

const props = defineProps({
  items: { type: Array, default: () => [] },
  rowHeight: { type: Number, default: 44 },
  visibleRows: { type: Number, default: 6 },
  // 滚动速度（每秒像素）
  speed: { type: Number, default: 32 },
})

const rootRef = ref(null)
const isHovered = useElementHover(rootRef)
const resetKey = ref(0)

const enabled = computed(() => props.items.length > props.visibleRows)

const renderedItems = computed(() =>
  enabled.value ? [...props.items, ...props.items] : props.items,
)

const viewportStyle = computed(() => ({
  height: `${props.visibleRows * props.rowHeight}px`,
}))

const listStyle = computed(() => {
  if (!enabled.value) return {}
  const distance = props.items.length * props.rowHeight
  const duration = Math.max(distance / props.speed, 4)
  return {
    '--scroll-distance': `-${distance}px`,
    '--scroll-duration': `${duration}s`,
  }
})

// 数据变更时重置动画，避免长度变化导致的视觉跳动
watch(
  () => props.items.length,
  () => {
    resetKey.value += 1
  },
)
</script>

<style lang="scss" scoped>
.seamless-scroller {
  width: 100%;
  overflow: hidden;
  position: relative;
}

.seamless-scroller__list {
  display: flex;
  flex-direction: column;
  will-change: transform;
}

.seamless-scroller__list.is-running {
  animation: scroller-roll var(--scroll-duration) linear infinite;
}

.seamless-scroller__list.is-paused {
  animation-play-state: paused;
}

.seamless-scroller__row {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

@keyframes scroller-roll {
  0% {
    transform: translateY(0);
  }
  100% {
    transform: translateY(var(--scroll-distance));
  }
}
</style>


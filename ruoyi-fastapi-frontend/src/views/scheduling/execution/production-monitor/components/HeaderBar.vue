<template>
  <div class="header-bar">
    <div class="header-bar__left">
      <div class="header-bar__title-block">
        <span class="header-bar__title">运营看板</span>
        <span class="header-bar__subtitle">OPERATIONS BOARD</span>
      </div>
      <a-tag class="header-bar__tag">业务监控</a-tag>
    </div>

    <div class="header-bar__center">
      <div class="header-bar__clock">{{ clockTime }}</div>
      <div class="header-bar__date">{{ clockDate }}</div>
    </div>

    <div class="header-bar__right">
      <div class="header-bar__refresh-info">
        <span class="header-bar__refresh-label">最近更新</span>
        <span class="header-bar__refresh-time">
          {{ lastUpdatedText }}
          <span v-if="isRefreshing" class="header-bar__refreshing-dot"></span>
        </span>
      </div>
      <a-button size="small" @click="$emit('refresh')">立即刷新</a-button>
      <a-button size="small" @click="$emit('toggle-fullscreen')">
        {{ isFullscreen ? '退出全屏' : '全屏显示' }}
      </a-button>
    </div>

    <a-alert
      v-if="errorMessage"
      class="header-bar__error"
      type="error"
      banner
      closable
      :message="`数据加载失败：${errorMessage}`"
      @close="$emit('dismiss-error')"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import dayjs from 'dayjs'

const props = defineProps({
  lastUpdated: { type: Number, default: null },
  isRefreshing: { type: Boolean, default: false },
  isFullscreen: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
})

defineEmits(['refresh', 'toggle-fullscreen', 'dismiss-error'])

const now = ref(Date.now())
let timer = null

const clockTime = computed(() => dayjs(now.value).format('HH:mm:ss'))
const clockDate = computed(() => dayjs(now.value).format('YYYY/MM/DD dddd'))

const lastUpdatedText = computed(() => {
  if (!props.lastUpdated) return '--:--:--'
  return dayjs(props.lastUpdated).format('HH:mm:ss')
})

onMounted(() => {
  timer = window.setInterval(() => {
    now.value = Date.now()
  }, 1000)
})

onUnmounted(() => {
  if (timer) {
    window.clearInterval(timer)
    timer = null
  }
})
</script>

<style lang="scss" scoped>
.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 16px 28px;
  flex-wrap: wrap;
  background: linear-gradient(180deg, rgba(10, 30, 70, 0.85) 0%, rgba(10, 30, 70, 0.55) 100%);
  border-bottom: 1px solid var(--panel-border);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

.header-bar__left,
.header-bar__right {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
  flex: 1 1 420px;
}

.header-bar__right {
  justify-content: flex-end;
  flex-wrap: wrap;
}

.header-bar__title-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.header-bar__title {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 4px;
  color: var(--text-primary);
  text-shadow: 0 0 16px rgba(0, 212, 255, 0.45);
  line-height: 1.1;
}

.header-bar__subtitle {
  font-size: 12px;
  letter-spacing: 6px;
  color: var(--accent);
  opacity: 0.7;
  white-space: nowrap;
}

.header-bar__tag {
  margin: 0;
  flex-shrink: 0;
}

.header-bar__center {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex: 0 1 260px;
  min-width: 0;
}

.header-bar__clock {
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 3px;
  line-height: 1;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
  text-shadow: 0 0 18px rgba(0, 212, 255, 0.5);
  white-space: nowrap;
}

.header-bar__date {
  font-size: 13px;
  color: var(--text-secondary);
  letter-spacing: 2px;
  white-space: nowrap;
}

.header-bar__refresh-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-align: right;
  min-width: 0;
}

.header-bar__refresh-label {
  font-size: 11px;
  color: var(--text-tertiary);
  letter-spacing: 1px;
}

.header-bar__refresh-time {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}

.header-bar__refreshing-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success);
  box-shadow: 0 0 8px var(--success);
  animation: header-pulse 1.2s ease-in-out infinite;
}

.header-bar__error {
  width: 100%;
  flex: 0 0 100%;
  margin-top: -4px;
}

@keyframes header-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.6); }
}
</style>


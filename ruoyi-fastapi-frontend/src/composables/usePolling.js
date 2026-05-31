import { ref, watch } from 'vue'
import { useIntervalFn, useDocumentVisibility } from '@vueuse/core'

/**
 * 大屏轮询：
 *   - 标签页隐藏时跳过本轮
 *   - in-flight 锁，防止网络慢时请求重叠
 *   - 失败时保留上次成功数据（不清空），错误暴露给上层
 *   - 标签页隐藏→可见时立即触发一次刷新
 */
export function usePolling(fetchFn, intervalMs = 30000) {
  const lastUpdated = ref(null)
  const isRefreshing = ref(false)
  const error = ref(null)
  const hasSuccess = ref(false)
  const inFlight = ref(false)
  const visibility = useDocumentVisibility()

  async function refresh() {
    if (inFlight.value) return
    inFlight.value = true
    isRefreshing.value = true
    try {
      await fetchFn()
      error.value = null
      hasSuccess.value = true
      lastUpdated.value = Date.now()
    } catch (e) {
      error.value = e
    } finally {
      inFlight.value = false
      isRefreshing.value = false
    }
  }

  const { pause, resume, isActive } = useIntervalFn(
    () => {
      if (visibility.value === 'hidden') return
      refresh()
    },
    intervalMs,
    { immediate: false, immediateCallback: false },
  )

  watch(visibility, (val, prev) => {
    if (prev === 'hidden' && val === 'visible') {
      refresh()
    }
  })

  function start() {
    resume()
    refresh()
  }

  function stop() {
    pause()
  }

  return {
    start,
    stop,
    refresh,
    lastUpdated,
    isRefreshing,
    error,
    hasSuccess,
    isActive,
  }
}


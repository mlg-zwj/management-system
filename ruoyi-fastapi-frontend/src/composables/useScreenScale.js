import { computed } from 'vue'
import { useElementSize } from '@vueuse/core'
import { BASE_WIDTH, BASE_HEIGHT, DARK_TOKENS } from '../views/execution/production-monitor/constants.js'

/**
 * 大屏等比缩放：以 1920×1080 为基准，按父容器实际尺寸缩放并居中填满。
 * 接收 wrapper 元素 ref，用 useElementSize 观察其真实渲染尺寸，
 * 避免直接用 100vw/100vh 导致溢出主布局产生滚动条。
 * 短边溢出部分由 wrapper 的 overflow:hidden 裁掉。
 */
export function useScreenScale(elementRef, { baseW = BASE_WIDTH, baseH = BASE_HEIGHT } = {}) {
  const { width, height } = useElementSize(elementRef)

  const scale = computed(() => {
    const w = width.value || baseW
    const h = height.value || baseH
    return Math.max(w / baseW, h / baseH)
  })

  const wrapperStyle = computed(() => ({
    // 填满父容器的可用区域，不再使用 100vw/100vh
    width: '100%',
    height: 'calc(100vh - var(--header-height, 48px) - 32px)',
    overflow: 'hidden',
    background: DARK_TOKENS.bgScreen,
    position: 'relative',
  }))

  const innerStyle = computed(() => {
    const s = scale.value
    const w = width.value || baseW
    const h = height.value || baseH
    const offsetX = (w - baseW * s) / 2
    const offsetY = (h - baseH * s) / 2
    return {
      width: `${baseW}px`,
      height: `${baseH}px`,
      transformOrigin: 'top left',
      transform: `scale(${s})`,
      position: 'absolute',
      top: `${offsetY}px`,
      left: `${offsetX}px`,
    }
  })

  return { scale, wrapperStyle, innerStyle }
}


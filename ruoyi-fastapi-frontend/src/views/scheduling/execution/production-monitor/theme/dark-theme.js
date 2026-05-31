import { DARK_TOKENS } from '../constants.js'

export const darkChartTheme = {
  textStyle: {
    color: DARK_TOKENS.textSecondary,
    fontSize: 12,
  },
  title: {
    textStyle: {
      color: DARK_TOKENS.textPrimary,
    },
  },
  legend: {
    textStyle: {
      color: DARK_TOKENS.textSecondary,
    },
    inactiveColor: DARK_TOKENS.textTertiary,
  },
  tooltip: {
    backgroundColor: DARK_TOKENS.tooltipBg,
    borderColor: DARK_TOKENS.panelBorder,
    textStyle: {
      color: DARK_TOKENS.textPrimary,
    },
  },
}

export const darkAxisTheme = {
  axisLine: {
    lineStyle: {
      color: DARK_TOKENS.panelBorder,
    },
  },
  axisLabel: {
    color: DARK_TOKENS.textSecondary,
    fontSize: 11,
  },
  axisTick: {
    show: false,
  },
  splitLine: {
    lineStyle: {
      color: DARK_TOKENS.gridLine,
      type: 'dashed',
    },
  },
}

/**
 * 把暗色 option 片段深度合并到调用方的 option 上。
 * 合并策略：通过 setOption(option, { notMerge: false }) 让 ECharts 自行 deep-merge。
 * 这里只负责把暗色默认与调用方传入的 option 做一次浅合并。
 */
export function withDarkTheme(option = {}) {
  return {
    ...darkChartTheme,
    ...option,
    xAxis: mergeAxis(option.xAxis),
    yAxis: mergeAxis(option.yAxis),
  }
}

function mergeAxis(axis) {
  if (!axis) return axis
  if (Array.isArray(axis)) {
    return axis.map((item) => ({ ...darkAxisTheme, ...item }))
  }
  return { ...darkAxisTheme, ...axis }
}

export { DARK_TOKENS }


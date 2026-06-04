import { formatBackendDateTime } from '@/utils/backendDateTime'

const MAX_VISIBLE_CANDIDATES = 4

const PREPLAN_DIFF_TYPE_LABELS = {
  added: '新增',
  removed: '移除',
  moved: '移动',
  resource_changed: '资源变更',
  delay_changed: '延期变化',
}

const PREPLAN_IMPACT_LEVEL_LABELS = {
  high: '高',
  medium: '中',
  low: '低',
}

const PREPLAN_SUGGESTION_TARGET_TYPE_LABELS = {
  operation: '工序',
  part: '零件',
}

function getVisibleMachineCandidates(candidates) {
  return (candidates || []).slice(0, MAX_VISIBLE_CANDIDATES)
}

function getHiddenMachineCandidateNames(candidates) {
  return (candidates || [])
    .slice(MAX_VISIBLE_CANDIDATES)
    .map((item) => item?.machine)
    .filter((item) => String(item || '').trim())
}

function getVisibleCandidateResources(candidates) {
  return (candidates || []).slice(0, MAX_VISIBLE_CANDIDATES)
}

function getHiddenCandidateResources(candidates) {
  return (candidates || [])
    .slice(MAX_VISIBLE_CANDIDATES)
    .filter((item) => String(item || '').trim())
}

function formatHours(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number) || number <= 0) {
    return '-'
  }
  return `${number.toFixed(1)}h`
}

function formatPreplanDiffType(value) {
  const normalized = String(value || '').trim().toLowerCase()
  return PREPLAN_DIFF_TYPE_LABELS[normalized] || value || '-'
}

function formatPreplanImpactLevel(value) {
  const normalized = String(value || '').trim().toLowerCase()
  return PREPLAN_IMPACT_LEVEL_LABELS[normalized] || value || '-'
}

function diffTypeTagColor(value) {
  const normalized = String(value || '').trim().toLowerCase()
  if (normalized === 'added') return 'green'
  if (normalized === 'removed') return 'red'
  if (normalized === 'moved') return 'blue'
  if (normalized === 'resource_changed') return 'gold'
  if (normalized === 'delay_changed') return 'volcano'
  return 'default'
}

function formatRiskLevelLabel(value) {
  const normalized = String(value || '').trim().toLowerCase()
  return PREPLAN_IMPACT_LEVEL_LABELS[normalized] || value || '-'
}

function formatSuggestionTargetType(value) {
  const normalized = String(value || '').trim().toLowerCase()
  return PREPLAN_SUGGESTION_TARGET_TYPE_LABELS[normalized] || value || '-'
}

function formatDelay(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number) || number <= 0) {
    return '0h'
  }
  return `${number.toFixed(1)}h`
}

function formatPreplanDiffShortTime(value) {
  const text = String(value || '').trim()
  if (!text) {
    return ''
  }

  const date = new Date(text)
  if (Number.isNaN(date.getTime())) {
    return text
  }

  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date).replace(/\//g, '-')
}

function formatPreplanWindow(startdate, enddate) {
  const startText = formatPreplanDiffShortTime(startdate)
  const endText = formatPreplanDiffShortTime(enddate)
  if (startText && endText) {
    return `${startText} ~ ${endText}`
  }
  return startText || endText || '-'
}

function formatInternalSlotLabel(value) {
  return value ? '有空档' : '无空档'
}

function formatSuggestedOutsourceText(record) {
  if (record.has_internal_slot_in_target_window) {
    return '-'
  }
  if (!record.suggest_outsource) {
    return '-'
  }
  const level = record.outsource_level || 'operation'
  const delayText = formatDelay(record.recommended_delay_hours)
  return `${level} / 目标时间段内内部兼容设备无空档；内部最优设备后仍延期 ${delayText}，建议评估委外`
}

function formatPreplanDiffHoursCompact(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) {
    return ''
  }
  return `${number.toFixed(1)}h`
}

function formatPreplanDiffWindow(startdate, enddate) {
  const startText = formatPreplanDiffShortTime(startdate)
  const endText = formatPreplanDiffShortTime(enddate)
  if (startText && endText) {
    return `${startText} ~ ${endText}`
  }
  return startText || endText || ''
}

function formatPreplanDiffState(record, side) {
  const snapshot = side === 'before' ? (record.before_value || {}) : (record.after_value || {})
  const diffType = String(record.diff_type || '').trim().toLowerCase()
  const values = []

  if (snapshot.resource) {
    values.push(`机台 ${snapshot.resource}`)
  }

  const windowText = formatPreplanDiffWindow(snapshot.startdate, snapshot.enddate)
  if (windowText) {
    values.push(windowText)
  }

  if (snapshot.delay_hours !== undefined && snapshot.delay_hours !== null && diffType === 'delay_changed') {
    values.push(`延期 ${formatPreplanDiffHoursCompact(snapshot.delay_hours)}`)
  }

  if (!values.length) {
    if (diffType === 'added' && side === 'before') return '原来未排'
    if (diffType === 'removed' && side === 'after') return '本次未排出'
    return '-'
  }

  return values.join(' / ')
}

function formatPreplanDiffSummary(record) {
  const diffType = String(record.diff_type || '').trim().toLowerCase()
  const beforeValue = record.before_value || {}
  const afterValue = record.after_value || {}

  if (diffType === 'added') {
    return afterValue.resource
      ? `正式没排，这次排到 ${afterValue.resource}`
      : '正式没排，这次排上了'
  }

  if (diffType === 'removed') {
    return '正式有排程，这次没排出来'
  }

  if (diffType === 'moved') {
    const beforeWindow = formatPreplanDiffWindow(beforeValue.startdate, beforeValue.enddate)
    const afterWindow = formatPreplanDiffWindow(afterValue.startdate, afterValue.enddate)
    if (beforeWindow && afterWindow) {
      return `时间从 ${beforeWindow} 调整到 ${afterWindow}`
    }
    return '排程时间发生调整'
  }

  if (diffType === 'resource_changed') {
    if (beforeValue.resource && afterValue.resource) {
      return `机台从 ${beforeValue.resource} 改到 ${afterValue.resource}`
    }
    if (afterValue.resource) {
      return `改为机台 ${afterValue.resource}`
    }
    return '机台分配发生变化'
  }

  if (diffType === 'delay_changed') {
    if (beforeValue.delay_hours !== undefined && afterValue.delay_hours !== undefined) {
      return `延期从 ${formatPreplanDiffHoursCompact(beforeValue.delay_hours)} 变成 ${formatPreplanDiffHoursCompact(afterValue.delay_hours)}`
    }
    return '延期结果发生变化'
  }

  return '-'
}

function formatShanghaiDateTime(value) {
  return formatBackendDateTime(value, { withSeconds: true })
}

function riskTagColor(level) {
  if (level === 'high') return 'red'
  if (level === 'medium') return 'orange'
  if (level === 'low') return 'green'
  return 'default'
}

function getSchedulingStatusText(status) {
  const map = {
    pending: '待排产',
    partial: '部分已排产',
    scheduled: '已排未开工',
    running: '执行中',
    paused: '暂停中',
    sendback: '已派回',
    completed: '已完成',
    canceled: '已取消',
  }
  return map[status] || status || '-'
}

export function useSmartSchedulingPresentation() {
  return {
    diffTypeTagColor,
    formatDelay,
    formatHours,
    formatInternalSlotLabel,
    formatPreplanDiffState,
    formatPreplanDiffSummary,
    formatPreplanDiffType,
    formatPreplanImpactLevel,
    formatPreplanWindow,
    formatRiskLevelLabel,
    formatShanghaiDateTime,
    formatSuggestedOutsourceText,
    formatSuggestionTargetType,
    getHiddenCandidateResources,
    getHiddenMachineCandidateNames,
    getSchedulingStatusText,
    getVisibleCandidateResources,
    getVisibleMachineCandidates,
    riskTagColor,
  }
}


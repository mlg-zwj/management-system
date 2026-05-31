const EXCEPTIONAL_PART_STATUSES = new Set(['pending', 'partial', 'delayed'])

const PART_STATUS_PRIORITY = {
  pending: 0,
  partial: 1,
  sendback: 2,
  delayed: 3,
  scheduled: 4,
  running: 5,
  paused: 6,
  completed: 7,
  canceled: 8,
}

function normalizedStatusPriority(part) {
  const status = String(part?.scheduling_status || '').trim().toLowerCase()
  return PART_STATUS_PRIORITY[status] ?? 99
}

function normalizedUnscheduledCount(part) {
  const value = Number(part?.unscheduled_count || 0)
  return Number.isFinite(value) ? value : 0
}

function shouldSurfacePartException(part) {
  const status = String(part?.scheduling_status || '').trim().toLowerCase()
  if (normalizedUnscheduledCount(part) > 0) return true
  return EXCEPTIONAL_PART_STATUSES.has(status)
}

export function pickOrderSchedulingPreferredPart(parts, explicitPart = '') {
  const normalizedExplicitPart = String(explicitPart || '').trim()
  if (normalizedExplicitPart && parts.some((part) => part?.name === normalizedExplicitPart)) {
    return normalizedExplicitPart
  }
  const ordered = [...(parts || [])].sort((left, right) => {
    const unscheduledDiff = normalizedUnscheduledCount(right) - normalizedUnscheduledCount(left)
    if (unscheduledDiff !== 0) return unscheduledDiff
    const priorityDiff = normalizedStatusPriority(left) - normalizedStatusPriority(right)
    if (priorityDiff !== 0) return priorityDiff
    return String(left?.name || '').localeCompare(String(right?.name || ''))
  })
  return String(ordered[0]?.name || '').trim()
}

export function findOrderSchedulingPartByName(parts, partName = '') {
  const normalizedPartName = String(partName || '').trim()
  if (!normalizedPartName) return null
  return (parts || []).find((part) => String(part?.name || '').trim() === normalizedPartName) || null
}

export function summarizeOrderSchedulingPartExceptions(parts, selectedPartName = '') {
  const normalizedSelectedPartName = String(selectedPartName || '').trim()
  return (parts || [])
    .filter((part) => String(part?.name || '').trim() !== normalizedSelectedPartName)
    .filter((part) => shouldSurfacePartException(part))
    .sort((left, right) => {
      const unscheduledDiff = normalizedUnscheduledCount(right) - normalizedUnscheduledCount(left)
      if (unscheduledDiff !== 0) return unscheduledDiff
      const priorityDiff = normalizedStatusPriority(left) - normalizedStatusPriority(right)
      if (priorityDiff !== 0) return priorityDiff
      return String(left?.name || '').localeCompare(String(right?.name || ''))
    })
    .map((part) => ({
      name: String(part?.name || '').trim(),
      scheduling_status: String(part?.scheduling_status || '').trim().toLowerCase(),
      unscheduled_count: normalizedUnscheduledCount(part),
    }))
}


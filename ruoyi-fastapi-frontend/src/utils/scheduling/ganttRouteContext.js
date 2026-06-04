import { normalizeQueryValue } from '../../utils/schedulingContext.js'

export function buildGanttPlanSelectionQuery({
  projectCode = '',
  moldCode = '',
  partName = '',
} = {}) {
  return {
    order: null,
    project: normalizeQueryValue(projectCode) || null,
    mold: normalizeQueryValue(moldCode) || null,
    part: normalizeQueryValue(partName) || null,
  }
}

export function resolveGanttBarsRequestParams({
  routeQuery = {},
  moldCode = '',
} = {}) {
  const normalizedMoldCode = normalizeQueryValue(moldCode)
  const normalizedProjectCode = normalizeQueryValue(routeQuery?.project)
  const normalizedOrderName = normalizeQueryValue(routeQuery?.order)

  return {
    mold: normalizedMoldCode || undefined,
    project: normalizedProjectCode || undefined,
    order: normalizedMoldCode ? undefined : normalizedOrderName || undefined,
  }
}

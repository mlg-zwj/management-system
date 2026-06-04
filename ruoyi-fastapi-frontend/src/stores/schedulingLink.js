import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchSchedulingLinkState } from '@/api/scheduling/schedulingLink'

function normalizeString(value) {
  return String(value || '').trim()
}

function normalizeArray(values) {
  if (!Array.isArray(values)) return []
  return values.map((item) => normalizeString(item)).filter(Boolean)
}

function normalizeContext(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
  const context = {}
  Object.entries(value).forEach(([key, item]) => {
    const normalized = normalizeString(item)
    if (normalized) {
      context[key] = normalized
    }
  })
  return context
}

function shallowEqualObject(left = {}, right = {}) {
  const leftKeys = Object.keys(left)
  const rightKeys = Object.keys(right)
  if (leftKeys.length !== rightKeys.length) return false
  return leftKeys.every((key) => left[key] === right[key])
}

function shallowEqualArray(left = [], right = []) {
  if (left.length !== right.length) return false
  return left.every((item, index) => item === right[index])
}

export const useSchedulingLinkStore = defineStore('schedulingLink', () => {
  const scheduleVersion = ref('')
  const planVersion = ref('')
  const executionVersion = ref('')
  const lastEventType = ref('')
  const lastScopeType = ref('')
  const lastScopeKey = ref('')
  const dirtyModules = ref([])
  const context = ref({})
  const changedAt = ref('')
  const lastFetchedAt = ref('')

  function applyLinkPayload(payload = {}, { force = false } = {}) {
    if (!payload || typeof payload !== 'object') return false

    const nextScheduleVersion = normalizeString(payload.schedule_version)
    const nextPlanVersion = normalizeString(payload.plan_version)
    const nextExecutionVersion = normalizeString(payload.execution_version)
    const nextEventType = normalizeString(payload.last_event_type)
    const nextScopeType = normalizeString(payload.last_scope_type)
    const nextScopeKey = normalizeString(payload.last_scope_key)
    const nextDirtyModules = normalizeArray(payload.dirty_modules)
    const nextContext = normalizeContext(payload.context)
    const nextChangedAt = normalizeString(payload.changed_at)

    const versionChanged = Boolean(nextScheduleVersion) && nextScheduleVersion !== scheduleVersion.value
    const eventChanged = (
      nextEventType !== lastEventType.value
      || nextScopeType !== lastScopeType.value
      || nextScopeKey !== lastScopeKey.value
    )
    const dirtyChanged = !shallowEqualArray(nextDirtyModules, dirtyModules.value)
    const contextChanged = !shallowEqualObject(nextContext, context.value)
    const changedAtChanged = nextChangedAt !== changedAt.value

    if (nextScheduleVersion) scheduleVersion.value = nextScheduleVersion
    if (nextPlanVersion) planVersion.value = nextPlanVersion
    if (nextExecutionVersion) executionVersion.value = nextExecutionVersion
    if (nextEventType || force) lastEventType.value = nextEventType
    if (nextScopeType || force) lastScopeType.value = nextScopeType
    if (nextScopeKey || force) lastScopeKey.value = nextScopeKey
    if (nextDirtyModules.length || force) dirtyModules.value = nextDirtyModules
    if (Object.keys(nextContext).length || force) context.value = nextContext
    if (nextChangedAt || force) changedAt.value = nextChangedAt
    lastFetchedAt.value = new Date().toISOString()

    return force || versionChanged || eventChanged || dirtyChanged || contextChanged || changedAtChanged
  }

  async function fetchLinkState({ silent = true } = {}) {
    try {
      const { data } = await fetchSchedulingLinkState()
      applyLinkPayload(data)
      return data
    } catch (error) {
      if (!silent) throw error
      return null
    }
  }

  function ingestLinkPayload(payload = {}) {
    return applyLinkPayload(payload, { force: false })
  }

  function isModuleDirty(moduleName) {
    const normalizedModule = normalizeString(moduleName)
    if (!normalizedModule) return true
    if (!dirtyModules.value.length) return true
    return dirtyModules.value.includes(normalizedModule)
  }

  return {
    scheduleVersion,
    planVersion,
    executionVersion,
    lastEventType,
    lastScopeType,
    lastScopeKey,
    dirtyModules,
    context,
    changedAt,
    lastFetchedAt,
    fetchLinkState,
    ingestLinkPayload,
    isModuleDirty,
  }
})


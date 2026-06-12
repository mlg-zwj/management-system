import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { message } from 'ant-design-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  fetchOrderSchedulingOperations,
  fetchOrderSchedulingOrders,
  fetchOrderSchedulingParts,
} from '@/api/scheduling/orderScheduling'
import {
  discardPreplan,
  fetchPreplanResult,
  fetchPreplanSessions,
  previewPreplan,
  recalcPreplan,
  recommendPreplanMode,
} from '@/api/scheduling/preplan'
import { buildContextRoute, normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { useSmartSchedulingColumns } from '@/composables/planning/useSmartSchedulingColumns'
import { useSmartSchedulingPresentation } from '@/composables/planning/useSmartSchedulingPresentation'

const ALL_ORDERS_VALUE = '__all__'

export function useSmartSchedulingWorkspace() {
  const route = useRoute()
  const router = useRouter()

  const orders = ref([])
  const parts = ref([])
  const operations = ref([])

  const selectedOrder = ref(undefined)
  const selectedPart = ref(undefined)

  const materialStatus = ref('unknown')
  const materialEta = ref(undefined)
  const materialArrivalAt = ref(undefined)
  const scheduleStart = ref(undefined)
  const scheduleMode = ref('backward')

  const respectLockedOperations = ref(true)
  const respectNowBoundary = ref(true)
  const enableOutsourceSuggestion = ref(true)

  const previewLoading = ref(false)
  const recalcLoading = ref(false)
  const recommendLoading = ref(false)
  const discardLoading = ref(false)
  const historyLoading = ref(false)

  const recommendation = ref(null)
  const currentSessionId = ref(null)
  const currentSession = ref(null)
  const previewSummary = ref('')
  const riskSummary = ref(null)
  const diffSummary = ref({ details: [] })
  const manHours = ref([])
  const machineAssignments = ref([])
  const tasks = ref([])
  const outsourceSuggestions = ref([])
  const sessionHistory = ref([])
  const historyStatusFilter = ref('active')
  const hydratingPreview = ref(false)

  const materialStatusOptions = [
    { value: 'unknown', label: '未确认' },
    { value: 'pending', label: '待到料' },
    { value: 'partial', label: '部分到料' },
    { value: 'arrived', label: '已到料' },
    { value: 'delayed', label: '延期' },
  ]

  function syncArrivedMaterialMode(status = materialStatus.value) {
    if (status === 'arrived' && scheduleMode.value !== 'forward') {
      scheduleMode.value = 'forward'
    }
    if (status === 'arrived') {
      scheduleStart.value = undefined
    }
  }

  const historyStatusOptions = [
    { value: 'active', label: '未废弃' },
    { value: 'all', label: '全部会话' },
    { value: 'draft', label: '草案' },
    { value: 'reviewed', label: '已评审' },
    { value: 'discarded', label: '已废弃' },
  ]

  const selectedOrderRecord = computed(
    () => orders.value.find((item) => item.name === selectedOrder.value) || null
  )
  const isAllOrdersSelected = computed(() => selectedOrder.value === ALL_ORDERS_VALUE)

  const orderOptions = computed(() => [
    { value: ALL_ORDERS_VALUE, label: '全选所有工单' },
    ...orders.value.map((item) => ({
      value: item.name,
      label: `${item.name}${item.mold_code ? ` / ${item.mold_code}` : ''}`,
    })),
  ])

  const partOptions = computed(() =>
    parts.value.map((item) => ({
      value: item.name,
      label: item.description && item.description !== item.name
        ? `${item.name} / ${item.description}`
        : item.name,
    }))
  )

  const selectedScopeType = computed(() => (selectedPart.value ? 'part' : selectedOrder.value && !isAllOrdersSelected.value ? 'order' : ''))
  const currentScopeType = computed(() => currentSession.value?.scope_type || selectedScopeType.value)
  const isOrderScope = computed(() => currentScopeType.value === 'order')
  const currentScopeDisplayName = computed(() => {
    if (currentScopeType.value === 'order') {
      return '工单级'
    }
    return selectedPart.value || currentSession.value?.part_name || '-'
  })

  const scheduleModeDescription = computed(() =>
    scheduleMode.value === 'backward'
      ? '从交期向前推导最晚到料时间、最晚开工时间，更适合新工单催料场景。'
      : '从当前时间或到料时间向后重算预计完工时间，更适合物料延期后的交付判断。'
  )

  const previewReady = computed(() => Boolean(currentSessionId.value))
  const workerWarningSummary = computed(() => (
    riskSummary.value?.worker_warning_summary ||
    currentSession.value?.summary?.worker_warning_summary ||
    {
      resource_idle_violations: [],
      worker_conflicts: [],
      warning_count: 0,
    }
  ))
  const backwardLatestMaterialTime = computed(() =>
    riskSummary.value?.latest_material_time ||
    riskSummary.value?.recommendation?.latest_material_time ||
    recommendation.value?.latest_material_time ||
    null
  )
  const backwardLatestStartTime = computed(() =>
    riskSummary.value?.latest_start_time ||
    riskSummary.value?.recommendation?.latest_start_time ||
    recommendation.value?.latest_start_time ||
    null
  )
  const summaryStartTime = computed(() =>
    currentSession.value?.schedule_mode === 'backward'
      ? backwardLatestStartTime.value
      : riskSummary.value?.earliest_start_time || null
  )
  const currentSessionBackwardStart = computed(() => {
    const task = tasks.value.find((item) => item.latest_start_time)
    return formatShanghaiDateTime(task?.latest_start_time || backwardLatestStartTime.value)
  })
  const recommendationModeLabel = computed(() => {
    if (!recommendation.value?.recommended_mode) return '-'
    return recommendation.value.recommended_mode === 'forward' ? '建议正排' : '建议倒排'
  })
  const currentSessionRecommendationLabel = computed(() => {
    const mode = currentSession.value?.summary?.recommendation?.recommended_mode || riskSummary.value?.recommendation?.recommended_mode
    if (!mode) return '-'
    return mode === 'forward' ? '该会话建议正排' : '该会话建议倒排'
  })
  const topCandidateCoverageEntries = computed(() =>
    (machineAssignments.value || [])
      .map((item) => {
        const operation = String(item.operation || '').trim()
        const partName = String(item.part_name || '').trim()
        const label = isOrderScope.value && partName ? `${partName} / ${operation}` : operation
        const candidateCount = Array.isArray(item.candidates) ? item.candidates.length : 0
        return {
          operation_key: item.operation_key || operation,
          label: label || '-',
          count: candidateCount,
          value: candidateCount > 0 ? `${candidateCount} 台候选` : '无候选',
        }
      })
      .sort((left, right) => right.count - left.count || left.label.localeCompare(right.label, 'zh-Hans-CN'))
      .slice(0, 5)
  )

  const {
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
  } = useSmartSchedulingPresentation()

  const {
    legacyManHourColumns,
    legacyMachineColumns,
    legacyTaskColumns,
    diffColumns,
    legacyHistoryColumns,
    manHourColumns,
    machineColumns,
    taskColumns,
    historyColumns,
    suggestionColumns,
  } = useSmartSchedulingColumns({
    currentSession,
    isOrderScope,
    formatPreplanDiffType,
    formatPreplanImpactLevel,
  })

  function resetPreview() {
    currentSessionId.value = null
    currentSession.value = null
    previewSummary.value = ''
    riskSummary.value = null
    diffSummary.value = { details: [] }
    manHours.value = []
    machineAssignments.value = []
    tasks.value = []
    outsourceSuggestions.value = []
  }

  async function applyPreviewResponse(data, { syncRoute = true } = {}) {
    hydratingPreview.value = true
    try {
      currentSessionId.value = data.session_id || null
      currentSession.value = data.session || null
      previewSummary.value = data.summary || ''
      riskSummary.value = data.risk_summary || null
      recommendation.value = data.recommendation || data.risk_summary?.recommendation || recommendation.value
      diffSummary.value = data.diff_summary || { details: [] }
      manHours.value = data.man_hours || []
      machineAssignments.value = data.machine_assignments || []
      tasks.value = data.tasks || []
      outsourceSuggestions.value = data.outsource_suggestions || []
      if (currentSession.value?.schedule_mode) {
        scheduleMode.value = currentSession.value.schedule_mode
      }
      if (currentSession.value?.schedule_start) {
        scheduleStart.value = currentSession.value.schedule_start
      }
      if (currentSession.value?.material_status) {
        materialStatus.value = currentSession.value.material_status
      }
      materialEta.value = currentSession.value?.material_eta || undefined
      materialArrivalAt.value = currentSession.value?.material_arrival_at || undefined
      if (syncRoute) {
        await replaceRouteQuery(router, route, {
          preplan_session: currentSessionId.value || null,
        })
      }
      await nextTick()
    } finally {
      hydratingPreview.value = false
    }
  }

  function buildPreplanScopeParams() {
    return {
      scope_type: selectedPart.value ? 'part' : 'order',
      part: selectedPart.value || null,
    }
  }

  async function fetchSessionHistory() {
    if (!selectedOrder.value || isAllOrdersSelected.value) {
      sessionHistory.value = []
      return
    }

    historyLoading.value = true
    try {
      const res = await fetchPreplanSessions({
        order: selectedOrder.value,
        ...buildPreplanScopeParams(),
        status: historyStatusFilter.value,
        limit: 12,
      })
      sessionHistory.value = res.data.sessions || []
    } catch (error) {
      sessionHistory.value = []
      message.error(`加载历史预案失败：${error.response?.data?.error || error.message}`)
    } finally {
      historyLoading.value = false
    }
  }

  async function loadSession(sessionId, { silent = false, syncRoute = true } = {}) {
    if (!sessionId) {
      return
    }

    historyLoading.value = true
    try {
      const res = await fetchPreplanResult(sessionId)
      await applyPreviewResponse({
        session_id: sessionId,
        session: res.data.session,
        summary: res.data.risk_summary?.core_message || '',
        risk_summary: res.data.risk_summary,
        diff_summary: res.data.diff_summary,
        man_hours: res.data.man_hours,
        machine_assignments: res.data.machine_assignments,
        tasks: res.data.tasks,
        outsource_suggestions: res.data.outsource_suggestions,
      }, { syncRoute })
      if (!silent) {
        message.success('历史预案已加载')
      }
    } catch (error) {
      message.error(`加载历史预案失败：${error.response?.data?.error || error.message}`)
    } finally {
      historyLoading.value = false
    }
  }

  async function restorePreviewFromRoute() {
    const routeSessionId = normalizeQueryValue(route.query.preplan_session)
    if (!routeSessionId) {
      return
    }
    if (String(currentSessionId.value || '') === String(routeSessionId)) {
      return
    }
    await loadSession(routeSessionId, { silent: true, syncRoute: false })
  }

  function openGanttWithSession(sessionRecord = null) {
    const targetSession =
      sessionRecord ||
      currentSession.value ||
      sessionHistory.value.find((item) => item.session_id === currentSessionId.value) ||
      null

    const sessionId = targetSession?.session_id || currentSessionId.value
    if (!sessionId) {
      message.warning('请先生成或加载预排产结果')
      return
    }

    const orderRecord = selectedOrderRecord.value
    const targetOrder = targetSession?.order_name || selectedOrder.value || orderRecord?.name || null
    const targetMold = targetSession?.mold_code || orderRecord?.mold_code || null
    const targetProject = orderRecord?.project_code || null
    const targetPart = targetSession?.scope_type === 'part'
      ? targetSession?.part_name || selectedPart.value || null
      : selectedPart.value || null

    router.push(
      buildContextRoute(route, '/scheduling/planning/gantt', {
        order: targetOrder,
        project: targetProject,
        mold: targetMold,
        part: targetPart,
        preplan_session: sessionId,
      })
    )
  }

  async function fetchOrders() {
    try {
      const res = await fetchOrderSchedulingOrders()
      orders.value = res.data.orders || []
    } catch (error) {
      orders.value = []
      message.error(`加载订单失败：${error.response?.data?.error || error.message}`)
    }
  }

  async function fetchParts(orderName) {
    if (!orderName) {
      parts.value = []
      return
    }

    try {
      const res = await fetchOrderSchedulingParts(orderName)
      parts.value = res.data.parts || []
    } catch (error) {
      parts.value = []
      message.error(`加载零件失败：${error.response?.data?.error || error.message}`)
    }
  }

  async function fetchOperations(partName) {
    if (!partName) {
      operations.value = []
      return
    }

    try {
      const res = await fetchOrderSchedulingOperations(partName, selectedOrder.value)
      operations.value = res.data.operations || []
    } catch (error) {
      operations.value = []
      message.error(`加载工序失败：${error.response?.data?.error || error.message}`)
    }
  }

  async function syncRouteContext() {
    const orderRecord = selectedOrderRecord.value
    await replaceRouteQuery(router, route, {
      order: isAllOrdersSelected.value ? null : selectedOrder.value || null,
      project: orderRecord?.project_code || null,
      mold: orderRecord?.mold_code || null,
      part: selectedPart.value || null,
      preplan_session: currentSessionId.value || null,
    })
  }

  async function setSelectedOrder(value, { syncRoute = true } = {}) {
    selectedOrder.value = value || undefined
    selectedPart.value = undefined
    parts.value = []
    operations.value = []
    sessionHistory.value = []
    resetPreview()

    if (selectedOrder.value && !isAllOrdersSelected.value) {
      await fetchParts(selectedOrder.value)
    }

    if (syncRoute) {
      await syncRouteContext()
    }
  }

  async function setSelectedPart(value, { syncRoute = true } = {}) {
    selectedPart.value = value || undefined
    resetPreview()
    await fetchOperations(selectedPart.value)

    if (syncRoute) {
      await syncRouteContext()
    }
  }

  async function handleOrderChange(value) {
    await setSelectedOrder(value || undefined)
  }

  async function handlePartChange(value) {
    await setSelectedPart(value || undefined)
  }

  async function applyRouteContext() {
    const explicitOrder = normalizeQueryValue(route.query.order)
    const projectCode = normalizeQueryValue(route.query.project)
    const moldCode = normalizeQueryValue(route.query.mold)
    const partName = normalizeQueryValue(route.query.part)

    const targetOrder =
      (explicitOrder && orders.value.find((item) => item.name === explicitOrder)) ||
      (moldCode && orders.value.find((item) => item.mold_code === moldCode)) ||
      (projectCode && orders.value.find((item) => item.project_code === projectCode)) ||
      null

    if (!targetOrder) {
      return
    }

    if (selectedOrder.value !== targetOrder.name) {
      await setSelectedOrder(targetOrder.name, { syncRoute: false })
    } else if (!parts.value.length) {
      await fetchParts(targetOrder.name)
    }

    if (partName && parts.value.some((item) => item.name === partName)) {
      if (selectedPart.value !== partName) {
        await setSelectedPart(partName, { syncRoute: false })
      } else if (!operations.value.length) {
        await fetchOperations(partName)
      }
    }
  }

  async function fetchRecommendation({ autoRecalc = false } = {}) {
    if (!selectedOrder.value || isAllOrdersSelected.value) {
      recommendation.value = null
      return
    }

    recommendLoading.value = true
    try {
      const res = await recommendPreplanMode({
        order: selectedOrder.value,
        ...buildPreplanScopeParams(),
        material_status: materialStatus.value,
        material_eta: materialEta.value || null,
        material_arrival_at: materialArrivalAt.value || null,
      })
      recommendation.value = res.data || null
      if (recommendation.value?.recommended_mode && !currentSessionId.value) {
        scheduleMode.value = recommendation.value.recommended_mode
      }
      if (autoRecalc && currentSessionId.value && !hydratingPreview.value) {
        await recalcPreview()
      }
    } catch (error) {
      recommendation.value = null
      message.error(`获取模式建议失败：${error.response?.data?.error || error.message}`)
    } finally {
      recommendLoading.value = false
    }
  }

  async function generatePreview() {
    if (!selectedOrder.value) {
      message.warning('请先选择订单')
      return
    }

    syncArrivedMaterialMode()
    previewLoading.value = true
    try {
      if (isAllOrdersSelected.value) {
        await generateAllPreviews()
        return
      }
      const res = await previewPreplan({
        order: selectedOrder.value,
        ...buildPreplanScopeParams(),
        schedule_mode: scheduleMode.value,
        material_status: materialStatus.value,
        material_eta: materialEta.value || null,
        material_arrival_at: materialArrivalAt.value || null,
        schedule_start: scheduleStart.value || null,
        solver_mode: 'enhanced',
        enable_outsource_suggestion: enableOutsourceSuggestion.value,
        respect_locked_operations: respectLockedOperations.value,
        respect_now_boundary: respectNowBoundary.value,
      })
      const data = res.data || {}
      const nextSessionId = data.session_id || data.session?.session_id || null
      await applyPreviewResponse(data)
      await fetchSessionHistory()
      if (nextSessionId) {
        await loadSession(nextSessionId, { silent: true })
      }
      message.success('预排方案已生成')
    } catch (error) {
      message.error(`生成预案失败：${error.response?.data?.error || error.message}`)
    } finally {
      previewLoading.value = false
    }
  }

  async function generateAllPreviews() {
    const schedulableOrders = orders.value
      .map((item) => item?.name)
      .filter(Boolean)

    if (!schedulableOrders.length) {
      message.warning('暂无可预排产工单')
      return
    }

    let successCount = 0
    const failures = []
    let lastSessionId = null

    for (const orderName of schedulableOrders) {
      try {
        const res = await previewPreplan({
          order: orderName,
          scope_type: 'order',
          part: null,
          schedule_mode: scheduleMode.value,
          material_status: materialStatus.value,
          material_eta: materialEta.value || null,
          material_arrival_at: materialArrivalAt.value || null,
          schedule_start: scheduleStart.value || null,
          solver_mode: 'enhanced',
          enable_outsource_suggestion: enableOutsourceSuggestion.value,
          respect_locked_operations: respectLockedOperations.value,
          respect_now_boundary: respectNowBoundary.value,
        })
        const data = res.data || {}
        successCount += 1
        lastSessionId = data.session_id || data.session?.session_id || lastSessionId
      } catch (error) {
        failures.push({
          order: orderName,
          error: error.response?.data?.error || error.message,
        })
      }
    }

    if (lastSessionId) {
      await loadSession(lastSessionId, { silent: true, syncRoute: false })
    } else {
      resetPreview()
    }

    if (failures.length) {
      message.warning(`全部工单预排完成：成功 ${successCount} 个，失败 ${failures.length} 个`)
    } else {
      message.success(`全部工单预排方案已生成，共 ${successCount} 个工单`)
    }
  }

  async function recalcPreview() {
    if (!currentSessionId.value) {
      message.warning('请先生成一版预案')
      return
    }

    syncArrivedMaterialMode()
    recalcLoading.value = true
    try {
      const res = await recalcPreplan({
        session_id: currentSessionId.value,
        schedule_mode: scheduleMode.value,
        material_status: materialStatus.value,
        material_eta: materialEta.value || null,
        material_arrival_at: materialArrivalAt.value || null,
        schedule_start: scheduleStart.value || null,
        solver_mode: 'enhanced',
        enable_outsource_suggestion: enableOutsourceSuggestion.value,
        respect_locked_operations: respectLockedOperations.value,
        respect_now_boundary: respectNowBoundary.value,
      })
      const data = res.data || {}
      const nextSessionId = data.session_id || data.session?.session_id || null
      await applyPreviewResponse(data)
      await fetchSessionHistory()
      if (nextSessionId) {
        await loadSession(nextSessionId, { silent: true })
      }
      message.success('预排方案已重新试排')
    } catch (error) {
      message.error(`重新试排失败：${error.response?.data?.error || error.message}`)
    } finally {
      recalcLoading.value = false
    }
  }

  async function discardPreview() {
    if (!currentSessionId.value) {
      return
    }

    discardLoading.value = true
    try {
      await discardPreplan({
        session_id: currentSessionId.value,
      })
      resetPreview()
      await syncRouteContext()
      await fetchSessionHistory()
      message.success('预排草案已废弃')
    } catch (error) {
      message.error(`废弃预案失败：${error.response?.data?.error || error.message}`)
    } finally {
      discardLoading.value = false
    }
  }

  function diffRowKey(record, index) {
    return `${record.operation_key || record.operation_id || 'diff'}-${record.diff_type || index}`
  }

  function suggestionRowKey(record, index) {
    return `${record.target_type || 'suggest'}-${record.target_code || index}`
  }

  function historyRowKey(record, index) {
    return `${record.session_id || 'session'}-${index}`
  }

  onMounted(async () => {
    await fetchOrders()
    await applyRouteContext()
    await fetchSessionHistory()
    await restorePreviewFromRoute()
    if (!currentSessionId.value) {
      await fetchRecommendation()
    }
  })

  watch(
    () => [route.query.order, route.query.part, route.query.project, route.query.mold],
    async () => {
      if (!orders.value.length) {
        await fetchOrders()
      }
      await applyRouteContext()
      await restorePreviewFromRoute()
    }
  )

  watch(
    () => [selectedOrder.value, selectedPart.value, materialStatus.value, materialEta.value, materialArrivalAt.value],
    async ([orderName, , status]) => {
      if (hydratingPreview.value) {
        return
      }
      syncArrivedMaterialMode(status)
      if (!orderName) {
        recommendation.value = null
        sessionHistory.value = []
        return
      }
      if (orderName === ALL_ORDERS_VALUE) {
        recommendation.value = null
        sessionHistory.value = []
        return
      }
      await fetchRecommendation({ autoRecalc: true })
      await fetchSessionHistory()
    }
  )

  watch(scheduleMode, () => {
    syncArrivedMaterialMode()
  })

  return {
    applyPreviewResponse,
    applyRouteContext,
    backwardLatestMaterialTime,
    backwardLatestStartTime,
    buildPreplanScopeParams,
    currentScopeDisplayName,
    currentScopeType,
    currentSession,
    currentSessionBackwardStart,
    currentSessionId,
    currentSessionRecommendationLabel,
    diffColumns,
    diffRowKey,
    diffSummary,
    diffTypeTagColor,
    discardLoading,
    discardPreview,
    enableOutsourceSuggestion,
    fetchOperations,
    fetchOrders,
    fetchParts,
    fetchRecommendation,
    fetchSessionHistory,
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
    generatePreview,
    getHiddenCandidateResources,
    getHiddenMachineCandidateNames,
    getSchedulingStatusText,
    getVisibleCandidateResources,
    getVisibleMachineCandidates,
    handleOrderChange,
    handlePartChange,
    historyColumns,
    historyLoading,
    historyRowKey,
    historyStatusFilter,
    historyStatusOptions,
    hydratingPreview,
    isOrderScope,
    isAllOrdersSelected,
    loadSession,
    machineAssignments,
    machineColumns,
    manHours,
    manHourColumns,
    materialArrivalAt,
    materialEta,
    materialStatus,
    materialStatusOptions,
    openGanttWithSession,
    operations,
    orderOptions,
    orders,
    outsourceSuggestions,
    partOptions,
    parts,
    previewLoading,
    previewReady,
    previewSummary,
    recalcLoading,
    recalcPreview,
    recommendLoading,
    recommendation,
    recommendationModeLabel,
    resetPreview,
    respectLockedOperations,
    respectNowBoundary,
    restorePreviewFromRoute,
    riskSummary,
    riskTagColor,
    route,
    router,
    scheduleMode,
    scheduleModeDescription,
    scheduleStart,
    selectedOrder,
    selectedOrderRecord,
    selectedPart,
    selectedScopeType,
    sessionHistory,
    setSelectedOrder,
    setSelectedPart,
    suggestionColumns,
    suggestionRowKey,
    summaryStartTime,
    syncArrivedMaterialMode,
    syncRouteContext,
    tasks,
    taskColumns,
    topCandidateCoverageEntries,
    workerWarningSummary,
  }
}


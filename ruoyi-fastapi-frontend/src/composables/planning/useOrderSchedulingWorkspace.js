import { ref, computed, onMounted, watch } from 'vue'
import { message } from 'ant-design-vue'
import { ReloadOutlined, ThunderboltOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  fetchOrderSchedulingOperations,
  fetchOrderSchedulingOrders,
  fetchOrderSchedulingParts,
  runOrderSchedulingAction,
  runOrderSchedulingBatchAction,
} from '@/api/scheduling/orderScheduling'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'
import {
  findOrderSchedulingPartByName,
  pickOrderSchedulingPreferredPart,
  summarizeOrderSchedulingPartExceptions,
} from './orderSchedulingPartSelection'

export function useOrderSchedulingWorkspace() {
  const loading = ref(false)
  const actionLoading = ref('')
  const createEmptySchedulingWarnings = () => ({
    resource_idle_violations: [],
    worker_conflicts: [],
    warning_count: 0,
  })
  const orderSearch = ref('')
  const orderStatus = ref('')
  const route = useRoute()
  const router = useRouter()
  const ALL_PART_CATEGORY = '全选'

  // === 数据 ===
  const orders = ref([])
  const parts = ref([])
  const operations = ref([])
  const machineAssignments = ref([])
  const schedulingSolver = ref(null)
  const schedulingWarnings = ref(createEmptySchedulingWarnings())
  const selectedOrderKeys = ref([])
  const selectedPartKeys = ref([])
  const partCategory = ref(ALL_PART_CATEGORY)
  const expandSameMoldParts = ref(false)
  const autoRunConsumedKey = ref('')
  const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
    moduleName: 'order-scheduling',
    refresh: async () => {
      await refreshCurrentSelection()
    },
  })

  // === 订单列 ===
  const orderCols = [
    { title: '订单号', dataIndex: 'gongdan_id', key: 'gongdan_id', width: 120 },
    { title: '项目号', dataIndex: 'project_code', key: 'project_code', width: 100 },
    { title: '模具号', dataIndex: 'mold_code', key: 'mold_code', width: 110 },
    { title: '优先级', key: 'priority', width: 70, align: 'center' },
    { title: '计划完成时间', dataIndex: 'due', key: 'due', width: 190 },
    { title: '状态', key: 'status', width: 90 },
  ]

  // === 工件列 ===
  orderCols.splice(5, 0, { title: '钢料', dataIndex: 'steel_material', key: 'steel_material', width: 120 })

  const partCols = [
    { title: '零件号', dataIndex: 'name', key: 'name', width: 180 },
    { title: '描述', dataIndex: 'description', key: 'description', width: 120 },
    { title: '分类', dataIndex: 'subcategory', key: 'subcategory', width: 80 },
    { title: '数量', dataIndex: 'quantity', key: 'quantity', width: 100, align: 'center' },
    { title: '排产状态', key: 'status', width: 110 },
    { title: '精度', key: 'precision_grade', width: 80 },
    { title: '材料硬度', dataIndex: 'material_hardness', key: 'material_hardness', width: 80, align: 'center' },
    { title: '尺寸(mm)', key: 'dimension', width: 140 },
    { title: '重量', dataIndex: 'weight', key: 'weight', width: 110, align: 'center' },
  ]

  // === 工序列 ===
  const opCols = [
    { title: '序号', dataIndex: 'sequence', key: 'sequence', width: 70, align: 'center' },
    { title: '工序名称', dataIndex: 'name', key: 'name', width: 220, ellipsis: true },
    { title: '工艺类型', key: 'process_type', width: 110 },
    { title: '类型', dataIndex: 'type', key: 'type', width: 80 },
    { title: '自制/委外', key: 'is_outsourced', width: 80 },
    { title: '标准工时', dataIndex: 'standard_duration_display', key: 'standard_duration_display', width: 90 },
    { title: '模拟工时', dataIndex: 'simulated_duration_display', key: 'simulated_duration_display', width: 90 },
    { title: '预留时间', dataIndex: 'reserve_hours_display', key: 'reserve_hours_display', width: 90 },
    { title: '分配机台', key: 'resource', width: 100 },
    { title: '对应人员', dataIndex: 'assigned_worker_display', key: 'assigned_worker_display', width: 180, ellipsis: true },
    { title: '首推设备', key: 'recommended_machine', width: 120 },
    { title: '候选设备', key: 'candidate_machines', width: 280 },
    { title: '面别明细', dataIndex: 'face_name', key: 'face_name', width: 120, ellipsis: true },
    { title: '计划开始', dataIndex: 'startdate', key: 'startdate', width: 140 },
    { title: '计划结束', dataIndex: 'enddate', key: 'enddate', width: 140 },
    { title: '排产状态', key: 'mo_status', width: 90 },
  ]

  const orderStatusMetaMap = {
    pending: { badge: 'default', text: '待排产' },
    partial: { badge: 'warning', text: '部分排产' },
    scheduled: { badge: 'processing', text: '已排未开工' },
    delayed: { badge: 'error', text: '延期' },
    running: { badge: 'processing', text: '生产中' },
    paused: { badge: 'warning', text: '暂停中' },
    completed: { badge: 'success', text: '已完成' },
    sendback: { badge: 'default', text: '已派回' },
    inquiry: { badge: 'default', text: '询单' },
    quote: { badge: 'warning', text: '待报价' },
    open: { badge: 'default', text: '待排产' },
    closed: { badge: 'default', text: '已关闭' },
    canceled: { badge: 'error', text: '已取消' },
  }

  const moStatusMetaMap = {
    proposed: { badge: 'processing', text: '已排产' },
    approved: { badge: 'warning', text: '已批准' },
    confirmed: { badge: 'success', text: '已确认' },
    paused: { badge: 'warning', text: '暂停中' },
    sendback: { badge: 'default', text: '已派回' },
    canceled: { badge: 'error', text: '已取消' },
    completed: { badge: 'success', text: '已完成' },
    closed: { badge: 'default', text: '已关闭' },
  }

  Object.assign(moStatusMetaMap, {
    scheduled: { badge: 'processing', text: '已排未开工' },
    running: { badge: 'processing', text: '生产中' },
  })

  function getOrderStatusMeta(status) {
    if (status && orderStatusMetaMap[status]) {
      return orderStatusMetaMap[status]
    }
    return { badge: 'default', text: '待排产' }
  }

  function getMoStatusMeta(status) {
    return moStatusMetaMap[status] || { badge: 'default', text: '待排' }
  }

  function formatAssignedWorkerNames(record) {
    const names = Array.isArray(record?.assigned_worker_names)
      ? record.assigned_worker_names.map((item) => String(item || '').trim()).filter(Boolean)
      : []
    if (names.length) {
      return names.join(' / ')
    }
    return record?.assigned_worker_display || '-'
  }

  const filteredOrders = computed(() => {
    let list = orders.value
    if (orderSearch.value) {
      const q = orderSearch.value.toLowerCase()
      list = list.filter((o) =>
        (o.gongdan_id || '').toLowerCase().includes(q) ||
        (o.project_code || '').toLowerCase().includes(q) ||
        (o.mold_code || '').toLowerCase().includes(q) ||
        (o.name || '').toLowerCase().includes(q)
      )
    }
    if (orderStatus.value) {
      list = list.filter((o) => (o.scheduling_status || o.status) === orderStatus.value)
    }
    return list
  })

  const filteredOrderNames = computed(() =>
    filteredOrders.value
      .map((item) => String(item.name || '').trim())
      .filter(Boolean)
  )

  function normalizePartCategory(value) {
    const normalized = String(value || '').trim()
    return normalized || '未分类'
  }

  const partCategoryOptions = computed(() => {
    const categories = [...new Set(parts.value.map((item) => normalizePartCategory(item.subcategory)))]
    return [ALL_PART_CATEGORY, ...categories]
  })

  const filteredParts = computed(() => {
    if (partCategory.value === ALL_PART_CATEGORY) {
      return parts.value
    }
    return parts.value.filter((item) => normalizePartCategory(item.subcategory) === partCategory.value)
  })
  const otherExceptionalParts = computed(() =>
    summarizeOrderSchedulingPartExceptions(parts.value, selectedPartKeys.value[0] || '')
  )

  const operationAssignmentMap = computed(() => {
    const map = new Map()
    for (const item of machineAssignments.value || []) {
      const operationKey = String(item?.operation_key || '').trim()
      const operationName = String(item?.operation || '').trim()
      const mapKey = operationKey || operationName
      if (!mapKey) {
        continue
      }
      map.set(mapKey, item)
    }
    return map
  })

  const operationsWithAssignments = computed(() =>
    operations.value.map((operation, index) => {
      const assignment =
        operationAssignmentMap.value.get(operation.operation_key) ||
        operationAssignmentMap.value.get(operation.name) ||
        {}
      const allMachineCandidates = Array.isArray(assignment.candidates)
        ? assignment.candidates.slice()
        : []
      const recommendedMachine = allMachineCandidates[0]?.machine || ''
      const machineCandidates = allMachineCandidates.slice(0, 6)
      return {
        ...operation,
        displaySequence: index + 1,
        machineCandidates,
        recommendedMachine,
        recommendedMachineReason: allMachineCandidates[0]?.reason || '',
        formalResourceBlocked: Boolean(assignment.formal_resource_blocked),
      }
    })
  )

  const operationMatchSummary = computed(() => {
    const total = operationsWithAssignments.value.length
    const matched = operationsWithAssignments.value.filter((item) => item.recommendedMachine).length
    const candidateCount = operationsWithAssignments.value.reduce(
      (sum, item) => sum + (item.machineCandidates?.length || 0),
      0
    )
    const scheduledCount = Number(schedulingSolver.value?.scheduled_count || 0)
    return {
      total,
      matched,
      candidateCount,
      scheduledCount,
    }
  })

  // === 事件 ===
  async function selectOrder(keys, { syncRoute = true } = {}) {
    selectedOrderKeys.value = keys
    selectedPartKeys.value = []
    operations.value = []
    machineAssignments.value = []
    schedulingSolver.value = null
    schedulingWarnings.value = createEmptySchedulingWarnings()
    partCategory.value = ALL_PART_CATEGORY
    if (keys.length) {
      await fetchParts(keys[0])
      const explicitPart = normalizeQueryValue(route.query.part)
      const preferredPart = !explicitPart ? pickOrderSchedulingPreferredPart(parts.value) : ''
      if (syncRoute) {
        const selectedOrder = orders.value.find((item) => item.name === keys[0])
        await replaceRouteQuery(router, route, {
          order: keys[0],
          project: selectedOrder?.project_code,
          mold: selectedOrder?.mold_code,
          part: preferredPart || null,
        })
      }
      if (preferredPart) {
        await selectPart([preferredPart], { syncRoute: false })
      }
    } else {
      parts.value = []
      partCategory.value = ALL_PART_CATEGORY
      if (syncRoute) {
        await replaceRouteQuery(router, route, {
          order: null,
          part: null,
        })
      }
    }
  }

  function onOrderSelect(keys) {
    selectOrder(keys)
  }

  async function selectPart(keys, { syncRoute = true } = {}) {
    selectedPartKeys.value = keys
    schedulingWarnings.value = createEmptySchedulingWarnings()
    if (keys.length) {
      await fetchOperations(keys[0], selectedOrderKeys.value[0])
      if (syncRoute) {
        await replaceRouteQuery(router, route, {
          order: selectedOrderKeys.value[0],
          part: keys[0],
        })
      }
    } else {
      operations.value = []
      machineAssignments.value = []
      schedulingSolver.value = null
      if (syncRoute) {
        await replaceRouteQuery(router, route, { part: null })
      }
    }
  }

  function onPartSelect(keys) {
    selectPart(keys)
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

    if (targetOrder && selectedOrderKeys.value[0] !== targetOrder.name) {
      await selectOrder([targetOrder.name], { syncRoute: false })
    }

    if (!targetOrder && !selectedOrderKeys.value.length) {
      return
    }

    if (partName) {
      const targetPart = findOrderSchedulingPartByName(parts.value, partName)
      if (targetPart && selectedPartKeys.value[0] !== partName) {
        await selectPart([partName], { syncRoute: false })
      }
    } else if (!selectedPartKeys.value.length && parts.value.length) {
      const preferredPart = pickOrderSchedulingPreferredPart(parts.value)
      if (preferredPart) {
        await selectPart([preferredPart], { syncRoute: false })
      }
    }
  }

  // === API ===
  async function fetchData(options = {}) {
    loading.value = true
    if (!options.preserveWarnings) {
      schedulingWarnings.value = createEmptySchedulingWarnings()
    }
    try {
      const res = await fetchOrderSchedulingOrders()
      orders.value = (res.data.orders || []).map((item) => ({
        ...item,
        gongdan_id: item.gongdan_id || '',
        project_code: item.project_code || '',
        mold_code: item.mold_code || '',
      }))
      await applyRouteContext()
      markSchedulingVersion()
      await maybeRunScheduleFromRoute()
    } catch (e) {
      message.error('加载订单失败: ' + (e.response?.data?.error || e.message))
    } finally {
      loading.value = false
    }
  }

  async function fetchParts(orderName) {
    try {
      const res = await fetchOrderSchedulingParts(orderName, expandSameMoldParts.value)
      parts.value = res.data.parts || []
      partCategory.value = ALL_PART_CATEGORY
    } catch {
      parts.value = []
      partCategory.value = ALL_PART_CATEGORY
    }
  }

  async function fetchOperations(partName, orderName = selectedOrderKeys.value[0] || '') {
    try {
      const res = await fetchOrderSchedulingOperations(partName, orderName)
      operations.value = res.data.operations || []
      machineAssignments.value = res.data.machine_assignments || []
      schedulingSolver.value = res.data.solver || null
    } catch {
      operations.value = []
      machineAssignments.value = []
      schedulingSolver.value = null
    }
  }

  async function refreshCurrentSelection() {
    await fetchData({ preserveWarnings: true })
    if (selectedOrderKeys.value.length) {
      await fetchParts(selectedOrderKeys.value[0])
    }
    if (selectedPartKeys.value.length) {
      await fetchOperations(selectedPartKeys.value[0], selectedOrderKeys.value[0])
    }
  }

  function validateScheduleSelection() {
    if (!selectedOrderKeys.value.length) {
      message.warning('请先选择一个订单')
      return false
    }
    if (!selectedPartKeys.value.length) {
      message.warning('请先选择一个零件')
      return false
    }
    return true
  }

  function handleScheduleActionResult(data, fallbackMessage) {
    if (data?.success) {
      message.success(data.message || fallbackMessage)
      return
    }
    if (data?.partial) {
      message.warning(data.message || fallbackMessage)
      return
    }
    message.warning(data?.message || data?.error || fallbackMessage)
  }

  function buildAutoRunKey() {
    return [
      normalizeQueryValue(route.query.order) || selectedOrderKeys.value[0] || '',
      normalizeQueryValue(route.query.part) || selectedPartKeys.value[0] || '',
      normalizeQueryValue(route.query.shipmentLineId) || '',
      normalizeQueryValue(route.query.t) || '',
    ].join('|')
  }

  async function maybeRunScheduleFromRoute() {
    if (normalizeQueryValue(route.query.autoRun) !== '1') {
      return
    }
    if (!selectedOrderKeys.value.length || !selectedPartKeys.value.length || actionLoading.value) {
      return
    }
    const autoRunKey = buildAutoRunKey()
    if (autoRunConsumedKey.value === autoRunKey) {
      return
    }
    autoRunConsumedKey.value = autoRunKey
    try {
      await runSchedule()
    } finally {
      await replaceRouteQuery(router, route, { autoRun: null })
    }
  }

  async function runSchedule() {
    if (!selectedOrderKeys.value.length) {
      message.warning('请先选择一个订单')
      return
    }
    if (!selectedPartKeys.value.length) {
      message.warning('请先选择一个零件')
      return
    }
    if (!validateScheduleSelection()) {
      return
    }
    actionLoading.value = 'run'
    try {
      const res = await runOrderSchedulingAction(
        selectedOrderKeys.value[0],
        selectedPartKeys.value[0],
        'run'
      )
      schedulingWarnings.value = res.data.worker_warning_summary || createEmptySchedulingWarnings()
      ingestSchedulingLink(res.data?.link)
      handleScheduleActionResult(res.data, 'APS排程已完成')
      await refreshCurrentSelection()
    } catch (e) {
      message.error('排程失败: ' + (e.response?.data?.error || e.response?.data?.detail || e.message))
    } finally {
      actionLoading.value = ''
    }
  }

  async function runBatchSchedule() {
    if (!filteredOrderNames.value.length) {
      message.warning('当前没有可批量排程的订单')
      return
    }

    actionLoading.value = 'batch-run'
    try {
      const res = await runOrderSchedulingBatchAction(filteredOrderNames.value, 'run')
      schedulingWarnings.value = createEmptySchedulingWarnings()
      ingestSchedulingLink(res.data?.link)
      handleScheduleActionResult(res.data, '批量排程已完成')
      await refreshCurrentSelection()
    } catch (e) {
      message.error('批量排程失败: ' + (e.response?.data?.error || e.response?.data?.detail || e.message))
    } finally {
      actionLoading.value = ''
    }
  }

  async function reschedulePart() {
    if (!validateScheduleSelection()) {
      return
    }

    actionLoading.value = 'reschedule'
    try {
      const res = await runOrderSchedulingAction(
        selectedOrderKeys.value[0],
        selectedPartKeys.value[0],
        'reschedule'
      )
      schedulingWarnings.value = res.data.worker_warning_summary || createEmptySchedulingWarnings()
      ingestSchedulingLink(res.data?.link)
      handleScheduleActionResult(res.data, 'APS重排已完成')
      await refreshCurrentSelection()
    } catch (e) {
      message.error('排程操作失败: ' + (e.response?.data?.error || e.response?.data?.detail || e.message))
    } finally {
      actionLoading.value = ''
    }
  }

  async function cancelSchedule() {
    if (!validateScheduleSelection()) {
      return
    }

    actionLoading.value = 'cancel'
    try {
      const res = await runOrderSchedulingAction(
        selectedOrderKeys.value[0],
        selectedPartKeys.value[0],
        'cancel'
      )
      schedulingWarnings.value = res.data.worker_warning_summary || createEmptySchedulingWarnings()
      ingestSchedulingLink(res.data?.link)
      handleScheduleActionResult(res.data, '取消排程已完成')
      await refreshCurrentSelection()
    } catch (e) {
      message.error('排程操作失败: ' + (e.response?.data?.error || e.response?.data?.detail || e.message))
    } finally {
      actionLoading.value = ''
    }
  }

  onMounted(() => fetchData())

  watch(partCategory, async () => {
    if (!selectedPartKeys.value.length) {
      return
    }
    const currentPart = selectedPartKeys.value[0]
    const stillVisible = filteredParts.value.some((item) => item.name === currentPart)
    if (!stillVisible) {
      await selectPart([], { syncRoute: true })
    }
  })

  watch(expandSameMoldParts, async () => {
    if (!selectedOrderKeys.value.length) {
      return
    }
    await fetchParts(selectedOrderKeys.value[0])
    if (!selectedPartKeys.value.length) {
      return
    }
    const currentPart = selectedPartKeys.value[0]
    const stillVisible = parts.value.some((item) => item.name === currentPart)
    if (!stillVisible) {
      await selectPart([], { syncRoute: true })
    }
  })

  watch(
    () => [
      route.query.order,
      route.query.part,
      route.query.project,
      route.query.mold,
      route.query.autoRun,
      route.query.shipmentLineId,
      route.query.t,
    ],
    async () => {
      if (!orders.value.length && !loading.value) {
        await fetchData()
        return
      }
      await applyRouteContext()
      await maybeRunScheduleFromRoute()
    }
  )

  return {
    ALL_PART_CATEGORY,
    ReloadOutlined,
    ThunderboltOutlined,
    actionLoading,
    applyRouteContext,
    cancelSchedule,
    createEmptySchedulingWarnings,
    expandSameMoldParts,
    fetchData,
    fetchOperations,
    fetchParts,
    filteredOrderNames,
    filteredOrders,
    filteredParts,
    formatAssignedWorkerNames,
    getMoStatusMeta,
    getOrderStatusMeta,
    handleScheduleActionResult,
    loading,
    machineAssignments,
    moStatusMetaMap,
    normalizePartCategory,
    onOrderSelect,
    onPartSelect,
    opCols,
    operationAssignmentMap,
    operationMatchSummary,
    operations,
    operationsWithAssignments,
    orderCols,
    orderSearch,
    orderStatus,
    orderStatusMetaMap,
    orders,
    otherExceptionalParts,
    partCategory,
    partCategoryOptions,
    partCols,
    parts,
    refreshCurrentSelection,
    reschedulePart,
    route,
    router,
    runBatchSchedule,
    runSchedule,
    schedulingSolver,
    schedulingWarnings,
    selectOrder,
    selectPart,
    selectedOrderKeys,
    selectedPartKeys,
    validateScheduleSelection,
  }
}


import { ref, computed, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createOutsourceBatch,
  fetchDashboardOrders as fetchDashboardOrdersApi,
  fetchDashboardOverview as fetchDashboardOverviewApi,
  fetchOutsourceBatchCandidates,
  runDashboardOrderAction,
} from '@/api/scheduling/dashboard'
import { outsourceMachineScheduleTask } from '@/api/scheduling/machineSchedule'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { formatBackendDateTime } from '@/utils/backendDateTime'
import { buildOutsourceContextSnapshot, buildOutsourceRequestPayload } from '@/utils/outsourceContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'

export function useDashboardWorkspace() {
  const FULL_DATETIME_WIDTH = 190

  const ORDER_PAGE_SIZE = 10
  const LINKED_CONTEXT_FETCH_PAGE_SIZE = 1000

  const loading = ref(false)
  const timeRange = ref('today')
  const orderFilter = ref('all')
  const showAllCards = ref(false)
  const orderRows = ref([])
  const orderPagination = ref({
    current: 1,
    pageSize: ORDER_PAGE_SIZE,
    total: 0,
  })
  const orderActionLoading = ref({})
  const outsourceModalVisible = ref(false)
  const outsourcePendingRow = ref(null)
  const outsourceSaving = ref(false)
  const outsourceCreateOrder = ref(true)
  const outsourceScope = ref('operation')
  const outsourceBatchVisible = ref(false)
  const outsourceBatchScope = ref('part')
  const outsourceBatchNo = ref('')
  const outsourceBatchTree = ref([])
  const outsourceBatchCheckedKeys = ref([])
  const outsourceBatchSaving = ref(false)
  const outsourceBatchLoading = ref(false)
  const outsourceBatchError = ref('')
  const outsourceBatchRemark = ref('')
  const outsourceBatchProcessType = ref('')
  const outsourceBatchProcessOptions = ref([])
  const qualityModalVisible = ref(false)
  const qualityPendingRow = ref(null)
  const qualitySaving = ref(false)
  const qualityResult = ref('pass')
  const qualityFailureDisposition = ref('')
  const qualityRemark = ref('')
  let outsourceBatchRequestToken = 0
  const route = useRoute()
  const router = useRouter()
  const isAgentModalOnly = computed(() => normalizeQueryValue(route.query.modal_only) === '1')
  const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
    moduleName: 'dashboard',
    refresh: async () => {
      await fetchAll()
    },
  })
  const showQualityUi = false
  const showQualityMetrics = false

  // 工序任务卡片数据
  const PROCESS_DEFS = [
    { code: 'S', label: 'CNC开粗', colorClass: 'badge-green', barColor: '#52c41a' },
    { code: 'Z', label: '钻床', colorClass: 'badge-teal', barColor: '#13c2c2' },
    { code: 'QC', label: '质检', colorClass: 'badge-cyan', barColor: '#1890ff' },
    { code: 'DG', label: '攻牙', colorClass: 'badge-orange', barColor: '#fa8c16' },
    { code: 'PTR', label: '普通热处理', colorClass: 'badge-gold', barColor: '#faad14' },
    { code: 'M', label: '大水磨', colorClass: 'badge-green', barColor: '#52c41a' },
    { code: 'WC', label: '快丝', colorClass: 'badge-red', barColor: '#ff4d4f' },
    { code: 'ZKR', label: '真空热处理', colorClass: 'badge-purple', barColor: '#722ed1' },
    { code: 'SS', label: 'CNC精铣', colorClass: 'badge-green', barColor: '#52c41a' },
    { code: 'WE', label: '慢丝', colorClass: 'badge-teal', barColor: '#13c2c2' },
    { code: 'CM', label: '粗磨', colorClass: 'badge-blue', barColor: '#1677ff' },
    { code: 'JM', label: '精磨', colorClass: 'badge-blue', barColor: '#1677ff' },
    { code: 'YM', label: '小磨床', colorClass: 'badge-cyan', barColor: '#1890ff' },
    { code: 'WZ', label: '中丝', colorClass: 'badge-red', barColor: '#ff4d4f' },
    { code: 'EDM', label: '放电加工', colorClass: 'badge-orange', barColor: '#fa8c16' },
    { code: 'DK', label: '雕刻', colorClass: 'badge-purple', barColor: '#722ed1' },
  ]

  const QUALITY_FAILURE_DISPOSITION_OPTIONS = [
    { label: '零件报废', value: 'scrap' },
    { label: '零件返修', value: 'rework' },
  ]

  const OUTSOURCE_BATCH_SCOPE_LABELS = {
    part: '零件',
    operation: '工序',
  }

  const processTaskData = ref({})

  const processCards = computed(() => {
    const mapped = PROCESS_DEFS.map(d => {
      const data = processTaskData.value[d.code] || {}
      return {
        ...d,
        taskCount: data.taskCount || 0,
        planCount: data.planCount || 0,
        goodCount: data.goodCount || 0,
        badCount: data.badCount || 0,
        percent: data.percent || 0,
      }
    })
    const visibleCards = showQualityUi
      ? mapped
      : mapped.filter((card) => card.code !== 'QC')
    if (showAllCards.value) {
      return visibleCards
    }
    const active = visibleCards.filter((card) => Number(card.taskCount || 0) > 0)
    const inactive = visibleCards.filter((card) => Number(card.taskCount || 0) <= 0)
    return [...active, ...inactive].slice(0, 10)
  })

  // 工单进度报表
  const orderTabs = [
    { label: '全部', value: 'all' },
    { label: '未开始', value: 'not_started' },
    { label: '执行中', value: 'running' },
    { label: '3天内到期', value: 'due_3d' },
    { label: '超期未完工', value: 'overdue' },
    { label: '本月超期完成', value: 'month_overdue_done' },
    { label: '今日完成', value: 'today_done' },
    { label: '本月完成', value: 'month_done' },
  ]

  const orderCols = [
    { title: '序号', dataIndex: 'seq', key: 'seq', width: 50, align: 'center' },
    { title: '工单编号', key: 'reference', width: 160 },
    { title: '项目编号', dataIndex: 'project_code', key: 'project_code', width: 120, ellipsis: true },
    { title: '模具编号', dataIndex: 'mold_code', key: 'mold_code', width: 140, ellipsis: true },
    { title: '零件编号', dataIndex: 'part_code', key: 'part_code', width: 180, ellipsis: true },
    { title: '订单到达时间', dataIndex: 'order_arrival_time', key: 'order_arrival_time', width: 170 },
    { title: '单位', dataIndex: 'unit', key: 'unit', width: 50, align: 'center' },
    { title: '是否委外', key: 'is_outsourced', width: 90, align: 'center' },
    { title: '状态', key: 'status', width: 80, align: 'center' },
    { title: '计划数', dataIndex: 'quantity', key: 'quantity', width: 65, align: 'center' },
    { title: '操作', key: 'action', width: 360 },
  ]

  orderCols.splice(5, 0, {
    title: '工序',
    dataIndex: 'process_label',
    key: 'process_label',
    width: 110,
    ellipsis: true,
  })

  orderCols.splice(6, 0, {
    title: '面别明细',
    dataIndex: 'face_detail',
    key: 'face_detail',
    width: 140,
    ellipsis: true,
  })

  orderCols.splice(7, 0, {
    title: '设备',
    dataIndex: 'resource_id',
    key: 'resource_id',
    width: 120,
    ellipsis: true,
  })

  orderCols.splice(8, 0, {
    title: '对应人员',
    dataIndex: 'assigned_worker_display',
    key: 'assigned_worker_display',
    width: 180,
    ellipsis: true,
  })

  const orderArrivalColumnIndex = orderCols.findIndex((column) => column.key === 'order_arrival_time')
  if (orderArrivalColumnIndex >= 0) {
    orderCols.splice(
      orderArrivalColumnIndex,
      1,
      { title: '计划开始', dataIndex: 'startdate', key: 'startdate', width: 190 },
      { title: '计划结束', dataIndex: 'enddate', key: 'enddate', width: 190 },
      { title: '实际开始时间', dataIndex: 'actual_start', key: 'actual_start', width: 190 },
      { title: '实际结束时间', dataIndex: 'actual_end', key: 'actual_end', width: 190 }
    )
  }

  const orderTableScrollX = computed(() => (
    orderCols.reduce((total, column) => total + Number(column.width || 120), 0)
  ))

  const orderActionText = {
    start: '开始',
    sendback: '派回',
    finish: '完成',
    cancel: '取消',
    pause: '暂停',
    quality: '质检',
  }

  const HEAT_TREATMENT_PROCESS_CODES = new Set(['PTR', 'ZKR', 'SL', 'CSL', 'WW'])
  const HEAT_TREATMENT_PROCESS_LABELS = ['热处理', '普通热处理', '真空热处理']

  function normalizeProcessCode(value) {
    return String(value || '').trim().toUpperCase()
  }

  function isHeatTreatmentProcess(record) {
    const processLabel = String(record?.process_label || '').trim()
    const normalizedProcessCode = normalizeProcessCode(processLabel)
    return (
      HEAT_TREATMENT_PROCESS_CODES.has(normalizedProcessCode)
      || HEAT_TREATMENT_PROCESS_LABELS.some((label) => processLabel.includes(label))
    )
  }

  function canOpenHeatTreatmentOutsource(record) {
    return Boolean(record?.reference) && Boolean(record?.is_outsourced) && isHeatTreatmentProcess(record)
  }

  function handleOutsourceStatusClick(record) {
    if (!canOpenHeatTreatmentOutsource(record)) return
    openOutsourceModal(record)
  }

  function getOutsourceModalTitle() {
    return outsourcePendingRow.value?.is_outsourced ? '委外信息' : '确认委外'
  }

  function getOutsourceModalAlertMessage() {
    if (outsourcePendingRow.value?.is_outsourced) {
      return '当前工单已委外，可补充同步委外单据。'
    }
    if (outsourceScope.value === 'part' && canSelectPartOutsourceScope()) {
      return '确认后将当前工单、当前零件的后续工序同步标记为委外。'
    }
    return '确认后将同步委外标记；可选同步生成委外单据。'
  }

  function getOutsourceModalOkText() {
    return outsourcePendingRow.value?.is_outsourced ? '保存' : '确认委外'
  }

  function isOutsourceCreateOrderDisabled() {
    return Boolean(outsourcePendingRow.value?.is_outsourced)
  }

  function canSelectPartOutsourceScope(row = outsourcePendingRow.value) {
    return Boolean(row?.reference) && !row?.is_outsourced && Boolean(row?.is_first_part_process)
  }

  function isDoneStatus(status) {
    return status === 'completed' || status === 'closed'
  }

  function isOrderDone(record) {
    const { dbStatus, businessStatus, displayStatus } = getOrderStatusState(record)
    return (
      isDoneStatus(displayStatus)
      || isDoneStatus(businessStatus)
      || isDoneStatus(dbStatus)
    )
  }

  function isOrderActionLoading(reference, action = null) {
    const currentAction = orderActionLoading.value[reference]
    return action ? currentAction === action : Boolean(currentAction)
  }

  function isOutsourceLoading(reference) {
    return (
      outsourceSaving.value
      && outsourcePendingRow.value
      && outsourcePendingRow.value.reference === reference
    )
  }

  function normalizeOrderStatus(value) {
    return String(value || '').trim().toLowerCase()
  }

  function normalizeQualityStatus(value) {
    const normalized = String(value || '').trim().toLowerCase()
    if (normalized === 'pass') return 'passed'
    if (normalized === 'fail') return 'failed'
    if (normalized === 'failed') return 'failed'
    return 'passed'
  }

  function getOrderStatusState(record) {
    const dbStatus = normalizeOrderStatus(record?.db_status)
    const businessStatus = normalizeOrderStatus(record?.business_status || record?.status)

    if (businessStatus === 'completed' || businessStatus === 'closed') {
      return { dbStatus, businessStatus, displayStatus: businessStatus }
    }
    if (!businessStatus && (dbStatus === 'completed' || dbStatus === 'closed')) {
      return { dbStatus, businessStatus, displayStatus: dbStatus }
    }
    if (record?.is_outsourced) {
      return { dbStatus, businessStatus, displayStatus: 'outsourced' }
    }
    return {
      dbStatus,
      businessStatus,
      displayStatus: businessStatus || dbStatus || 'pending',
    }
  }

  function canStartBySequence(record) {
    return !record?.start_blocked
  }

  function getStartBlockedReason(record) {
    return String(record?.start_block_reason || '').trim()
  }

  function canOrderAction(record, action) {
    const { dbStatus, businessStatus } = getOrderStatusState(record)
    if (isOrderDone(record)) {
      return false
    }
    if (record?.is_outsourced) {
      if (action !== 'finish') return false
      return !['completed', 'closed'].includes(dbStatus) && !['completed', 'closed'].includes(businessStatus)
    }
    if (record?.start_blocked && action === 'start') return false

    switch (action) {
      case 'start':
        return (
          ['proposed', 'approved'].includes(dbStatus)
          || (dbStatus === 'confirmed' && businessStatus === 'scheduled')
          || ['paused', 'sendback', 'canceled'].includes(businessStatus)
        )
      case 'sendback':
        return ['approved', 'confirmed'].includes(dbStatus) || ['running', 'paused'].includes(businessStatus)
      case 'finish':
        return ['running', 'paused'].includes(businessStatus)
      case 'cancel':
        return ['proposed', 'approved', 'confirmed'].includes(dbStatus) || ['running', 'paused', 'sendback'].includes(businessStatus)
      case 'pause':
        return businessStatus === 'running'
      default:
        return false
    }
  }

  function canFinishOrder(record) {
    return canOrderAction(record, 'finish')
  }

  function canQualityAction(record) {
    if (!record?.reference) return false
    if (normalizeQualityStatus(record?.quality_status) !== 'pending') return false
    const { businessStatus, displayStatus, dbStatus } = getOrderStatusState(record)
    return ['completed'].includes(displayStatus) || ['completed'].includes(businessStatus) || ['completed'].includes(dbStatus)
  }

  function canOpenQualityModal(record) {
    return canQualityAction(record)
  }

  function getQualityButtonText(record) {
    const qualityStatus = normalizeQualityStatus(record?.quality_status)
    if (qualityStatus === 'passed') return '已质检'
    if (qualityStatus === 'failed') return '质检失败'
    return '质检'
  }

  const contextOrderFilter = computed(() => normalizeQueryValue(route.query.order) || '')
  const contextResourceFilter = computed(() => normalizeQueryValue(route.query.resource) || '')
  const hasLinkedContext = computed(() => Boolean(contextOrderFilter.value || contextResourceFilter.value))

  const filteredOrders = computed(() => {
    const orderKeyword = contextOrderFilter.value.trim().toLowerCase()
    const resourceKeyword = contextResourceFilter.value.trim().toLowerCase()

    return orderRows.value.filter((record) => {
      const matchesOrder = !orderKeyword || [
        record?.reference,
        record?.gongdan_id,
      ].some((value) => String(value || '').trim().toLowerCase() === orderKeyword)

      const matchesResource = !resourceKeyword
        || String(record?.resource_id || '').trim().toLowerCase() === resourceKeyword

      return matchesOrder && matchesResource
    })
  })

  const tableOrderPagination = computed(() => {
    if (hasLinkedContext.value) {
      const total = filteredOrders.value.length
      return {
        current: orderPagination.value.current,
        pageSize: orderPagination.value.pageSize,
        total,
        size: 'small',
        hideOnSinglePage: true,
        showTotal: (count) => `共 ${count} 条结果`,
      }
    }

    return {
      current: orderPagination.value.current,
      pageSize: orderPagination.value.pageSize,
      total: orderPagination.value.total,
      size: 'small',
      hideOnSinglePage: true,
      showTotal: (count) => `共 ${count} 条结果`,
    }
  })

  const outsourceBatchLeafKeySet = computed(() => {
    const keySet = new Set()

    function visit(nodes = []) {
      nodes.forEach((node) => {
        if (!node) return
        const children = Array.isArray(node.children) ? node.children : []
        if (!children.length && node.selectable) {
          keySet.add(String(node.key || '').trim())
        }
        if (children.length) {
          visit(children)
        }
      })
    }

    visit(outsourceBatchTree.value)
    return keySet
  })

  const outsourceBatchCheckedLeafKeys = computed(() => {
    const leafKeySet = outsourceBatchLeafKeySet.value
    return outsourceBatchCheckedKeys.value.filter((key) => leafKeySet.has(String(key || '').trim()))
  })

  const outsourceBatchStats = computed(() => {
    const selectedLeaves = new Set(outsourceBatchCheckedLeafKeys.value)
    const selectedOrders = new Set()
    const selectedParts = new Set()
    let operationCount = 0

    function visit(nodes = [], orderKey = '', partKey = '') {
      nodes.forEach((node) => {
        if (!node) return
        const normalizedKey = String(node.key || '').trim()
        const nodeType = String(node.type || '').trim()
        const children = Array.isArray(node.children) ? node.children : []

        let nextOrderKey = orderKey
        let nextPartKey = partKey
        if (nodeType === 'order') nextOrderKey = normalizedKey
        if (nodeType === 'part') nextPartKey = normalizedKey

        if (!children.length && selectedLeaves.has(normalizedKey)) {
          if (nextOrderKey) selectedOrders.add(nextOrderKey)
          if (nextPartKey) selectedParts.add(nextPartKey)
          if (nodeType === 'operation') {
            operationCount += 1
          } else if (nodeType === 'part') {
            operationCount += 1
          }
        }

        if (children.length) {
          visit(children, nextOrderKey, nextPartKey)
        }
      })
    }

    visit(outsourceBatchTree.value)

    return {
      orderCount: selectedOrders.size,
      leafCount: outsourceBatchCheckedLeafKeys.value.length,
      operationCount,
      scopeLabel: outsourceBatchScope.value === 'part' ? '已选零件' : '已选工序',
    }
  })

  const outsourceBatchHelpText = computed(() => {
    if (outsourceBatchScope.value === 'part') {
      return '零件委外仅展示到零件层；勾选零件表示该零件全部未完成工序一起委外。'
    }
    return '工序委外会展开到工序层；已被其他有效批次占用的节点会禁用并显示原因。'
  })

  function displayOrderStatus(record) {
    return getOrderStatusState(record).displayStatus
  }

  function statusColor(s) {
    return {
      outsourced: 'orange',
      pending: 'default',
      scheduled: 'blue',
      running: 'cyan',
      paused: 'orange',
      sendback: 'gold',
      completed: 'green',
      canceled: 'red',
      proposed: 'default',
      approved: 'blue',
      confirmed: 'cyan',
      closed: 'red',
    }[s] || 'default'
  }
  function statusText(s) {
    return {
      outsourced: '委外',
      pending: '待排',
      scheduled: '已排未开工',
      running: '执行中',
      paused: '暂停中',
      sendback: '已派回',
      completed: '已完成',
      canceled: '已取消',
      proposed: '未开始',
      approved: '已批准',
      confirmed: '执行中',
      closed: '已关闭',
    }[s] || s || '未开始'
  }

  function getErrorMessage(error, fallback) {
    return error?.response?.data?.error || error?.response?.data?.detail || error?.message || fallback
  }

  function formatOrderCellValue(record, column) {
    const key = column?.dataIndex || column?.key
    if (!key) return '-'
    const value = record?.[key]
    if (value === null || value === undefined || value === '') return '-'
    return value
  }

  function getOutsourceBatchCreateErrorMessage(error) {
    const rawMessage = getErrorMessage(error, '批次委外失败')
    const normalized = String(rawMessage || '').trim().toLowerCase()
    if (
      normalized.includes('current transaction is aborted')
      || normalized.includes('当前事务被终止')
      || normalized.includes('事务块结束之前的查询被忽略')
    ) {
      return '批次委外创建失败，请刷新候选后重试；如重复出现，请联系开发排查后端事务错误'
    }
    return rawMessage
  }

  function isPartContextMismatchError(error) {
    return error?.response?.data?.error_code === 'part_context_mismatch'
  }

  function getOutsourceBatchConflictMessage(conflicts) {
    if (!Array.isArray(conflicts) || !conflicts.length) return ''
    const items = conflicts
      .slice(0, 3)
      .map((item) => {
        const part = String(item?.part_no || '').trim()
        const process = String(item?.process_name || item?.operation_name || '').trim()
        const batchNo = String(item?.batch_no || '').trim()
        return [part, process, batchNo ? `已在 ${batchNo}` : ''].filter(Boolean).join(' / ')
      })
      .filter(Boolean)
    return items.join('；')
  }

  function collectSelectableLeafKeys(node) {
    if (!node) return []
    const children = Array.isArray(node.children) ? node.children : []
    if (!children.length) {
      return node.selectable ? [String(node.key || '').trim()].filter(Boolean) : []
    }
    return children.flatMap((child) => collectSelectableLeafKeys(child))
  }

  function findOutsourceBatchNodeByKey(nodes, targetKey) {
    const normalizedTargetKey = String(targetKey || '').trim()
    if (!normalizedTargetKey) return null

    for (const node of nodes || []) {
      if (String(node?.key || '').trim() === normalizedTargetKey) {
        return node
      }
      const children = Array.isArray(node?.children) ? node.children : []
      const match = findOutsourceBatchNodeByKey(children, normalizedTargetKey)
      if (match) return match
    }

    return null
  }

  function normalizeOutsourceBatchTreeNodes(nodes = []) {
    return (Array.isArray(nodes) ? nodes : []).map((node) => {
      const selectable = Boolean(node?.selectable)
      const children = normalizeOutsourceBatchTreeNodes(node?.children || [])
      const disabledReason = String(node?.disabled_reason || '').trim()

      return {
        ...node,
        key: String(node?.key || '').trim(),
        title: String(node?.title || '').trim(),
        selectable,
        disableCheckbox: !selectable,
        disabled: false,
        completed: Boolean(node?.completed),
        already_batched: Boolean(node?.already_batched),
        disabled_reason: disabledReason,
        children,
      }
    })
  }

  function normalizeOutsourceBatchProcessOptions(options = []) {
    const seen = new Set()
    return (Array.isArray(options) ? options : [])
      .map((option) => {
        const value = String(option?.value || option?.process_type || option || '').trim()
        if (!value || seen.has(value)) return null
        seen.add(value)
        const label = String(option?.label || option?.process_label || value).trim() || value
        return { value, label }
      })
      .filter(Boolean)
  }

  function filterOutsourceBatchProcessOption(input, option) {
    const keyword = String(input || '').trim().toLowerCase()
    if (!keyword) return true
    return [option?.label, option?.value]
      .some((value) => String(value || '').trim().toLowerCase().includes(keyword))
  }

  function applyOutsourceBatchAffectedFlags(references = []) {
    const affectedRefSet = new Set(
      (Array.isArray(references) ? references : [])
        .map((value) => String(value || '').trim())
        .filter(Boolean)
    )
    if (!affectedRefSet.size) return

    orderRows.value = orderRows.value.map((item) => {
      if (!affectedRefSet.has(String(item?.reference || '').trim())) return item
      return {
        ...item,
        is_outsourced: true,
      }
    })
  }

  async function clearStalePartContext() {
    await replaceRouteQuery(router, route, {
      part: null,
      process: null,
    })
    await fetchDashboardOrders(1)
  }

  async function openOutsourceModal(record) {
    if (!record?.reference) {
      message.warning('未找到工单号，无法执行委外')
      return
    }
    if (record?.is_outsourced && !canOpenHeatTreatmentOutsource(record)) {
      message.info('当前工单已委外')
      return
    }
    outsourcePendingRow.value = buildOutsourceContextSnapshot(record, {
      reference: String(record.reference || '').trim(),
    })
    outsourceCreateOrder.value = true
    outsourceScope.value = 'operation'
    outsourceModalVisible.value = true
  }

  async function loadOutsourceBatchCandidates({ keepSelection = false } = {}) {
    const requestToken = ++outsourceBatchRequestToken
    outsourceBatchLoading.value = true
    outsourceBatchError.value = ''
    if (!keepSelection) {
      outsourceBatchCheckedKeys.value = []
    }

    try {
      const params = {
        outsource_scope: outsourceBatchScope.value,
        process_type: outsourceBatchProcessType.value,
      }
      if (outsourceBatchScope.value !== 'operation' || !params.process_type) {
        delete params.process_type
      }
      const { data } = await fetchOutsourceBatchCandidates({
        ...params,
      })
      if (requestToken !== outsourceBatchRequestToken) return

      outsourceBatchNo.value = String(data?.batch_no_preview || '').trim()
      outsourceBatchProcessOptions.value = outsourceBatchScope.value === 'operation'
        ? normalizeOutsourceBatchProcessOptions(data?.process_options || [])
        : []
      outsourceBatchTree.value = normalizeOutsourceBatchTreeNodes(data?.tree || [])
      if (keepSelection) {
        const availableLeafKeys = outsourceBatchLeafKeySet.value
        outsourceBatchCheckedKeys.value = outsourceBatchCheckedKeys.value.filter((key) => availableLeafKeys.has(String(key || '').trim()))
      }
    } catch (error) {
      if (requestToken !== outsourceBatchRequestToken) return
      outsourceBatchTree.value = []
      outsourceBatchNo.value = ''
      outsourceBatchError.value = getErrorMessage(error, '加载批次委外候选树失败')
      if (outsourceBatchScope.value !== 'operation') {
        outsourceBatchProcessOptions.value = []
      }
    } finally {
      if (requestToken === outsourceBatchRequestToken) {
        outsourceBatchLoading.value = false
      }
    }
  }

  async function openOutsourceBatchModal() {
    if (outsourceBatchVisible.value) return
    const requestedScope = normalizeQueryValue(route.query.outsource_scope)
    const requestedProcessType = normalizeQueryValue(route.query.process_type)
    outsourceBatchVisible.value = true
    outsourceBatchScope.value = requestedScope === 'operation' ? 'operation' : 'part'
    outsourceBatchNo.value = ''
    outsourceBatchTree.value = []
    outsourceBatchCheckedKeys.value = []
    outsourceBatchSaving.value = false
    outsourceBatchLoading.value = false
    outsourceBatchError.value = ''
    outsourceBatchRemark.value = ''
    outsourceBatchProcessType.value = requestedScope === 'operation' ? requestedProcessType : ''
    outsourceBatchProcessOptions.value = []
    await loadOutsourceBatchCandidates()
  }

  function closeAgentModalOnlyContainer() {
    if (!isAgentModalOnly.value || typeof window === 'undefined' || window.parent === window) return
    window.parent.postMessage({ type: 'agent.schedulingViewClose' }, window.location.origin)
  }

  function cancelOutsourceBatch() {
    if (outsourceBatchSaving.value) return
    outsourceBatchRequestToken += 1
    outsourceBatchVisible.value = false
    outsourceBatchError.value = ''
    outsourceBatchLoading.value = false
    outsourceBatchCheckedKeys.value = []
    outsourceBatchProcessType.value = ''
    closeAgentModalOnlyContainer()
  }

  async function handleOutsourceBatchScopeChange() {
    outsourceBatchCheckedKeys.value = []
    if (outsourceBatchScope.value !== 'operation') {
      outsourceBatchProcessType.value = ''
      outsourceBatchProcessOptions.value = []
    }
    await loadOutsourceBatchCandidates()
  }

  async function handleOutsourceBatchProcessTypeChange(value) {
    outsourceBatchProcessType.value = String(value || '').trim()
    outsourceBatchCheckedKeys.value = []
    await loadOutsourceBatchCandidates()
  }

  function handleOutsourceBatchCheck(checkedKeys, event) {
    const rawCheckedKeys = Array.isArray(checkedKeys) ? checkedKeys : (checkedKeys?.checked || [])
    const eventNodeKey = String(event?.node?.key || '').trim()
    const eventNode = findOutsourceBatchNodeByKey(outsourceBatchTree.value, eventNodeKey)
    const leafKeySet = outsourceBatchLeafKeySet.value
    const selectedLeafKeys = new Set(
      rawCheckedKeys
        .map((key) => String(key || '').trim())
        .filter((key) => leafKeySet.has(key))
    )

    if (eventNode) {
      const targetLeafKeys = collectSelectableLeafKeys(eventNode)
      if (event.checked) {
        targetLeafKeys.forEach((key) => selectedLeafKeys.add(key))
      } else {
        targetLeafKeys.forEach((key) => selectedLeafKeys.delete(key))
      }
    }

    outsourceBatchCheckedKeys.value = Array.from(selectedLeafKeys)
  }

  async function confirmOutsourceBatch() {
    if (!outsourceBatchCheckedKeys.value.length) {
      message.warning(`请至少选择一个${OUTSOURCE_BATCH_SCOPE_LABELS[outsourceBatchScope.value] || '委外'}节点`)
      return
    }
    if (outsourceBatchSaving.value) return

    outsourceBatchSaving.value = true
    outsourceBatchError.value = ''
    try {
      const payload = {
        outsource_scope: outsourceBatchScope.value,
        selected_keys: outsourceBatchCheckedKeys.value,
      }
      const remark = String(outsourceBatchRemark.value || '').trim()
      if (remark) {
        payload.remark = remark
      }

      const { data } = await createOutsourceBatch(payload)

      if (!data?.success) {
        const conflictMessage = getOutsourceBatchConflictMessage(data?.conflicts)
        message.error([data?.error || '批次委外失败', conflictMessage].filter(Boolean).join('：'))
        return
      }

      const batchNo = String(data?.batch_no || '').trim()
      const itemCount = Number(data?.item_count || 0)
      const affectedRefs = Array.isArray(data?.affected_references) ? data.affected_references : []

      applyOutsourceBatchAffectedFlags(affectedRefs)
      outsourceBatchVisible.value = false
      outsourceBatchCheckedKeys.value = []
      outsourceBatchRemark.value = ''
      message.success(`批次委外创建成功${batchNo ? `：${batchNo}` : ''}${itemCount ? `，共 ${itemCount} 项` : ''}`)
      closeAgentModalOnlyContainer()

      Promise.allSettled([
        fetchDashboardOverview(),
        fetchDashboardOrders(orderPagination.value.current),
      ]).finally(() => {
        markSchedulingVersion()
      })
    } catch (error) {
      const responseData = error?.response?.data
      const conflictMessage = getOutsourceBatchConflictMessage(responseData?.conflicts)
      message.error([getOutsourceBatchCreateErrorMessage(error), conflictMessage].filter(Boolean).join('：'))
      if (error?.response?.status === 409) {
        await loadOutsourceBatchCandidates()
      }
    } finally {
      outsourceBatchSaving.value = false
    }
  }

  function cancelOutsource() {
    if (outsourceSaving.value) return
    outsourceModalVisible.value = false
    outsourcePendingRow.value = null
    outsourceScope.value = 'operation'
  }

  async function confirmOutsource() {
    const row = outsourcePendingRow.value
    if (!row?.reference) {
      message.warning('未找到工单号，无法执行委外')
      return
    }
    const shouldCreateOutsourceOrder = Boolean(outsourceCreateOrder.value || row?.is_outsourced)
    if (outsourceSaving.value) return

    outsourceSaving.value = true
    try {
      const payload = buildOutsourceRequestPayload(row, {
        create_outsource_order: shouldCreateOutsourceOrder,
        outsource_scope: canSelectPartOutsourceScope(row) ? outsourceScope.value : 'operation',
      })
      const { data } = await outsourceMachineScheduleTask(payload, {
        timeout: 15000,
      })
      if (!data?.success) {
        message.error(data?.error || '委外失败')
        return
      }

      ingestSchedulingLink(data?.link)
      const syncedOrderNos = Array.isArray(data?.outsource_order_nos)
        ? data.outsource_order_nos.filter(Boolean)
        : (data?.outsource_order_no ? [data.outsource_order_no] : [])
      const suffix = data?.outsource_order_synced
        ? (syncedOrderNos.length > 1
            ? `，${syncedOrderNos.length} 张委外单已同步`
            : `，委外单 ${syncedOrderNos[0] || data?.outsource_order_no || ''} 已同步`)
        : ''
      const affectedRefs = Array.isArray(data?.affected_references) && data.affected_references.length
        ? data.affected_references.map((value) => String(value || '').trim()).filter(Boolean)
        : [payload.reference]
      const defaultSuccessMessage = payload.outsource_scope === 'part'
        ? `零件委外同步成功，共 ${data?.affected_count || affectedRefs.length} 道工序`
        : '委外同步成功'
      message.success((data?.message || defaultSuccessMessage) + suffix)
      showVirtualSyncMessages(data)
      outsourceModalVisible.value = false
      outsourcePendingRow.value = null
      outsourceScope.value = 'operation'

      // 先本地打标，避免等待刷新接口期间按钮一直转圈。
      const affectedRefSet = new Set(affectedRefs)
      orderRows.value = orderRows.value.map((item) => {
        if (!affectedRefSet.has(String(item?.reference || '').trim())) return item
        return {
          ...item,
          is_outsourced: true,
        }
      })

      // 后台刷新，不阻塞当前交互。
      Promise.allSettled([
        fetchDashboardOverview(),
        fetchDashboardOrders(orderPagination.value.current),
      ]).finally(() => {
        markSchedulingVersion()
      })
    } catch (error) {
      message.error(getErrorMessage(error, '委外失败'))
    } finally {
      outsourceSaving.value = false
    }
  }

  async function clearLinkedContext() {
    orderPagination.value = {
      ...orderPagination.value,
      current: 1,
      pageSize: ORDER_PAGE_SIZE,
    }
    await replaceRouteQuery(router, route, {
      order: null,
      resource: null,
      project: null,
      mold: null,
      part: null,
      process: null,
    })
    await fetchDashboardOrders(1)
  }

  async function fetchDashboardOverview() {
    const { data } = await fetchDashboardOverviewApi()
    processTaskData.value = data.process_cards || {}
  }

  async function fetchDashboardOrders(page = orderPagination.value.current) {
    const requestUsesLinkedContext = hasLinkedContext.value
    const requestPage = requestUsesLinkedContext ? 1 : page
    const requestPageSize = requestUsesLinkedContext
      ? LINKED_CONTEXT_FETCH_PAGE_SIZE
      : orderPagination.value.pageSize
    const { data } = await fetchDashboardOrdersApi({
      filter: requestUsesLinkedContext ? 'all' : orderFilter.value,
      page: requestPage,
      page_size: requestPageSize,
    })
    orderRows.value = data.rows || []
    orderPagination.value = {
      ...orderPagination.value,
      current: requestUsesLinkedContext ? 1 : (data.page || requestPage),
      pageSize: requestUsesLinkedContext
        ? orderPagination.value.pageSize
        : (data.page_size || requestPageSize),
      total: data.total || 0,
    }
  }

  function openQualityModal(record) {
    if (!record?.reference) {
      message.warning('未找到工单号，无法执行质检')
      return
    }
    const qualityStatus = normalizeQualityStatus(record?.quality_status)
    if (qualityStatus === 'passed') {
      message.info('当前工序已质检通过')
      return
    }
    if (qualityStatus === 'failed') {
      message.info('当前工序已判定不合格')
      return
    }
    if (!canQualityAction(record)) {
      message.warning('请先完成当前工序，再执行质检')
      return
    }
    qualityPendingRow.value = { ...record }
    qualityResult.value = 'pass'
    qualityFailureDisposition.value = ''
    qualityRemark.value = ''
    qualityModalVisible.value = true
  }

  function cancelQuality() {
    if (qualitySaving.value) return
    qualityModalVisible.value = false
    qualityPendingRow.value = null
    qualityFailureDisposition.value = ''
  }

  async function confirmQuality() {
    const row = qualityPendingRow.value
    if (!row?.reference) {
      message.warning('未找到工单号，无法执行质检')
      return
    }
    if (qualityResult.value === 'fail' && !qualityFailureDisposition.value) {
      message.warning('请选择零件报废或零件返修')
      return
    }
    const remark = String(qualityRemark.value || '').trim()
    if (qualityResult.value === 'fail' && !remark) {
      message.warning('请填写不合格原因')
      return
    }
    if (qualitySaving.value) return

    qualitySaving.value = true
    orderActionLoading.value = {
      ...orderActionLoading.value,
      [row.reference]: 'quality',
    }

    try {
      const payload = {
        reference: row.reference,
        action: 'quality',
        quality_result: qualityResult.value,
        remark,
      }
      if (qualityResult.value === 'fail') {
        payload.failure_disposition = qualityFailureDisposition.value
      }
      const { data } = await runDashboardOrderAction(payload)
      ingestSchedulingLink(data?.link)
      message.success(data?.message || '质检提交成功')
      showVirtualSyncMessages(data)
      qualityModalVisible.value = false
      qualityPendingRow.value = null
      qualityFailureDisposition.value = ''
      await Promise.all([
        fetchDashboardOverview(),
        fetchDashboardOrders(orderPagination.value.current),
      ])
      markSchedulingVersion()
    } catch (error) {
      message.error(getErrorMessage(error, `${orderActionText.quality}失败`))
    } finally {
      qualitySaving.value = false
      const nextLoading = { ...orderActionLoading.value }
      delete nextLoading[row.reference]
      orderActionLoading.value = nextLoading
    }
  }

  function getOrderPageSize() {
    return ORDER_PAGE_SIZE
  }

  function showVirtualSyncMessages(data) {
    const syncMessages = Array.isArray(data?.syncMessages) ? data.syncMessages : []
    syncMessages.filter(Boolean).forEach((item) => {
      message.success(item)
    })
  }

  function changeOrderFilter(filterValue) {
    if (orderFilter.value === filterValue) return
    orderFilter.value = filterValue
    orderPagination.value = {
      ...orderPagination.value,
      current: 1,
      pageSize: getOrderPageSize(filterValue),
    }
    fetchDashboardOrders(1)
  }

  function handleOrderTableChange(pagination) {
    const nextPage = pagination?.current || 1
    if (nextPage === orderPagination.value.current) return
    orderPagination.value = {
      ...orderPagination.value,
      current: nextPage,
    }
    if (hasLinkedContext.value) return
    fetchDashboardOrders(nextPage)
  }

  async function handleOrderAction(record, action) {
    if (record?.is_outsourced && action !== 'finish') {
      message.warning('当前工单已委外，不能执行该操作')
      return
    }
    if (record?.start_blocked && action === 'start') {
      message.warning(getStartBlockedReason(record) || '上一顺序工序未全部完成，不能执行该操作')
      return
    }
    if (!canOrderAction(record, action)) return

    orderActionLoading.value = {
      ...orderActionLoading.value,
      [record.reference]: action,
    }

    try {
      const { data } = await runDashboardOrderAction({
        reference: record.reference,
        action,
      })
      ingestSchedulingLink(data?.link)
      message.success(data.message || `工单 ${record.reference} 已${orderActionText[action]}`)
      showVirtualSyncMessages(data)
      await Promise.all([
        fetchDashboardOverview(),
        fetchDashboardOrders(orderPagination.value.current),
      ])
      markSchedulingVersion()
    } catch (error) {
      if (isPartContextMismatchError(error)) {
        await clearStalePartContext()
        message.warning(getErrorMessage(error, `${orderActionText[action]}失败`))
        return
      }
      message.error(getErrorMessage(error, `${orderActionText[action]}失败`))
    } finally {
      const nextLoading = { ...orderActionLoading.value }
      delete nextLoading[record.reference]
      orderActionLoading.value = nextLoading
    }
  }

  async function fetchAll() {
    loading.value = true
    try {
      await Promise.all([
        fetchDashboardOverview(),
        fetchDashboardOrders(1),
      ])
      markSchedulingVersion()
    } catch (e) {
      processTaskData.value = {}
      orderRows.value = []
      orderPagination.value = { current: 1, pageSize: getOrderPageSize(), total: 0 }
    } finally {
      loading.value = false
    }
  }

  async function openRouteRequestedModal() {
    const modal = normalizeQueryValue(route.query.modal)
    if (modal !== 'outsource-batch') return
    await openOutsourceBatchModal()
  }

  onMounted(async () => {
    await fetchAll()
    await openRouteRequestedModal()
  })

  return {
    FULL_DATETIME_WIDTH,
    HEAT_TREATMENT_PROCESS_CODES,
    HEAT_TREATMENT_PROCESS_LABELS,
    LINKED_CONTEXT_FETCH_PAGE_SIZE,
    ORDER_PAGE_SIZE,
    OUTSOURCE_BATCH_SCOPE_LABELS,
    PROCESS_DEFS,
    QUALITY_FAILURE_DISPOSITION_OPTIONS,
    ReloadOutlined,
    applyOutsourceBatchAffectedFlags,
    canFinishOrder,
    canOpenHeatTreatmentOutsource,
    canOpenQualityModal,
    canOrderAction,
    canQualityAction,
    canSelectPartOutsourceScope,
    canStartBySequence,
    cancelOutsource,
    cancelOutsourceBatch,
    cancelQuality,
    changeOrderFilter,
    clearLinkedContext,
    clearStalePartContext,
    collectSelectableLeafKeys,
    confirmOutsource,
    confirmOutsourceBatch,
    confirmQuality,
    contextOrderFilter,
    contextResourceFilter,
    displayOrderStatus,
    fetchAll,
    fetchDashboardOrders,
    fetchDashboardOverview,
    formatBackendDateTime,
    formatOrderCellValue,
    filteredOrders,
    findOutsourceBatchNodeByKey,
    filterOutsourceBatchProcessOption,
    getErrorMessage,
    getOrderPageSize,
    getOrderStatusState,
    getOutsourceBatchConflictMessage,
    getOutsourceBatchCreateErrorMessage,
    getOutsourceModalAlertMessage,
    getOutsourceModalOkText,
    getOutsourceModalTitle,
    getQualityButtonText,
    getStartBlockedReason,
    handleOrderAction,
    handleOrderTableChange,
    handleOutsourceBatchCheck,
    handleOutsourceBatchProcessTypeChange,
    handleOutsourceBatchScopeChange,
    handleOutsourceStatusClick,
    hasLinkedContext,
    isDoneStatus,
    isHeatTreatmentProcess,
    isAgentModalOnly,
    isOrderActionLoading,
    isOrderDone,
    isOutsourceCreateOrderDisabled,
    isOutsourceLoading,
    isPartContextMismatchError,
    loadOutsourceBatchCandidates,
    loading,
    normalizeOrderStatus,
    normalizeOutsourceBatchProcessOptions,
    normalizeOutsourceBatchTreeNodes,
    normalizeProcessCode,
    normalizeQualityStatus,
    openOutsourceBatchModal,
    openOutsourceModal,
    openQualityModal,
    openRouteRequestedModal,
    orderActionLoading,
    orderActionText,
    orderArrivalColumnIndex,
    orderCols,
    orderFilter,
    orderPagination,
    orderRows,
    orderTableScrollX,
    orderTabs,
    outsourceBatchCheckedKeys,
    outsourceBatchCheckedLeafKeys,
    outsourceBatchError,
    outsourceBatchHelpText,
    outsourceBatchLeafKeySet,
    outsourceBatchLoading,
    outsourceBatchNo,
    outsourceBatchProcessOptions,
    outsourceBatchProcessType,
    outsourceBatchRemark,
    outsourceBatchRequestToken,
    outsourceBatchSaving,
    outsourceBatchScope,
    outsourceBatchStats,
    outsourceBatchTree,
    outsourceBatchVisible,
    outsourceCreateOrder,
    outsourceModalVisible,
    outsourcePendingRow,
    outsourceSaving,
    outsourceScope,
    processCards,
    processTaskData,
    qualityFailureDisposition,
    qualityModalVisible,
    qualityPendingRow,
    qualityRemark,
    qualityResult,
    qualitySaving,
    route,
    router,
    showAllCards,
    showQualityMetrics,
    showQualityUi,
    statusColor,
    statusText,
    tableOrderPagination,
    timeRange,
  }
}


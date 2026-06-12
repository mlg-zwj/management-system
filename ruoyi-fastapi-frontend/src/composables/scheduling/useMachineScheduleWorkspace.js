import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  fetchMachineSchedule,
  fetchMachineScheduleDetail,
  moveMachineScheduleTask,
  outsourceMachineScheduleTask,
} from '@/api/scheduling/machineSchedule'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { buildOutsourceContextSnapshot, buildOutsourceRequestPayload } from '@/utils/outsourceContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'
import {
  getMachineScheduleDisplayEnd,
  getMachineScheduleDisplayHours,
  getMachineScheduleDisplayStart,
} from './useMachineSchedulePresentation'

export function useMachineScheduleWorkspace() {
  const loading = ref(false)
  const saving = ref(false)
  const searchText = ref('')
  const dateRange = ref([
    dayjs(),
    dayjs(),
  ])
  const route = useRoute()
  const router = useRouter()
  const viewScale = ref('day')
  const machines = ref([])
  const machinePagination = ref({
    current: 1,
    pageSize: 8,
    total: 0,
  })
  const timeMin = ref(null)
  const timeMax = ref(null)
  const pageRef = ref(null)
  const pageHeight = ref(0)
  const panelBodyRef = ref(null)
  const rightPanelRef = ref(null)
  const timelineScrollRef = ref(null)
  const timelineVScrollRef = ref(null)
  const timelineViewportWidth = ref(0)
  const allExpanded = ref(true)
  const detailVisible = ref(false)
  const detailLoading = ref(false)
  const detailData = ref(null)
  const outsourceSaving = ref(false)
  const outsourceConfirmVisible = ref(false)
  const pendingOutsourceTask = ref(null)
  const outsourceFormCreateOrder = ref(true)
  const applyingRouteContext = ref(false)
  const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
    moduleName: 'machine-schedule',
    refresh: async () => {
      await fetchData()
    },
  })
  const routeMachineContext = computed(() => (
    normalizeQueryValue(route.query.resource)
    || normalizeQueryValue(route.query.machine)
    || ''
  ))
  const effectiveMachineFilter = computed(() => routeMachineContext.value || '')
  const pageStyle = computed(() => (
    pageHeight.value > 0
      ? { height: `${pageHeight.value}px` }
      : {}
  ))
  const detailPart = computed(() => detailData.value?.part || null)
  const detailTask = computed(() => detailData.value?.current_task || null)
  const detailResources = computed(() => detailData.value?.resources || [])
  const detailOperations = computed(() => detailData.value?.operations || [])
  const LABEL_GUTTER = 156

  const timelineWidth = computed(() => {
    // 根据刻度和时间范围动态计算宽度，确保每个 tick 至少 80px
    const { min, max } = timeRange.value
    const span = max - min
    const stepMap = { '4h': 14400000, half: 43200000, day: 86400000 }
    const step = stepMap[viewScale.value] || 86400000
    const tickCount = Math.ceil(span / step)
    const minPerTickMap = { '4h': 108, half: 72, day: 56 }
    const minPerTick = minPerTickMap[viewScale.value] || 56
    const contentWidth = Math.max(
      tickCount * minPerTick,
      Math.max((timelineViewportWidth.value || 0) - LABEL_GUTTER, 0),
      320
    )
    return contentWidth + LABEL_GUTTER
  })

  const STAGE_MAP = {
    S: 'CNC开粗', SS: 'CNC精铣', SS_PIN: 'CNC精铣-拼料',
    Z: '钻床', X: '铣床',
    CM: '粗磨', JM: '精磨', M: '大水磨', PM: '拼磨',
    YM: '小磨床', MZ: '磨直角',
    PTR: '普通热处理', ZKR: '真空热处理', SL: '深冷热处理', CSL: '超深冷热处理',
    CK: '车床',
    WZ: '中丝', WC: '快丝', WE: '慢丝',
    DK: '雕刻', EDM: '放电加工',
    QC: '质检', BH: '补焊', DH: '点焊', PG: '抛光', DG: '攻牙',
    NH: '氮化', CJNH: '超级氮化', PVD: 'PVD', DYG: '镀硬铬', DLC: 'DLC', NHGL: '氮化铬铝',
  }
  const COLOR_MAP = {
    S: '#1677ff', SS: '#2f54eb', SS_PIN: '#4096ff',
    Z: '#8c8c8c', X: '#597ef7',
    CM: '#52c41a', JM: '#73d13d', M: '#389e0d', PM: '#95de64',
    YM: '#b7eb8f', MZ: '#d9f7be',
    PTR: '#cf1322', ZKR: '#a8071a', SL: '#ff4d4f', CSL: '#ff7875',
    CK: '#13c2c2',
    WZ: '#faad14', WC: '#ffc53d', WE: '#fa8c16',
    DK: '#722ed1', EDM: '#9254de',
    QC: '#bfbfbf', BH: '#d48806', DH: '#d48806', PG: '#eb2f96', DG: '#8c8c8c',
    NH: '#cf1322', CJNH: '#cf1322', PVD: '#cf1322', DYG: '#cf1322', DLC: '#cf1322', NHGL: '#cf1322',
  }
  const HEAT_TREATMENT_PROCESS_CODES = new Set(['PTR', 'ZKR', 'SL', 'CSL', 'NH', 'CJNH', 'PVD', 'DYG', 'DLC', 'NHGL', 'WW'])
  const HEAT_TREATMENT_PROCESS_LABELS = ['热处理', '真空热处理', '普通热处理', '深冷', '氮化', '镀硬铬', 'DLC', 'PVD']

  function stageLabel(pt) { return STAGE_MAP[pt] || pt || '-' }
  function normalizeProcessCode(value) { return String(value || '').trim().toUpperCase() }
  function isHeatTreatmentProcess(task) {
    const processCode = normalizeProcessCode(task?.process_type)
    const processLabel = String(stageLabel(task?.process_type) || '').trim()
    const operationName = String(task?.operation || task?.operation_id || '').trim()
    return (
      HEAT_TREATMENT_PROCESS_CODES.has(processCode)
      || HEAT_TREATMENT_PROCESS_LABELS.some((label) => processLabel.includes(label) || operationName.includes(label))
    )
  }
  function canOpenHeatTreatmentOutsource(task) {
    return Boolean(task?.reference) && Boolean(task?.is_outsourced) && isHeatTreatmentProcess(task)
  }
  function getOutsourceModalTitle() {
    return pendingOutsourceTask.value?.is_outsourced ? '委外信息' : '确认委外'
  }
  function getOutsourceModalAlertMessage() {
    return pendingOutsourceTask.value?.is_outsourced
      ? '当前工单已委外，可补充同步委外单据。'
      : '确认后将同步委外标记；可选同步生成委外单据。'
  }
  function getOutsourceModalOkText() {
    return pendingOutsourceTask.value?.is_outsourced ? '保存' : '确认委外'
  }
  function isOutsourceCreateOrderDisabled() {
    return Boolean(pendingOutsourceTask.value?.is_outsourced)
  }
  function processColor(pt) {
    if (!pt) return 'default'
    if (['PTR', 'ZKR', 'SL', 'CSL', 'NH', 'CJNH', 'PVD', 'DYG', 'DLC', 'NHGL'].includes(pt)) return 'red'
    if (['S', 'SS', 'SS_PIN', 'X'].includes(pt)) return 'blue'
    if (['CM', 'JM', 'M', 'PM', 'YM', 'MZ'].includes(pt)) return 'green'
    if (['EDM', 'DK', 'WE', 'WZ', 'WC'].includes(pt)) return 'orange'
    return 'default'
  }
  function barColor(pt, outsourced) {
    if (outsourced) return 'repeating-linear-gradient(45deg, #cf1322, #cf1322 4px, #ff7875 4px, #ff7875 8px)'
    return COLOR_MAP[pt] || '#1677ff'
  }
  function shortName(name) {
    if (!name) return '-'
    const p = name.split('-')
    return p.length > 1 ? p.slice(1).join('-') : name
  }
  function taskDomKey(machineName, task, idx) {
    const raw = `${machineName || 'na'}_${task?.reference || task?.item || idx}_${idx}`
    return raw.replace(/[^a-zA-Z0-9_-]/g, '_')
  }
  function fmtDate(d) { return d ? dayjs(d).format('MM/DD HH:mm') : '-' }
  function formatLoadRate(value) {
    const numeric = Number(value)
    return Number.isFinite(numeric) ? `${numeric.toFixed(1)}%` : '-'
  }
  function statusColor(s) {
    return {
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
      pending: '待排',
      scheduled: '已排',
      running: '执行中',
      paused: '暂停中',
      sendback: '已派回',
      completed: '完成',
      canceled: '已取消',
      proposed: '待排',
      approved: '已批',
      confirmed: '确认',
      closed: '关闭',
    }[s] || s || '待排'
  }
  function machineLoadRate(machine) {
    const days = selectedWindowDays.value
    const capacityHours = 24 * days
    const totalHours = Number(machine?.total_hours || 0)
    if (!capacityHours) return 0
    return Math.round((totalHours / capacityHours) * 1000) / 10
  }
  function sameDayRange(left, right) {
    if (!left && !right) return true
    if (!left || !right || left.length !== right.length) return false
    return left.every((value, index) => {
      const other = right[index]
      if (!value && !other) return true
      if (!value || !other) return false
      return dayjs(value).format('YYYY-MM-DD') === dayjs(other).format('YYYY-MM-DD')
    })
  }
  function applyRouteContext() {
    applyingRouteContext.value = true
    const routeSearch = normalizeQueryValue(route.query.search) || ''
    searchText.value = routeSearch && routeSearch !== effectiveMachineFilter.value ? routeSearch : ''
    const routeFrom = normalizeQueryValue(route.query.from)
    const routeTo = normalizeQueryValue(route.query.to)
    if (routeFrom && routeTo && dayjs(routeFrom).isValid() && dayjs(routeTo).isValid()) {
      const nextRange = [dayjs(routeFrom), dayjs(routeTo)]
      if (!sameDayRange(dateRange.value, nextRange)) {
        dateRange.value = nextRange
      }
    }
    const routePage = Number(normalizeQueryValue(route.query.page) || 1)
    const routePageSize = Number(normalizeQueryValue(route.query.page_size) || machinePagination.value.pageSize || 8)
    machinePagination.value.current = Number.isFinite(routePage) && routePage > 0 ? routePage : 1
    machinePagination.value.pageSize = Number.isFinite(routePageSize) && routePageSize > 0 ? routePageSize : 8
    nextTick(() => {
      applyingRouteContext.value = false
    })
  }

  function formatHours(hours) {
    const value = Number(hours)
    return Number.isFinite(value) ? `${value.toFixed(1)}h` : '-'
  }

  function taskFaceName(taskLike) {
    return String(taskLike?.face_name || '').trim()
  }

  function displayTaskStart(task) {
    return getMachineScheduleDisplayStart(task)
  }

  function displayTaskEnd(task) {
    return getMachineScheduleDisplayEnd(task)
  }

  function displayTaskHours(task) {
    return getMachineScheduleDisplayHours(task)
  }


  function updatePageHeight() {
    if (typeof window === 'undefined') return
    const el = pageRef.value
    if (!el) return
    const rect = el.getBoundingClientRect()
    pageHeight.value = Math.max(Math.floor(window.innerHeight - rect.top - 12), 420)
    timelineViewportWidth.value = Math.max(
      timelineScrollRef.value?.clientWidth || rightPanelRef.value?.clientWidth || 0,
      0
    )
  }
  function focusTaskContext(machine, task) {
    replaceRouteQuery(router, route, {
      resource: machine?.name,
      order: task?.reference,
      part: task?.item,
      mold: task?.mold_code,
      project: task?.project_code,
      process: stageLabel(task?.process_type) || null,
    })
  }
  function clearResourceContext(event) {
    event?.preventDefault?.()
    replaceRouteQuery(router, route, {
      resource: null,
      machine: null,
    })
  }

  async function openTaskDetail(machine, task) {
    if (!task?.reference && !task?.item) return

    detailVisible.value = true
    detailLoading.value = true
    detailData.value = {
      part: {
        item: task?.item || '',
        description: '',
        mold_code: task?.mold_code || '',
        project_code: task?.project_code || '',
        category: '',
        subcategory: '',
        plan_type: '',
      },
      current_task: {
        reference: task?.reference || '',
        item: task?.item || '',
        process_type: task?.process_type || '',
        resource: machine?.name || '',
        resource_desc: '',
        resource_category: machine?.type || '',
        resource_workshop: '',
        quantity: task?.quantity ?? null,
        hours: task?.hours ?? null,
        status: task?.status || '',
        is_outsourced: Boolean(task?.is_outsourced),
        startdate: task?.startdate || '',
        enddate: task?.enddate || '',
      },
      resources: machine?.name ? [{
        name: machine.name,
        description: '',
        category: machine?.type || '',
        workshop: '',
      }] : [],
      operations: [],
    }

    try {
      const { data } = await fetchMachineScheduleDetail({
        reference: task?.reference || undefined,
        item: task?.item || undefined,
      })
      detailData.value = data
    } catch (e) {
      message.error('Load detail failed: ' + (e.response?.data?.error || e.message))
    } finally {
      detailLoading.value = false
    }
  }

  async function submitOutsource(payload) {
    const reference = payload?.reference
    if (!reference) {
      message.warning('未找到工单号，无法执行委外')
      return
    }
    if (outsourceSaving.value) return

    outsourceSaving.value = true
    try {
      const { data } = await outsourceMachineScheduleTask(payload)
      if (!data?.success) {
        message.error(data?.error || '委外失败')
        return
      }

      ingestSchedulingLink(data?.link)
      const suffix = data?.outsource_order_synced
        ? `，委外单 ${data?.outsource_order_no || ''} 已同步`
        : ''
      message.success((data?.message || '委外同步成功') + suffix)
      const syncMessages = Array.isArray(data?.syncMessages) ? data.syncMessages : []
      syncMessages.filter(Boolean).forEach((item) => {
        message.success(item)
      })
      outsourceConfirmVisible.value = false
      pendingOutsourceTask.value = null
      detailVisible.value = false
      detailData.value = null
      await fetchData()
    } catch (e) {
      message.error('委外失败: ' + (e.response?.data?.error || e.message))
    } finally {
      outsourceSaving.value = false
    }
  }

  async function handleOutsourceClick() {
    const currentTask = detailTask.value
    if (!currentTask?.reference) {
      message.warning('未找到工单号，无法执行委外')
      return
    }
    if (currentTask?.is_outsourced && !canOpenHeatTreatmentOutsource(currentTask)) {
      message.info('当前工序已委外')
      return
    }
    const snapshotTask = buildOutsourceContextSnapshot(currentTask, {
      reference: currentTask.reference,
      order: currentTask.reference,
      process: stageLabel(currentTask.process_type),
      part_code: detailPart.value?.item || currentTask.item || '',
      mold_code: detailPart.value?.mold_code || '',
      project_code: detailPart.value?.project_code || '',
      quantity: currentTask.quantity ?? null,
      hours: currentTask.hours ?? null,
      status: currentTask.status || '',
      startdate: currentTask.startdate || '',
      enddate: currentTask.enddate || '',
      is_outsourced: Boolean(currentTask.is_outsourced),
    })
    pendingOutsourceTask.value = snapshotTask
    outsourceFormCreateOrder.value = true
    outsourceConfirmVisible.value = true
  }

  function cancelOutsource() {
    if (outsourceSaving.value) return
    outsourceConfirmVisible.value = false
  }

  async function confirmOutsource() {
    const task = pendingOutsourceTask.value
    if (!task?.reference) {
      message.warning('未找到工单号，无法执行委外')
      return
    }
    const shouldCreateOutsourceOrder = Boolean(outsourceFormCreateOrder.value || task?.is_outsourced)

    const payload = buildOutsourceRequestPayload(task, {
      create_outsource_order: shouldCreateOutsourceOrder,
    })
    await submitOutsource(payload)
  }

  function toggleAll() { allExpanded.value = !allExpanded.value; machines.value.forEach(m => { m.expanded = allExpanded.value }); nextTick(() => calcBars()) }
  function toggleMachine(m) { m.expanded = !m.expanded; nextTick(() => calcBars()) }

  const loadRate = computed(() => {
    let cap = 0, used = 0
    const days = selectedWindowDays.value
    machines.value.forEach(m => { cap += 24 * days; used += Number(m.total_hours || 0) })
    return cap > 0 ? Math.round((used / cap) * 1000) / 10 : 0
  })

  // ── 时间轴计算 ──
  const selectedTimeRange = computed(() => {
    const [start, end] = dateRange.value || []
    if (!start || !end) return null
    return {
      min: dayjs(start).startOf('day').valueOf(),
      max: dayjs(end).endOf('day').valueOf(),
    }
  })
  const selectedWindowDays = computed(() => {
    const [start, end] = dateRange.value || []
    if (start && end) {
      return Math.max(dayjs(end).startOf('day').diff(dayjs(start).startOf('day'), 'day') + 1, 1)
    }
    const span = Math.max(timeRange.value.max - timeRange.value.min, 0)
    return Math.max(Math.ceil(span / 86400000), 1)
  })
  const timeRange = computed(() => {
    if (selectedTimeRange.value) {
      const { min, max } = selectedTimeRange.value
      return max > min ? { min, max } : { min, max: min + 3600000 }
    }
    let min = timeMin.value ? new Date(timeMin.value).getTime() : Date.now()
    let max = timeMax.value ? new Date(timeMax.value).getTime() : Date.now() + 86400000 * 30
    const pad = (max - min) * 0.05 || 86400000
    return { min: min - pad, max: max + pad }
  })
  function timeToX(ts) {
    const { min, max } = timeRange.value
    const usableWidth = Math.max(timelineWidth.value - LABEL_GUTTER, 1)
    return max <= min ? LABEL_GUTTER : LABEL_GUTTER + ((ts - min) / (max - min)) * usableWidth
  }
  function xToTime(x) {
    const { min, max } = timeRange.value
    const usableWidth = Math.max(timelineWidth.value - LABEL_GUTTER, 1)
    const clampedX = Math.max(x - LABEL_GUTTER, 0)
    return min + (clampedX / usableWidth) * (max - min)
  }
  function alignTickStart(minValue) {
    const base = dayjs(minValue)
    if (viewScale.value === 'day') return base.startOf('day')
    if (viewScale.value === 'half') {
      const aligned = base.startOf('day').add(base.hour() < 12 ? 0 : 12, 'hour')
      return aligned.valueOf() < minValue ? aligned.add(12, 'hour') : aligned
    }
    const aligned = base.startOf('day').add(Math.floor(base.hour() / 4) * 4, 'hour').startOf('hour')
    return aligned.valueOf() < minValue ? aligned.add(4, 'hour') : aligned
  }
  function nextTickPoint(value) {
    if (viewScale.value === 'day') return value.add(1, 'day')
    if (viewScale.value === 'half') return value.add(12, 'hour')
    return value.add(4, 'hour')
  }
  const timeTicks = computed(() => {
    const { min, max } = timeRange.value
    const ticks = []
    let cursor = alignTickStart(min)
    while (cursor.valueOf() < max) {
      const next = nextTickPoint(cursor)
      const startTs = cursor.valueOf()
      const x = timeToX(startTs)
      const fmt = viewScale.value === 'day' ? cursor.format('MM/DD') : cursor.format('MM/DD HH:mm')
      ticks.push({
        key: startTs,
        left: x,
        width: Math.max(timeToX(next.valueOf()) - x, 1),
        text: fmt,
      })
      cursor = next
    }
    return ticks
  })

  // ── 拖拽逻辑 ──
  const dragging = ref(false)
  const dragMachine = ref('')
  const dragIdx = ref(-1)
  const dragLeft = ref(0)
  const dragOffset = ref(0)
  const dragOrigLeft = ref(0)
  const dragTask = ref(null)
  const dragInfo = ref(null)
  const confirmVisible = ref(false)
  const pendingDrag = ref(null)
  let autoScrollTimer = null
  let lastMouseX = 0
  const AUTO_SCROLL_ZONE = 60
  const AUTO_SCROLL_SPEED = 10

  function isDragging(machineName, idx) {
    return dragging.value && dragMachine.value === machineName && dragIdx.value === idx
  }

  // 鼠标 clientX → 时间轴内容区绝对 x 坐标
  function clientXToContentX(clientX) {
    const scrollEl = timelineScrollRef.value
    if (!scrollEl) return clientX
    const rect = scrollEl.getBoundingClientRect()
    return clientX - rect.left + scrollEl.scrollLeft
  }

  function onDragStart(e, machine, task, idx) {
    if (['completed', 'closed', 'canceled'].includes(task.status)) return
    dragging.value = true
    dragMachine.value = machine.name
    dragIdx.value = idx
    dragTask.value = task
    dragLeft.value = task._barLeft
    dragOrigLeft.value = task._barLeft
    dragOffset.value = clientXToContentX(e.clientX) - task._barLeft
    lastMouseX = e.clientX
    dragInfo.value = null
    task._origStart = task.startdate
    task._origEnd = task.enddate
    document.body.style.cursor = 'grabbing'
    document.body.style.userSelect = 'none'
    document.addEventListener('mousemove', onDragMove)
    document.addEventListener('mouseup', onDragEnd)
  }

  function updateDragPosition(clientX) {
    const contentX = clientXToContentX(clientX)
    const minLeft = LABEL_GUTTER + 4
    const newLeft = Math.max(minLeft, Math.min(timelineWidth.value - 10, contentX - dragOffset.value))
    dragLeft.value = newLeft
    const task = dragTask.value
    if (task && task._origStart && task._origEnd) {
      const dur = new Date(task._origEnd).getTime() - new Date(task._origStart).getTime()
      const ns = xToTime(newLeft)
      dragInfo.value = {
        task, machine: dragMachine.value,
        newStart: dayjs(ns).format('MM/DD HH:mm'),
        newEnd: dayjs(ns + dur).format('MM/DD HH:mm'),
        newStartTs: ns, newEndTs: ns + dur,
      }
    }
  }

  function onDragMove(e) {
    if (!dragging.value) return
    lastMouseX = e.clientX
    updateDragPosition(e.clientX)

    const scrollEl = timelineScrollRef.value
    if (scrollEl) {
      const rect = scrollEl.getBoundingClientRect()
      const mouseInContainer = e.clientX - rect.left
      const containerWidth = rect.width
      clearAutoScroll()
      if (mouseInContainer > containerWidth - AUTO_SCROLL_ZONE) {
        autoScrollTimer = setInterval(() => {
          scrollEl.scrollLeft += AUTO_SCROLL_SPEED
          updateDragPosition(lastMouseX)
        }, 16)
      } else if (mouseInContainer < AUTO_SCROLL_ZONE) {
        autoScrollTimer = setInterval(() => {
          scrollEl.scrollLeft -= AUTO_SCROLL_SPEED
          updateDragPosition(lastMouseX)
        }, 16)
      }
    }
  }

  function clearAutoScroll() {
    if (autoScrollTimer) {
      clearInterval(autoScrollTimer)
      autoScrollTimer = null
    }
  }

  function onDragEnd() {
    if (!dragging.value) return
    clearAutoScroll()
    document.removeEventListener('mousemove', onDragMove)
    document.removeEventListener('mouseup', onDragEnd)
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    dragging.value = false
    if (Math.abs(dragLeft.value - dragOrigLeft.value) < 5) {
      dragInfo.value = null
      return
    }
    if (dragInfo.value) {
      pendingDrag.value = { ...dragInfo.value }
      confirmVisible.value = true
    }
  }

  async function confirmDrag() {
    if (!pendingDrag.value) return
    saving.value = true
    const pd = pendingDrag.value
    try {
      const res = await moveMachineScheduleTask({
        reference: pd.task.reference,
        new_start: new Date(pd.newStartTs).toISOString(),
        new_end: new Date(pd.newEndTs).toISOString(),
        machine: pd.machine,
      })
      if (res.data.success) {
        ingestSchedulingLink(res.data?.link)
        const cascaded = res.data.cascaded_count || 0
        message.success(cascaded > 0 ? `已调整，级联顺延 ${cascaded} 个后续任务` : '已调整排程')
        await fetchData()
      } else {
        message.error(res.data.error || '调整失败')
      }
    } catch (e) {
      message.error('调整失败: ' + (e.response?.data?.error || e.message))
    } finally {
      saving.value = false
      confirmVisible.value = false
      pendingDrag.value = null
      dragInfo.value = null
    }
  }

  function cancelDrag() {
    confirmVisible.value = false
    pendingDrag.value = null
    dragInfo.value = null
    nextTick(() => calcBars())
  }

  // ── 数据加载 ──
  async function fetchData() {
    loading.value = true
    try {
      const params = {}
      if (dateRange.value && dateRange.value[0]) params.from = dayjs(dateRange.value[0]).format('YYYY-MM-DD')
      if (dateRange.value && dateRange.value[1]) params.to = dayjs(dateRange.value[1]).format('YYYY-MM-DD')
      if (effectiveMachineFilter.value) params.resource = effectiveMachineFilter.value
      if (searchText.value) params.search = searchText.value
      params.page = machinePagination.value.current
      params.page_size = machinePagination.value.pageSize

      const res = await fetchMachineSchedule(params)
      const data = res.data
      timeMin.value = data.time_min
      timeMax.value = data.time_max
      machinePagination.value.total = data.total || 0
      machinePagination.value.current = data.page || machinePagination.value.current
      machinePagination.value.pageSize = data.page_size || machinePagination.value.pageSize
      machines.value = (data.machines || []).map(m => ({
        ...m, expanded: allExpanded.value, _barLeft: null, _barWidth: 0,
        tasks: m.tasks.map(t => ({
          ...t, _barLeft: null, _barWidth: 0, _origStart: t.startdate, _origEnd: t.enddate,
        })),
      }))
      nextTick(() => calcBars())
      markSchedulingVersion()
    } catch (e) {
      message.error('加载失败: ' + (e.response?.data?.error || e.message))
    } finally { loading.value = false }
  }

  function handlePageChange(page, pageSize) {
    machinePagination.value.current = page
    machinePagination.value.pageSize = pageSize
    replaceRouteQuery(router, route, {
      page,
      page_size: pageSize,
    })
    fetchData()
  }

  function resetAndFetch() {
    machinePagination.value.current = 1
    replaceRouteQuery(router, route, {
      search: searchText.value || null,
      from: dateRange.value && dateRange.value[0] ? dayjs(dateRange.value[0]).format('YYYY-MM-DD') : null,
      to: dateRange.value && dateRange.value[1] ? dayjs(dateRange.value[1]).format('YYYY-MM-DD') : null,
      page: 1,
      page_size: machinePagination.value.pageSize,
    })
    fetchData()
  }

  function calcBars() {
    machines.value.forEach(m => {
      let mMin = Infinity, mMax = -Infinity
      m.tasks.forEach(t => {
        const start = displayTaskStart(t)
        const end = displayTaskEnd(t)
        if (start && end) {
          const s = new Date(start).getTime()
          const e = new Date(end).getTime()
          t._barLeft = timeToX(s)
          t._barWidth = Math.max(timeToX(e) - t._barLeft, 6)
          if (s < mMin) mMin = s
          if (e > mMax) mMax = e
        }
      })
      if (mMin !== Infinity) {
        m._barLeft = timeToX(mMin)
        m._barWidth = Math.max(timeToX(mMax) - m._barLeft, 8)
      }
    })
  }

  watch([dateRange, viewScale], () => {
    if (applyingRouteContext.value) return
    resetAndFetch()
  })
  watch(
    () => route.fullPath,
    () => nextTick(() => updatePageHeight())
  )
  watch(
    () => [route.query.resource, route.query.machine, route.query.order, route.query.part, route.query.mold, route.query.project, route.query.search, route.query.from, route.query.to, route.query.page, route.query.page_size],
    async () => {
      applyRouteContext()
      if (!loading.value) {
        machinePagination.value.current = 1
        await fetchData()
      }
    }
  )
  onMounted(() => {
    applyRouteContext()
    nextTick(() => updatePageHeight())
    window.addEventListener('resize', updatePageHeight)
    fetchData()
  })
  onUnmounted(() => {
    window.removeEventListener('resize', updatePageHeight)
  })

  return {
    AUTO_SCROLL_SPEED,
    AUTO_SCROLL_ZONE,
    COLOR_MAP,
    HEAT_TREATMENT_PROCESS_CODES,
    HEAT_TREATMENT_PROCESS_LABELS,
    LABEL_GUTTER,
    ReloadOutlined,
    STAGE_MAP,
    alignTickStart,
    allExpanded,
    applyRouteContext,
    applyingRouteContext,
    autoScrollTimer,
    barColor,
    calcBars,
    canOpenHeatTreatmentOutsource,
    cancelDrag,
    cancelOutsource,
    clearAutoScroll,
    clearResourceContext,
    clientXToContentX,
    confirmDrag,
    confirmOutsource,
    confirmVisible,
    dateRange,
    detailData,
    detailLoading,
    detailOperations,
    detailPart,
    detailResources,
    detailTask,
    detailVisible,
    displayTaskEnd,
    displayTaskHours,
    displayTaskStart,
    dragIdx,
    dragInfo,
    dragLeft,
    dragMachine,
    dragOffset,
    dragOrigLeft,
    dragTask,
    dragging,
    effectiveMachineFilter,
    fetchData,
    fmtDate,
    focusTaskContext,
    formatHours,
    formatLoadRate,
    getOutsourceModalAlertMessage,
    getOutsourceModalOkText,
    getOutsourceModalTitle,
    handleOutsourceClick,
    handlePageChange,
    isDragging,
    isHeatTreatmentProcess,
    isOutsourceCreateOrderDisabled,
    lastMouseX,
    loadRate,
    loading,
    machineLoadRate,
    machinePagination,
    machines,
    nextTickPoint,
    normalizeProcessCode,
    onDragEnd,
    onDragMove,
    onDragStart,
    openTaskDetail,
    outsourceConfirmVisible,
    outsourceFormCreateOrder,
    outsourceSaving,
    pageHeight,
    pageRef,
    pageStyle,
    panelBodyRef,
    pendingDrag,
    pendingOutsourceTask,
    processColor,
    resetAndFetch,
    rightPanelRef,
    route,
    routeMachineContext,
    router,
    sameDayRange,
    saving,
    searchText,
    selectedTimeRange,
    selectedWindowDays,
    shortName,
    stageLabel,
    statusColor,
    statusText,
    submitOutsource,
    taskDomKey,
    taskFaceName,
    timeMax,
    timeMin,
    timeRange,
    timeTicks,
    timeToX,
    timelineScrollRef,
    timelineVScrollRef,
    timelineViewportWidth,
    timelineWidth,
    toggleAll,
    toggleMachine,
    updateDragPosition,
    updatePageHeight,
    viewScale,
    xToTime,
  }
}


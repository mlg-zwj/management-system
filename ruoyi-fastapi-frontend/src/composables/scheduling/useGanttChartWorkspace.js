import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { message } from 'ant-design-vue'
import dayjs from 'dayjs'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import {
  fetchGanttBars,
  fetchGanttPlan,
  fetchPreplanResult,
  fetchPreplanSessions,
  moveGanttOperation,
} from '@/api/scheduling/gantt'
import { normalizeQueryValue, replaceRouteQuery } from '@/utils/schedulingContext'
import { useSchedulingAutoRefresh } from '@/utils/schedulingLink'
import {
  buildGanttPlanSelectionQuery,
  resolveGanttBarsRequestParams,
} from '@/utils/scheduling/ganttRouteContext'

export function useGanttChartWorkspace() {
  const loading = ref(false)
  const displayMode = ref('gantt')
  const filterProject = ref(null)
  const filterMold = ref(null)
  const selectedParts = ref([])
  const selectedPlanMold = ref(null)
  const honorRouteMoldSelection = ref(false)
  const ganttLeftRef = ref(null)
  const ganttRightRef = ref(null)
  const planPage = ref(1)
  const planPageSize = 15
  const scaleNum = ref(1)
  const scaleUnit = ref('d')
  const saving = ref(false)
  const draggingBarKey = ref('')
  const dragLeft = ref(0)
  const dragOffset = ref(0)
  const dragOrigLeft = ref(0)
  const dragRow = ref(null)
  const pendingMove = ref(null)
  const confirmVisible = ref(false)
  const preplanLoading = ref(false)
  const preplanError = ref('')
  const preplanSession = ref(null)
  const preplanTasks = ref([])
  const preplanSessionCandidates = ref([])
  const autoPreplanSessionId = ref('')
  const route = useRoute()
  const router = useRouter()
  const showFormalRowsByMold = ref(false)
  const { markSchedulingVersion, ingestSchedulingLink } = useSchedulingAutoRefresh({
    moduleName: 'gantt',
    refresh: async () => {
      await fetchData()
    },
  })

  const stages = ['CNC开粗', 'CNC精铣', '大水磨', '粗磨', '精磨', '小磨床', '慢丝', '中丝', '放电加工', '普通热处理', '真空热处理', '钻床', '攻牙']

  const projectList = ref([])
  const allMoldList = ref([])
  const planRows = ref([])
  const ganttData = ref([])
  const allParts = ref([])  // 当前模具下的所有零件

  // 根据自定义刻度计算 step(ms), 最小像素, 格式
  const UNIT_MS = { h: 3600000, d: 86400000, w: 86400000 * 7 }
  const scaleStep = computed(() => (scaleNum.value || 1) * (UNIT_MS[scaleUnit.value] || 86400000))
  const scaleFmt = computed(() => scaleUnit.value === 'h' ? 'MM/DD HH:mm' : 'MM/DD')
  const scaleMinPx = computed(() => scaleUnit.value === 'h' ? 76 : 56)

  // 动态计算甘特图宽度
  const ganttWidth = computed(() => {
    const { min, max } = timeRange.value
    const range = max - min
    if (range <= 0) return 1200
    const tickCount = Math.ceil(range / scaleStep.value)
    return Math.max(tickCount * scaleMinPx.value, 800)
  })

  // 模具筛选列表 (跟随项目筛选)
  const moldFilterList = computed(() => {
    if (filterProject.value) {
      return allMoldList.value.filter(m => m.startsWith(filterProject.value))
    }
    return allMoldList.value
  })

  // 零件选项
  const partOptions = computed(() => {
    return allParts.value.map(p => ({ value: p, label: p.split('-').slice(1).join('-') || p }))
  })

  const filteredPlanRows = computed(() => {
    let rows = planRows.value
    if (filterProject.value) rows = rows.filter(r => r.project === filterProject.value)
    if (filterMold.value) rows = rows.filter(r => r.mold === filterMold.value)
    return rows
  })

  const pagedPlanRows = computed(() => {
    const start = (planPage.value - 1) * planPageSize
    return filteredPlanRows.value.slice(start, start + planPageSize)
  })

  // === 甘特图计算 ===
  const statusColorMap = {
    running: '#52c41a',
    paused: '#fa8c16',
    scheduled: '#1677ff',
    sendback: '#d4b106',
    completed: '#8c8c8c',
    canceled: '#ff4d4f',
    confirmed: '#52c41a',
    proposed: '#1677ff',
    closed: '#ff4d4f',
  }
  const statusTextMap = {
    running: '执行中',
    paused: '暂停中',
    scheduled: '计划中',
    approved: '已批准',
    sendback: '已派回',
    completed: '已完成',
    canceled: '已取消',
    confirmed: '已确认',
    proposed: '计划中',
    closed: '已关闭',
    outsourced: '委外',
  }
  const PREPLAN_RISK_COLOR_MAP = {
    high: '#ff4d4f',
    medium: '#fa8c16',
    low: '#13c2c2',
  }
  const PREPLAN_RISK_TEXT_MAP = {
    high: '高风险',
    medium: '中风险',
    low: '低风险',
  }
  const PROCESS_STAGE_MAP = {
    S: 'CNC开粗',
    SS: 'CNC精铣',
    CM: '粗磨',
    JM: '精磨',
    M: '大水磨',
    PM: '拼磨',
    YM: '小磨床',
    MZ: '磨直角',
    WE: '慢丝',
    WZ: '中丝',
    WC: '快丝',
    EDM: '放电加工',
    DK: '雕刻',
    Z: '钻床',
    DG: '攻牙',
    CK: '车床',
    X: '铣床',
    PTR: '普通热处理',
    ZKR: '真空热处理',
    SL: '深冷处理',
    CSL: '超深冷处理',
    QC: '质检',
    BH: '钳工-合模',
    DH: '钳工-打合',
    PG: '抛光',
    NH: '氮化',
    CJNH: '超级氮化',
    PVD: 'PVD涂层',
    DYG: '镀硬铬',
    DLC: 'DLC涂层',
    NHGL: '氮化+抛光',
  }
  const activePreplanSessionId = computed(() => normalizeQueryValue(route.query.preplan_session))
  const effectivePreplanSessionId = computed(() => activePreplanSessionId.value || autoPreplanSessionId.value || '')
  const preplanSessionOptions = computed(() =>
    (preplanSessionCandidates.value || []).map((item) => ({
      value: item.session_id,
      label: item.session_code || String(item.session_id || '').trim(),
    }))
  )
  const preplanWorkerWarningSummary = computed(() => (
    preplanSession.value?.summary?.worker_warning_summary || {
      resource_idle_violations: [],
      worker_conflicts: [],
      warning_count: 0,
    }
  ))
  const preplanSummary = computed(() => {
    if (!preplanSession.value) return null
    const taskCount = preplanBarRows.value.length
    const modeText = preplanSession.value.schedule_mode === 'forward' ? '正排预案' : '倒排预案'
    const scopeText = preplanSession.value.scope_label || preplanSession.value.scope_type || '-'
    return {
      sessionCode: preplanSession.value.session_code || String(preplanSession.value.session_id || '').trim(),
      modeText,
      scopeText,
      taskCount,
      moldCode: preplanSession.value.mold_code || selectedPlanMold.value || '-',
      orderName: preplanSession.value.order_name || normalizeQueryValue(route.query.order) || '-',
    }
  })

  const activeMoldLabel = computed(() => (
    selectedPlanMold.value ? `模具 ${selectedPlanMold.value}` : '全部模具'
  ))

  function resolveRouteTargetPlanRow({ projectCode = '', moldCode = '', partName = '' } = {}) {
    const normalizedProject = String(projectCode || '').trim()
    const normalizedMold = String(moldCode || '').trim()
    const normalizedPart = String(partName || '').trim()

    const projectScopedRows = normalizedProject
      ? planRows.value.filter((item) => String(item.project || '').trim() === normalizedProject)
      : [...planRows.value]

    if (normalizedMold) {
      const exactMatch = projectScopedRows.find((item) => String(item.mold || '').trim() === normalizedMold)
      if (exactMatch) {
        return exactMatch
      }
    }

    if (normalizedPart) {
      const prefixMatch = projectScopedRows
        .filter((item) => {
          const moldValue = String(item.mold || '').trim()
          return moldValue && normalizedPart.startsWith(`${moldValue}-`)
        })
        .sort((left, right) => String(right.mold || '').length - String(left.mold || '').length)[0]
      if (prefixMatch) {
        return prefixMatch
      }
    }

    if (normalizedMold && projectScopedRows.length === 1) {
      return projectScopedRows[0]
    }

    return null
  }

  function getPartShortName(value) {
    const normalized = String(value || '').trim()
    if (!normalized) return ''
    return normalized.includes('-') ? normalized.split('-').slice(1).join('-') || normalized : normalized
  }

  function getPreplanStageName(task) {
    const processType = String(task?.process_type || '').trim()
    if (processType && PROCESS_STAGE_MAP[processType]) {
      return PROCESS_STAGE_MAP[processType]
    }
    const operationName = String(task?.operation || task?.operation_id || '').trim()
    if (operationName.includes(' ')) {
      return operationName.split(' ').pop()
    }
    return processType || operationName || '预排工序'
  }

  function buildOperationDisplayLabel(operationName, fallbackLabel = '', faceName = '') {
    const normalizedOperationName = String(operationName || '').trim()
    const normalizedFallbackLabel = String(fallbackLabel || '').trim()
    const normalizedFaceName = String(faceName || '').trim()
    const baseLabel = normalizedOperationName || normalizedFallbackLabel
    if (!baseLabel) {
      return normalizedFaceName || '预排工序'
    }
    if (normalizedFaceName && !baseLabel.includes(normalizedFaceName)) {
      return `${baseLabel} (${normalizedFaceName})`
    }
    return baseLabel
  }

  function normalizeSharedParts(sharedParts) {
    return Array.isArray(sharedParts)
      ? sharedParts.map((item) => String(item || '').trim()).filter(Boolean)
      : []
  }

  function matchesSelectedPart(item, selectedPart) {
    const normalizedSelectedPart = String(selectedPart || '').trim()
    if (!normalizedSelectedPart) {
      return false
    }
    if (String(item?.item || '').trim() === normalizedSelectedPart) {
      return true
    }
    return normalizeSharedParts(item?.sharedParts || item?.shared_parts).includes(normalizedSelectedPart)
  }

  function getFormalWorkOrder(item) {
    return String(item?.workOrder || item?.gongdan_id || '').trim()
  }

  function compareGanttTimeRows(left, right) {
    const leftStart = Number(left?.start ?? Number.POSITIVE_INFINITY)
    const rightStart = Number(right?.start ?? Number.POSITIVE_INFINITY)
    if (leftStart !== rightStart) {
      return leftStart - rightStart
    }

    const leftEnd = Number(left?.end ?? Number.POSITIVE_INFINITY)
    const rightEnd = Number(right?.end ?? Number.POSITIVE_INFINITY)
    if (leftEnd !== rightEnd) {
      return leftEnd - rightEnd
    }

    return JSON.stringify([
      String(left?.reference || ''),
      String(left?.resource || ''),
      String(left?.operation_name || left?.label || ''),
    ]).localeCompare(
      JSON.stringify([
        String(right?.reference || ''),
        String(right?.resource || ''),
        String(right?.operation_name || right?.label || ''),
      ]),
      'zh-Hans-CN',
    )
  }

  function buildPreplanBarLabel(task) {
    const operationName = String(task?.operation || task?.operation_id || '').trim()
    const partShort = getPartShortName(task?.part_name)
    const stageName = getPreplanStageName(task)
    const fallbackLabel = `${partShort || '零件'} ${stageName}`.trim()
    return buildOperationDisplayLabel(operationName, fallbackLabel, task?.face_name)
  }

  function getPreplanStatusText(task) {
    if (task?.is_outsourced) {
      return '预排委外'
    }
    const modeText = preplanSession.value?.schedule_mode === 'forward' ? '预排正排' : '预排倒排'
    const riskText = PREPLAN_RISK_TEXT_MAP[String(task?.risk_level || '').trim().toLowerCase()] || '预排'
    return `${modeText} / ${riskText}`
  }

  function getPreplanBarColor(task) {
    if (task?.is_outsourced) {
      return '#fa8c16'
    }
    const riskLevel = String(task?.risk_level || '').trim().toLowerCase()
    return PREPLAN_RISK_COLOR_MAP[riskLevel] || '#13c2c2'
  }

  function getPreplanDurationDisplay(task, start, end) {
    if (task?.duration_hours != null && Number(task.duration_hours) > 0) {
      return `${Number(task.duration_hours).toFixed(1)}h`
    }
    if (start != null && end != null && end > start) {
      return `${((end - start) / 3600000).toFixed(1)}h`
    }
    return '-'
  }

  const officialBarRows = computed(() => {
    if (!selectedParts.value.length) return []
    return ganttData.value
      .filter((item) => selectedParts.value.some((part) => matchesSelectedPart(item, part)))
      .slice()
      .sort(compareGanttTimeRows)
      .map((item, index) => ({
        rowType: 'bar',
        source: 'formal',
        key: `formal-${item.reference || item.item || 'row'}-${index}`,
        label: buildOperationDisplayLabel(item.operation_name, item.label, item.face_name),
        resource: item.resource,
        reference: item.reference,
        item: item.item,
        workOrder: getFormalWorkOrder(item),
        sharedParts: normalizeSharedParts(item.sharedParts || item.shared_parts),
        moldCode: item.mold_code || '',
        is_outsourced: Boolean(item.is_outsourced),
        start: item.start,
        end: item.end,
        occupiedEnd: item.occupied_enddate ? new Date(item.occupied_enddate).getTime() : item.end,
        reserveHours: Number(item.reserve_hours || 0) || 0,
        reserveDisplay: item.reserve_hours_display || ((Number(item.reserve_hours || 0) || 0) > 0 ? `${(Number(item.reserve_hours || 0) || 0).toFixed(2)}h` : '-'),
        color: item.is_outsourced ? '#fa8c16' : (statusColorMap[item.status] || '#1677ff'),
        startText: item.start ? dayjs(item.start).format('MM/DD HH:mm') : '-',
        endText: item.end ? dayjs(item.end).format('MM/DD HH:mm') : '-',
        occupiedEndText: (item.occupied_enddate ? dayjs(item.occupied_enddate) : (item.end ? dayjs(item.end) : null))?.format('MM/DD HH:mm') || '-',
        duration: item.duration_display || '-',
        statusText: item.is_outsourced ? '委外' : (statusTextMap[item.status] || item.status),
      }))
  })

  const preplanBarRows = computed(() => {
    if (!effectivePreplanSessionId.value || !selectedParts.value.length) return []
    return (preplanTasks.value || [])
      .filter((task) => selectedParts.value.some((part) => part === task.part_name))
      .slice()
      .map((task, index) => {
        const start = task.startdate ? new Date(task.startdate).getTime() : null
        const end = task.enddate ? new Date(task.enddate).getTime() : null
        return {
          rowType: 'bar',
          source: 'preplan',
          key: `preplan-${task.operation_key || task.operation_id || index}`,
          label: buildPreplanBarLabel(task),
          resource: task.resource_id || '',
          reference: task.source_reference || '',
          item: task.part_name || '',
          is_outsourced: Boolean(task.is_outsourced),
          start,
          end,
          color: getPreplanBarColor(task),
          startText: start ? dayjs(start).format('MM/DD HH:mm') : '-',
          endText: end ? dayjs(end).format('MM/DD HH:mm') : '-',
          duration: getPreplanDurationDisplay(task, start, end),
          statusText: getPreplanStatusText(task),
          riskLevel: task.risk_level || '',
        }
      })
      .sort(compareGanttTimeRows)
  })

  const timeRange = computed(() => {
    const data = [...officialBarRows.value, ...preplanBarRows.value].filter((item) => item.start && item.end)
    if (!data.length) return { min: Date.now(), max: Date.now() + 86400000 * 30 }
    let min = Infinity
    let max = -Infinity
    data.forEach((item) => {
      if (item.start < min) min = item.start
      if (item.end > max) max = item.end
    })
    const pad = (max - min) * 0.05 || 86400000
    return { min: min - pad, max: max + pad }
  })

  function timeToX(ts) {
    const { min, max } = timeRange.value
    const range = max - min
    if (range <= 0) return 0
    return ((ts - min) / range) * ganttWidth.value
  }

  function xToTime(x) {
    const { min, max } = timeRange.value
    const range = max - min
    if (range <= 0) return min
    const clampedX = Math.max(0, Math.min(x, ganttWidth.value))
    return min + (clampedX / ganttWidth.value) * range
  }

  const todayLeft = computed(() => timeToX(Date.now()))

  const timeLabels = computed(() => {
    const { min, max } = timeRange.value
    const labels = []
    const step = scaleStep.value
    const fmt = scaleFmt.value
    let t = Math.ceil(min / step) * step
    while (t < max) {
      const x = timeToX(t)
      const w = timeToX(t + step) - x
      labels.push({ key: t, left: x, width: w, text: dayjs(t).format(fmt) })
      t += step
    }
    return labels
  })

  const ganttRows = computed(() => {
    if (!selectedParts.value.length) return []

    const rows = []
    if (officialBarRows.value.length) {
      const groupedFormalRowsByWorkOrder = {}
      officialBarRows.value.forEach((item) => {
        const workOrder = item.workOrder || '未分工单'
        groupedFormalRowsByWorkOrder[workOrder] = groupedFormalRowsByWorkOrder[workOrder] || []
        groupedFormalRowsByWorkOrder[workOrder].push(item)
      })
      Object.entries(groupedFormalRowsByWorkOrder)
        .sort((left, right) => {
          const leftRows = left[1] || []
          const rightRows = right[1] || []
          const firstCompare = compareGanttTimeRows(leftRows[0] || {}, rightRows[0] || {})
          if (firstCompare !== 0) {
            return firstCompare
          }
          return String(left[0] || '').localeCompare(String(right[0] || ''), 'zh-Hans-CN')
        })
        .forEach(([workOrder, workOrderRows]) => {
          const moldCodes = [...new Set(workOrderRows.map((item) => String(item.moldCode || '').trim()).filter(Boolean))]
          const titleSuffix = moldCodes.length === 1 ? ` · 模具 ${moldCodes[0]}` : ''
          rows.push({
            rowType: 'section',
            source: 'formal',
            key: `section-formal-order-${workOrder || 'unknown'}`,
            title: `正式排产 · 工单 ${workOrder}${titleSuffix}`,
          })
          rows.push(
            ...workOrderRows.map((item) => {
              const barLeft = item.start ? timeToX(item.start) : 0
              const barRight = item.end ? timeToX(item.end) : 0
              const reserveRight = item.occupiedEnd ? timeToX(item.occupiedEnd) : barRight
              return {
                ...item,
                barLeft,
                barWidth: barRight - barLeft,
                reserveWidth: Math.max(reserveRight - barRight, 0),
              }
            })
          )
        })
    }
    if (showFormalRowsByMold.value && officialBarRows.value.length) {
      const groupedFormalRows = {}
      officialBarRows.value.forEach((item) => {
        const moldCode = item.moldCode || '未分模具'
        groupedFormalRows[moldCode] = groupedFormalRows[moldCode] || []
        groupedFormalRows[moldCode].push(item)
      })
      Object.keys(groupedFormalRows).sort().forEach((moldCode) => {
        rows.push({
          rowType: 'section',
          source: 'formal',
          key: `section-formal-${moldCode}`,
          title: `正式排产 · 模具 ${moldCode}`,
        })
        rows.push(
          ...groupedFormalRows[moldCode].map((item) => {
            const barLeft = item.start ? timeToX(item.start) : 0
            const barRight = item.end ? timeToX(item.end) : 0
            return {
              ...item,
              barLeft,
              barWidth: barRight - barLeft,
            }
          })
        )
      })
    }

    if (effectivePreplanSessionId.value && preplanBarRows.value.length) {
      rows.push({
        rowType: 'section',
        source: 'preplan',
        key: 'section-preplan',
        title: `预排产结果${preplanSession.value?.session_code ? ` · ${preplanSession.value.session_code}` : ''}`,
      })
      rows.push(
        ...preplanBarRows.value.map((item) => {
          const barLeft = item.start ? timeToX(item.start) : 0
          const barRight = item.end ? timeToX(item.end) : 0
          return {
            ...item,
            barLeft,
            barWidth: barRight - barLeft,
            reserveWidth: 0,
          }
        })
      )
    }

    return rows
  })

  function isDragging(row) {
    return draggingBarKey.value && draggingBarKey.value === row.key
  }

  function displayBarWidth(row) {
    return Math.max(Number(row?.barWidth || 0), row?.source === 'preplan' ? 8 : 4)
  }

  function clientXToContentX(clientX) {
    const scrollEl = ganttRightRef.value
    if (!scrollEl) return clientX
    const rect = scrollEl.getBoundingClientRect()
    return clientX - rect.left + scrollEl.scrollLeft
  }

  function cleanupDrag() {
    document.removeEventListener('mousemove', onBarDragMove)
    document.removeEventListener('mouseup', onBarDragEnd)
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    draggingBarKey.value = ''
    dragRow.value = null
  }

  function onBarDragStart(event, row) {
    if (row?.source !== 'formal' || !row?.reference || row.start == null || row.end == null || row.is_outsourced) {
      return
    }
    draggingBarKey.value = row.key
    dragRow.value = row
    dragOrigLeft.value = row.barLeft
    dragLeft.value = row.barLeft
    dragOffset.value = clientXToContentX(event.clientX) - row.barLeft
    document.body.style.cursor = 'grabbing'
    document.body.style.userSelect = 'none'
    document.addEventListener('mousemove', onBarDragMove)
    document.addEventListener('mouseup', onBarDragEnd)
  }

  function onBarDragMove(event) {
    if (!dragRow.value) return
    const nextLeft = clientXToContentX(event.clientX) - dragOffset.value
    dragLeft.value = Math.max(0, Math.min(nextLeft, ganttWidth.value))
  }

  function onBarDragEnd() {
    if (!dragRow.value) {
      cleanupDrag()
      return
    }

    const row = dragRow.value
    const movedDistance = Math.abs(dragLeft.value - dragOrigLeft.value)
    cleanupDrag()
    if (movedDistance < 4) {
      return
    }

    const duration = row.end - row.start
    const newStartTs = xToTime(dragLeft.value)
    pendingMove.value = {
      row,
      newStartTs,
      newEndTs: newStartTs + duration,
    }
    confirmVisible.value = true
  }

  function cancelMove() {
    confirmVisible.value = false
    pendingMove.value = null
  }

  async function confirmMove() {
    if (!pendingMove.value) return
    saving.value = true
    try {
      const response = await moveGanttOperation({
        reference: pendingMove.value.row.reference,
        new_start: new Date(pendingMove.value.newStartTs).toISOString(),
        new_end: new Date(pendingMove.value.newEndTs).toISOString(),
        machine: pendingMove.value.row.resource || undefined,
      })
      ingestSchedulingLink(response.data?.link)
      message.success(response.data?.message || '甘特图调排已保存')
      confirmVisible.value = false
      pendingMove.value = null
      await fetchData()
    } catch (error) {
      message.error(`甘特图调排失败: ${error.response?.data?.error || error.message}`)
    } finally {
      saving.value = false
    }
  }

  // 同步左右滚动
  function syncScroll(source) {
    if (source === 'left' && ganttLeftRef.value && ganttRightRef.value) {
      ganttRightRef.value.scrollTop = ganttLeftRef.value.scrollTop
    } else if (source === 'right' && ganttRightRef.value && ganttLeftRef.value) {
      ganttLeftRef.value.scrollTop = ganttRightRef.value.scrollTop
    }
  }

  // === 事件 ===
  async function onProjectChange() {
    honorRouteMoldSelection.value = false
    filterMold.value = null
    selectedPlanMold.value = null
    planPage.value = 1
    await replaceRouteQuery(router, route, {
      order: null,
      project: filterProject.value,
      mold: null,
      part: null,
    })
    await fetchPartList(null)
  }

  async function onMoldChange() {
    selectedParts.value = []
    if (filterMold.value) {
      honorRouteMoldSelection.value = true
      await selectPlanRow({
        mold: filterMold.value,
        project: filterProject.value,
      })
    } else {
      honorRouteMoldSelection.value = false
      selectedPlanMold.value = null
      await replaceRouteQuery(router, route, {
        order: null,
        mold: null,
        part: null,
      })
      await fetchPartList(null)
    }
  }

  async function onPartsChange() {
    await replaceRouteQuery(router, route, {
      part: selectedParts.value[0] || null,
    })
    // 零件选择变化时，甘特图自动过滤
  }

  async function selectPlanRow(row, { syncRoute = true, preferredPart = null } = {}) {
    honorRouteMoldSelection.value = true
    selectedPlanMold.value = row.mold
    filterProject.value = row.project || filterProject.value
    filterMold.value = row.mold
    await fetchPartList(row.mold, preferredPart)
    if (syncRoute) {
      await replaceRouteQuery(
        router,
        route,
        buildGanttPlanSelectionQuery({
          projectCode: row.project || filterProject.value,
          moldCode: row.mold,
          partName: preferredPart || null,
        })
      )
    }
  }

  // === API ===
  async function fetchData() {
    loading.value = true
    try {
      const res = await fetchGanttPlan()
      const data = res.data
      planRows.value = data.plan_rows || []
      projectList.value = [...new Set(planRows.value.map(r => r.project))].filter(Boolean).sort()
      allMoldList.value = [...new Set(planRows.value.map(r => r.mold))].filter(Boolean).sort()
      await applyRouteContext()
      await fetchAvailablePreplanSessions()
      await fetchPreplanOverlay()
      markSchedulingVersion()
    } catch (e) {
      message.error('加载失败: ' + (e.response?.data?.error || e.message))
    } finally {
      loading.value = false
    }
  }

  async function fetchPartList(moldCode, preferredPart = null) {
    try {
      const requestParams = resolveGanttBarsRequestParams({
        routeQuery: route.query,
        moldCode,
      })
      const res = await fetchGanttBars(requestParams)
      const bars = res.data.bars || []
      // 只提取零件列表，不填充甘特数据
      const partSet = new Set()
      bars.forEach((b) => {
        const itemName = String(b.item || '').trim()
        if (itemName && itemName !== '工单级') {
          partSet.add(itemName)
        }
        normalizeSharedParts(b.shared_parts).forEach((partName) => partSet.add(partName))
      })
      allParts.value = [...partSet].sort()
      selectedParts.value = preferredPart && allParts.value.includes(preferredPart)
        ? [preferredPart]
        : [...allParts.value]
      // 缓存bars数据，选零件时直接过滤
      ganttData.value = bars.map(b => ({
        ...b,
        sharedParts: normalizeSharedParts(b.shared_parts),
        start: b.startdate ? new Date(b.startdate).getTime() : null,
        end: b.enddate ? new Date(b.enddate).getTime() : null,
      }))
    } catch {
      allParts.value = []
      selectedParts.value = []
      ganttData.value = []
    }
  }

  function resetPreplanOverlay() {
    preplanError.value = ''
    preplanSession.value = null
    preplanTasks.value = []
  }

  async function fetchAvailablePreplanSessions() {
    const orderName = normalizeQueryValue(route.query.order)
    const partName = normalizeQueryValue(route.query.part)
    if (!orderName) {
      preplanSessionCandidates.value = []
      autoPreplanSessionId.value = ''
      return
    }

    try {
      const res = await fetchPreplanSessions({
        order: orderName,
        status: 'active',
        limit: 12,
      })
      const sessions = Array.isArray(res.data?.sessions) ? res.data.sessions : []
      preplanSessionCandidates.value = sessions
      if (activePreplanSessionId.value) {
        autoPreplanSessionId.value = ''
        return
      }
      const preferred = partName
        ? sessions.find((item) => item.scope_type === 'part' && item.part_name === partName)
        : sessions.find((item) => item.scope_type === 'order')
      autoPreplanSessionId.value = String((preferred || sessions[0] || {}).session_id || '').trim()
    } catch {
      preplanSessionCandidates.value = []
      autoPreplanSessionId.value = ''
    }
  }

  async function fetchPreplanOverlay(sessionId = effectivePreplanSessionId.value) {
    if (!sessionId) {
      resetPreplanOverlay()
      return
    }

    preplanLoading.value = true
    preplanError.value = ''
    try {
      const res = await fetchPreplanResult(sessionId)
      preplanSession.value = res.data?.session || null
      preplanTasks.value = Array.isArray(res.data?.tasks) ? res.data.tasks : []
    } catch (error) {
      resetPreplanOverlay()
      preplanError.value = error.response?.data?.error || error.message || '预排产结果加载失败'
    } finally {
      preplanLoading.value = false
    }
  }

  async function handlePreplanSessionSelect(value) {
    autoPreplanSessionId.value = ''
    await replaceRouteQuery(router, route, {
      preplan_session: value || null,
    })
  }

  async function applyRouteContext() {
    const projectCode = normalizeQueryValue(route.query.project)
    const moldCode = normalizeQueryValue(route.query.mold)
    const partName = normalizeQueryValue(route.query.part)

    filterProject.value = projectCode || null

    if (!moldCode) {
      honorRouteMoldSelection.value = false
      filterMold.value = null
      selectedPlanMold.value = null
      await fetchPartList(null, partName || null)
      return
    }

    const targetRow = resolveRouteTargetPlanRow({
      projectCode,
      moldCode,
      partName,
    })
    if (!targetRow) {
      honorRouteMoldSelection.value = false
      filterMold.value = null
      selectedPlanMold.value = null
      await replaceRouteQuery(router, route, {
        order: null,
        mold: null,
        part: null,
      })
      await fetchPartList(null)
      return
    }

    honorRouteMoldSelection.value = true

    if (selectedPlanMold.value !== moldCode || !allParts.value.length) {
      await selectPlanRow(
        {
          mold: targetRow.mold,
          project: targetRow.project,
        },
        { syncRoute: false, preferredPart: partName }
      )
      if (targetRow.mold !== moldCode) {
        await replaceRouteQuery(
          router,
          route,
          buildGanttPlanSelectionQuery({
            projectCode: targetRow.project || filterProject.value,
            moldCode: targetRow.mold,
            partName: partName || null,
          })
        )
      }
      return
    }

    if (partName && allParts.value.includes(partName)) {
      selectedParts.value = [partName]
    }
  }

  watch(filteredPlanRows, () => { planPage.value = 1 })

  watch(
    () => [route.query.order, route.query.project, route.query.mold, route.query.part, route.query.preplan_session],
    async () => {
      if (!planRows.value.length && !loading.value) {
        await fetchData()
        return
      }
      await applyRouteContext()
      await fetchAvailablePreplanSessions()
      await fetchPreplanOverlay()
    }
  )

  onMounted(() => fetchData())

  onUnmounted(() => {
    cleanupDrag()
  })

  return {
    PREPLAN_RISK_COLOR_MAP,
    PREPLAN_RISK_TEXT_MAP,
    PROCESS_STAGE_MAP,
    ReloadOutlined,
    UNIT_MS,
    activeMoldLabel,
    activePreplanSessionId,
    allMoldList,
    allParts,
    applyRouteContext,
    autoPreplanSessionId,
    buildOperationDisplayLabel,
    buildPreplanBarLabel,
    cancelMove,
    cleanupDrag,
    clientXToContentX,
    compareGanttTimeRows,
    confirmMove,
    confirmVisible,
    displayBarWidth,
    displayMode,
    dragLeft,
    dragOffset,
    dragOrigLeft,
    dragRow,
    draggingBarKey,
    effectivePreplanSessionId,
    fetchAvailablePreplanSessions,
    fetchData,
    fetchPartList,
    fetchPreplanOverlay,
    filterMold,
    filterProject,
    filteredPlanRows,
    ganttData,
    ganttLeftRef,
    ganttRightRef,
    ganttRows,
    ganttWidth,
    getFormalWorkOrder,
    getPartShortName,
    getPreplanBarColor,
    getPreplanDurationDisplay,
    getPreplanStageName,
    getPreplanStatusText,
    handlePreplanSessionSelect,
    honorRouteMoldSelection,
    isDragging,
    loading,
    matchesSelectedPart,
    moldFilterList,
    normalizeSharedParts,
    officialBarRows,
    onBarDragEnd,
    onBarDragMove,
    onBarDragStart,
    onMoldChange,
    onPartsChange,
    onProjectChange,
    pagedPlanRows,
    partOptions,
    pendingMove,
    planPage,
    planPageSize,
    planRows,
    preplanBarRows,
    preplanError,
    preplanLoading,
    preplanSession,
    preplanSessionCandidates,
    preplanSessionOptions,
    preplanSummary,
    preplanTasks,
    preplanWorkerWarningSummary,
    projectList,
    resetPreplanOverlay,
    resolveRouteTargetPlanRow,
    route,
    router,
    saving,
    scaleFmt,
    scaleMinPx,
    scaleNum,
    scaleStep,
    scaleUnit,
    selectPlanRow,
    selectedParts,
    selectedPlanMold,
    showFormalRowsByMold,
    stages,
    statusColorMap,
    statusTextMap,
    syncScroll,
    timeLabels,
    timeRange,
    timeToX,
    todayLeft,
    xToTime,
  }
}


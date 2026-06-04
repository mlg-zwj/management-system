import { computed } from 'vue'

export function useSmartSchedulingColumns({
  currentSession,
  isOrderScope,
  formatPreplanDiffType,
  formatPreplanImpactLevel,
}) {
  const legacyManHourColumns = [
    { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
    { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 110 },
    { title: '基础工时(h)', dataIndex: 'base_hour', key: 'base_hour', width: 110 },
    { title: '预计工时', key: 'estimated_hours', width: 110 },
  ]

  const legacyMachineColumns = [
    { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
    { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 110 },
    { title: '候选机台', key: 'candidates', width: 320 },
  ]

  const legacyTaskColumns = computed(() => {
    const common = [
      { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
      { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 100 },
      { title: '机台', dataIndex: 'resource_id', key: 'resource_id', width: 120 },
      { title: '开始', dataIndex: 'startdate', key: 'startdate', width: 180 },
      { title: '结束', dataIndex: 'enddate', key: 'enddate', width: 180 },
      { title: '风险', key: 'risk_level', width: 100 },
      { title: '锁定', key: 'locked', width: 90 },
      { title: '类型', key: 'is_outsourced', width: 90 },
    ]

    if (currentSession.value?.schedule_mode === 'forward') {
      return [
        ...common,
        { title: '延期', key: 'delay_hours', width: 110 },
        { title: '候选机台', key: 'candidate_resources', width: 240 },
        { title: '委外建议', key: 'suggest_outsource', width: 300 },
      ]
    }

    return [
      ...common,
      { title: '最晚到料', key: 'latest_material_time', width: 180 },
      { title: '最晚开工', key: 'latest_start_time', width: 180 },
      { title: '候选机台', key: 'candidate_resources', width: 240 },
    ]
  })

  const diffColumns = [
    { title: '工序', dataIndex: 'operation_id', key: 'operation_id', width: 220, ellipsis: true },
    {
      title: '差异类型',
      dataIndex: 'diff_type',
      key: 'diff_type',
      width: 120,
      customRender: ({ text }) => formatPreplanDiffType(text),
    },
    { title: '差异摘要', key: 'summary', width: 230, ellipsis: true },
    { title: '正式计划', dataIndex: 'before_value', key: 'before_value', width: 220 },
    { title: '预排结果', dataIndex: 'after_value', key: 'after_value', width: 220 },
    {
      title: '影响等级',
      dataIndex: 'impact_level',
      key: 'impact_level',
      width: 100,
      customRender: ({ text }) => formatPreplanImpactLevel(text),
    },
    { title: '算法原因', dataIndex: 'impact_reason', key: 'impact_reason', width: 320, ellipsis: true },
  ]

  const legacyHistoryColumns = [
    { title: '会话', dataIndex: 'session_code', key: 'session_code', width: 170, ellipsis: true },
    { title: '模式', key: 'schedule_mode', width: 90 },
    { title: '风险', key: 'risk_level', width: 90 },
    { title: '延期工序', dataIndex: 'delayed_count', key: 'delayed_count', width: 90 },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 180 },
    { title: '操作', key: 'action', width: 80 },
  ]

  const manHourColumns = computed(() => {
    const columns = [
      { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
      { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 110 },
      { title: '基础工时(h)', dataIndex: 'base_hour', key: 'base_hour', width: 110 },
      { title: '预计工时', key: 'estimated_hours', width: 110 },
    ]
    if (isOrderScope.value) {
      columns.splice(1, 0, { title: '零件', dataIndex: 'part_name', key: 'part_name', width: 180, ellipsis: true })
    }
    return columns
  })

  const machineColumns = computed(() => {
    const columns = [
      { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
      { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 110 },
      { title: '候选资源', key: 'candidates', width: 320 },
    ]
    if (isOrderScope.value) {
      columns.splice(1, 0, { title: '零件', dataIndex: 'part_name', key: 'part_name', width: 180, ellipsis: true })
    }
    return columns
  })

  const taskColumns = computed(() => {
    const common = [
      { title: '工序', dataIndex: 'operation', key: 'operation', width: 220, ellipsis: true },
      { title: '工艺', dataIndex: 'process_type', key: 'process_type', width: 100 },
      { title: '开始', dataIndex: 'startdate', key: 'startdate', width: 180 },
      { title: '结束', dataIndex: 'enddate', key: 'enddate', width: 180 },
      { title: '风险', key: 'risk_level', width: 100 },
      { title: '锁定', key: 'locked', width: 90 },
      { title: '类型', key: 'is_outsourced', width: 90 },
    ]

    if (isOrderScope.value) {
      common.splice(1, 0, { title: '零件', dataIndex: 'part_name', key: 'part_name', width: 180, ellipsis: true })
    }

    if (currentSession.value?.schedule_mode === 'forward') {
      return [
        ...common,
        { title: '延期', key: 'delay_hours', width: 110 },
        { title: '预排设备', key: 'recommended_resource_id', width: 140 },
        { title: '对应人员', dataIndex: 'recommended_worker_display', key: 'recommended_worker_display', width: 180, ellipsis: true },
        { title: '候选资源', key: 'candidate_resources', width: 240 },
        { title: '委外建议', key: 'suggest_outsource', width: 320 },
      ]
    }

    return [
      ...common,
      { title: '最晚到料', key: 'latest_material_time', width: 180 },
      { title: '最晚开工', key: 'latest_start_time', width: 180 },
      { title: '候选资源', key: 'candidate_resources', width: 240 },
    ]
  })

  const historyColumns = [
    { title: '会话', dataIndex: 'session_code', key: 'session_code', width: 170, ellipsis: true },
    { title: '范围', dataIndex: 'scope_label', key: 'scope_label', width: 110 },
    { title: '模式', key: 'schedule_mode', width: 90 },
    { title: '风险', key: 'risk_level', width: 90 },
    { title: '延期工序', dataIndex: 'delayed_count', key: 'delayed_count', width: 90 },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 180 },
    { title: '操作', key: 'action', width: 80 },
  ]

  const suggestionColumns = [
    { title: '建议级别', key: 'target_type', width: 110 },
    { title: '目标', dataIndex: 'target_name', key: 'target_name', width: 180, ellipsis: true },
    { title: '内部推荐设备', dataIndex: 'recommended_resource_id', key: 'recommended_resource_id', width: 140 },
    { title: '目标时间窗', key: 'target_window', width: 220 },
    { title: '内部有无空档', key: 'has_internal_slot_in_target_window', width: 120 },
    { title: '委外前延期(h)', dataIndex: 'delay_hours_before', key: 'delay_hours_before', width: 120 },
    { title: '内部优化后延期(h)', dataIndex: 'delay_hours_after_internal', key: 'delay_hours_after_internal', width: 140 },
    { title: '委外后预计延期(h)', dataIndex: 'estimated_delay_hours_after_outsource', key: 'estimated_delay_hours_after_outsource', width: 140 },
    { title: '委外收益(h)', dataIndex: 'gain_vs_internal_hours', key: 'gain_vs_internal_hours', width: 120 },
    { title: '原因', dataIndex: 'reason', key: 'reason', ellipsis: true },
  ]


  return {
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
  }
}


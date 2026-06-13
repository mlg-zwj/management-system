<template>
  <div class="gantt-page">
    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <h3 class="page-title">项目计划管理</h3>
        <a-radio-group v-model:value="displayMode" size="small" button-style="solid">
          <a-radio-button value="table">二维图</a-radio-button>
          <a-radio-button value="gantt">甘特图</a-radio-button>
        </a-radio-group>
      </div>
      <div class="toolbar-right">
        <a-select v-model:value="filterProject" placeholder="项目" style="width: 130px" size="small"
          allow-clear show-search @change="onProjectChange">
          <a-select-option v-for="p in projectList" :key="p" :value="p">{{ p }}</a-select-option>
        </a-select>
        <a-select v-model:value="filterMold" placeholder="模具" style="width: 140px" size="small"
          allow-clear show-search @change="onMoldChange">
          <a-select-option v-for="m in moldFilterList" :key="m" :value="m">{{ m }}</a-select-option>
        </a-select>
        <a-select v-model:value="selectedParts" placeholder="选择零件 (可多选)" mode="multiple"
          style="width: 320px" size="small" :max-tag-count="3" allow-clear
          :options="partOptions" @change="onPartsChange" />
        <a-button size="small" @click="fetchData" :loading="loading">
          <template #icon><ReloadOutlined /></template>
        </a-button>
      </div>
    </div>

    <!-- 上半部分: 项目计划节点二维表 -->
    <div class="section section-table" v-if="displayMode === 'table'">
      <div class="section-head">
        <span class="section-title">项目计划节点</span>
        <span class="section-hint">共 {{ filteredPlanRows.length }} 条</span>
      </div>
      <div class="plan-table-wrap">
        <table class="plan-table">
          <thead>
            <tr>
              <th class="col-fixed" style="width:50px">序号</th>
              <th class="col-fixed" style="width:110px">模具编号</th>
              <th class="col-fixed" style="width:80px">状态</th>
              <th class="col-fixed" style="width:70px">进度</th>
              <th v-for="stage in stages" :key="stage" class="col-stage">{{ stage }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, idx) in pagedPlanRows" :key="row.mold"
              :class="{ 'row-active': selectedPlanMold === row.mold }"
              @click="selectPlanRow(row)">
              <td class="col-fixed">{{ (planPage - 1) * planPageSize + idx + 1 }}</td>
              <td class="col-fixed mold-cell">{{ row.mold }}</td>
              <td class="col-fixed">
                <span :class="['status-dot', row.is_overdue ? 'red' : row.progress >= 100 ? 'green' : 'blue']"></span>
                {{ row.is_overdue ? '延期' : row.progress >= 100 ? '完成' : '进行中' }}
              </td>
              <td class="col-fixed">
                <div class="mini-progress">
                  <div class="mini-bar" :style="{ width: row.progress + '%', background: row.is_overdue ? '#ff4d4f' : '#1677ff' }"></div>
                </div>
                <span class="progress-text">{{ row.progress }}%</span>
              </td>
              <td v-for="stage in stages" :key="stage" class="col-stage">
                <template v-if="row.stages[stage]">
                  <span :class="['stage-badge', row.stages[stage].cls]">{{ row.stages[stage].text }}</span>
                </template>
                <span v-else class="stage-empty">-</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="plan-pager" v-if="filteredPlanRows.length > planPageSize">
        <a-pagination v-model:current="planPage" :total="filteredPlanRows.length"
          :page-size="planPageSize" size="small" show-less-items />
      </div>
    </div>

    <!-- 下半部分: 甘特图 -->
    <div class="section section-gantt" v-if="displayMode === 'gantt'">
      <div class="section-head">
        <span class="section-title">甘特图</span>
        <span class="section-hint">
          {{ activeMoldLabel }}
          <template v-if="selectedParts.length"> · {{ selectedParts.length }} 个零件 ({{ officialBarRows.length + preplanBarRows.length }} 道工序)</template>
          <template v-else> · 请选择零件</template>
        </span>
        <a-tag v-if="agentDialogReadOnly" color="default">只读查看</a-tag>
        <a-tag v-if="effectivePreplanSessionId" color="cyan">预排产联动</a-tag>
        <a-select
          v-if="preplanSessionOptions.length"
          :value="effectivePreplanSessionId || undefined"
          :options="preplanSessionOptions"
          size="small"
          style="width: 220px"
          placeholder="选择预排产会话"
          @change="handlePreplanSessionSelect"
        />
        <div class="scale-picker" style="margin-left:auto;display:flex;align-items:center;gap:4px">
          <span style="font-size:12px;color:#595959">刻度:</span>
          <a-input-number v-model:value="scaleNum" :min="1" :max="99" size="small" style="width:56px" />
          <a-select v-model:value="scaleUnit" size="small" style="width:68px">
            <a-select-option value="h">小时</a-select-option>
            <a-select-option value="d">天</a-select-option>
            <a-select-option value="w">周</a-select-option>
          </a-select>
        </div>
      </div>
      <a-alert
        v-if="effectivePreplanSessionId"
        :type="preplanError ? 'warning' : 'info'"
        show-icon
        class="preplan-alert"
        :message="preplanError || (preplanSession?.session_code ? `正在对比预排产会话 ${preplanSession.session_code}` : '正在展示预排产结果')"
        :description="preplanLoading ? '正在加载预排产结果...' : '只有从预排产页面带着会话进入时，才会在这里额外展示预排产条形结果。'"
      />
      <a-alert
        v-if="preplanWorkerWarningSummary.warning_count && !preplanError"
        type="warning"
        show-icon
        class="preplan-alert"
        :message="`人员/设备空闲预警 ${preplanWorkerWarningSummary.warning_count} 条`"
        :description="`单机空闲超限 ${preplanWorkerWarningSummary.resource_idle_violations.length} 条；多人多设备同时空闲 ${preplanWorkerWarningSummary.worker_conflicts.length} 条`"
      />
      <div v-if="preplanSummary && !preplanError" class="preplan-summary">
        <div class="preplan-summary-main">
          <span class="preplan-summary-badge">预排产</span>
          <span class="preplan-summary-code">{{ preplanSummary.sessionCode }}</span>
          <span class="preplan-summary-meta">{{ preplanSummary.modeText }}</span>
          <span class="preplan-summary-meta">{{ preplanSummary.scopeText }}</span>
          <span class="preplan-summary-meta">工单 {{ preplanSummary.orderName }}</span>
          <span class="preplan-summary-meta">模具 {{ preplanSummary.moldCode }}</span>
        </div>
        <div class="preplan-summary-side">
          <span class="preplan-summary-count">{{ preplanSummary.taskCount }} 道预排工序</span>
        </div>
      </div>
      <div class="gantt-wrap" v-if="ganttRows.length">
        <!-- 左侧工序列表 -->
        <div class="gantt-left" ref="ganttLeftRef" @scroll="syncScroll('left')">
          <div class="gantt-header-row">工序名称</div>
          <div
            v-for="row in ganttRows"
            :key="row.key"
            :class="row.rowType === 'section' ? 'gantt-section-label-row' : 'gantt-label-row'"
          >
            <template v-if="row.rowType === 'section'">
              <span class="gantt-section-label">{{ row.title }}</span>
            </template>
            <template v-else>
              <span class="gantt-label-time">{{ row.startText && row.startText !== '-' ? row.startText : '未排' }}</span>
              <span :class="['gantt-label', { 'gantt-label-preplan': row.source === 'preplan' }]" :title="row.label">{{ row.label }}</span>
              <a-tag v-if="row.resource" size="small" :color="row.source === 'preplan' ? 'cyan' : 'blue'" class="gantt-res-tag">{{ row.resource }}</a-tag>
            </template>
          </div>
        </div>
        <!-- 右侧时间轴 -->
        <div class="gantt-right" ref="ganttRightRef" @scroll="syncScroll('right')">
          <div class="gantt-header-row time-header" :style="{ width: ganttWidth + 'px' }">
            <span v-for="d in timeLabels" :key="d.key" class="time-tick"
              :style="{ left: d.left + 'px', width: d.width + 'px' }">{{ d.text }}</span>
          </div>
          <div
            v-for="row in ganttRows"
            :key="row.key"
            :class="row.rowType === 'section' ? 'gantt-section-row' : 'gantt-bar-row'"
            :style="{ width: ganttWidth + 'px' }"
          >
            <template v-if="row.rowType === 'section'">
              <div class="gantt-section-band">{{ row.title }}</div>
            </template>
            <template v-else>
              <div class="gantt-bg-line"></div>
              <a-tooltip v-if="row.start != null" placement="top" :mouse-enter-delay="0.1">
                <template #title>
                  <div style="font-size:12px;line-height:1.6">
                    <div><b>{{ row.label }}</b></div>
                    <div>来源: {{ row.source === 'preplan' ? '预排产结果' : '正式排产' }}</div>
                    <div>机台: {{ row.resource || '委外' }}</div>
                    <div>开始: {{ row.startText }}</div>
                    <div>结束: {{ row.endText }}</div>
                    <div>工时: {{ row.duration }}</div>
                    <div>状态: {{ row.statusText }}</div>
                  </div>
                </template>
                <div
                  class="gantt-bar-wrap"
                  :style="{
                    left: (isDragging(row) ? dragLeft : row.barLeft) + 'px',
                    width: (displayBarWidth(row) + (row.reserveWidth || 0)) + 'px',
                  }"
                >
                  <div
                    v-if="row.source === 'formal' && row.reserveWidth > 0"
                    class="gantt-reserve-tail"
                    :style="{
                      left: displayBarWidth(row) + 'px',
                      width: row.reserveWidth + 'px',
                    }"
                  ></div>
                  <div class="gantt-bar"
                    :class="{
                      'is-draggable': row.source === 'formal' && row.reference && !row.is_outsourced && !agentDialogReadOnly,
                      'is-dragging': isDragging(row),
                      'gantt-bar-preplan': row.source === 'preplan',
                    }"
                    :style="{
                      left: '0px',
                      width: displayBarWidth(row) + 'px',
                      background: row.color,
                    }"
                    @mousedown.prevent="handleBarMouseDown($event, row)">
                    <span class="bar-text" v-if="row.barWidth > 40">{{ row.duration }}</span>
                  </div>
                </div>
              </a-tooltip>
            </template>
          </div>
          <div class="today-line" :style="{ left: todayLeft + 'px' }" v-if="todayLeft > 0">
            <span class="today-label">今日</span>
          </div>
        </div>
      </div>
      <a-empty v-if="!ganttRows.length && selectedParts.length" description="当前范围暂无排产数据" :image-style="{ height: '40px' }" />
      <a-empty v-if="!ganttRows.length && !selectedParts.length" description="请选择零件查看甘特图" :image-style="{ height: '40px' }" />
    </div>

    <a-modal
      v-model:open="confirmVisible"
      title="确认甘特图调排"
      ok-text="确认保存"
      cancel-text="取消"
      :confirm-loading="saving"
      @ok="confirmMove"
      @cancel="cancelMove"
    >
      <a-alert
        message="该操作会直接写回计划真源，并联动刷新订单排程、机台排程、控制台和生产订单。"
        type="info"
        show-icon
        style="margin-bottom: 12px"
      />
      <div v-if="pendingMove">
        <p>工序: <b>{{ pendingMove.row.label }}</b></p>
        <p>工单: <b>{{ pendingMove.row.reference }}</b></p>
        <p>设备: <b>{{ pendingMove.row.resource || '未分配' }}</b></p>
        <p>原时间: {{ pendingMove.row.start ? dayjs(pendingMove.row.start).format('MM/DD HH:mm') : '-' }} ~ {{ pendingMove.row.end ? dayjs(pendingMove.row.end).format('MM/DD HH:mm') : '-' }}</p>
        <p>新时间: {{ dayjs(pendingMove.newStartTs).format('MM/DD HH:mm') }} ~ {{ dayjs(pendingMove.newEndTs).format('MM/DD HH:mm') }}</p>
      </div>
    </a-modal>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useGanttChartWorkspace } from '@/composables/scheduling/useGanttChartWorkspace'

const {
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
} = useGanttChartWorkspace()

const agentDialogReadOnly = computed(() => {
  const query = route.query || {}
  return query.readOnly === '1' || query.readonly === '1' || query.fromAgent === '1'
})

function handleBarMouseDown(event, row) {
  if (agentDialogReadOnly.value) {
    return
  }
  onBarDragStart(event, row)
}
</script>

<style lang="scss" scoped src="./GanttChartWorkspace.scss"></style>


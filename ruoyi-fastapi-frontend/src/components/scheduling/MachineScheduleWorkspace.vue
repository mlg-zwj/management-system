<template>
  <div ref="pageRef" class="machine-schedule-page" :style="pageStyle">
    <!-- 顶部筛选栏 -->
    <div class="filter-bar">
      <div class="filter-left">
        <a-input-search v-model:value="searchText" placeholder="搜索模具号/件号/任务号" size="small"
          style="width: 220px" allow-clear @search="resetAndFetch" />
        <span class="filter-label">时间刻度:</span>
        <a-radio-group v-model:value="viewScale" size="small">
          <a-radio-button value="4h">4小时</a-radio-button>
          <a-radio-button value="half">半天</a-radio-button>
          <a-radio-button value="day">按天</a-radio-button>
        </a-radio-group>
        <a-range-picker v-model:value="dateRange" size="small" style="width: 230px" />
        <a-tag
          v-if="routeMachineContext"
          closable
          color="blue"
          class="context-machine-tag"
          @close="clearResourceContext"
        >
          联动机台: {{ routeMachineContext }}
        </a-tag>
      </div>
      <div class="filter-right">
        <div v-if="loadRate > 0" class="load-indicator">
          负荷率: <span :class="loadRate > 80 ? 'load-high' : 'load-ok'">{{ loadRate }}%</span>
        </div>
        <a-tag v-if="agentDialogReadOnly" color="default" style="margin:0">只读查看</a-tag>
        <a-tag v-if="dragInfo && !agentDialogReadOnly" color="processing" style="margin:0">
          拖拽中: {{ shortName(dragInfo.task.item) }} → {{ dragInfo.newStart }}
        </a-tag>
        <a-button size="small" @click="fetchData" :loading="loading">
          <template #icon><ReloadOutlined /></template>刷新
        </a-button>
        <a-pagination
          size="small"
          :current="machinePagination.current"
          :page-size="machinePagination.pageSize"
          :total="machinePagination.total"
          :show-size-changer="true"
          :page-size-options="['6', '8', '12', '16']"
          @change="handlePageChange"
          @showSizeChange="handlePageChange"
        />
      </div>
    </div>

    <div class="main-body">
      <!-- 左侧面板: 机台任务列表 -->
      <div class="left-panel">
        <div class="panel-header">
          <span>机台任务明细</span>
          <div style="display:flex;align-items:center;gap:6px">
            <a-tag size="small" color="blue">{{ machinePagination.total || machines.length }}台</a-tag>
            <a-button size="small" type="text" @click="toggleAll">
              {{ allExpanded ? '收起全部 ▲' : '展开全部 ▼' }}
            </a-button>
          </div>
        </div>
        <div class="panel-body" ref="panelBodyRef">
          <div v-for="machine in machines" :key="'l-' + machine.name" class="machine-group">
            <div class="machine-group-header" @click="toggleMachine(machine)">
              <span class="expand-icon">{{ machine.expanded ? '▼' : '▶' }}</span>
              <span class="mg-name">{{ machine.name }}</span>
              <span class="mg-type">{{ machine.type || '' }}</span>
              <span class="mg-stats">
                {{ machine.tasks.length }}件 / {{ machine.total_hours }}h /
                <span :class="machineLoadRate(machine) > 90 ? 'mg-load-high' : 'mg-load-ok'">
                  {{ formatLoadRate(machineLoadRate(machine)) }}
                </span>
              </span>
            </div>
            <template v-if="machine.expanded">
              <div v-for="(task, idx) in machine.tasks" :key="task.reference || idx"
                class="task-card"
                :data-task-key="taskDomKey(machine.name, task, idx)"
                :class="{ 'task-dragging': isDragging(machine.name, idx) }"
                @click="focusTaskContext(machine, task)">
                <div class="tc-row">
                  <span class="tc-item" :title="task.item || shortName(task.item)">{{ shortName(task.item) }}</span>
                  <a-tag size="small" :color="processColor(task.process_type)">{{ stageLabel(task.process_type) }}</a-tag>
                  <a-tag v-if="task.is_outsourced" size="small" color="red">委外</a-tag>
                </div>
                <div class="tc-row tc-meta">
                  <span>模具: {{ task.mold_code || '-' }}</span>
                  <span>项目: {{ task.project_code || '-' }}</span>
                </div>
                <div class="tc-row tc-meta">
                  <span>单号: {{ task.reference }}</span>
                  <span>数量: {{ task.quantity }}</span>
                </div>
                <div class="tc-row tc-meta">
                  <span>工时: {{ formatHours(displayTaskHours(task)) }}</span>
                  <a-tag size="small" :color="statusColor(task.status)">{{ statusText(task.status) }}</a-tag>
                </div>
                <div v-if="taskFaceName(task)" class="tc-row tc-meta tc-face">
                  <span>加工面: {{ taskFaceName(task) }}</span>
                </div>
                <div class="tc-row tc-time">
                  <span>{{ fmtDate(displayTaskStart(task)) }} ~ {{ fmtDate(displayTaskEnd(task)) }}</span>
                </div>
              </div>
            </template>
          </div>
          <a-empty v-if="!machines.length && !loading" description="暂无数据" />
        </div>
      </div>

      <!-- 右侧: 甘特时间轴 -->
      <div class="right-panel" ref="rightPanelRef">
        <!-- 外层: 只负责水平滚动，滚动条固定在面板底部 -->
        <div class="timeline-hscroll" ref="timelineScrollRef">
          <!-- 时间刻度头部 -->
          <div class="timeline-header" :style="{ width: timelineWidth + 'px' }">
            <div v-for="tick in timeTicks" :key="tick.key" class="time-tick"
              :style="{ left: tick.left + 'px', width: tick.width + 'px' }">
              {{ tick.text }}
            </div>
          </div>
          <!-- 内层: 只负责垂直滚动 -->
          <div class="timeline-vscroll" ref="timelineVScrollRef">
            <div class="timeline-body" :style="{ width: timelineWidth + 'px' }">
              <template v-for="machine in machines" :key="'g-' + machine.name">
                <!-- 机台汇总行 -->
                <div class="bar-row machine-row" :data-machine="machine.name">
                  <div class="row-label">{{ machine.name }}</div>
                </div>
                <!-- 展开的任务行 -->
                <template v-if="machine.expanded">
                  <div v-for="(task, idx) in machine.tasks" :key="'t-' + (task.reference || idx)"
                    class="bar-row task-row"
                    :data-task-key="taskDomKey(machine.name, task, idx)"
                    >
                    <div class="row-label task-label" :title="task.item || shortName(task.item)">{{ shortName(task.item) }}</div>
                    <a-tooltip v-if="task._barLeft != null" placement="top" :mouse-enter-delay="0.1">
                      <template #title>
                        <div class="machine-bar-tooltip">
                          <div class="bt-title">{{ task.item }}</div>
                          <div>工序: {{ stageLabel(task.process_type) }}</div>
                          <div>机台: {{ machine.name }}</div>
                          <div>模具: {{ task.mold_code || '-' }}</div>
                          <div>项目: {{ task.project_code || '-' }}</div>
                          <div>单号: {{ task.reference }}</div>
                          <div>数量: {{ task.quantity }} · 工时: {{ formatHours(displayTaskHours(task)) }}</div>
                          <div>时间: {{ fmtDate(displayTaskStart(task)) }} ~ {{ fmtDate(displayTaskEnd(task)) }}</div>
                          <div v-if="taskFaceName(task)">加工面: {{ taskFaceName(task) }}</div>
                          <div>状态: {{ statusText(task.status) }}</div>
                          <div v-if="!agentDialogReadOnly" class="bt-hint">拖拽可调整排程</div>
                        </div>
                      </template>
                      <div
                        class="gantt-bar task-bar"
                        :class="{
                          outsourced: task.is_outsourced,
                          'is-dragging': isDragging(machine.name, idx),
                          completed: ['completed', 'closed', 'canceled'].includes(task.status),
                        }"
                        :style="{
                          left: (isDragging(machine.name, idx) ? dragLeft : task._barLeft) + 'px',
                          width: Math.max(task._barWidth, 6) + 'px',
                          background: barColor(task.process_type, task.is_outsourced),
                          zIndex: isDragging(machine.name, idx) ? 20 : 2,
                        }"
                        @click.stop="openTaskDetail(machine, task)"
                        @mousedown.prevent="handleTaskBarMouseDown($event, machine, task, idx)"
                      >
                        <span class="bar-text" v-if="task._barWidth > 50">
                          {{ shortName(task.item) }} {{ formatHours(displayTaskHours(task)) }}
                        </span>
                      </div>
                    </a-tooltip>
                  </div>
                </template>
              </template>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 拖拽确认弹窗 -->
    <a-modal v-model:open="confirmVisible" title="确认调整排程" @ok="confirmDrag" @cancel="cancelDrag"
      :confirm-loading="saving" ok-text="确认并重排" cancel-text="取消" width="480px">
      <a-alert message="确认后将更新数据库，同机台后续任务将自动级联顺延。" type="info" show-icon style="margin-bottom: 12px" />
      <div v-if="pendingDrag" class="confirm-detail">
        <p>零件: <b>{{ pendingDrag.task.item }}</b></p>
        <p>工序: <b>{{ stageLabel(pendingDrag.task.process_type) }}</b></p>
        <p>机台: <b>{{ pendingDrag.machine }}</b></p>
        <p>原时间: {{ fmtDate(pendingDrag.task._origStart) }} ~ {{ fmtDate(pendingDrag.task._origEnd) }}</p>
        <p class="new-time">新时间: {{ pendingDrag.newStart }} ~ {{ pendingDrag.newEnd }}</p>
      </div>
    </a-modal>
    <a-drawer v-model:open="detailVisible" title="零件详情" width="560">
      <a-spin :spinning="detailLoading">
        <div v-if="detailPart" class="task-detail">
          <a-descriptions :column="1" bordered size="small">
            <a-descriptions-item label="零件">{{ detailPart.item || '-' }}</a-descriptions-item>
            <a-descriptions-item label="零件说明">{{ detailPart.description || '-' }}</a-descriptions-item>
            <a-descriptions-item label="模具">{{ detailPart.mold_code || '-' }}</a-descriptions-item>
            <a-descriptions-item label="项目">{{ detailPart.project_code || '-' }}</a-descriptions-item>
            <a-descriptions-item label="分类">{{ detailPart.category || '-' }}</a-descriptions-item>
            <a-descriptions-item label="子分类">{{ detailPart.subcategory || '-' }}</a-descriptions-item>
            <a-descriptions-item label="计划类型">{{ detailPart.plan_type || '-' }}</a-descriptions-item>
          </a-descriptions>

          <div class="detail-section">
            <div class="detail-section-title">当前工序</div>
            <a-descriptions :column="1" bordered size="small">
              <a-descriptions-item label="工单">{{ detailTask?.reference || '-' }}</a-descriptions-item>
              <a-descriptions-item label="工序">{{ stageLabel(detailTask?.process_type) }}</a-descriptions-item>
              <a-descriptions-item label="当前工序面别">{{ detailTask?.face_name || '-' }}</a-descriptions-item>
              <a-descriptions-item label="设备">{{ detailTask?.resource || '委外/未分配' }}</a-descriptions-item>
              <a-descriptions-item label="设备说明">{{ detailTask?.resource_desc || '-' }}</a-descriptions-item>
              <a-descriptions-item label="设备类型">{{ detailTask?.resource_category || '-' }}</a-descriptions-item>
              <a-descriptions-item label="所属车间">{{ detailTask?.resource_workshop || '-' }}</a-descriptions-item>
              <a-descriptions-item label="数量">{{ detailTask?.quantity ?? '-' }}</a-descriptions-item>
              <a-descriptions-item label="工时">{{ formatHours(detailTask?.hours) }}</a-descriptions-item>
              <a-descriptions-item label="状态">{{ statusText(detailTask?.status) }}</a-descriptions-item>
              <a-descriptions-item label="开始时间">{{ fmtDate(detailTask?.startdate) }}</a-descriptions-item>
              <a-descriptions-item label="结束时间">{{ fmtDate(detailTask?.enddate) }}</a-descriptions-item>
            </a-descriptions>
          </div>

          <div class="detail-section">
            <div class="detail-section-title">所用设备</div>
            <div v-if="detailResources.length" class="detail-resource-list">
              <div v-for="resource in detailResources" :key="resource.name" class="detail-resource-card">
                <div class="detail-resource-name">{{ resource.name }}</div>
                <div class="detail-resource-meta">
                  {{ [resource.workshop, resource.category].filter(Boolean).join(' / ') || '未维护设备信息' }}
                </div>
                <div v-if="resource.description" class="detail-resource-desc">{{ resource.description }}</div>
              </div>
            </div>
            <a-empty v-else description="暂无设备信息" :image-style="{ height: '40px' }" />
          </div>

          <div class="detail-section">
            <div class="detail-section-title">工序设备清单</div>
            <div v-if="detailOperations.length" class="detail-operation-list">
              <div
                v-for="operation in detailOperations"
                :key="`${operation.reference}-${operation.process_type}-${operation.resource || 'na'}`"
                class="detail-operation-item"
              >
                <div class="detail-operation-head">
                  <div class="detail-operation-title">{{ stageLabel(operation.process_type) }}</div>
                  <a-tag :color="operation.is_outsourced ? 'red' : processColor(operation.process_type)">
                    {{ operation.resource || (operation.is_outsourced ? '委外' : '未分配') }}
                  </a-tag>
                </div>
                <div class="detail-operation-meta">工单: {{ operation.reference || '-' }}</div>
                <div class="detail-operation-meta">面别: {{ operation.face_name || '-' }}</div>
                <div class="detail-operation-meta">状态: {{ statusText(operation.status) }}</div>
                <div class="detail-operation-meta">时间: {{ fmtDate(operation.startdate) }} ~ {{ fmtDate(operation.enddate) }}</div>
                <div class="detail-operation-meta">数量: {{ operation.quantity ?? '-' }} / 工时: {{ formatHours(operation.hours) }}</div>
              </div>
            </div>
            <a-empty v-else description="暂无工序记录" :image-style="{ height: '40px' }" />
          </div>

          <div v-if="!agentDialogReadOnly" class="detail-actions">
            <a-button
              type="primary"
              danger
              :loading="outsourceSaving"
              :disabled="!detailTask?.reference || (detailTask?.is_outsourced && !canOpenHeatTreatmentOutsource(detailTask))"
              @click="handleOutsourceClick"
            >
              委外
            </a-button>
            <a-tag v-if="detailTask?.is_outsourced" color="red">当前工序已委外</a-tag>
          </div>
        </div>
      </a-spin>
    </a-drawer>
    <a-modal
      v-model:open="outsourceConfirmVisible"
      :title="getOutsourceModalTitle()"
      width="520px"
      :confirm-loading="outsourceSaving"
      :ok-text="getOutsourceModalOkText()"
      cancel-text="取消"
      @ok="confirmOutsource"
      @cancel="cancelOutsource"
    >
      <a-alert
        :message="getOutsourceModalAlertMessage()"
        type="warning"
        show-icon
        style="margin-bottom: 12px"
      />
      <div class="outsource-modal-body">
        <div class="outsource-row">
          <span class="outsource-label">工单</span>
          <span class="outsource-value">{{ pendingOutsourceTask?.order || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">零件</span>
          <span class="outsource-value">{{ pendingOutsourceTask?.part_code || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">工序</span>
          <span class="outsource-value">{{ pendingOutsourceTask?.process || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">模具编号</span>
          <span class="outsource-value">{{ pendingOutsourceTask?.mold_code || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">项目编号</span>
          <span class="outsource-value">{{ pendingOutsourceTask?.project_code || '-' }}</span>
        </div>
        <a-checkbox v-model:checked="outsourceFormCreateOrder" :disabled="isOutsourceCreateOrderDisabled()">
          同步生成委外单
        </a-checkbox>
      </div>
    </a-modal>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useMachineScheduleWorkspace } from '@/composables/scheduling/useMachineScheduleWorkspace'

const {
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
} = useMachineScheduleWorkspace()

const agentDialogReadOnly = computed(() => {
  const query = route.query || {}
  return query.readOnly === '1' || query.readonly === '1' || query.fromAgent === '1'
})

function handleTaskBarMouseDown(event, machine, task, idx) {
  if (agentDialogReadOnly.value) {
    return
  }
  onDragStart(event, machine, task, idx)
}
</script>

<style scoped src="./MachineScheduleWorkspace.scss"></style>


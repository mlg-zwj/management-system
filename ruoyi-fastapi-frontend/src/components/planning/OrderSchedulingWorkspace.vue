<template>
  <div class="order-scheduling">
    <!-- 顶部工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <h3 class="page-title">订单排程</h3>
        <a-tag color="blue">订单 → 工件 → 工序 三层联动</a-tag>
      </div>
      <div class="toolbar-right">
        <a-button @click="fetchData" :loading="loading">
          <template #icon><ReloadOutlined /></template>刷新
        </a-button>
        <a-button type="primary" @click="runSchedule" :loading="actionLoading === 'run'">
          <template #icon><ThunderboltOutlined /></template>APS排程
        </a-button>
        <a-button type="primary" ghost @click="runBatchSchedule" :loading="actionLoading === 'batch-run'">
          批量排程
        </a-button>
        <a-button @click="reschedulePart" :loading="actionLoading === 'reschedule'">
          APS重排
        </a-button>
        <a-popconfirm title="确定取消当前零件排程吗？" @confirm="cancelSchedule">
          <a-button danger :loading="actionLoading === 'cancel'">
            取消排程
          </a-button>
        </a-popconfirm>
      </div>
    </div>

    <!-- 第一层: 订单信息 -->
    <a-alert
      v-if="schedulingWarnings.warning_count"
      type="warning"
      show-icon
      :message="`人员/设备空闲预警 ${schedulingWarnings.warning_count} 条`"
      :description="`单机空闲超限 ${schedulingWarnings.resource_idle_violations.length} 条；多人多设备同时空闲 ${schedulingWarnings.worker_conflicts.length} 条`"
    />

    <div class="section">
      <div class="section-head">
        <span class="section-title">订单信息</span>
        <div class="section-actions">
          <a-input-search v-model:value="orderSearch" placeholder="搜索订单号/项目号/模具号" style="width: 220px" size="small" allow-clear />
          <a-radio-group v-model:value="orderStatus" size="small" button-style="solid">
            <a-radio-button value="">全部</a-radio-button>
            <a-radio-button value="pending">待排产</a-radio-button>
            <a-radio-button value="partial">部分排产</a-radio-button>
            <a-radio-button value="scheduled">已排未开工</a-radio-button>
            <a-radio-button value="delayed">延期</a-radio-button>
            <a-radio-button value="running">生产中</a-radio-button>
            <a-radio-button value="paused">暂停中</a-radio-button>
            <a-radio-button value="sendback">已派回</a-radio-button>
            <a-radio-button value="completed">已完成</a-radio-button>
            <a-radio-button value="canceled">已取消</a-radio-button>
          </a-radio-group>
        </div>
      </div>
      <a-table :columns="orderCols" :data-source="filteredOrders" size="small"
        :row-selection="{ type: 'radio', selectedRowKeys: selectedOrderKeys, onChange: onOrderSelect }"
        :pagination="{ pageSize: 5, size: 'small', showTotal: (t) => `共 ${t} 条` }"
        row-key="name" class="compact-table"
        :row-class-name="(r) => selectedOrderKeys.includes(r.name) ? 'row-selected' : ''">
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'priority'">
            <a-tag :color="record.priority >= 10 ? 'red' : record.priority >= 8 ? 'orange' : 'blue'" size="small">
              {{ record.priority }}
            </a-tag>
          </template>
          <template v-if="column.key === 'due'">
            <span>{{ record.due || '-' }}</span>
          </template>
          <template v-if="column.key === 'status'">
            <a-badge :status="getOrderStatusMeta(record.scheduling_status || record.status).badge"
              :text="getOrderStatusMeta(record.scheduling_status || record.status).text" />
          </template>
        </template>
      </a-table>
    </div>

    <!-- 第二层: 工件清单 -->
    <div class="section">
      <div class="section-head">
        <span class="section-title">工件清单</span>
        <div class="section-actions">
          <a-switch
            v-model:checked="expandSameMoldParts"
            size="small"
            :disabled="!selectedOrderKeys.length"
          />
          <span class="section-hint">展开同模具零件</span>
          <a-select
            v-model:value="partCategory"
            size="small"
            style="width: 160px"
            :disabled="!selectedOrderKeys.length || !parts.length"
          >
            <a-select-option v-for="category in partCategoryOptions" :key="category" :value="category">
              {{ category }}
            </a-select-option>
          </a-select>
          <span class="section-hint" v-if="!selectedOrderKeys.length">← 请先选择一个订单</span>
          <span class="section-hint" v-else>订单 {{ selectedOrderKeys[0] }} 下属零件</span>
        </div>
      </div>
      <a-table :columns="partCols" :data-source="filteredParts" size="small"
        :row-selection="{ type: 'radio', selectedRowKeys: selectedPartKeys, onChange: onPartSelect }"
        :pagination="false" row-key="name" class="compact-table"
        :row-class-name="(r) => selectedPartKeys.includes(r.name) ? 'row-selected' : ''">
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'precision_grade'">
            <a-tag :color="record.precision_grade === 'high' ? 'red' : 'blue'" size="small">
              {{ record.precision_grade === 'high' ? '高精度' : '标准' }}
            </a-tag>
          </template>
          <template v-if="column.key === 'status'">
            <a-badge
              :status="getOrderStatusMeta(record.scheduling_status || 'pending').badge"
              :text="getOrderStatusMeta(record.scheduling_status || 'pending').text"
            />
          </template>
          <template v-if="column.key === 'dimension'">
            {{ record.dimension_x }}×{{ record.dimension_y }}×{{ record.dimension_z }}
          </template>
          <template v-if="column.key === 'weight'">
            {{ record.weight || '-' }}
          </template>
        </template>
      </a-table>
      <a-empty v-if="selectedOrderKeys.length && !parts.length" description="该订单下无零件数据" :image-style="{ height: '40px' }" />
    </div>

    <!-- 第三层: 工序工时明细 -->
    <div class="section">
      <div class="section-head">
        <span class="section-title">工序工时明细</span>
        <span class="section-hint" v-if="!selectedPartKeys.length">← 请先选择一个零件</span>
        <span class="section-hint" v-else>零件 {{ selectedPartKeys[0] }} 的工艺路线</span>
      </div>
      <a-alert
        v-if="otherExceptionalParts.length"
        type="info"
        show-icon
        class="section-alert"
        :message="`当前选中零件 ${selectedPartKeys[0]}，但同工单还有 ${otherExceptionalParts.length} 个零件存在未排工序`"
        :description="otherExceptionalParts.map((item) => `${item.name}（${getOrderStatusMeta(item.scheduling_status).text}${item.unscheduled_count > 0 ? `，未排 ${item.unscheduled_count} 道` : ''}）`).join('；')"
      />
      <div v-if="selectedPartKeys.length && operationMatchSummary.total" class="match-summary">
        <a-tag color="green">首推设备 {{ operationMatchSummary.matched }}/{{ operationMatchSummary.total }}</a-tag>
        <a-tag color="blue">候选设备 {{ operationMatchSummary.candidateCount }}</a-tag>
        <a-tag color="cyan">已排产 {{ operationMatchSummary.scheduledCount }}/{{ operationMatchSummary.total }}</a-tag>
      </div>
      <a-table :columns="opCols" :data-source="operationsWithAssignments" size="small"
        :pagination="false" :row-key="(record) => record.operation_key || record.name" class="compact-table" :scroll="{ x: 1900 }">
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'sequence'">
            {{ record.displaySequence ?? record.sequence ?? '-' }}
          </template>
          <template v-if="column.key === 'process_type'">
            <a-tag size="small">{{ record.process_type }}</a-tag>
          </template>
          <template v-if="column.key === 'is_outsourced'">
            <a-tag :color="record.is_outsourced ? 'orange' : 'green'" size="small">
              {{ record.is_outsourced ? '委外' : '自制' }}
            </a-tag>
          </template>
          <template v-if="column.key === 'standard_duration_display'">
            <span style="font-weight: 500">{{ record.standard_duration_display }}</span>
          </template>
          <template v-if="column.key === 'simulated_duration_display'">
            <span>{{ record.simulated_duration_display || '-' }}</span>
          </template>
          <template v-if="column.key === 'reserve_hours_display'">
            <span>{{ record.reserve_hours_display || '-' }}</span>
          </template>
          <template v-if="column.key === 'resource'">
            <a-tag v-if="record.resource" color="blue" size="small">{{ record.resource }}</a-tag>
            <span v-else style="color: #bfbfbf">未分配</span>
            <a-tag v-if="record.formalResourceBlocked" color="red" size="small" style="margin-left: 4px">
              已失效
            </a-tag>
          </template>
          <template v-if="column.key === 'assigned_worker_display'">
            <span>{{ formatAssignedWorkerNames(record) }}</span>
          </template>
          <template v-if="column.key === 'recommended_machine'">
            <a-tooltip
              v-if="record.recommendedMachine"
              :title="record.recommendedMachineReason || record.recommendedMachine"
            >
              <a-tag color="green" size="small">{{ record.recommendedMachine }}</a-tag>
            </a-tooltip>
            <span v-else style="color: #bfbfbf">暂无匹配</span>
          </template>
          <template v-if="column.key === 'candidate_machines'">
            <div class="candidate-wrap">
              <a-tooltip
                v-for="candidate in record.machineCandidates"
                :key="`${record.name}-${candidate.machine}`"
                :title="candidate.reason || candidate.machine"
              >
                <a-tag :color="candidate.assigned ? 'blue' : candidate.primary ? 'green' : 'default'" size="small">
                  {{ candidate.machine }}
                </a-tag>
              </a-tooltip>
              <span v-if="!record.machineCandidates.length" style="color: #bfbfbf">暂无候选</span>
            </div>
          </template>
          <template v-if="column.key === 'face_name'">
            <span>{{ record.face_name || '-' }}</span>
          </template>
          <template v-if="column.key === 'mo_status'">
            <a-badge :status="getMoStatusMeta(record.business_status || record.mo_status).badge"
              :text="getMoStatusMeta(record.business_status || record.mo_status).text" />
          </template>
        </template>
      </a-table>
      <a-empty v-if="selectedPartKeys.length && !operations.length" description="该零件下无工序数据" :image-style="{ height: '40px' }" />
    </div>
  </div>
</template>

<script setup>
import { useOrderSchedulingWorkspace } from '@/composables/planning/useOrderSchedulingWorkspace'

const {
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
} = useOrderSchedulingWorkspace()
</script>

<style lang="scss" scoped src="./OrderSchedulingWorkspace.scss"></style>


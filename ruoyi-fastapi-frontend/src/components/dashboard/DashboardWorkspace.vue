<template>
  <div :class="['dashboard-page', { 'dashboard-page--modal-only': isAgentModalOnly }]">
    <a-card v-if="!isAgentModalOnly" :bordered="false" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <h2 class="page-title">工序任务</h2>
          <span class="page-hint">包含未开始生产任务</span>
          <a-button size="small" type="primary" ghost @click="openOutsourceBatchModal">
            委外
          </a-button>
        </div>
        <div class="toolbar-right">
          <a-radio-group v-model:value="timeRange" size="small">
            <a-radio-button value="today">今天</a-radio-button>
            <a-radio-button value="yesterday">昨天</a-radio-button>
            <a-radio-button value="month">本月</a-radio-button>
          </a-radio-group>
          <a-button size="small" @click="fetchAll" :loading="loading">
            <template #icon><ReloadOutlined /></template>
            刷新
          </a-button>
        </div>
      </div>

      <div class="process-cards">
        <div v-for="card in processCards" :key="card.code" class="process-card">
          <div class="pc-top">
            <div class="pc-process-id">
              <span :class="['pc-badge', card.colorClass]">{{ card.label }}</span>
              <span class="pc-code">{{ card.code }}</span>
            </div>
            <div class="pc-stats-right">
              <div class="pc-stat-item">计划数 <span class="pc-stat-val">{{ card.planCount }}</span></div>
              <div v-if="showQualityMetrics" class="pc-stat-item">良品数 <span class="pc-stat-val">{{ card.goodCount }}</span></div>
              <div v-if="showQualityMetrics" class="pc-stat-item">不良品数 <span class="pc-stat-val">{{ card.badCount }}</span></div>
            </div>
          </div>
          <div class="pc-main-num">{{ card.taskCount }}</div>
          <div class="pc-sub">生产任务数</div>
          <div class="pc-progress-row">
            <span class="pc-progress-label">进度</span>
            <div class="pc-progress-bar">
              <div class="pc-progress-fill" :style="{ width: `${card.percent}%`, background: card.barColor }"></div>
            </div>
            <span class="pc-progress-pct">{{ card.percent }}%</span>
          </div>
        </div>
      </div>

      <div class="expand-toggle" @click="showAllCards = !showAllCards">
        {{ showAllCards ? '收起' : '展开更多' }}
      </div>
    </a-card>

    <a-card v-if="!isAgentModalOnly" :bordered="false" class="detail-card page-section">
      <div class="section-header">
        <div class="section-header__left">
          <span class="section-title">工单进度报表</span>
          <span class="section-description">按工单状态查看当前执行情况</span>
        </div>
        <div class="status-tabs">
          <span
            v-for="tab in orderTabs"
            :key="tab.value"
            :class="['status-tab', { active: orderFilter === tab.value }]"
            @click="changeOrderFilter(tab.value)"
          >{{ tab.label }}</span>
        </div>
      </div>

      <div v-if="hasLinkedContext" class="context-banner">
        <span class="context-banner__label">已按联动上下文筛选</span>
        <a-tag v-if="contextOrderFilter" color="blue">工单 {{ contextOrderFilter }}</a-tag>
        <a-tag v-if="contextResourceFilter" color="geekblue">设备 {{ contextResourceFilter }}</a-tag>
        <a-button type="link" size="small" @click="clearLinkedContext">清除筛选</a-button>
      </div>

      <div class="table-wrapper">
        <a-table
          :columns="orderCols"
          :data-source="filteredOrders"
          size="small"
          row-key="reference"
          :loading="loading"
          :pagination="tableOrderPagination"
          @change="handleOrderTableChange"
          :scroll="{ x: orderTableScrollX }"
          bordered
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'reference'">
              <div class="ref-cell">
                <span class="ref-link">{{ record.gongdan_id || record.reference }}</span>
                <span v-if="record.reference && record.reference !== record.gongdan_id" class="ref-meta">
                  {{ record.reference }}
                </span>
              </div>
              <a-tag v-if="record.is_overdue" color="red" size="small" class="inline-status-tag">逾期</a-tag>
            </template>
            <template v-else-if="column.key === 'status'">
              <a-tag
                :color="statusColor(displayOrderStatus(record))"
                size="small"
                :class="{ 'status-tag-clickable': canOpenHeatTreatmentOutsource(record) }"
                @click.stop="handleOutsourceStatusClick(record)"
              >{{ statusText(displayOrderStatus(record)) }}</a-tag>
            </template>
            <template v-else-if="column.key === 'resource_id'">
              <span>{{ record.resource_id || '-' }}</span>
            </template>
            <template v-else-if="column.key === 'assigned_worker_display'">
              <span>{{ record.assigned_worker_display || '-' }}</span>
            </template>
            <template v-else-if="column.key === 'is_outsourced'">
              <a-tag :color="record.is_outsourced ? 'orange' : 'default'" size="small">
                {{ record.is_outsourced ? '是' : '否' }}
              </a-tag>
            </template>
            <template v-else-if="column.key === 'order_arrival_time'">
              {{ formatBackendDateTime(record.order_arrival_time) }}
            </template>
            <template v-else-if="['startdate', 'enddate', 'actual_start', 'actual_end'].includes(column.key)">
              {{ formatBackendDateTime(record[column.key]) }}
            </template>
            <template v-else-if="column.key === 'action'">
              <a-space :size="2">
                <a-button
                  type="link"
                  size="small"
                  :title="getStartBlockedReason(record) || ''"
                  :disabled="!canOrderAction(record, 'start') || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'start')"
                  @click="handleOrderAction(record, 'start')"
                >开始</a-button>
                <a-button
                  type="link"
                  size="small"
                  :disabled="!canOrderAction(record, 'sendback') || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'sendback')"
                  @click="handleOrderAction(record, 'sendback')"
                >派回</a-button>
                <a-button
                  type="link"
                  size="small"
                  :disabled="!canFinishOrder(record) || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'finish')"
                  @click="handleOrderAction(record, 'finish')"
                >完成</a-button>
                <a-button
                  type="link"
                  size="small"
                  :disabled="!canOrderAction(record, 'cancel') || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'cancel')"
                  @click="handleOrderAction(record, 'cancel')"
                >取消</a-button>
                <a-button
                  type="link"
                  size="small"
                  :disabled="!canOrderAction(record, 'pause') || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'pause')"
                  @click="handleOrderAction(record, 'pause')"
                >暂停</a-button>
                <a-button
                  type="link"
                  size="small"
                  danger
                  :disabled="isOrderDone(record) || (!canOpenHeatTreatmentOutsource(record) && record.is_outsourced) || isOutsourceLoading(record.reference)"
                  :loading="isOutsourceLoading(record.reference)"
                  @click="openOutsourceModal(record)"
                >委外</a-button>
                <a-button
                  v-if="showQualityUi"
                  type="link"
                  size="small"
                  :disabled="!canOpenQualityModal(record) || isOrderActionLoading(record.reference)"
                  :loading="isOrderActionLoading(record.reference, 'quality')"
                  @click="openQualityModal(record)"
                >{{ getQualityButtonText(record) }}</a-button>
              </a-space>
            </template>
            <template v-else>
              {{ formatOrderCellValue(record, column) }}
            </template>
          </template>
        </a-table>
      </div>
    </a-card>

    <a-modal
      v-model:open="outsourceBatchVisible"
      title="批次委外"
      width="860px"
      :confirm-loading="outsourceBatchSaving"
      :ok-button-props="{ disabled: !outsourceBatchCheckedKeys.length || outsourceBatchLoading }"
      :mask="!isAgentModalOnly"
      ok-text="创建批次"
      cancel-text="取消"
      @ok="confirmOutsourceBatch"
      @cancel="cancelOutsourceBatch"
    >
      <div class="outsource-batch-modal">
        <div class="outsource-batch-toolbar">
          <div class="outsource-batch-toolbar__row">
            <span class="outsource-batch-label required">委外类型</span>
            <a-radio-group
              v-model:value="outsourceBatchScope"
              button-style="solid"
              size="small"
              :disabled="outsourceBatchLoading || outsourceBatchSaving"
              @change="handleOutsourceBatchScopeChange"
            >
              <a-radio-button value="part">零件委外</a-radio-button>
              <a-radio-button value="operation">工序委外</a-radio-button>
            </a-radio-group>
          </div>
          <div class="outsource-batch-toolbar__row">
            <span class="outsource-batch-label">批次号预览</span>
            <span class="outsource-batch-no">{{ outsourceBatchNo || '-' }}</span>
          </div>
          <div v-if="outsourceBatchScope === 'operation'" class="outsource-batch-toolbar__row">
            <span class="outsource-batch-label">工序种类</span>
            <a-select
              v-model:value="outsourceBatchProcessType"
              :options="outsourceBatchProcessOptions"
              allow-clear
              show-search
              size="small"
              placeholder="全部工序"
              class="outsource-batch-process-select"
              :disabled="outsourceBatchLoading || outsourceBatchSaving"
              :filter-option="filterOutsourceBatchProcessOption"
              @change="handleOutsourceBatchProcessTypeChange"
            />
          </div>
        </div>

        <a-alert
          v-if="outsourceBatchError"
          :message="outsourceBatchError"
          type="error"
          show-icon
          class="outsource-batch-alert"
        />

        <a-alert
          v-else
          :message="outsourceBatchHelpText"
          type="info"
          show-icon
          class="outsource-batch-alert"
        />

        <div class="outsource-batch-tree-panel">
          <div class="outsource-batch-tree-header">
            <span>工单树</span>
            <a-button
              size="small"
              type="link"
              :loading="outsourceBatchLoading"
              @click="loadOutsourceBatchCandidates({ keepSelection: false })"
            >
              重新加载
            </a-button>
          </div>

          <div v-if="outsourceBatchLoading" class="outsource-batch-loading">
            正在加载候选树...
          </div>
          <a-empty
            v-else-if="!outsourceBatchTree.length"
            description="当前没有可委外候选项"
            class="outsource-batch-empty"
          />
          <a-tree
            v-else
            checkable
            block-node
            multiple
            default-expand-all
            :tree-data="outsourceBatchTree"
            :checked-keys="outsourceBatchCheckedKeys"
            @check="handleOutsourceBatchCheck"
          >
            <template #title="{ title, type, selectable, disabled_reason: disabledReason, already_batched: alreadyBatched, completed, process_name: processName }">
              <div class="outsource-batch-node">
                <span class="outsource-batch-node__title">{{ title }}</span>
                <a-tag v-if="type === 'part'" color="blue" size="small">零件</a-tag>
                <a-tag v-else-if="type === 'operation'" color="geekblue" size="small">
                  {{ processName || '工序' }}
                </a-tag>
                <a-tag v-else color="default" size="small">工单</a-tag>
                <a-tag v-if="completed" color="green" size="small">已完成</a-tag>
                <a-tag v-if="alreadyBatched" color="orange" size="small">已入批次</a-tag>
                <span v-if="!selectable && disabledReason" class="outsource-batch-node__reason">
                  {{ disabledReason }}
                </span>
              </div>
            </template>
          </a-tree>
        </div>

        <div class="outsource-batch-footer">
          <div class="outsource-batch-stats">
            <span>已选工单 {{ outsourceBatchStats.orderCount }}</span>
            <span>{{ outsourceBatchStats.scopeLabel }} {{ outsourceBatchStats.leafCount }}</span>
            <span>关联工序 {{ outsourceBatchStats.operationCount }}</span>
          </div>
          <a-input
            v-model:value="outsourceBatchRemark"
            :maxlength="500"
            placeholder="备注，可选"
            class="outsource-batch-remark"
          />
        </div>
      </div>
    </a-modal>

    <a-modal
      v-model:open="outsourceModalVisible"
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
        class="outsource-modal-alert"
      />
      <div class="outsource-modal-body">
        <div class="outsource-row">
          <span class="outsource-label">工单</span>
          <span class="outsource-value">{{ outsourcePendingRow?.order || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">零件</span>
          <span class="outsource-value">{{ outsourcePendingRow?.part_code || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">工序</span>
          <span class="outsource-value">{{ outsourcePendingRow?.process || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">模具编号</span>
          <span class="outsource-value">{{ outsourcePendingRow?.mold_code || '-' }}</span>
        </div>
        <div class="outsource-row">
          <span class="outsource-label">项目编号</span>
          <span class="outsource-value">{{ outsourcePendingRow?.project_code || '-' }}</span>
        </div>
        <div v-if="canSelectPartOutsourceScope()" class="outsource-field-row">
          <span class="outsource-label">委外范围</span>
          <a-radio-group v-model:value="outsourceScope" button-style="solid" size="small">
            <a-radio-button value="operation">单工序委外</a-radio-button>
            <a-radio-button value="part">零件委外</a-radio-button>
          </a-radio-group>
        </div>
        <a-checkbox
          v-model:checked="outsourceCreateOrder"
          :disabled="isOutsourceCreateOrderDisabled()"
        >
          同步生成委外单
        </a-checkbox>
      </div>
    </a-modal>

    <a-modal
      v-if="showQualityUi"
      v-model:open="qualityModalVisible"
      title="质检"
      width="480px"
      :confirm-loading="qualitySaving"
      ok-text="提交"
      cancel-text="取消"
      @ok="confirmQuality"
      @cancel="cancelQuality"
    >
      <div class="quality-modal-body">
        <div class="quality-row">
          <span class="quality-label">工单</span>
          <span class="quality-value">{{ qualityPendingRow?.gongdan_id || qualityPendingRow?.reference || '-' }}</span>
        </div>
        <div class="quality-row">
          <span class="quality-label">零件</span>
          <span class="quality-value">{{ qualityPendingRow?.part_code || '-' }}</span>
        </div>
        <div class="quality-row">
          <span class="quality-label">工序</span>
          <span class="quality-value">{{ qualityPendingRow?.process_label || '-' }}</span>
        </div>
        <div class="quality-field-row">
          <span class="quality-label required">结果</span>
          <a-radio-group v-model:value="qualityResult">
            <a-radio value="pass">合格</a-radio>
            <a-radio value="fail">不合格</a-radio>
          </a-radio-group>
        </div>
        <div v-if="qualityResult === 'fail'" class="quality-field-row">
          <span class="quality-label required">处置</span>
          <a-radio-group v-model:value="qualityFailureDisposition">
            <a-radio
              v-for="option in QUALITY_FAILURE_DISPOSITION_OPTIONS"
              :key="option.value"
              :value="option.value"
            >
              {{ option.label }}
            </a-radio>
          </a-radio-group>
        </div>
        <div class="quality-field-row">
          <span class="quality-label" :class="{ required: qualityResult === 'fail' }">
            {{ qualityResult === 'fail' ? '原因' : '备注' }}
          </span>
          <a-input
            v-model:value="qualityRemark"
            class="quality-remark-input"
            :placeholder="qualityResult === 'fail' ? '请填写不合格原因' : '可选'"
          />
        </div>
      </div>
    </a-modal>
  </div>
</template>

<script setup>
import { useDashboardWorkspace } from '@/composables/dashboard/useDashboardWorkspace'

const {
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
} = useDashboardWorkspace()
</script>

<style lang="scss" scoped src="./DashboardWorkspace.scss"></style>


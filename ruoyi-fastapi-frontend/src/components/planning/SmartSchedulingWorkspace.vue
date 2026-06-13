<template>
  <div class="smart-scheduling-page">
    <a-card :bordered="false" class="hero-card">
      <div class="hero">
        <div>
          <h2 class="page-title">预排产工作台</h2>
          <p class="page-subtitle">
            基于外部工单识别，支持倒排与正排双模式，只生成预案，不直接修改正式计划。
          </p>
        </div>
        <div class="hero-tags">
          <a-tag color="blue">预案层</a-tag>
          <a-tag color="green">倒排 / 正排</a-tag>
          <a-tag color="gold">委外建议仅预览</a-tag>
        </div>
      </div>
    </a-card>

    <a-row :gutter="12" class="top-row">
      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="工单识别" class="panel-card">
          <div class="form-grid">
            <a-select
              v-model:value="selectedOrder"
              placeholder="请选择订单"
              :options="orderOptions"
              show-search
              allow-clear
              @change="handleOrderChange"
            />
            <a-select
              v-model:value="selectedPart"
              placeholder="请选择零件"
              :options="partOptions"
              :disabled="!selectedOrder || isAllOrdersSelected"
              show-search
              allow-clear
              @change="handlePartChange"
            />
            <a-select
              v-model:value="materialStatus"
              placeholder="物料状态"
              :options="materialStatusOptions"
            />
            <a-date-picker
              v-model:value="materialEta"
              show-time
              value-format="YYYY-MM-DDTHH:mm:ss"
              placeholder="预计到料时间"
              style="width: 100%"
            />
            <a-date-picker
              v-model:value="materialArrivalAt"
              show-time
              value-format="YYYY-MM-DDTHH:mm:ss"
              placeholder="实际到料时间"
              style="width: 100%"
            />
          </div>

          <a-descriptions
            v-if="selectedOrderRecord"
            :column="2"
            size="small"
            bordered
            class="meta-descriptions"
          >
            <a-descriptions-item label="订单">{{ selectedOrderRecord.name }}</a-descriptions-item>
            <a-descriptions-item label="模具">{{ selectedOrderRecord.mold_code || '-' }}</a-descriptions-item>
            <a-descriptions-item label="项目">{{ selectedOrderRecord.project_code || '-' }}</a-descriptions-item>
            <a-descriptions-item label="交期">{{ selectedOrderRecord.due || '-' }}</a-descriptions-item>
            <a-descriptions-item label="订单状态">
              {{ getSchedulingStatusText(selectedOrderRecord.scheduling_status || selectedOrderRecord.status) }}
            </a-descriptions-item>
            <a-descriptions-item label="预排范围">{{ currentScopeDisplayName }}</a-descriptions-item>
          </a-descriptions>
        </a-card>
      </a-col>

      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="模式切换" class="panel-card">
          <a-radio-group v-model:value="scheduleMode" button-style="solid" class="mode-switch">
            <a-radio-button value="backward">倒排</a-radio-button>
            <a-radio-button value="forward">正排</a-radio-button>
          </a-radio-group>

          <a-alert
            :type="scheduleMode === 'backward' ? 'info' : 'warning'"
            show-icon
            :message="scheduleMode === 'backward' ? '倒排用于生成最晚到料要求' : '正排用于延期后重算与委外建议'"
            :description="scheduleModeDescription"
            class="mode-alert"
          />

          <a-alert
            v-if="recommendation"
            :type="recommendation.recommended_mode === scheduleMode ? 'success' : 'warning'"
            show-icon
            :message="`系统建议：${recommendation.recommended_mode === 'forward' ? '正排' : '倒排'}`"
            :description="recommendation.reason"
            class="mode-alert"
          />

          <div class="action-bar">
            <a-button
              type="primary"
              :loading="previewLoading"
              @click="generatePreview"
            >
              生成预案
            </a-button>
            <a-button
              :disabled="!currentSessionId || isAllOrdersSelected"
              :loading="recalcLoading"
              @click="recalcPreview"
            >
              重新试排
            </a-button>
            <a-button
              :loading="recommendLoading"
              @click="fetchRecommendation"
            >
              刷新模式建议
            </a-button>
            <a-button
              danger
              :disabled="!currentSessionId"
              :loading="discardLoading"
              @click="discardPreview"
            >
              废弃预案
            </a-button>
            <a-button
              :disabled="!currentSessionId"
              @click="openGanttWithSession()"
            >
              甘特图查看预排结果
            </a-button>
          </div>
        </a-card>
      </a-col>
    </a-row>

    <a-card :bordered="false" title="规则参数" class="panel-card">
      <div class="switch-grid">
        <div class="switch-item">
          <span>锁定已开工/已确认工序</span>
          <a-switch v-model:checked="respectLockedOperations" />
        </div>
        <div class="switch-item">
          <span>遵守当前时间边界</span>
          <a-switch v-model:checked="respectNowBoundary" />
        </div>
        <div class="switch-item">
          <span>允许输出委外建议</span>
          <a-switch v-model:checked="enableOutsourceSuggestion" />
        </div>
        <div class="switch-item switch-item-wide">
          <span>重算起点</span>
          <a-date-picker
            v-model:value="scheduleStart"
            show-time
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="可选，重新试排时生效"
            style="width: 220px"
          />
        </div>
      </div>
    </a-card>

    <a-card :bordered="false" title="预排摘要" class="panel-card">
      <a-empty v-if="!previewReady" description="请选择订单和零件后生成预案" />

      <template v-else>
        <a-alert
          :type="riskSummary?.risk_level === 'high' ? 'warning' : riskSummary?.risk_level === 'medium' ? 'info' : 'success'"
          show-icon
          :message="previewSummary || '预排完成'"
          class="summary-alert"
        />

        <a-alert
          v-if="workerWarningSummary.warning_count"
          type="warning"
          show-icon
          :message="`人员/设备空闲预警 ${workerWarningSummary.warning_count} 条`"
          :description="`单机空闲超限 ${workerWarningSummary.resource_idle_violations.length} 条；多人多设备同时空闲 ${workerWarningSummary.worker_conflicts.length} 条`"
          class="summary-alert"
          style="margin-top: 12px"
        />

        <a-descriptions :column="3" size="small" bordered>
          <a-descriptions-item label="会话">
            {{ currentSession?.session_code || currentSessionId || '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="模式">
            {{ currentSession?.schedule_mode === 'forward' ? '正排' : '倒排' }}
          </a-descriptions-item>
          <a-descriptions-item label="风险等级">
            <a-tag :color="riskTagColor(riskSummary?.risk_level)">
              {{ formatRiskLevelLabel(riskSummary?.risk_level) }}
            </a-tag>
          </a-descriptions-item>
          <a-descriptions-item label="最晚到料时间">
            {{ formatShanghaiDateTime(backwardLatestMaterialTime) }}
          </a-descriptions-item>
          <a-descriptions-item :label="currentSession?.schedule_mode === 'backward' ? '最晚开工时间' : '最早开工时间'">
            {{ formatShanghaiDateTime(summaryStartTime) }}
          </a-descriptions-item>
          <a-descriptions-item label="预计完工时间">
            {{ formatShanghaiDateTime(riskSummary?.estimated_completion_time) }}
          </a-descriptions-item>
          <a-descriptions-item label="延期工序">
            {{ riskSummary?.delayed_count ?? '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="未排入工序">
            {{ riskSummary?.unscheduled_count ?? '-' }}
          </a-descriptions-item>
          <a-descriptions-item label="锁定工序">
            {{ riskSummary?.locked_count ?? '-' }}
          </a-descriptions-item>
        </a-descriptions>

        <a-row :gutter="12" class="mode-result-row">
          <a-col :xs="24" :xl="8">
            <a-card :bordered="false" class="result-mini result-mini-primary">
              <template v-if="currentSession?.schedule_mode === 'backward'">
                <div class="result-mini-title">倒排结果</div>
                <div class="result-mini-value">{{ formatShanghaiDateTime(backwardLatestMaterialTime) }}</div>
                <div class="result-mini-hint">最晚到料时间</div>
                <div class="result-mini-meta">最晚开工：{{ currentSessionBackwardStart }}</div>
                <div class="result-mini-meta">建议动作：{{ riskSummary?.recommended_action || '-' }}</div>
              </template>
              <template v-else>
                <div class="result-mini-title">正排结果</div>
                <div class="result-mini-value">{{ formatShanghaiDateTime(riskSummary?.estimated_completion_time) }}</div>
                <div class="result-mini-hint">预计完工时间</div>
                <div class="result-mini-meta">最大延期：{{ formatDelay(riskSummary?.max_delay_hours) }}</div>
                <div class="result-mini-meta">交付风险：{{ formatRiskLevelLabel(riskSummary?.delivery_risk) }}</div>
              </template>
            </a-card>
          </a-col>
          <a-col :xs="24" :xl="8">
            <a-card :bordered="false" class="result-mini result-mini-secondary">
              <div class="result-mini-title">系统建议</div>
              <div class="result-mini-value">{{ currentSessionRecommendationLabel }}</div>
              <div class="result-mini-hint">
                {{ riskSummary?.recommendation?.reason || recommendation?.reason || '暂无建议' }}
              </div>
              <div class="result-mini-meta">当前表单建议：{{ recommendationModeLabel }}</div>
              <div class="result-mini-meta">推荐动作：{{ riskSummary?.recommended_action || '-' }}</div>
            </a-card>
          </a-col>
          <a-col :xs="24" :xl="8">
            <a-card :bordered="false" class="result-mini result-mini-tertiary">
              <div class="result-mini-title">候选资源覆盖</div>
              <div class="utilization-list">
                <div
                  v-for="item in topCandidateCoverageEntries"
                  :key="item.operation_key"
                  class="utilization-row"
                >
                  <span>{{ item.label }}</span>
                  <span>{{ item.value }}</span>
                </div>
                <a-empty
                  v-if="!topCandidateCoverageEntries.length"
                  description="仅展示候选资源，不做设备分配"
                  :image-style="{ height: '32px' }"
                />
              </div>
            </a-card>
          </a-col>
        </a-row>
      </template>
    </a-card>

    <a-card :bordered="false" title="历史预案" class="panel-card">
      <div class="history-toolbar">
        <span class="history-hint">按当前订单和零件查看最近预排会话</span>
        <div class="history-toolbar-actions">
          <a-select
            v-model:value="historyStatusFilter"
            size="small"
            style="width: 140px"
            :options="historyStatusOptions"
            @change="fetchSessionHistory"
          />
          <a-button size="small" :loading="historyLoading" @click="fetchSessionHistory">
            刷新历史
          </a-button>
        </div>
      </div>
      <a-table
        :columns="historyColumns"
        :data-source="sessionHistory"
        size="small"
        :row-key="historyRowKey"
        :pagination="{ pageSize: 5 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'schedule_mode'">
            <a-tag :color="record.schedule_mode === 'forward' ? 'orange' : 'blue'">
              {{ record.schedule_mode === 'forward' ? '正排' : '倒排' }}
            </a-tag>
          </template>
          <template v-else-if="column.key === 'created_at'">
            <span>{{ formatShanghaiDateTime(record.created_at) }}</span>
          </template>
          <template v-else-if="column.key === 'risk_level'">
            <a-tag :color="riskTagColor(record.risk_level)">{{ formatRiskLevelLabel(record.risk_level) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'action'">
            <a-button type="link" size="small" @click="loadSession(record.session_id)">
              查看
            </a-button>
          </template>
        </template>
      </a-table>
      <a-empty v-if="!sessionHistory.length" description="暂无历史预案" />
    </a-card>

    <a-row :gutter="12" class="data-row">
      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="工时测算" class="panel-card">
          <a-table
            :columns="manHourColumns"
            :data-source="manHours"
            size="small"
            row-key="operation_key"
            :pagination="{ pageSize: 6 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'estimated_hours'">
                <a-tag :color="record.is_outsourced ? 'orange' : 'blue'">
                  {{ formatHours(record.estimated_hours) }}
                </a-tag>
              </template>
            </template>
          </a-table>
          <a-empty v-if="!manHours.length" description="暂无工时结果" />
        </a-card>
      </a-col>

      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="候选资源参考" class="panel-card">
          <a-table
            :columns="machineColumns"
            :data-source="machineAssignments"
            size="small"
            row-key="operation_key"
            :pagination="{ pageSize: 6 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'candidates'">
                <div class="tag-list">
                  <a-tag
                    v-for="candidate in getVisibleMachineCandidates(record.candidates)"
                    :key="`${record.operation_key}-${candidate.machine}`"
                    :color="candidate.primary ? 'green' : 'default'"
                  >
                    {{ candidate.machine }}
                  </a-tag>
                  <a-tooltip
                    v-if="getHiddenMachineCandidateNames(record.candidates).length"
                    :title="getHiddenMachineCandidateNames(record.candidates).join(' / ')"
                  >
                    <a-tag color="blue">
                      +{{ getHiddenMachineCandidateNames(record.candidates).length }}
                    </a-tag>
                  </a-tooltip>
                </div>
              </template>
            </template>
          </a-table>
          <a-empty v-if="!machineAssignments.length" description="暂无候选资源结果" />
        </a-card>
      </a-col>
    </a-row>

    <a-card :bordered="false" title="预排工序结果" class="panel-card">
      <a-table
        :columns="taskColumns"
        :data-source="tasks"
        size="small"
        row-key="operation_key"
        :pagination="{ pageSize: 10 }"
        :scroll="{ x: 1600 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'startdate'">
            <span>{{ formatShanghaiDateTime(record.startdate) }}</span>
          </template>
          <template v-else-if="column.key === 'enddate'">
            <span>{{ formatShanghaiDateTime(record.enddate) }}</span>
          </template>
          <template v-else-if="column.key === 'latest_material_time'">
            <span>{{ formatShanghaiDateTime(record.latest_material_time) }}</span>
          </template>
          <template v-else-if="column.key === 'latest_start_time'">
            <span>{{ formatShanghaiDateTime(record.latest_start_time) }}</span>
          </template>
          <template v-else-if="column.key === 'delay_hours'">
            <span>{{ formatDelay(record.delay_hours) }}</span>
          </template>
          <template v-else-if="column.key === 'recommended_resource_id'">
            <span v-if="!record.recommended_resource_id">-</span>
            <a-tooltip v-else>
              <template #title>
                <div>推荐开始：{{ formatShanghaiDateTime(record.recommended_startdate) || '-' }}</div>
                <div>推荐结束：{{ formatShanghaiDateTime(record.recommended_enddate) || '-' }}</div>
                <div>推荐延期：{{ formatDelay(record.recommended_delay_hours) }}</div>
                <div>减少延期：{{ formatDelay(record.recommended_delay_reduction_hours) }}</div>
                <div>推荐原因：{{ record.recommended_resource_reason || '-' }}</div>
              </template>
              <span>{{ record.recommended_resource_id }}</span>
            </a-tooltip>
          </template>
          <template v-else-if="column.key === 'recommended_worker_display'">
            <span>{{ record.recommended_worker_display || '-' }}</span>
          </template>
          <template v-else-if="column.key === 'candidate_resources'">            <div class="tag-list">
              <a-tag
                v-for="candidate in getVisibleCandidateResources(record.candidate_resources)"
                :key="`${record.operation_key}-${candidate}`"
                color="default"
              >
                {{ candidate }}
              </a-tag>
              <a-tooltip
                v-if="getHiddenCandidateResources(record.candidate_resources).length"
                :title="getHiddenCandidateResources(record.candidate_resources).join(' / ')"
              >
                <a-tag color="blue">
                  +{{ getHiddenCandidateResources(record.candidate_resources).length }}
                </a-tag>
              </a-tooltip>
              <span v-if="!(record.candidate_resources || []).length">-</span>
            </div>
          </template>
          <template v-else-if="column.key === 'risk_level'">
            <a-tag :color="riskTagColor(record.risk_level)">{{ formatRiskLevelLabel(record.risk_level) }}</a-tag>
          </template>
          <template v-else-if="column.key === 'locked'">
            <a-tag :color="record.locked ? 'purple' : 'default'">{{ record.locked ? '锁定' : '可重排' }}</a-tag>
          </template>
          <template v-else-if="column.key === 'is_outsourced'">
            <a-tag :color="record.is_outsourced ? 'orange' : 'green'">{{ record.is_outsourced ? '委外' : '自制' }}</a-tag>
          </template>
          <template v-else-if="column.key === 'suggest_outsource'">
            <span>{{ formatSuggestedOutsourceText(record) }}</span>
          </template>
        </template>
      </a-table>
      <a-empty v-if="!tasks.length" description="暂无预排工序结果" />
    </a-card>

    <a-row :gutter="12" class="data-row">
      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="与正式计划差异" class="panel-card">
          <div class="history-hint diff-hint">
            一条记录只表示一个差异点，同一工序可能同时出现“换机”“时间移动”等多条差异。
          </div>
          <a-table
            :columns="diffColumns"
            :data-source="diffSummary.details || []"
            size="small"
            :row-key="diffRowKey"
            :pagination="{ pageSize: 8 }"
            :scroll="{ x: 1280 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'diff_type'">
                <a-tag :color="diffTypeTagColor(record.diff_type)">
                  {{ formatPreplanDiffType(record.diff_type) }}
                </a-tag>
              </template>
              <template v-else-if="column.key === 'impact_level'">
                <a-tag :color="riskTagColor(record.impact_level)">
                  {{ formatPreplanImpactLevel(record.impact_level) }}
                </a-tag>
              </template>
              <template v-else-if="column.key === 'summary'">
                <div class="diff-summary">
                  {{ formatPreplanDiffSummary(record) }}
                </div>
              </template>
              <template v-else-if="column.key === 'before_value'">
                <div class="diff-state">
                  <div class="diff-state-label">正式计划</div>
                  <div class="diff-state-value">{{ formatPreplanDiffState(record, 'before') }}</div>
                </div>
              </template>
              <template v-else-if="column.key === 'after_value'">
                <div class="diff-state">
                  <div class="diff-state-label diff-state-label-after">预排结果</div>
                  <div class="diff-state-value">{{ formatPreplanDiffState(record, 'after') }}</div>
                </div>
              </template>
              <template v-else-if="column.key === 'impact_reason'">
                <div class="diff-reason">
                  {{ record.impact_reason || '-' }}
                </div>
              </template>
            </template>
          </a-table>
          <a-empty v-if="!(diffSummary.details || []).length" description="暂无差异" />
        </a-card>
      </a-col>

      <a-col :xs="24" :xl="12">
        <a-card :bordered="false" title="委外建议" class="panel-card">
          <a-table
            :columns="suggestionColumns"
            :data-source="outsourceSuggestions"
            size="small"
            :row-key="suggestionRowKey"
            :pagination="{ pageSize: 8 }"
            :scroll="{ x: 1500 }"
          >
            <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'target_type'">
                <a-tag :color="record.target_type === 'part' ? 'red' : 'orange'">
                  {{ formatSuggestionTargetType(record.target_type) }}
                </a-tag>
              </template>
              <template v-else-if="column.key === 'recommended_resource_id'">
                <span>{{ record.recommended_resource_id || '-' }}</span>
              </template>
              <template v-else-if="column.key === 'target_window'">
                <span>{{ formatPreplanWindow(record.target_window_start, record.target_window_end) }}</span>
              </template>
              <template v-else-if="column.key === 'has_internal_slot_in_target_window'">
                <a-tag :color="record.has_internal_slot_in_target_window ? 'green' : 'red'">
                  {{ formatInternalSlotLabel(record.has_internal_slot_in_target_window) }}
                </a-tag>
              </template>
              <template v-else-if="column.key === 'delay_hours_before'">
                <span>{{ formatDelay(record.delay_hours_before) }}</span>
              </template>
              <template v-else-if="column.key === 'delay_hours_after_internal'">
                <span>{{ formatDelay(record.delay_hours_after_internal) }}</span>
              </template>
              <template v-else-if="column.key === 'estimated_delay_hours_after_outsource'">
                <span>{{ formatDelay(record.estimated_delay_hours_after_outsource) }}</span>
              </template>
              <template v-else-if="column.key === 'gain_vs_internal_hours'">
                <span>{{ formatDelay(record.gain_vs_internal_hours) }}</span>
              </template>
            </template>
          </a-table>
          <a-empty v-if="!outsourceSuggestions.length" description="当前没有委外建议" />
        </a-card>
      </a-col>
    </a-row>
  </div>
</template>

<script setup>
import { useSmartSchedulingWorkspace } from '@/composables/planning/useSmartSchedulingWorkspace'

const {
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
  isAllOrdersSelected,
  isOrderScope,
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
} = useSmartSchedulingWorkspace()
</script>

<style lang="scss" scoped src="./SmartSchedulingWorkspace.scss"></style>


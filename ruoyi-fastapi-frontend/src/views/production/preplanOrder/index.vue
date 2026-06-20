<template>
  <div class="app-container preplan-order-page">
    <el-card shadow="never" class="toolbar-card">
      <div class="toolbar">
        <div>
          <div class="page-title">预排产工单</div>
          <div class="page-subtitle">用于未齐套但已具备工艺基础的零件提前测算排产，不进入正式生产执行链路。</div>
        </div>
        <div class="toolbar-actions">
          <el-button type="primary" icon="Plus" @click="openCreateDialog" v-hasPermi="['production:preplanOrder:add']">
            新建预排产
          </el-button>
          <el-button icon="Refresh" :loading="loading" @click="getList">刷新</el-button>
        </div>
      </div>

      <el-form :model="queryParams" ref="queryRef" inline class="filter-form">
        <el-form-item label="任务号" prop="preplanNo">
          <el-input v-model="queryParams.preplanNo" placeholder="预排产任务号" clearable style="width: 180px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="项目" prop="projectNo">
          <el-input v-model="queryParams.projectNo" placeholder="项目编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="模具" prop="moldNo">
          <el-input v-model="queryParams.moldNo" placeholder="模具编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="零件编号" prop="partNo">
          <el-input v-model="queryParams.partNo" placeholder="零件编号" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="零件名称" prop="partName">
          <el-input v-model="queryParams.partName" placeholder="零件名称" clearable style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="物料" prop="materialStatus">
          <el-select v-model="queryParams.materialStatus" clearable placeholder="物料状态" style="width: 140px" @change="handleQuery">
            <el-option v-for="item in materialStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" :loading="loading" @click="handleQuery">搜索</el-button>
          <el-button icon="Refresh" :disabled="loading" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-row :gutter="12" class="stat-row">
      <el-col v-for="item in statCards" :key="item.key" :xs="12" :sm="6">
        <div class="stat-card">
          <span class="stat-label">{{ item.label }}</span>
          <strong :class="['stat-value', item.tone]">{{ item.value }}</strong>
          <span class="stat-foot">{{ item.foot }}</span>
        </div>
      </el-col>
    </el-row>

    <el-card shadow="never" class="content-card">
      <div class="table-actions">
        <el-button
          type="success"
          icon="Finished"
          :disabled="!convertibleSelectedRows.length"
          :loading="batchConvertLoading"
          @click="handleBatchConvert"
          v-hasPermi="['production:preplanOrder:convert']"
        >
          批量转正式工单
        </el-button>
        <el-button
          type="danger"
          icon="Delete"
          :disabled="!discardableSelectedRows.length"
          :loading="batchDiscardLoading"
          @click="handleBatchDiscard"
          v-hasPermi="['production:preplanOrder:discard']"
        >
          批量废弃
        </el-button>
        <span v-if="selectedPreplanRows.length" class="table-actions__summary">
          已选择 {{ selectedPreplanRows.length }} 条
        </span>
      </div>
      <el-table
        v-loading="loading"
        :data="preplanTreeFlatRows"
        row-key="rowKey"
        :row-class-name="preplanTreeRowClassName"
        :span-method="preplanTableSpanMethod"
        class="preplan-table"
        @selection-change="handlePreplanSelectionChange"
      >
        <el-table-column type="selection" width="48" align="center" :selectable="preplanRowSelectable" />
        <el-table-column label="项目编号" align="center" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.rowType === 'operationDetail'" class="operation-expand">
              <div class="operation-expand__head">
                <span>工序明细</span>
                <span class="operation-expand__hint">{{ operationExpandSummary(row.parentOrder) }}</span>
              </div>
              <el-table
                :data="operationDetailsOf(row.parentOrder)"
                border
                size="small"
                class="operation-detail-table"
                empty-text="暂无工序明细"
              >
                <el-table-column label="工序号" prop="operationNo" width="90" show-overflow-tooltip />
                <el-table-column label="工序名称" prop="operationName" min-width="160" show-overflow-tooltip />
                <el-table-column label="计划工时" width="90" align="center">
                  <template #default="{ row: operation }">{{ formatQuantity(operation.planHours) }}</template>
                </el-table-column>
                <el-table-column label="预留工时" width="90" align="center">
                  <template #default="{ row: operation }">{{ formatQuantity(operation.reserveHours) }}</template>
                </el-table-column>
                <el-table-column label="排产状态" width="95" align="center">
                  <template #default="{ row: operation }">
                    <el-tag :type="operationScheduleTag(operation.scheduleStatus)">
                      {{ operationScheduleText(operation.scheduleStatus) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="委外判断" width="105" align="center">
                  <template #default="{ row: operation }">
                    <el-tag :type="operationOutsourceTag(operation.outsourceType)">
                      {{ operationOutsourceText(operation.outsourceType) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="预计开始" min-width="145" show-overflow-tooltip>
                  <template #default="{ row: operation }">{{ formatDateTime(operation.scheduleStart) }}</template>
                </el-table-column>
                <el-table-column label="预计结束" min-width="145" show-overflow-tooltip>
                  <template #default="{ row: operation }">{{ formatDateTime(operation.scheduleEnd) }}</template>
                </el-table-column>
                <el-table-column label="说明" min-width="180" show-overflow-tooltip>
                  <template #default="{ row: operation }">{{ operation.outsourceReason || '-' }}</template>
                </el-table-column>
              </el-table>
            </div>
            <div v-else-if="row.rowType === 'project'" class="preplan-tree-cell preplan-tree-cell--group">
              <el-button
                v-if="preplanTreeCanExpand(row)"
                class="preplan-tree-toggle"
                text
                @click.stop="togglePreplanTreeRow(row)"
              >
                <el-icon>
                  <ArrowDown v-if="preplanTreeIsExpanded(row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="preplan-tree-toggle-spacer"></span>
              <span class="preplan-tree-main">{{ row.projectNo || '-' }}</span>
              <span class="preplan-tree-toggle-spacer"></span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="模具编号" align="center" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.rowType === 'mold'" class="preplan-tree-cell preplan-tree-cell--group">
              <el-button
                v-if="preplanTreeCanExpand(row)"
                class="preplan-tree-toggle"
                text
                @click.stop="togglePreplanTreeRow(row)"
              >
                <el-icon>
                  <ArrowDown v-if="preplanTreeIsExpanded(row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="preplan-tree-toggle-spacer"></span>
              <span class="preplan-tree-main">{{ row.moldNo || '-' }}</span>
              <span class="preplan-tree-toggle-spacer"></span>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="任务号" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.rowType === 'order'" class="preplan-tree-cell">
              <el-button
                v-if="operationDetailsOf(row).length"
                class="preplan-tree-toggle"
                text
                @click.stop="togglePreplanOrderDetails(row)"
              >
                <el-icon>
                  <ArrowDown v-if="preplanOrderDetailsExpanded(row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="preplan-tree-toggle-spacer"></span>
              <span>{{ row.preplanNo || '-' }}</span>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="零件编号" min-width="115" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.rowType === 'order'">{{ row.partNo || '-' }}</span>
            <span v-else-if="row.rowType === 'operation'" class="preplan-tree-operation">{{ row.operationNo || '-' }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="数量" prop="quantity" width="60" align="center">
          <template #default="{ row }">{{ row.rowType === 'order' ? formatQuantity(row.quantity) : '' }}</template>
        </el-table-column>
        <el-table-column label="计划交期" min-width="110" align="center" show-overflow-tooltip>
          <template #default="{ row }">{{ row.rowType === 'order' ? formatDateTime(row.plannedDueTime) : '-' }}</template>
        </el-table-column>
        <el-table-column label="物料状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.rowType === 'order'" :type="materialStatusTag(row.materialStatus)">{{ materialStatusText(row.materialStatus) }}</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="排产决策" min-width="110" align="center" show-overflow-tooltip>
          <template #default="{ row }">
            <el-tag v-if="row.rowType === 'order'" :type="schedulingDecisionTag(row.schedulingDecision)">
              {{ schedulingDecisionText(row.schedulingDecision) }}
            </el-tag>
            <el-tag v-else-if="row.rowType === 'operation'" :type="operationOutsourceTag(row.outsourceType)">
              {{ operationOutsourceText(row.outsourceType) }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="预计到料" min-width="110" align="center" show-overflow-tooltip>
          <template #default="{ row }">{{ row.rowType === 'order' ? formatDateTime(row.materialEta) : '-' }}</template>
        </el-table-column>
        <el-table-column label="转正式工单" min-width="115" show-overflow-tooltip>
          <template #default="{ row }">{{ row.rowType === 'order' ? row.convertedWorkOrderNo || '-' : row.rowType === 'operation' ? operationScheduleText(row.scheduleStatus) : '-' }}</template>
        </el-table-column>
        <el-table-column label="创建时间" min-width="155" align="center" class-name="datetime-cell" show-overflow-tooltip>
          <template #default="{ row }">{{ row.rowType === 'order' ? formatDateTime(row.createdAt) : row.rowType === 'operation' ? formatDateTime(row.scheduleStart) : '-' }}</template>
        </el-table-column>
        <el-table-column label="说明" min-width="240" class-name="preplan-description-cell">
          <template #default="{ row }">
            <span class="preplan-description-text">{{ preplanOutsourceSummaryText(row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <template v-if="row.rowType === 'order'">
            <el-button
              link
              type="success"
              :loading="isRowActionLoading(row, 'convert')"
              :disabled="!isConvertible(row)"
              @click="handleConvert(row)"
              v-hasPermi="['production:preplanOrder:convert']"
            >
              转正式工单
            </el-button>
            <el-button
              link
              type="danger"
              :loading="isRowActionLoading(row, 'discard')"
              :disabled="isDiscarded(row)"
              @click="handleDiscard(row)"
              v-hasPermi="['production:preplanOrder:discard']"
            >
              废弃
            </el-button>
            </template>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-show="preplanGroupTotal > 0"
        :total="preplanGroupTotal"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="handlePreplanGroupPagination"
      />
    </el-card>

    <el-dialog
      v-model="createOpen"
      title="新建预排产工单"
      width="calc(100vw - 96px)"
      top="4vh"
      append-to-body
      class="preplan-create-dialog"
      @closed="handleCreateClosed"
    >
      <div class="candidate-toolbar">
        <el-form :model="candidateQuery" inline>
          <el-form-item label="关键字">
            <el-input v-model="candidateQuery.keyword" placeholder="项目/模具/零件" clearable style="width: 220px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="模具">
            <el-input v-model="candidateQuery.moldNo" placeholder="模具编号" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="零件编号">
            <el-input v-model="candidateQuery.partNo" placeholder="零件编号" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item label="零件名称">
            <el-input v-model="candidateQuery.partName" placeholder="零件名称" clearable style="width: 150px" @keyup.enter="getCandidateList" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" :loading="candidateLoading" @click="getCandidateList">查询候选</el-button>
          </el-form-item>
          <el-form-item>
            <el-checkbox v-model="showUnavailableCandidates">显示不可下达</el-checkbox>
          </el-form-item>
        </el-form>
        <el-form :model="generateForm" inline>
          <el-form-item label="目标交期">
            <el-date-picker
              v-model="generateForm.plannedDueTime"
              type="datetime"
              value-format="YYYY-MM-DD HH:mm:ss"
              placeholder="可选"
              style="width: 190px"
            />
          </el-form-item>
          <el-form-item label="预计到料">
            <el-date-picker
              v-model="generateForm.materialEta"
              type="datetime"
              value-format="YYYY-MM-DD HH:mm:ss"
              placeholder="可选"
              style="width: 190px"
            />
          </el-form-item>
        </el-form>
      </div>

      <el-alert
        class="candidate-alert"
        type="info"
        :closable="false"
        :title="`候选池 ${candidateList.length} 条，可下达 ${selectableCandidateCount} 条，不可下达 ${unavailableCandidateCount} 条，已选择 ${selectedCandidatePartIds.length} 个零件`"
      />

      <el-table
        ref="candidateTableRef"
        v-loading="candidateLoading"
        :data="candidateTreeFlatRows"
        row-key="rowKey"
        border
        class="candidate-table"
        :row-class-name="candidateTreeRowClassName"
        @selection-change="handleCandidateSelectionChange"
        @row-click="handleCandidateTreeRowClick"
      >
        <el-table-column type="selection" width="52" align="center" :selectable="candidateSelectable" />
        <el-table-column label="项目编号" width="130" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.rowType === 'project'" class="candidate-tree-cell candidate-tree-cell--group">
              <el-button
                v-if="candidateTreeCanExpand(row)"
                class="candidate-tree-toggle"
                text
                @click.stop="toggleCandidateTreeRow(row)"
              >
                <el-icon>
                  <ArrowDown v-if="candidateTreeIsExpanded(row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="candidate-tree-toggle-spacer"></span>
              <span class="candidate-tree-main">{{ row.projectNo || '-' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="模具编号" width="170" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.rowType === 'mold'" class="candidate-tree-cell candidate-tree-cell--group">
              <el-button
                v-if="candidateTreeCanExpand(row)"
                class="candidate-tree-toggle"
                text
                @click.stop="toggleCandidateTreeRow(row)"
              >
                <el-icon>
                  <ArrowDown v-if="candidateTreeIsExpanded(row)" />
                  <ArrowRight v-else />
                </el-icon>
              </el-button>
              <span v-else class="candidate-tree-toggle-spacer"></span>
              <span class="candidate-tree-main candidate-tree-main--mold">{{ row.moldNo || '-' }}</span>
            </div>
            <span v-else-if="row.rowType === 'project'">-</span>
          </template>
        </el-table-column>
        <el-table-column label="零件编号" width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.rowType === 'part'" class="candidate-tree-part">{{ row.partNo || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="零件名称" width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.rowType === 'part'">{{ row.partName || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="数量" prop="quantity" width="70" align="center">
          <template #default="{ row }">{{ row.rowType === 'part' ? formatQuantity(row.quantity) : '' }}</template>
        </el-table-column>
        <el-table-column label="工艺路线" prop="processRouteText" min-width="260" show-overflow-tooltip />
        <el-table-column label="物料状态" width="96" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.rowType === 'part'" :type="materialStatusTag(row.materialStatus)">{{ materialStatusText(row.materialStatus) }}</el-tag>
            <el-tag v-else :type="Number(row.blockedPartCount || 0) > 0 ? 'warning' : 'success'">
              {{ Number(row.blockedPartCount || 0) > 0 ? '部分可下达' : '可下达' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="可下达" width="108" align="center">
          <template #default="{ row }">
            <el-tag :type="candidateAvailabilityTag(row)">
              {{ candidateAvailabilityText(row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="说明" min-width="210" show-overflow-tooltip>
          <template #default="{ row }">{{ candidateTreeRemarkText(row) }}</template>
        </el-table-column>
      </el-table>

      <el-form :model="generateForm" class="remark-form">
        <el-form-item label="备注">
          <el-input v-model="generateForm.remark" type="textarea" :rows="2" maxlength="300" show-word-limit />
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="generateLoading" :disabled="selectedCandidatePartIds.length === 0" @click="submitGenerate">
            生成并推送排产
          </el-button>
          <el-button @click="createOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PreplanOrder">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, ArrowRight } from '@element-plus/icons-vue'
import { parseTime } from '@/utils/ruoyi'
import {
  convertPreplanOrder,
  convertPreplanOrders,
  discardPreplanOrder,
  generatePreplanOrder,
  listPreplanOrder,
  listPreplanOrderCandidates
} from '@/api/production/preplanOrder'

const loading = ref(false)
const candidateLoading = ref(false)
const generateLoading = ref(false)
const batchDiscardLoading = ref(false)
const batchConvertLoading = ref(false)
const createOpen = ref(false)
const orderTotal = ref(0)
const preplanOrderList = ref([])
const candidateList = ref([])
const selectedPreplanRows = ref([])
const selectedCandidateRows = ref([])
const showUnavailableCandidates = ref(false)
const rowActionLoading = ref({})
const expandedPreplanProjectKeys = ref(new Set())
const expandedPreplanMoldKeys = ref(new Set())
const expandedPreplanOrderKeys = ref(new Set())
const expandedCandidateProjectKeys = ref(new Set())
const expandedCandidateMoldKeys = ref(new Set())
const queryRef = ref()
const candidateTableRef = ref()

const queryParams = reactive({
  pageNum: 1,
  pageSize: 10,
  preplanNo: undefined,
  projectNo: undefined,
  moldNo: undefined,
  partNo: undefined,
  partName: undefined,
  materialStatus: undefined
})

const PREPLAN_FETCH_PAGE_SIZE = 5000

const candidateQuery = reactive({
  keyword: undefined,
  moldNo: undefined,
  partNo: undefined,
  partName: undefined
})

const generateForm = reactive({
  plannedDueTime: undefined,
  materialEta: undefined,
  remark: undefined
})

const materialStatusOptions = [
  { value: 'pending_material', label: '待到料' },
  { value: 'pending', label: '待到料' },
  { value: 'partial', label: '部分到料' },
  { value: 'arrived', label: '已满足' },
  { value: 'delayed', label: '延期' }
]

const statCards = computed(() => {
  const rows = preplanOrderList.value
  const pendingMaterial = rows.filter((item) => ['pending_material', 'pending'].includes(normalizedStatus(item.materialStatus))).length
  const partialMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'partial').length
  const arrivedMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'arrived').length
  const delayedMaterial = rows.filter((item) => normalizedStatus(item.materialStatus) === 'delayed').length
  return [
    { key: 'total', label: '当前任务', value: rows.length, foot: `工单总数 ${orderTotal.value}`, tone: 'primary' },
    { key: 'pending', label: '待到料', value: pendingMaterial, foot: '默认预排产物料状态', tone: 'warning' },
    { key: 'partial', label: '部分到料', value: partialMaterial, foot: '需要继续跟踪到料', tone: 'primary' },
    { key: 'arrived', label: '已满足/延期', value: arrivedMaterial, foot: `延期 ${delayedMaterial}`, tone: delayedMaterial ? 'danger' : 'success' }
  ]
})

const preplanTreeRows = computed(() => {
  const projectMap = new Map()
  preplanOrderList.value.forEach((item, index) => {
    const projectKey = item.projectNo || `NO_PROJECT_${index}`
    if (!projectMap.has(projectKey)) {
      projectMap.set(projectKey, new Map())
    }
    const moldMap = projectMap.get(projectKey)
    const moldKey = item.moldNo || item.moldId || `NO_MOLD_${index}`
    if (!moldMap.has(moldKey)) {
      moldMap.set(moldKey, [])
    }
    moldMap.get(moldKey).push(item)
  })

  return Array.from(projectMap.entries()).map(([projectKey, moldMap], projectIndex) => {
    const moldRows = Array.from(moldMap.entries()).map(([moldKey, orders], moldIndex) => {
      const firstOrder = orders[0] || {}
      const orderRows = orders.map((order, orderIndex) => ({
        ...order,
        rowType: 'order',
        rowKey: `ORDER_${order.id || order.preplanNo || orderIndex}`
      }))
      return {
        rowType: 'mold',
        rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_${moldIndex}`,
        projectNo: firstOrder.projectNo,
        moldNo: firstOrder.moldNo,
        orderCount: orders.length,
        operationCount: orderRows.reduce((sum, order) => sum + operationDetailsOf(order).length, 0),
        mandatoryOutsourceCount: orderRows.reduce((sum, order) => sum + operationDetailsOf(order).filter((item) => normalizedStatus(item.outsourceType) === 'mandatory_outsource').length, 0),
        suggestionOutsourceCount: orderRows.reduce((sum, order) => sum + operationDetailsOf(order).filter((item) => normalizedStatus(item.outsourceType) === 'needs_outsource').length, 0),
        partOutsourceCount: orderRows.filter((order) => isOutsourcePreplanOrder(order)).length,
        children: orderRows
      }
    })
    const orderCount = moldRows.reduce((sum, item) => sum + Number(item.orderCount || 0), 0)
    const operationCount = moldRows.reduce((sum, item) => sum + Number(item.operationCount || 0), 0)
    const mandatoryOutsourceCount = moldRows.reduce((sum, item) => sum + Number(item.mandatoryOutsourceCount || 0), 0)
    const suggestionOutsourceCount = moldRows.reduce((sum, item) => sum + Number(item.suggestionOutsourceCount || 0), 0)
    const partOutsourceCount = moldRows.reduce((sum, item) => sum + Number(item.partOutsourceCount || 0), 0)
    return {
      rowType: 'project',
      rowKey: `PROJECT_${projectKey}_${projectIndex}`,
      projectNo: moldRows[0]?.projectNo || projectKey,
      orderCount,
      operationCount,
      mandatoryOutsourceCount,
      suggestionOutsourceCount,
      partOutsourceCount,
      children: moldRows
    }
  })
})

const preplanGroupTotal = computed(() => preplanTreeRows.value.length)

const pagedPreplanTreeRows = computed(() => {
  const pageNum = Math.max(1, Number(queryParams.pageNum || 1))
  const pageSize = Math.max(1, Number(queryParams.pageSize || 10))
  const start = (pageNum - 1) * pageSize
  return preplanTreeRows.value.slice(start, start + pageSize)
})

const preplanTreeFlatRows = computed(() => {
  const rows = []
  pagedPreplanTreeRows.value.forEach((projectRow) => {
    rows.push(preplanDisplayRow(projectRow))
    if (!preplanTreeIsExpanded(projectRow)) return
    ;(projectRow.children || []).forEach((moldRow) => {
      rows.push(preplanDisplayRow(moldRow))
      if (!preplanTreeIsExpanded(moldRow)) return
      ;(moldRow.children || []).forEach((orderRow) => {
        rows.push(preplanDisplayRow(orderRow))
        if (preplanOrderDetailsExpanded(orderRow)) {
          rows.push({
            rowType: 'operationDetail',
            rowKey: `${orderRow.rowKey}_OPERATION_DETAIL`,
            parentOrder: orderRow
          })
        }
      })
    })
  })
  return rows
})

const candidateHierarchy = computed(() => {
  const projectMap = new Map()
  candidateList.value.forEach((item, index) => {
    const projectKey = item.projectNo || `NO_PROJECT_${item.moldNo || index}`
    if (!projectMap.has(projectKey)) {
      projectMap.set(projectKey, new Map())
    }
    const moldMap = projectMap.get(projectKey)
    const moldKey = item.moldId || item.moldNo || `NO_MOLD_${index}`
    if (!moldMap.has(moldKey)) {
      moldMap.set(moldKey, [])
    }
    moldMap.get(moldKey).push(item)
  })

  const projectRows = []
  const moldRowsByProjectKey = new Map()
  const partRowsByMoldRowKey = new Map()

  Array.from(projectMap.entries()).forEach(([projectKey, moldMap], projectIndex) => {
    const moldRows = []
    Array.from(moldMap.entries()).forEach(([moldKey, items], moldIndex) => {
      const allPartRows = items.map((item, partIndex) => {
        const selectablePartIds = item.selectable && item.partId ? [Number(item.partId)] : []
        return {
          ...item,
          rowType: 'part',
          rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_PART_${item.partId || item.partNo || partIndex}_${partIndex}`,
          totalPartCount: 1,
          selectablePartCount: selectablePartIds.length,
          blockedPartCount: selectablePartIds.length ? 0 : 1,
          selectablePartIds
        }
      })
      const visiblePartRows = showUnavailableCandidates.value ? allPartRows : allPartRows.filter((item) => candidateSelectable(item))
      const firstPart = allPartRows[0]
      if (!firstPart) return
      const selectablePartIds = uniqueNumberList(allPartRows.flatMap((item) => item.selectablePartIds || []))
      if (!showUnavailableCandidates.value && !selectablePartIds.length) return
      const moldRow = {
        rowType: 'mold',
        rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_${projectIndex}_${moldIndex}`,
        projectNo: firstPart.projectNo,
        moldId: firstPart.moldId,
        moldNo: firstPart.moldNo,
        totalPartCount: allPartRows.length,
        visiblePartCount: visiblePartRows.length,
        childCount: visiblePartRows.length,
        selectablePartCount: selectablePartIds.length,
        blockedPartCount: Math.max(allPartRows.length - selectablePartIds.length, 0),
        selectablePartIds,
        selectable: selectablePartIds.length > 0,
        blockReason: summarizeCandidateBlockReason(allPartRows),
        processRouteText: ''
      }
      moldRows.push(moldRow)
      partRowsByMoldRowKey.set(moldRow.rowKey, visiblePartRows)
    })
    const firstMold = moldRows[0]
    if (!firstMold) return
    const selectablePartIds = uniqueNumberList(moldRows.flatMap((item) => item.selectablePartIds || []))
    const totalPartCount = moldRows.reduce((sum, item) => sum + Number(item.totalPartCount || 0), 0)
    const projectRow = {
      rowType: 'project',
      rowKey: `PROJECT_${projectKey}_${projectIndex}`,
      projectNo: firstMold.projectNo,
      totalPartCount,
      childCount: moldRows.length,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount: Math.max(totalPartCount - selectablePartIds.length, 0),
      selectablePartIds,
      selectable: selectablePartIds.length > 0,
      blockReason: summarizeCandidateBlockReason(moldRows),
      processRouteText: ''
    }
    projectRows.push(projectRow)
    moldRowsByProjectKey.set(projectRow.rowKey, moldRows)
  })

  return { projectRows, moldRowsByProjectKey, partRowsByMoldRowKey }
})

const candidateTreeFlatRows = computed(() => {
  const rows = []
  try {
    candidateHierarchy.value.projectRows.forEach((projectRow) => {
      rows.push(projectRow)
      if (!candidateTreeIsExpanded(projectRow)) return
      const moldRows = candidateHierarchy.value.moldRowsByProjectKey.get(projectRow.rowKey) || []
      moldRows.forEach((moldRow) => {
        rows.push(moldRow)
        if (!candidateTreeIsExpanded(moldRow)) return
        rows.push(...(candidateHierarchy.value.partRowsByMoldRowKey.get(moldRow.rowKey) || []))
      })
    })
  } catch {
    return []
  }
  return rows
})

const selectableCandidateCount = computed(() => candidateList.value.filter((item) => candidateSelectable(item)).length)

const unavailableCandidateCount = computed(() => candidateList.value.length - selectableCandidateCount.value)

const selectedCandidatePartIds = computed(() => uniqueNumberList(selectedCandidateRows.value.flatMap((item) => selectablePartIdsOf(item))))

const discardableSelectedRows = computed(() => selectedPreplanRows.value.filter((item) => preplanRowSelectable(item)))

const convertibleSelectedRows = computed(() => selectedPreplanRows.value.filter((item) => isConvertible(item)))

function rowsOf(response) {
  const data = response?.data
  if (Array.isArray(response?.rows)) return response.rows
  if (Array.isArray(data?.rows)) return data.rows
  if (Array.isArray(data?.list)) return data.list
  if (Array.isArray(data)) return data
  return []
}

function totalOf(response, rows = []) {
  return Number(response?.total ?? response?.data?.total ?? response?.data?.count ?? rows.length)
}

function pick(row, ...keys) {
  for (const key of keys) {
    if (row?.[key] !== undefined && row?.[key] !== null) {
      return row[key]
    }
  }
  return undefined
}

function normalizeOperationDetails(rows = []) {
  if (!Array.isArray(rows)) return []
  return rows.map((item, index) => ({
    ...item,
    rowKey: pick(item, 'rowKey', 'row_key') || `${pick(item, 'operationNo', 'operation_no', 'operationName', 'operation_name') || index}-${index}`,
    sequence: pick(item, 'sequence') || index + 1,
    operationNo: pick(item, 'operationNo', 'operation_no') || '-',
    operationName: pick(item, 'operationName', 'operation_name') || '-',
    planHours: pick(item, 'planHours', 'plan_hours'),
    reserveHours: pick(item, 'reserveHours', 'reserve_hours'),
    scheduleStatus: pick(item, 'scheduleStatus', 'schedule_status'),
    outsourceType: pick(item, 'outsourceType', 'outsource_type'),
    outsourceReason: pick(item, 'outsourceReason', 'outsource_reason'),
    scheduleStart: pick(item, 'scheduleStart', 'schedule_start', 'startdate', 'startDate'),
    scheduleEnd: pick(item, 'scheduleEnd', 'schedule_end', 'enddate', 'endDate')
  }))
}

function normalizePreplanOrder(row = {}) {
  return {
    ...row,
    id: pick(row, 'id', 'preplanOrderId', 'preplan_order_id'),
    preplanNo: pick(row, 'preplanNo', 'preplan_no', 'orderNo', 'order_no'),
    projectNo: pick(row, 'projectNo', 'project_no', 'projectCode', 'project_code'),
    moldNo: pick(row, 'moldNo', 'mold_no', 'moldCode', 'mold_code'),
    partNo: pick(row, 'partNo', 'part_no', 'partCode', 'part_code'),
    partName: pick(row, 'partName', 'part_name', 'name'),
    partId: pick(row, 'partId', 'part_id'),
    quantity: pick(row, 'quantity', 'planQuantity', 'plan_quantity', 'partQuantity', 'part_quantity'),
    processName: pick(row, 'processName', 'process_name', 'routeName', 'route_name'),
    processRouteText: pick(row, 'processRouteText', 'process_route_text', 'routeText', 'route_text'),
    plannedDueTime: pick(row, 'plannedDueTime', 'planned_due_time', 'dueTime', 'due_time', 'due'),
    materialStatus: pick(row, 'materialStatus', 'material_status'),
    status: pick(row, 'status', 'preplanStatus', 'preplan_status'),
    materialEta: pick(row, 'materialEta', 'material_eta', 'expectedArrivalTime', 'expected_arrival_time'),
    remoteDemandName: pick(row, 'remoteDemandName', 'remote_demand_name', 'demandName', 'demand_name'),
    remoteSyncStatus: pick(row, 'remoteSyncStatus', 'remote_sync_status', 'syncStatus', 'sync_status'),
    remoteSyncMessage: pick(row, 'remoteSyncMessage', 'remote_sync_message', 'syncMessage', 'sync_message'),
    schedulingSessionId: pick(row, 'schedulingSessionId', 'scheduling_session_id', 'preplanSessionId', 'preplan_session_id'),
    schedulingSessionCode: pick(row, 'schedulingSessionCode', 'scheduling_session_code'),
    schedulingDecision: pick(row, 'schedulingDecision', 'scheduling_decision', 'decision'),
    capacityStatus: pick(row, 'capacityStatus', 'capacity_status'),
    outsourceDecisionStatus: pick(row, 'outsourceDecisionStatus', 'outsource_decision_status'),
    schedulingDecisionSummary: pick(row, 'schedulingDecisionSummary', 'scheduling_decision_summary'),
    schedulingDecisionPayload: pick(row, 'schedulingDecisionPayload', 'scheduling_decision_payload'),
    operationDetails: normalizeOperationDetails(pick(row, 'operationDetails', 'operation_details')),
    schedulingDecisionAt: pick(row, 'schedulingDecisionAt', 'scheduling_decision_at'),
    convertedWorkOrderNo: pick(row, 'convertedWorkOrderNo', 'converted_work_order_no'),
    createdAt: pick(row, 'createdAt', 'created_at', 'createTime', 'create_time'),
    discardedAt: pick(row, 'discardedAt', 'discarded_at')
  }
}

function normalizeCandidate(row = {}, index = 0) {
  const normalized = normalizePreplanOrder(row)
  const partId = pick(row, 'partId', 'part_id', 'id')
  const selectableValue = pick(row, 'selectable', 'canGenerate', 'can_generate', 'available')
  const blockReason = pick(row, 'blockReason', 'block_reason', 'reason', 'message')
  return {
    ...normalized,
    processRouteText: pick(row, 'processRouteText', 'process_route_text', 'routeText', 'route_text') || normalized.processName,
    rowKey: String(pick(row, 'rowKey', 'row_key', 'id', 'partId', 'part_id') ?? index),
    partId,
    selectable: selectableValue === undefined ? !blockReason : Boolean(selectableValue),
    blockReason,
    formalWorkOrderCount: pick(row, 'formalWorkOrderCount', 'formal_work_order_count') || 0,
    existingPreplanNo: pick(row, 'existingPreplanNo', 'existing_preplan_no')
  }
}

function uniqueNumberList(values = []) {
  return [...new Set(values.map((item) => Number(item)).filter((item) => Number.isInteger(item) && item > 0))]
}

function selectablePartIdsOf(row = {}) {
  if (Array.isArray(row.selectablePartIds)) {
    return uniqueNumberList(row.selectablePartIds)
  }
  if (row.selectable && row.partId) {
    return [Number(row.partId)]
  }
  return []
}

function summarizeCandidateBlockReason(rows = []) {
  const reasons = rows
    .map((item) => item.blockReason)
    .filter(Boolean)
  if (!reasons.length) return ''
  const counts = reasons.reduce((result, reason) => {
    result[reason] = (result[reason] || 0) + 1
    return result
  }, {})
  return Object.entries(counts).map(([reason, count]) => `${reason}${count > 1 ? count + '个' : ''}`).join('；')
}

function preplanDisplayRow(row = {}) {
  const { children, ...displayRow } = row
  return {
    ...displayRow,
    childCount: Array.isArray(children) ? children.length : 0,
    _children: Array.isArray(children) ? children : []
  }
}

function preplanTreeCanExpand(row = {}) {
  return ['project', 'mold'].includes(row.rowType) && Number(row.childCount || row.children?.length || 0) > 0
}

function preplanTreeIsExpanded(row = {}) {
  if (row.rowType === 'project') return expandedPreplanProjectKeys.value.has(row.rowKey)
  if (row.rowType === 'mold') return expandedPreplanMoldKeys.value.has(row.rowKey)
  return false
}

function togglePreplanTreeRow(row = {}) {
  if (!preplanTreeCanExpand(row)) return
  const targetRef = row.rowType === 'project' ? expandedPreplanProjectKeys : expandedPreplanMoldKeys
  const next = new Set(targetRef.value)
  if (next.has(row.rowKey)) {
    next.delete(row.rowKey)
  } else {
    next.add(row.rowKey)
  }
  targetRef.value = next
}

function preplanOrderDetailsExpanded(row = {}) {
  return expandedPreplanOrderKeys.value.has(row.rowKey)
}

function togglePreplanOrderDetails(row = {}) {
  if (!operationDetailsOf(row).length) return
  const next = new Set(expandedPreplanOrderKeys.value)
  if (next.has(row.rowKey)) {
    next.delete(row.rowKey)
  } else {
    next.add(row.rowKey)
  }
  expandedPreplanOrderKeys.value = next
}

function preplanTableSpanMethod({ row, columnIndex }) {
  if (row?.rowType !== 'operationDetail') return undefined
  if (columnIndex === 0) return [1, 1]
  if (columnIndex === 1) return [1, 13]
  return [0, 0]
}

function expandAllPreplanGroups() {
  const projectKeys = new Set()
  const moldKeys = new Set()
  preplanTreeRows.value.forEach((projectRow) => {
    projectKeys.add(projectRow.rowKey)
    ;(projectRow.children || []).forEach((moldRow) => moldKeys.add(moldRow.rowKey))
  })
  expandedPreplanProjectKeys.value = projectKeys
  expandedPreplanMoldKeys.value = moldKeys
}

function resetPreplanExpandedState() {
  expandedPreplanProjectKeys.value = new Set()
  expandedPreplanMoldKeys.value = new Set()
  expandedPreplanOrderKeys.value = new Set()
}

function candidateTreeCanExpand(row = {}) {
  return ['project', 'mold'].includes(row.rowType) && Number(row.childCount || 0) > 0
}

function candidateTreeIsExpanded(row = {}) {
  if (row.rowType === 'project') return expandedCandidateProjectKeys.value.has(row.rowKey)
  if (row.rowType === 'mold') return expandedCandidateMoldKeys.value.has(row.rowKey)
  return false
}

function toggleCandidateTreeRow(row = {}) {
  if (!candidateTreeCanExpand(row)) return
  const targetRef = row.rowType === 'project' ? expandedCandidateProjectKeys : expandedCandidateMoldKeys
  const next = new Set(targetRef.value)
  if (next.has(row.rowKey)) {
    next.delete(row.rowKey)
  } else {
    next.add(row.rowKey)
  }
  targetRef.value = next
  relayoutCandidateTable()
}

function handleCandidateTreeRowClick(row = {}, column = {}) {
  if (column?.type === 'selection' || row.rowType === 'part') return
  toggleCandidateTreeRow(row)
}

function relayoutCandidateTable() {
  nextTick(() => candidateTableRef.value?.doLayout?.())
}

function candidateAvailabilityText(row = {}) {
  if (row.rowType === 'part') {
    return row.selectable ? '可下达' : '不可下达'
  }
  const selectablePartCount = Number(row.selectablePartCount || 0)
  const blockedPartCount = Number(row.blockedPartCount || 0)
  if (selectablePartCount > 0 && blockedPartCount > 0) return '部分可下达'
  if (selectablePartCount > 0) return '可下达'
  return '不可下达'
}

function candidateAvailabilityTag(row = {}) {
  return candidateAvailabilityText(row) === '可下达' ? 'success' : 'warning'
}

function candidateTreeRemarkText(row = {}) {
  if (!['project', 'mold'].includes(row.rowType)) return ''
  const totalPartCount = Number(row.totalPartCount || 0)
  const selectablePartCount = Number(row.selectablePartCount || 0)
  const blockedPartCount = Number(row.blockedPartCount || 0)
  if (!totalPartCount) return ''
  return `共${totalPartCount}个零件，可下达${selectablePartCount}个，不可下达${blockedPartCount}个`
}

function candidateTreeRowClassName({ row }) {
  if (row.rowType === 'project') return 'candidate-tree-row is-project'
  if (row.rowType === 'mold') return 'candidate-tree-row is-mold'
  return 'candidate-tree-row is-part'
}

function expandAllCandidateGroups() {
  const projectKeys = new Set()
  const moldKeys = new Set()
  candidateHierarchy.value.projectRows.forEach((projectRow) => {
    projectKeys.add(projectRow.rowKey)
    const moldRows = candidateHierarchy.value.moldRowsByProjectKey.get(projectRow.rowKey) || []
    moldRows.forEach((moldRow) => moldKeys.add(moldRow.rowKey))
  })
  expandedCandidateProjectKeys.value = projectKeys
  expandedCandidateMoldKeys.value = moldKeys
}

async function getList() {
  loading.value = true
  try {
    const response = await listPreplanOrder({
      ...queryParams,
      pageNum: 1,
      pageSize: PREPLAN_FETCH_PAGE_SIZE
    })
    const rows = rowsOf(response).map((item) => normalizePreplanOrder(item))
    preplanOrderList.value = rows
    orderTotal.value = totalOf(response, rows)
    normalizePreplanGroupPage()
    resetPreplanExpandedState()
  } finally {
    loading.value = false
  }
}

function handleQuery() {
  queryParams.pageNum = 1
  getList()
}

function resetQuery() {
  queryRef.value?.resetFields()
  handleQuery()
}

function handlePreplanGroupPagination() {
  normalizePreplanGroupPage()
}

function normalizePreplanGroupPage() {
  const pageSize = Math.max(1, Number(queryParams.pageSize || 10))
  const maxPage = Math.max(1, Math.ceil(preplanGroupTotal.value / pageSize))
  if (Number(queryParams.pageNum || 1) > maxPage) {
    queryParams.pageNum = maxPage
  }
}

function openCreateDialog() {
  createOpen.value = true
  selectedCandidateRows.value = []
  candidateList.value = []
  nextTick(() => {
    getCandidateList().catch(() => {
      candidateLoading.value = false
    })
  })
}

function handleCreateClosed() {
  selectedCandidateRows.value = []
  candidateTableRef.value?.clearSelection?.()
  expandedCandidateProjectKeys.value = new Set()
  expandedCandidateMoldKeys.value = new Set()
}

async function getCandidateList() {
  candidateLoading.value = true
  try {
    const response = await listPreplanOrderCandidates({ ...candidateQuery })
    candidateList.value = rowsOf(response).map((item, index) => normalizeCandidate(item, index))
    expandAllCandidateGroups()
    relayoutCandidateTable()
  } finally {
    candidateLoading.value = false
  }
}

function candidateSelectable(row) {
  return selectablePartIdsOf(row).length > 0
}

function handleCandidateSelectionChange(selection) {
  selectedCandidateRows.value = (selection || []).filter((item) => candidateSelectable(item))
}

function handlePreplanSelectionChange(selection) {
  const orderMap = new Map()
  ;(selection || []).forEach((item) => {
    preplanSelectableOrdersOf(item).forEach((order) => {
      if (order?.id) {
        orderMap.set(order.id, order)
      }
    })
  })
  selectedPreplanRows.value = Array.from(orderMap.values())
}

function preplanRowSelectable(row) {
  if (row?.rowType === 'order') return preplanOrderSelectable(row)
  if (['project', 'mold'].includes(row?.rowType)) return preplanSelectableOrdersOf(row).length > 0
  return false
}

function preplanOrderSelectable(row = {}) {
  return Boolean(row?.id && !isDiscarded(row))
}

function preplanSelectableOrdersOf(row = {}) {
  if (row.rowType === 'order') return preplanOrderSelectable(row) ? [row] : []
  const children = Array.isArray(row._children) ? row._children : Array.isArray(row.children) ? row.children : []
  return children.flatMap((child) => preplanSelectableOrdersOf(child))
}

async function submitGenerate() {
  const partIds = selectedCandidatePartIds.value
  if (!partIds.length) {
    ElMessage.warning('请选择可下达的候选零件')
    return
  }
  generateLoading.value = true
  try {
    const response = await generatePreplanOrder({
      partIds,
      targets: partIds.map((partId) => ({ targetType: 'part', partId })),
      candidateQuery: { ...candidateQuery },
      plannedDueTime: generateForm.plannedDueTime,
      materialEta: generateForm.materialEta,
      remark: generateForm.remark,
      autoSync: true
    })
    const result = response?.data || {}
    const count = Number(result.generatedPreplanOrderCount ?? result.generatedCount ?? result.count ?? partIds.length)
    const syncResult = result.remoteSync || {}
    if (syncResult.success === false) {
      ElMessage.warning(`预排产工单已生成 ${count} 条，但推送排产失败，请检查排产桥接配置`)
    } else {
      ElMessage.success(`预排产工单已生成并推送排产，共 ${count} 条`)
    }
    createOpen.value = false
    getList()
  } finally {
    generateLoading.value = false
  }
}

async function handleDiscard(row) {
  if (!row?.id) return
  try {
    await ElMessageBox.confirm(`确认废弃预排产工单 ${row.preplanNo || row.id}？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  removePreplanRows([row])
  await runRowAction(row, 'discard', async () => {
    try {
      await discardPreplanOrder(row.id)
      ElMessage.success('预排产工单已废弃')
    } catch (error) {
      getList()
      throw error
    }
  })
}

async function handleConvert(row) {
  if (!row?.id || !isConvertible(row)) return
  try {
    await ElMessageBox.confirm(
      `确认将预排产工单 ${row.preplanNo || row.id} 转为正式工单？系统会按正式生产工单规则校验物料齐套。`,
      '提示',
      { type: 'warning' }
    )
  } catch {
    return
  }
  await runRowAction(row, 'convert', async () => {
    await convertPreplanOrder(row.id)
    ElMessage.success('已转正式工单')
    getList()
  })
}

async function handleBatchConvert() {
  const rows = convertibleSelectedRows.value
  if (!rows.length) {
    ElMessage.warning('请选择可转正式的预排产工单')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确认将选中的 ${rows.length} 张预排产工单转为正式工单？系统会按正式生产工单规则校验物料齐套。`,
      '提示',
      { type: 'warning' }
    )
  } catch {
    return
  }
  batchConvertLoading.value = true
  try {
    const ids = rows.map((row) => row.id).filter(Boolean)
    const response = await convertPreplanOrders({ ids })
    const result = response?.data || {}
    const generatedCount = Number(result.generatedWorkOrderCount || ids.length)
    const skippedCount = Number(result.skippedPartCount || 0)
    if (skippedCount > 0) {
      ElMessage.warning(`转正式完成，生成 ${generatedCount} 张正式工单，未生成 ${skippedCount} 个零件`)
    } else {
      ElMessage.success(`已生成 ${generatedCount} 张正式工单`)
    }
    selectedPreplanRows.value = []
    getList()
  } finally {
    batchConvertLoading.value = false
  }
}

async function handleBatchDiscard() {
  const rows = discardableSelectedRows.value
  if (!rows.length) {
    ElMessage.warning('请选择需要废弃的预排产工单')
    return
  }
  try {
    await ElMessageBox.confirm(`确认批量废弃选中的 ${rows.length} 张预排产工单？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  removePreplanRows(rows)
  batchDiscardLoading.value = true
  try {
    const results = await Promise.allSettled(rows.map((row) => discardPreplanOrder(row.id)))
    const failedCount = results.filter((item) => item.status === 'rejected').length
    const successCount = results.length - failedCount
    if (failedCount) {
      ElMessage.warning(`批量废弃完成：成功 ${successCount} 条，失败 ${failedCount} 条`)
    } else {
      ElMessage.success(`已废弃 ${successCount} 张预排产工单`)
    }
    selectedPreplanRows.value = []
    if (failedCount) {
      getList()
    }
  } finally {
    batchDiscardLoading.value = false
  }
}

function removePreplanRows(rows) {
  const ids = new Set(rows.map((row) => row?.id).filter(Boolean))
  if (!ids.size) return
  preplanOrderList.value = preplanOrderList.value.filter((item) => !ids.has(item.id))
  selectedPreplanRows.value = selectedPreplanRows.value.filter((item) => !ids.has(item.id))
  orderTotal.value = Math.max(0, Number(orderTotal.value || 0) - ids.size)
  normalizePreplanGroupPage()
}

async function runRowAction(row, action, runner) {
  const key = rowActionKey(row, action)
  rowActionLoading.value = { ...rowActionLoading.value, [key]: true }
  try {
    await runner()
  } finally {
    const next = { ...rowActionLoading.value }
    delete next[key]
    rowActionLoading.value = next
  }
}

function isRowActionLoading(row, action) {
  return Boolean(rowActionLoading.value[rowActionKey(row, action)])
}

function rowActionKey(row, action) {
  return `${row?.id || row?.preplanNo || 'unknown'}:${action}`
}

function normalizedStatus(value) {
  return String(value || '').trim().toLowerCase()
}

function isDiscarded(row) {
  const status = normalizedStatus(row?.status)
  const syncStatus = normalizedStatus(row?.remoteSyncStatus)
  const materialStatus = normalizedStatus(row?.materialStatus)
  return Boolean(row?.discardedAt || status === 'discarded' || syncStatus === 'discarded' || materialStatus === 'discarded')
}

function isConvertible(row) {
  const status = normalizedStatus(row?.status)
  const decision = normalizedStatus(row?.schedulingDecision)
  return Boolean(row?.rowType === 'order' && row?.id && row?.partId && !isDiscarded(row) && status !== 'converted' && !['needs_outsource', 'mandatory_outsource', 'blocked'].includes(decision))
}

function schedulingDecisionText(decision) {
  const value = normalizedStatus(decision)
  const map = {
    capacity_ok: '可转正式',
    needs_outsource: '待委外审批',
    mandatory_outsource: '必定委外',
    blocked: '不可转'
  }
  return map[value] || '未决策'
}

function schedulingDecisionTag(decision) {
  const value = normalizedStatus(decision)
  if (value === 'capacity_ok') return 'success'
  if (value === 'needs_outsource' || value === 'mandatory_outsource') return 'warning'
  if (value === 'blocked') return 'danger'
  return 'info'
}

function operationDetailsOf(row) {
  return Array.isArray(row?.operationDetails) ? row.operationDetails : []
}

function operationExpandSummary(row) {
  const details = operationDetailsOf(row)
  if (!details.length) return '暂无工序明细'
  const mandatoryCount = details.filter((item) => normalizedStatus(item.outsourceType) === 'mandatory_outsource').length
  const suggestCount = details.filter((item) => normalizedStatus(item.outsourceType) === 'needs_outsource').length
  const scheduledCount = details.filter((item) => ['scheduled', 'outsourced', 'suggest_outsource'].includes(normalizedStatus(item.scheduleStatus))).length
  return `共 ${details.length} 道工序，已排 ${scheduledCount} 道，必定委外 ${mandatoryCount} 道，建议委外 ${suggestCount} 道`
}

function preplanTreeSummaryText(row = {}) {
  if (!['project', 'mold'].includes(row.rowType)) return ''
  const orderCount = Number(row.orderCount || 0)
  const operationCount = Number(row.operationCount || 0)
  const mandatoryCount = Number(row.mandatoryOutsourceCount || 0)
  const suggestCount = Number(row.suggestionOutsourceCount || 0)
  return `${orderCount} 张工单 / ${operationCount} 道工序 / 必定委外 ${mandatoryCount} / 建议委外 ${suggestCount}`
}

function isOutsourceOperation(operation = {}) {
  return ['mandatory_outsource', 'needs_outsource'].includes(normalizedStatus(operation.outsourceType))
}

function isOutsourcePreplanOrder(row = {}) {
  if (['mandatory_outsource', 'needs_outsource'].includes(normalizedStatus(row.schedulingDecision))) return true
  return operationDetailsOf(row).some((operation) => isOutsourceOperation(operation))
}

function preplanOutsourceSummaryText(row = {}) {
  if (['project', 'mold'].includes(row.rowType)) {
    const operationOutsourceCount = Number(row.mandatoryOutsourceCount || 0) + Number(row.suggestionOutsourceCount || 0)
    return `工序委外 ${operationOutsourceCount} 道，零件委外 ${Number(row.partOutsourceCount || 0)} 个`
  }
  if (row.rowType === 'order') {
    const operationOutsourceCount = operationDetailsOf(row).filter((operation) => isOutsourceOperation(operation)).length
    return `工序委外 ${operationOutsourceCount} 道，零件委外 ${isOutsourcePreplanOrder(row) ? 1 : 0} 个`
  }
  return '-'
}

function preplanTreeRowClassName({ row }) {
  if (row.rowType === 'project') return 'preplan-tree-row is-project'
  if (row.rowType === 'mold') return 'preplan-tree-row is-mold'
  if (row.rowType === 'operationDetail') return 'preplan-tree-row is-operation-detail'
  return 'preplan-tree-row is-order'
}

function operationScheduleText(status) {
  const value = normalizedStatus(status)
  const map = {
    scheduled: '已预排',
    outsourced: '委外',
    suggest_outsource: '建议委外',
    need_review: '待审批',
    pending: '未决策'
  }
  return map[value] || '未决策'
}

function operationScheduleTag(status) {
  const value = normalizedStatus(status)
  if (value === 'scheduled') return 'success'
  if (value === 'outsourced' || value === 'suggest_outsource' || value === 'need_review') return 'warning'
  return 'info'
}

function operationOutsourceText(type) {
  const value = normalizedStatus(type)
  const map = {
    mandatory_outsource: '必定委外',
    needs_outsource: '建议委外'
  }
  return map[value] || '本厂'
}

function operationOutsourceTag(type) {
  const value = normalizedStatus(type)
  if (value === 'mandatory_outsource') return 'danger'
  if (value === 'needs_outsource') return 'warning'
  return 'success'
}

function materialStatusText(status) {
  const value = normalizedStatus(status)
  const map = {
    pending_material: '待到料',
    pending: '待到料',
    partial: '部分到料',
    arrived: '已满足',
    delayed: '延期',
    discarded: '已废弃'
  }
  return map[value] || '未确认'
}

function materialStatusTag(status) {
  const value = normalizedStatus(status)
  if (value === 'arrived') return 'success'
  if (value === 'delayed') return 'danger'
  if (value === 'partial') return 'warning'
  if (value === 'discarded') return 'info'
  return 'warning'
}

function formatDateTime(value) {
  return value ? parseTime(value) : '-'
}

function formatQuantity(value) {
  const number = Number(value)
  return Number.isFinite(number) ? number : '-'
}

onMounted(() => {
  getList()
})

watch(showUnavailableCandidates, () => {
  relayoutCandidateTable()
})
</script>

<style scoped>
.preplan-order-page {
  background: #fff;
}

.toolbar-card,
.content-card {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.page-title {
  color: #1f2937;
  font-size: 20px;
  font-weight: 700;
  line-height: 28px;
}

.page-subtitle {
  margin-top: 4px;
  color: #6b7280;
  font-size: 13px;
}

.toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-form {
  margin-bottom: -18px;
}

.preplan-table {
  width: 100%;
}

.preplan-table :deep(.el-table__cell) {
  padding: 6px 0;
}

.table-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.table-actions__summary {
  color: #6b7280;
  font-size: 13px;
}

.preplan-table :deep(.datetime-cell .cell) {
  white-space: nowrap;
}

.preplan-table :deep(.preplan-description-cell .cell) {
  white-space: nowrap;
}

.preplan-description-text {
  color: #1f2937;
}

.preplan-table :deep(.preplan-tree-row.is-project),
.preplan-table :deep(.preplan-tree-row.is-mold) {
  background: #f8fafc;
  font-weight: 600;
}

.preplan-table :deep(.preplan-tree-row.is-project .el-table__cell),
.preplan-table :deep(.preplan-tree-row.is-mold .el-table__cell) {
  border-bottom-color: #dbeafe;
}

.preplan-table :deep(.preplan-tree-row.is-operation) {
  color: #4b5563;
  background: #fcfcfd;
}

.preplan-tree-main {
  max-width: 100%;
  overflow: hidden;
  color: #1f2937;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.preplan-tree-cell {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  width: 100%;
  gap: 4px;
}

.preplan-tree-cell--group {
  display: grid;
  grid-template-columns: 20px minmax(0, auto) 20px;
  justify-content: center;
  justify-items: center;
  align-items: center;
  width: 100%;
  min-width: 0;
  max-width: 100%;
  min-height: 22px;
}

.preplan-tree-toggle {
  width: 20px;
  height: 20px;
  min-height: 20px;
  padding: 0;
  color: #3b82f6;
}

.preplan-tree-toggle-spacer {
  display: inline-block;
  width: 20px;
  height: 20px;
}

.preplan-tree-operation {
  color: #4b5563;
}

.operation-expand {
  padding: 8px 12px 10px;
  background: #fafafa;
}

.operation-expand__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  color: #1f2937;
  font-size: 13px;
  font-weight: 600;
}

.operation-expand__hint {
  color: #6b7280;
  font-weight: 400;
}

.operation-detail-table {
  width: 100%;
  background: #fff;
}

.operation-detail-table :deep(.el-table__cell) {
  padding: 6px 0;
}

.stat-row {
  margin: 12px 0;
}

.stat-card {
  min-height: 88px;
  padding: 14px 16px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.stat-label,
.stat-foot {
  display: block;
  color: #6b7280;
  font-size: 12px;
}

.stat-value {
  display: block;
  margin: 6px 0 4px;
  color: #1f2937;
  font-size: 24px;
  line-height: 30px;
}

.stat-value.primary {
  color: #2563eb;
}

.stat-value.warning {
  color: #d97706;
}

.stat-value.success {
  color: #059669;
}

.stat-value.danger {
  color: #dc2626;
}

.candidate-toolbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.candidate-toolbar :deep(.el-form) {
  display: flex;
  flex-wrap: wrap;
  gap: 0 12px;
}

.candidate-alert {
  margin-bottom: 10px;
}

.candidate-table {
  width: 100%;
}

.candidate-table :deep(.el-table__body-wrapper) {
  overflow-x: hidden;
}

.candidate-table :deep(.el-table__inner-wrapper::before) {
  display: none;
}

.candidate-table :deep(.candidate-tree-row.is-project),
.candidate-table :deep(.candidate-tree-row.is-mold) {
  background: #f8fafc;
  font-weight: 600;
}

.candidate-table :deep(.candidate-tree-row.is-project .el-table__cell),
.candidate-table :deep(.candidate-tree-row.is-mold .el-table__cell) {
  border-bottom-color: #dbeafe;
}

.candidate-tree-cell {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  max-width: 100%;
  gap: 4px;
}

.candidate-tree-toggle {
  width: 20px;
  height: 20px;
  min-height: 20px;
  padding: 0;
  color: #3b82f6;
}

.candidate-tree-toggle-spacer {
  display: inline-block;
  width: 20px;
  height: 20px;
}

.candidate-tree-main {
  overflow: hidden;
  color: #1f2937;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.candidate-tree-main--mold {
  overflow: visible;
  text-overflow: clip;
}

.candidate-tree-part {
  display: inline-block;
  padding-left: 16px;
}

.remark-form {
  margin-top: 14px;
}

:global(.preplan-create-dialog) {
  max-width: 1480px;
}

:global(.preplan-create-dialog .el-dialog__body) {
  max-height: calc(92vh - 136px);
  overflow-y: auto;
  padding-top: 14px;
}

@media (max-width: 768px) {
  .toolbar,
  .candidate-toolbar {
    flex-direction: column;
  }
}
</style>

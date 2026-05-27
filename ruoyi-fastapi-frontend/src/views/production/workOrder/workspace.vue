<template>
  <div class="app-container work-order-workspace">
    <el-page-header class="page-header" @back="goBack">
      <template #content>
        <span class="page-title">生成工单工作台</span>
      </template>
      <template #extra>
        <div class="page-actions">
          <el-button @click="goBack">返回工单列表</el-button>
          <el-button type="primary" @click="getCandidateList">刷新候选</el-button>
        </div>
      </template>
    </el-page-header>

    <el-card shadow="never" class="workspace-filter-card">
      <div class="workspace-filter-bar">
        <el-form :model="candidateQuery" :inline="true" size="small" class="workspace-filter-form">
        <el-form-item label="模具编号">
          <el-input v-model="candidateQuery.moldNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件编号">
          <el-input v-model="candidateQuery.partNo" clearable style="width: 180px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item label="零件名称">
          <el-input v-model="candidateQuery.partName" clearable style="width: 200px" @keyup.enter="getCandidateList" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="small" @click="getCandidateList">查询</el-button>
          <el-button size="small" @click="resetCandidateQuery">重置</el-button>
        </el-form-item>
        </el-form>
        <div class="workspace-filter-stats">
          <div class="filter-stat">
            <span class="filter-stat__text">候选 <strong class="filter-stat__value">{{ candidateList.length }}</strong></span>
          </div>
          <div class="filter-stat">
            <span class="filter-stat__text">可生成 <strong class="filter-stat__value">{{ candidateSelectableCount }}</strong></span>
          </div>
          <div class="filter-stat">
            <span class="filter-stat__text">勾选 <strong class="filter-stat__value">{{ candidateIds.length }}</strong></span>
          </div>
        </div>
      </div>
    </el-card>

    <el-row :gutter="16" class="workspace-main-row">
      <el-col :xs="24" :lg="16" :xl="16" class="workspace-primary-col">
        <el-card shadow="never" class="workspace-panel workspace-primary-panel">
          <template #header>
            <div class="panel-header">
              <div>
                <div class="panel-title">生成范围选择</div>
                <div class="panel-subtitle">{{ selectedTargetSummary }}</div>
              </div>
              <div class="panel-actions">
                <el-button
                  type="primary"
                  :disabled="candidateIds.length === 0"
                  :loading="submitting"
                  v-hasPermi="['production:workOrder:add']"
                  @click="submitGenerate"
                >
                  生成工单
                </el-button>
              </div>
            </div>
          </template>

          <div class="workspace-candidate-table-wrap">
            <el-table
              class="workspace-candidate-table generate-candidate-table"
              ref="candidateTableRef"
              v-loading="candidateLoading"
              :data="candidateTreeFlatRows"
              :max-height="candidateTableMaxHeight"
              size="small"
              row-key="rowKey"
              highlight-current-row
              :row-class-name="candidateTreeRowClassName"
              :empty-text="candidateLoading ? '加载中...' : '未查询到可分析的零件数据'"
              @selection-change="handleCandidateSelectionChange"
              @current-change="handleCurrentRowChange"
            >
              <el-table-column type="selection" width="42" align="center" :selectable="candidateSelectable" />
              <el-table-column class-name="candidate-project-no-column" label="项目编号" align="center" width="136">
                <template #default="scope">
                  <div v-if="scope.row.rowType === 'project'" class="candidate-tree-cell candidate-tree-cell--group">
                    <el-button
                      v-if="candidateTreeCanExpand(scope.row)"
                      class="candidate-tree-toggle"
                      text
                      @click.stop="toggleCandidateTreeRow(scope.row)"
                    >
                      <el-icon>
                        <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                        <ArrowRight v-else />
                      </el-icon>
                    </el-button>
                    <span v-else class="candidate-tree-toggle-spacer"></span>
                    <el-tooltip v-if="scope.row.displayProjectNo" :content="scope.row.displayProjectNo" placement="top">
                      <span class="candidate-tree-main">{{ scope.row.displayProjectNo }}</span>
                    </el-tooltip>
                    <span v-else class="candidate-tree-main">--</span>
                    <span class="candidate-tree-count">{{ candidateTreeCountText(scope.row) }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column class-name="candidate-mold-no-column" label="模具编号" align="center" width="138">
                <template #default="scope">
                  <div v-if="scope.row.rowType === 'mold'" class="candidate-tree-cell candidate-tree-cell--group">
                    <el-button
                      v-if="candidateTreeCanExpand(scope.row)"
                      class="candidate-tree-toggle"
                      text
                      @click.stop="toggleCandidateTreeRow(scope.row)"
                    >
                      <el-icon>
                        <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                        <ArrowRight v-else />
                      </el-icon>
                    </el-button>
                    <span v-else class="candidate-tree-toggle-spacer"></span>
                    <el-tooltip v-if="scope.row.moldNo" :content="scope.row.moldNo" placement="top">
                      <span class="candidate-tree-main">{{ scope.row.moldNo }}</span>
                    </el-tooltip>
                    <span v-else class="candidate-tree-main">--</span>
                    <span class="candidate-tree-count">{{ candidateTreeCountText(scope.row) }}</span>
                  </div>
                  <span v-else-if="scope.row.rowType === 'project'">--</span>
                  <span v-else-if="candidateSharedFollowerCountText(scope.row)" class="candidate-shared-count">
                    {{ candidateSharedFollowerCountText(scope.row) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column class-name="candidate-part-no-column" label="零件编号" align="center" width="86">
                <template #default="scope">
                  <div
                    v-if="candidateIsPartLike(scope.row)"
                    :class="['candidate-tree-part-cell', `is-${scope.row.rowType}`]"
                  >
                    <el-button
                      v-if="candidateTreeCanExpand(scope.row)"
                      class="candidate-tree-part-toggle"
                      text
                      @click.stop="toggleCandidateTreeRow(scope.row)"
                    >
                      <el-icon>
                        <ArrowDown v-if="candidateTreeIsExpanded(scope.row)" />
                        <ArrowRight v-else />
                      </el-icon>
                    </el-button>
                    <span v-else class="candidate-tree-part-spacer"></span>
                    <span>{{ scope.row.partNo || '--' }}</span>
                    <span class="candidate-tree-part-spacer"></span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column class-name="candidate-part-name-column" label="零件名称" align="center" width="92" show-overflow-tooltip>
                <template #default="scope">
                  <span>{{ candidateIsPartLike(scope.row) ? scope.row.partName : '' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="需求类型" align="center" prop="bomVersion" width="110">
                <template #default="scope">
                  <el-tooltip v-if="candidateDemandLabels(scope.row).length" :content="scope.row.bomVersion" placement="top">
                    <span class="candidate-demand-badges">
                      <span
                        v-for="label in candidateDemandLabels(scope.row)"
                        :key="label"
                        :class="['demand-type-badge', demandTypeBadgeClass(label)]"
                      >
                        {{ label }}
                      </span>
                    </span>
                  </el-tooltip>
                  <span v-else>{{ candidateIsPartLike(scope.row) ? '--' : '' }}</span>
                </template>
              </el-table-column>
              <el-table-column label="物料种类" align="center" prop="bomCount" width="72">
                <template #default="scope">
                  <span>{{ candidateIsSharedFollower(scope.row) ? '' : scope.row.bomCount }}</span>
                </template>
              </el-table-column>
              <el-table-column label="工序数" align="center" prop="operationCount" width="66" />
              <el-table-column label="零件数量" align="center" prop="partQuantity" width="78" />
              <el-table-column label="NC程序状态" align="center" width="104">
                <template #default="scope">
                  <span v-if="candidateIsSharedFollower(scope.row)"></span>
                  <el-tag v-else :type="candidateNcProgramTagType(scope.row)">
                    {{ candidateNcProgramLabel(scope.row) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="物料状态" align="center" width="92">
                <template #default="scope">
                  <span v-if="candidateIsSharedFollower(scope.row)"></span>
                  <template v-else-if="!candidateIsPartLike(scope.row)">
                    <el-tag v-if="Number(scope.row.blockedPartCount || 0) === 0" type="success">本组可生成</el-tag>
                    <el-tag v-else-if="Number(scope.row.selectablePartCount || 0) > 0" type="warning">部分可生成</el-tag>
                    <el-tag v-else type="info">不可生成</el-tag>
                  </template>
                  <template v-else>
                    <el-tag v-if="Number(scope.row.bomCount || 0) <= 0" type="info">未配置BOM</el-tag>
                    <el-tag v-else-if="Number(scope.row.shortageItemCount || 0) === 0" type="success">已满足</el-tag>
                    <el-tag v-else type="danger">有缺料</el-tag>
                  </template>
                </template>
              </el-table-column>
              <el-table-column label="预计到货" align="center" width="118">
                <template #default="scope">
                  <span>{{ candidateIsSharedFollower(scope.row) ? '' : formatCandidateExpectedArrival(scope.row) }}</span>
                </template>
              </el-table-column>
              <el-table-column class-name="candidate-generate-status-column" label="生成状态" align="center" width="102">
                <template #default="scope">
                  <span v-if="candidateIsSharedFollower(scope.row)"></span>
                  <el-tag
                    v-else-if="candidateIsPartLike(scope.row) ? scope.row.selectable : Number(scope.row.selectablePartCount || 0) > 0"
                    type="success"
                  >
                    {{ candidateIsPartLike(scope.row) ? '可生成' : `可生成${scope.row.selectablePartCount}个` }}
                  </el-tag>
                  <el-tag v-else type="warning">
                    {{ candidateIsPartLike(scope.row) ? '不可生成' : '无可生成零件' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column class-name="candidate-block-reason-column" label="不可生成原因" align="center" :show-overflow-tooltip="true">
                <template #default="scope">
                  <span>{{ candidateIsSharedFollower(scope.row) ? '' : (scope.row.blockReason || '--') }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8" :xl="8" class="workspace-side-col">
        <el-card shadow="never" class="workspace-panel focus-panel">
          <template #header>
            <div class="panel-header">
              <div>
                <div class="panel-title">当前焦点</div>
                <div class="panel-subtitle">{{ currentFocusLabel }}</div>
              </div>
              <div class="panel-actions">
                <el-button v-if="focusedMoldIds.length === 1" link type="primary" @click="openFocusedMoldDetail">查看模具详情</el-button>
                <el-button v-if="focusedPartId" link type="primary" @click="openFocusedPartDetail">查看零件详情</el-button>
              </div>
            </div>
          </template>

          <template v-if="focusedRow">
            <el-descriptions class="focus-descriptions" :column="2" size="small" border>
              <el-descriptions-item label="焦点层级">{{ focusTypeLabel }}</el-descriptions-item>
              <el-descriptions-item label="项目编号">{{ formatDisplayValue(focusedRow.projectNo || focusedRow.displayProjectNo) }}</el-descriptions-item>
              <el-descriptions-item label="模具编号">{{ formatDisplayValue(focusedRow.moldNo) }}</el-descriptions-item>
              <el-descriptions-item label="零件编号">{{ formatDisplayValue(focusedRow.partNo) }}</el-descriptions-item>
              <el-descriptions-item label="零件名称">{{ formatDisplayValue(focusedRow.partName) }}</el-descriptions-item>
              <el-descriptions-item label="物料种类">{{ focusedRow.bomCount ?? 0 }}</el-descriptions-item>
              <el-descriptions-item label="总零件数">{{ focusedRow.totalPartCount ?? 1 }}</el-descriptions-item>
              <el-descriptions-item label="可生成零件">{{ focusedRow.selectablePartCount ?? (focusedRow.selectable ? 1 : 0) }}</el-descriptions-item>
              <el-descriptions-item label="阻塞零件">{{ focusedRow.blockedPartCount ?? (focusedRow.selectable ? 0 : 1) }}</el-descriptions-item>
              <el-descriptions-item label="展示模具">{{ focusedMoldIds.length }}</el-descriptions-item>
            </el-descriptions>
          </template>
          <el-empty v-else description="点击左侧项目 / 模具 / 零件后，在这里查看联动明细" />
        </el-card>

        <el-card shadow="never" class="workspace-panel detail-panel" v-loading="detailLoading">
          <template #header>
            <div class="panel-header">
              <div>
                <div class="panel-title">齐套联动详情</div>
                <div class="panel-subtitle">{{ detailPanelSubtitle }}</div>
              </div>
            </div>
          </template>

          <template v-if="focusedRow">
            <div class="detail-stat-grid">
              <div v-for="item in detailOverviewCards" :key="item.key" class="detail-stat-card">
                <span class="detail-stat-card__label">{{ item.label }}</span>
                <div class="detail-stat-card__main">
                  <strong class="detail-stat-card__value" :class="detailStatValueClass(item)">{{ item.value }}</strong>
                  <span class="detail-stat-card__foot">{{ item.foot }}</span>
                </div>
              </div>
            </div>

            <el-tabs v-model="detailTab" class="detail-tabs">
              <el-tab-pane label="物料汇总" name="summary">
                <el-table :data="mergedBomSummaryList" size="small" border :max-height="detailTableMaxHeight">
                  <el-table-column label="模具" align="center" prop="moldNo" min-width="110" />
                  <el-table-column label="物料编号" align="center" prop="materialNo" min-width="110" />
                  <el-table-column label="物料名称" align="center" prop="materialName" min-width="130" show-overflow-tooltip />
                  <el-table-column label="需求" align="center" prop="requiredQuantity" width="90" />
                  <el-table-column label="可用" align="center" prop="availableQuantity" width="90" />
                  <el-table-column label="缺口" align="center" prop="shortageQuantity" width="90">
                    <template #default="scope">
                      <el-tag v-if="isQuantityAvailable(scope.row.shortageQuantity)" type="success" effect="light">可用</el-tag>
                      <span v-else class="shortage-quantity shortage-quantity--danger">{{ formatQuantity(scope.row.shortageQuantity) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="已到库" align="center" prop="inboundQuantity" width="90" />
                  <el-table-column label="未分配" align="center" prop="unallocatedInboundQuantity" width="90" />
                  <el-table-column label="采购在途" align="center" prop="inTransitQuantity" width="100" />
                  <el-table-column label="采购状态" align="center" prop="purchaseStatus" width="100">
                    <template #default="scope">
                      <el-tag :type="purchaseStatusTag(scope.row.purchaseStatus)">{{ scope.row.purchaseStatus || '-' }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="预计到货" align="center" min-width="110">
                    <template #default="scope">{{ formatDate(scope.row.latestExpectedDate || scope.row.expectedDate) }}</template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="物料明细" name="bom">
                <el-table :data="mergedBomDetailList" size="small" border :max-height="detailTableMaxHeight">
                  <el-table-column label="模具" align="center" prop="moldNo" min-width="110" />
                  <el-table-column label="零件" align="center" prop="partName" min-width="120" show-overflow-tooltip />
                  <el-table-column label="物料编号" align="center" prop="materialNo" min-width="120" show-overflow-tooltip />
                  <el-table-column label="物料名称" align="center" prop="materialName" min-width="130" show-overflow-tooltip />
                  <el-table-column label="需求" align="center" prop="quantity" width="90" />
                  <el-table-column label="库存" align="center" prop="stockQuantity" width="90" />
                  <el-table-column label="可用指定料" align="center" prop="availableQuantity" width="100" />
                  <el-table-column label="请购量" align="center" prop="requestedQuantity" width="90" />
                  <el-table-column label="下单量" align="center" prop="orderedQuantity" width="90" />
                  <el-table-column label="已到库" align="center" prop="inboundQuantity" width="90" />
                  <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="90" />
                  <el-table-column label="未分配" align="center" prop="unallocatedInboundQuantity" width="90" />
                  <el-table-column label="缺口" align="center" prop="shortageQuantity" width="90">
                    <template #default="scope">
                      <el-tag v-if="isQuantityAvailable(scope.row.shortageQuantity)" type="success" effect="light">可用</el-tag>
                      <span v-else class="shortage-quantity shortage-quantity--danger">{{ formatQuantity(scope.row.shortageQuantity) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="待补采" align="center" prop="pendingPurchaseQuantity" width="90" />
                  <el-table-column label="采购状态" align="center" prop="purchaseStatus" width="100">
                    <template #default="scope">
                      <el-tag :type="purchaseStatusTag(resolvePurchaseStatus(scope.row))">{{ resolvePurchaseStatus(scope.row) }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="预计到货" align="center" min-width="120">
                    <template #default="scope">{{ formatDate(scope.row.latestExpectedDate || scope.row.expectedDate) }}</template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="采购在途" name="purchase">
                <el-table :data="inTransitPurchaseList" size="small" border :max-height="detailTableMaxHeight">
                  <el-table-column label="模具" align="center" prop="moldNo" min-width="110" />
                  <el-table-column label="物料名称" align="center" prop="materialName" min-width="130" show-overflow-tooltip />
                  <el-table-column label="缺口" align="center" prop="shortageQuantity" width="90">
                    <template #default="scope">
                      <el-tag v-if="isQuantityAvailable(scope.row.shortageQuantity)" type="success" effect="light">可用</el-tag>
                      <span v-else class="shortage-quantity shortage-quantity--danger">{{ formatQuantity(scope.row.shortageQuantity) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="请购量" align="center" prop="requestedQuantity" width="90" />
                  <el-table-column label="下单量" align="center" prop="orderedQuantity" width="90" />
                  <el-table-column label="已到库" align="center" prop="inboundQuantity" width="90" />
                  <el-table-column label="供应商已发" align="center" prop="supplierDeliveryQuantity" width="100" />
                  <el-table-column label="供应商已收" align="center" prop="supplierReceivedQuantity" width="100" />
                  <el-table-column label="直送发出" align="center" prop="directDeliveryQuantity" width="100" />
                  <el-table-column label="直送确认" align="center" prop="directConfirmedQuantity" width="100" />
                  <el-table-column label="采购在途" align="center" prop="inTransitQuantity" width="100" />
                  <el-table-column label="覆盖率" align="center" min-width="90">
                    <template #default="scope">{{ formatPercent(scope.row.coverageRate) }}</template>
                  </el-table-column>
                  <el-table-column label="状态" align="center" prop="purchaseStatus" width="100">
                    <template #default="scope">
                      <el-tag :type="purchaseStatusTag(scope.row.purchaseStatus)">{{ scope.row.purchaseStatus || '-' }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="最新预计到货" align="center" min-width="120">
                    <template #default="scope">{{ formatDate(scope.row.latestExpectedDate || scope.row.expectedDate) }}</template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>

              <el-tab-pane label="最近入库" name="inbound">
                <el-table :data="recentInboundPreview" size="small" border :max-height="detailTableMaxHeight">
                  <el-table-column label="模具" align="center" prop="moldNo" min-width="110" />
                  <el-table-column label="入库单号" align="center" prop="inboundNo" min-width="130" />
                  <el-table-column label="订单号" align="center" prop="orderNo" min-width="120" />
                  <el-table-column label="物料名称" align="center" prop="materialName" min-width="130" show-overflow-tooltip />
                  <el-table-column label="批次" align="center" prop="batchNo" min-width="100" />
                  <el-table-column label="仓库" align="center" prop="warehouse" min-width="100" />
                  <el-table-column label="来源" align="center" prop="sourceType" min-width="120" />
                  <el-table-column label="入库数量" align="center" prop="qualifiedQuantity" width="90" />
                  <el-table-column label="入库日期" align="center" min-width="120">
                    <template #default="scope">{{ formatDate(scope.row.inboundDate) }}</template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>
            </el-tabs>
          </template>
          <el-empty v-else description="选择左侧分组后加载 BOM / 采购 / 入库联动数据" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup name="WorkOrderWorkspace">
import { computed, nextTick, onActivated, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown, ArrowRight } from '@element-plus/icons-vue'
import { generateWorkOrder, getWorkOrderWorkspaceFocusDetails, listWorkOrder, listWorkOrderCandidates } from '@/api/production/workOrder'
import { getMaterialInbound, listMaterialInbound } from '@/api/material/inbound'
import { mergeMaterialDemandRows } from '@/utils/materialDemand'
import { loadViewState, markViewStateDirty, saveViewState } from '@/utils/viewStateCache'

const VIEW_CACHE_KEY = 'production:workOrder:workspace'
const WORK_ORDER_VIEW_CACHE_KEY = 'production:workOrder:index'
const VIEW_CACHE_TTL = 2 * 60 * 1000
const VIEW_CACHE_SCHEMA_VERSION = 3

const router = useRouter()
const route = useRoute()

const candidateLoading = ref(false)
const detailLoading = ref(false)
const submitting = ref(false)
const candidateTableRef = ref()
const candidateQuery = ref({
  moldNo: '',
  partNo: '',
  partName: ''
})
const candidateList = ref([])
const candidateIds = ref([])
const candidateTargets = ref([])
const candidatePendingPoolTotal = ref(0)
const focusedRow = ref(null)
const detailTab = ref('summary')
const detailBomList = ref([])
const detailRequirementList = ref([])
const detailBomSummaryList = ref([])
const detailPurchaseProgressList = ref([])
const detailRecentInboundList = ref([])
let detailRequestKey = 0
let skipNextFocusedDetailLoad = false
const detailWorkspacePayloadCache = new Map()
const detailInboundCache = new Map()
const expandedCandidateProjectKeys = ref(new Set())
const expandedCandidateMoldKeys = ref(new Set())
const expandedCandidateSharedKeys = ref(new Set())
const candidateTableMaxHeight = computed(() => 635)
const detailTableMaxHeight = computed(() => 170)

function buildRouteCandidateQuery() {
  return {
    moldNo: typeof route.query.moldNo === 'string' ? route.query.moldNo : '',
    partNo: typeof route.query.partNo === 'string' ? route.query.partNo : '',
    partName: typeof route.query.partName === 'string' ? route.query.partName : '',
  }
}

function sameCandidateQuery(left = {}, right = {}) {
  return ['moldNo', 'partNo', 'partName'].every((key) => (left?.[key] ?? '') === (right?.[key] ?? ''))
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    schemaVersion: VIEW_CACHE_SCHEMA_VERSION,
    candidateQuery: { ...candidateQuery.value },
    candidateList: candidateList.value,
    candidatePendingPoolTotal: candidatePendingPoolTotal.value,
    focusedRowKey: focusedRow.value?.rowKey ?? '',
    detailTab: detailTab.value,
    detailBomList: detailBomList.value,
    detailRequirementList: detailRequirementList.value,
    detailBomSummaryList: detailBomSummaryList.value,
    detailPurchaseProgressList: detailPurchaseProgressList.value,
    detailRecentInboundList: detailRecentInboundList.value,
  })
}

function detailKeyOf(moldIds = []) {
  return uniqueNumberList(moldIds).sort((left, right) => left - right).join(',')
}

async function restoreViewState(expectedQuery = buildRouteCandidateQuery()) {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
  if (
    !cached
    || Number(cached.schemaVersion || 0) !== VIEW_CACHE_SCHEMA_VERSION
    || !sameCandidateQuery(cached.candidateQuery || {}, expectedQuery)
  ) {
    return false
  }
  candidateQuery.value = { ...buildRouteCandidateQuery(), ...(cached.candidateQuery || {}) }
  candidateList.value = normalizeCandidateRows(cached.candidateList)
  candidatePendingPoolTotal.value = Number(cached.candidatePendingPoolTotal ?? 0)
  detailTab.value = cached.detailTab || 'summary'
  detailBomList.value = Array.isArray(cached.detailBomList) ? cached.detailBomList : []
  detailRequirementList.value = Array.isArray(cached.detailRequirementList) ? cached.detailRequirementList : []
  detailBomSummaryList.value = Array.isArray(cached.detailBomSummaryList) ? cached.detailBomSummaryList : []
  if (!detailBomSummaryList.value.length && (detailBomList.value.length || detailRequirementList.value.length)) {
    detailBomSummaryList.value = buildBomSummaryRows([...detailBomList.value, ...detailRequirementList.value])
  }
  detailPurchaseProgressList.value = Array.isArray(cached.detailPurchaseProgressList) ? cached.detailPurchaseProgressList : []
  detailRecentInboundList.value = Array.isArray(cached.detailRecentInboundList) ? cached.detailRecentInboundList : []
  skipNextFocusedDetailLoad = true
  focusedRow.value = cached.focusedRowKey ? { rowKey: cached.focusedRowKey } : null
  await syncFocusedRow(candidateTreeRoots.value)
  return true
}

function shouldReloadFocusedDetailsAfterRestore() {
  if (!focusedRow.value || !focusedMoldIds.value.length) {
    return false
  }
  const bomCount = Number(focusedRow.value?.bomCount || 0)
  return bomCount > 0 && !detailBomList.value.length && !detailRequirementList.value.length && !detailBomSummaryList.value.length
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? []
}

function rowsOf(res) {
  return res?.rows ?? res?.data?.rows ?? res?.result?.rows ?? []
}

function uniqueNumberList(values = []) {
  return [...new Set(values.map((item) => Number(item)).filter((item) => Number.isInteger(item) && item > 0))]
}

function selectablePartIdsOf(row) {
  if (!row) {
    return []
  }
  if (Array.isArray(row.selectablePartIds)) {
    const ownIds = uniqueNumberList(row.selectablePartIds)
    const children = Array.isArray(row.rawChildren) ? row.rawChildren : row.children
    const childIds = Array.isArray(children)
      ? children.flatMap((item) => selectablePartIdsOf(item))
      : []
    return uniqueNumberList([...ownIds, ...childIds])
  }
  if (candidateIsPartLike(row) && row.selectable && row.partId) {
    return [Number(row.partId)]
  }
  return []
}

function formatDisplayValue(value) {
  return value === undefined || value === null || value === '' ? '--' : value
}

function formatDate(value) {
  if (!value) {
    return '--'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return String(value)
  }
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

function formatCandidateExpectedArrival(row = {}) {
  if (!candidateIsPartLike(row)) {
    return '--'
  }
  if (Number(row.inTransitQuantity || 0) <= 0) {
    return '--'
  }
  return formatDate(row.latestExpectedDate)
}

function toNumber(value) {
  const numeric = Number(value ?? 0)
  return Number.isFinite(numeric) ? numeric : 0
}

function firstPresentValue(...values) {
  return values.find((item) => item !== undefined && item !== null && item !== '')
}

function toOptionalNumber(value) {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : undefined
}

function normalizeCandidateRow(row = {}) {
  const partId = toOptionalNumber(firstPresentValue(row.partId, row.part_id))
  const moldId = toOptionalNumber(firstPresentValue(row.moldId, row.mold_id))
  const selectable = Boolean(firstPresentValue(row.selectable, row.simulatedSelectable, row.simulated_selectable, false))
  return {
    ...row,
    partId,
    projectNo: firstPresentValue(row.projectNo, row.project_no, row.projectCode, row.project_code, ''),
    partNo: firstPresentValue(row.partNo, row.part_no, row.sourcePartCode, row.source_part_code, ''),
    partName: firstPresentValue(row.partName, row.part_name, row.sourcePartName, row.source_part_name, ''),
    partQuantity: toNumber(firstPresentValue(row.partQuantity, row.part_quantity, row.quantity)),
    completedQuantity: toNumber(firstPresentValue(row.completedQuantity, row.completed_quantity)),
    remainingQuantity: toNumber(firstPresentValue(row.remainingQuantity, row.remaining_quantity)),
    workOrderCount: toNumber(firstPresentValue(row.workOrderCount, row.work_order_count)),
    processId: firstPresentValue(row.processId, row.process_id),
    processName: firstPresentValue(row.processName, row.process_name, ''),
    moldId,
    moldNo: firstPresentValue(row.moldNo, row.mold_no, row.moldCode, row.mold_code, ''),
    moldName: firstPresentValue(row.moldName, row.mold_name, ''),
    moldPriority: toNumber(firstPresentValue(row.moldPriority, row.mold_priority)),
    materialComplete: toNumber(firstPresentValue(row.materialComplete, row.material_complete)),
    materialCompleteDate: firstPresentValue(row.materialCompleteDate, row.material_complete_date),
    plannedEndTime: firstPresentValue(row.plannedEndTime, row.planned_end_time),
    operationCount: toNumber(firstPresentValue(row.operationCount, row.operation_count)),
    bomVersion: firstPresentValue(row.bomVersion, row.bom_version, ''),
    bomCount: toNumber(firstPresentValue(row.bomCount, row.bom_count)),
    shortageItemCount: toNumber(firstPresentValue(row.shortageItemCount, row.shortage_item_count)),
    totalShortageQuantity: toNumber(firstPresentValue(row.totalShortageQuantity, row.total_shortage_quantity)),
    bomScope: firstPresentValue(row.bomScope, row.bom_scope, ''),
    bomScopeLabel: firstPresentValue(row.bomScopeLabel, row.bom_scope_label, ''),
    sharedGroupKey: firstPresentValue(row.sharedGroupKey, row.shared_group_key, ''),
    sharedGroupCode: firstPresentValue(row.sharedGroupCode, row.shared_group_code, ''),
    sharedGroupRole: firstPresentValue(row.sharedGroupRole, row.shared_group_role, ''),
    sharedBoardPartId: toOptionalNumber(firstPresentValue(row.sharedBoardPartId, row.shared_board_part_id)),
    sharedBoardPartCode: firstPresentValue(row.sharedBoardPartCode, row.shared_board_part_code, ''),
    sharedBoardPartName: firstPresentValue(row.sharedBoardPartName, row.shared_board_part_name, ''),
    inTransitQuantity: toNumber(firstPresentValue(row.inTransitQuantity, row.in_transit_quantity)),
    latestExpectedDate: firstPresentValue(row.latestExpectedDate, row.latest_expected_date),
    ncProgramStatus: firstPresentValue(row.ncProgramStatus, row.nc_program_status, ''),
    ncProgramStatusLabel: firstPresentValue(row.ncProgramStatusLabel, row.nc_program_status_label, ''),
    ncProgramVerifiedAt: firstPresentValue(row.ncProgramVerifiedAt, row.nc_program_verified_at),
    ncProgramCheckMessage: firstPresentValue(row.ncProgramCheckMessage, row.nc_program_check_message, ''),
    selectable,
    blockCode: firstPresentValue(row.blockCode, row.block_code, ''),
    blockReason: firstPresentValue(row.blockReason, row.block_reason, ''),
    simulatedPlanQuantity: toNumber(firstPresentValue(row.simulatedPlanQuantity, row.simulated_plan_quantity)),
    simulatedSelectable: Boolean(firstPresentValue(row.simulatedSelectable, row.simulated_selectable, false)),
    simulatedBlockReason: firstPresentValue(row.simulatedBlockReason, row.simulated_block_reason, ''),
  }
}

function normalizeCandidateRows(rows = []) {
  return (Array.isArray(rows) ? rows : []).map((item) => normalizeCandidateRow(item))
}

function formatQuantity(value) {
  return toNumber(value).toLocaleString('zh-CN', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 3,
  })
}

function formatPercent(value) {
  return `${toNumber(value).toFixed(1)}%`
}

function isQuantityAvailable(value) {
  return toNumber(value) <= 0
}

function detailStatValueClass(item) {
  if (item?.key !== 'shortage') {
    return ''
  }
  return isQuantityAvailable(detailTotalShortageQuantity.value) ? 'is-available' : 'is-shortage'
}

function dateValueOf(value) {
  if (!value) {
    return 0
  }
  const timestamp = new Date(value).getTime()
  return Number.isNaN(timestamp) ? 0 : timestamp
}

function laterDateOf(...values) {
  return values.reduce((latest, current) => (dateValueOf(current) > dateValueOf(latest) ? current : latest), '')
}

function formatCandidateReasonSummary(summary) {
  const entries = Object.entries(summary)
  if (!entries.length) {
    return '当前结果均可生成'
  }
  return entries.map(([reason, count]) => `${reason}${count > 1 ? `${count}个` : ''}`).join('，')
}

function summarizeGroupBlockReason(rows = []) {
  const blockedSummary = {}
  rows.forEach((item) => {
    if (!item?.selectable && item?.blockReason) {
      blockedSummary[item.blockReason] = (blockedSummary[item.blockReason] || 0) + 1
    }
  })
  const blockedCount = rows.length - rows.filter((item) => item?.selectable).length
  if (blockedCount <= 0) {
    return ''
  }
  const reasonText = formatCandidateReasonSummary(blockedSummary)
  const selectableCount = rows.length - blockedCount
  if (selectableCount <= 0) {
    return `共${blockedCount}个零件不可生成：${reasonText}`
  }
  return `可生成${selectableCount}个，阻塞${blockedCount}个：${reasonText}`
}

function candidateNcProgramPartRows(row) {
  if (!row) {
    return []
  }
  if (candidateIsPartLike(row)) {
    return [row]
  }
  const children = Array.isArray(row.rawChildren) ? row.rawChildren : row.children
  if (!Array.isArray(children)) {
    return []
  }
  return children.flatMap((item) => candidateNcProgramPartRows(item))
}

function candidateNcProgramSummary(row) {
  const partRows = candidateNcProgramPartRows(row)
  if (!partRows.length) {
    return { label: '--', tagType: 'info' }
  }
  if (candidateIsPartLike(row)) {
    const status = row.ncProgramStatus
    if (status === 'missing_program') {
      return { label: row.ncProgramStatusLabel || '缺失', tagType: 'danger' }
    }
    if (status === 'ready') {
      return { label: row.ncProgramStatusLabel || '齐全', tagType: 'success' }
    }
    if (status === 'not_required') {
      return { label: row.ncProgramStatusLabel || '不涉及', tagType: 'info' }
    }
    return { label: row.ncProgramStatusLabel || '--', tagType: 'info' }
  }
  const missingCount = partRows.filter((item) => item.ncProgramStatus === 'missing_program').length
  const readyCount = partRows.filter((item) => item.ncProgramStatus === 'ready').length
  const requiredCount = partRows.filter((item) => ['missing_program', 'ready'].includes(item.ncProgramStatus)).length
  if (missingCount > 0) {
    return { label: `缺失${missingCount}个`, tagType: readyCount > 0 ? 'warning' : 'danger' }
  }
  if (requiredCount > 0) {
    return { label: readyCount === partRows.length ? '齐全' : `齐全${readyCount}个`, tagType: 'success' }
  }
  return { label: '不涉及', tagType: 'info' }
}

function candidateNcProgramLabel(row) {
  return candidateNcProgramSummary(row).label
}

function candidateNcProgramTagType(row) {
  return candidateNcProgramSummary(row).tagType
}

function sumBomCount(rows = []) {
  return rows.reduce((sum, item) => sum + Number(item?.bomCount || 0), 0)
}

function resolvePurchaseStatus(row = {}) {
  return row.purchaseStatus || (Number(row.isPurchased) === 1 ? '已请购' : '待采购')
}

function purchaseStatusTag(status) {
  if (['已满足', '库存充足'].includes(status)) {
    return 'success'
  }
  if (status === '部分到货') {
    return 'warning'
  }
  if (status === '已下单' || status === '已请购') {
    return 'primary'
  }
  if (status === '待采购') {
    return 'danger'
  }
  return 'info'
}

const moldMetaMap = computed(() => {
  const map = new Map()
  candidateList.value.forEach((item) => {
    if (item.moldId === undefined || item.moldId === null || item.moldId === '') {
      return
    }
    map.set(String(item.moldId), {
      moldId: Number(item.moldId),
      moldNo: item.moldNo || '',
      projectNo: item.projectNo || '',
    })
  })
  return map
})
const workspaceMoldOptionMap = computed(() => Object.fromEntries(Array.from(moldMetaMap.value.entries())))

const candidateHierarchy = computed(() => {
  const projectMap = new Map()
  candidateList.value.forEach((item, index) => {
    const projectKey = item.projectNo || `NO_PROJECT_${item.moldId || item.moldNo || index}`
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

  function createPartRow(item, projectKey, moldKey, index) {
    const selectablePartIds = item.selectable && item.partId ? [Number(item.partId)] : []
    const partKey = item.partId || item.partNo || index
    return {
      ...item,
      rowKey: `${projectKey}_${moldKey}_${partKey}_${index}`,
      rowType: 'part',
      displayProjectNo: '',
      totalPartCount: 1,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount: selectablePartIds.length ? 0 : 1,
      selectablePartIds,
      hasChildren: false,
    }
  }

  function createSharedMasterRow(masterRow, followerRows, projectKey, moldKey, moldIndex, groupIndex) {
    const childRows = followerRows.map((item, followerIndex) => ({
      ...item,
      rowKey: `${projectKey}_${moldKey}_SHARED_${masterRow.sharedGroupKey || masterRow.partId}_${item.partId || 'NO_PART'}_${moldIndex}_${groupIndex}_${followerIndex}`,
      rowType: 'sharedFollower',
      displayProjectNo: '',
      totalPartCount: 1,
      selectablePartCount: item.selectablePartIds?.length || 0,
      blockedPartCount: item.selectablePartIds?.length ? 0 : 1,
      hasChildren: false,
    }))
    const selectablePartIds = uniqueNumberList([
      ...(masterRow.selectablePartIds || []),
      ...childRows.flatMap((item) => item.selectablePartIds || []),
    ])
    return {
      ...masterRow,
      rowKey: `${projectKey}_${moldKey}_SHARED_MASTER_${masterRow.sharedGroupKey || masterRow.partId}_${moldIndex}_${groupIndex}`,
      rowType: 'sharedMaster',
      partNo: masterRow.sharedBoardPartCode || masterRow.partNo,
      partName: masterRow.sharedBoardPartName || masterRow.partName,
      totalPartCount: 1 + childRows.length,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount: (Number(masterRow.selectablePartIds?.length || 0) > 0 ? 0 : 1)
        + childRows.reduce((sum, item) => sum + Number(item.blockedPartCount || 0), 0),
      selectablePartIds,
      children: childRows,
      hasChildren: childRows.length > 0,
    }
  }

  const projectRows = []
  const moldRowsByProjectKey = new Map()
  const partRowsByMoldRowKey = new Map()
  const followerRowsBySharedRowKey = new Map()

  function buildMoldRow(projectKey, moldKey, items, moldIndex, projectIndex) {
    const rawPartRows = items.map((item, partIndex) => createPartRow(item, projectKey, moldKey, `${moldIndex}_${partIndex}`))
    const sharedGroupRows = new Map()
    const standaloneRows = []
    rawPartRows.forEach((partRow) => {
      const groupKey = partRow.sharedGroupKey
      if (!groupKey) {
        standaloneRows.push(partRow)
        return
      }
      if (!sharedGroupRows.has(groupKey)) {
        sharedGroupRows.set(groupKey, [])
      }
      sharedGroupRows.get(groupKey).push(partRow)
    })
    const partRows = [...standaloneRows]
    sharedGroupRows.forEach((rows, groupIndex) => {
      const masterRow = rows.find((item) => item.sharedGroupRole === 'master') || rows[0]
      const followerRows = rows.filter((item) => item.partId !== masterRow.partId)
      const sharedMasterRow = createSharedMasterRow(masterRow, followerRows, projectKey, moldKey, moldIndex, groupIndex)
      followerRowsBySharedRowKey.set(sharedMasterRow.rowKey, sharedMasterRow.children || [])
      partRows.push(sharedMasterRow)
    })
    const [firstPart] = partRows
    if (!firstPart) {
      return null
    }
    const selectablePartIds = uniqueNumberList(partRows.flatMap((item) => selectablePartIdsOf(item)))
    const blockedPartCount = Math.max(partRows.length - selectablePartIds.length, 0)
    return {
      rowKey: `PROJECT_${projectKey}_MOLD_${moldKey}_${projectIndex}_${moldIndex}`,
      rowType: 'mold',
      displayProjectNo: '',
      projectNo: firstPart.projectNo,
      moldId: firstPart.moldId,
      moldNo: firstPart.moldNo,
      moldName: firstPart.moldName,
      partNo: '',
      partName: '',
      bomScopeLabel: '',
      bomVersion: '',
      bomCount: sumBomCount(partRows),
      remainingQuantity: partRows.reduce((sum, item) => sum + Number(item.remainingQuantity || 0), 0),
      totalPartCount: partRows.length,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount,
      selectablePartIds,
      selectable: selectablePartIds.length > 0,
      blockReason: summarizeGroupBlockReason(partRows),
      children: partRows,
      hasChildren: partRows.length > 0,
    }
  }

  Array.from(projectMap.entries()).forEach(([projectKey, moldMap], projectIndex) => {
    const moldEntries = Array.from(moldMap.entries())
    const [, firstMoldItems = []] = moldEntries[0] || []
    const [firstPart] = firstMoldItems
    if (!firstPart) {
      return
    }

    const moldRows = moldEntries.map(([moldKey, items], moldIndex) => buildMoldRow(projectKey, moldKey, items, moldIndex, projectIndex)).filter(Boolean)
    moldRows.forEach((row) => {
      partRowsByMoldRowKey.set(row.rowKey, row.children || [])
    })
    const selectablePartIds = uniqueNumberList(moldRows.flatMap((item) => selectablePartIdsOf(item)))
    const totalPartCount = moldRows.reduce((sum, item) => sum + Number(item.totalPartCount || 0), 0)
    const blockedPartCount = Math.max(totalPartCount - selectablePartIds.length, 0)
    const allPartRows = moldRows.flatMap((item) => partRowsByMoldRowKey.get(item.rowKey) || [])
    const projectRowKey = `PROJECT_${projectKey}_${projectIndex}`

    moldRowsByProjectKey.set(projectRowKey, moldRows)
    projectRows.push({
      rowKey: projectRowKey,
      rowType: 'project',
      displayProjectNo: firstPart.projectNo || '',
      projectNo: firstPart.projectNo,
      moldIds: uniqueNumberList(moldRows.map((item) => item.moldId)),
      moldId: undefined,
      moldNo: '',
      moldName: '',
      partNo: '',
      partName: '',
      bomScopeLabel: '',
      bomVersion: '',
      bomCount: sumBomCount(allPartRows),
      remainingQuantity: moldRows.reduce((sum, item) => sum + Number(item.remainingQuantity || 0), 0),
      totalPartCount,
      selectablePartCount: selectablePartIds.length,
      blockedPartCount,
      selectablePartIds,
      selectable: selectablePartIds.length > 0,
      blockReason: summarizeGroupBlockReason(allPartRows),
      hasChildren: moldRows.length > 0,
    })
  })

  return {
    projectRows,
    moldRowsByProjectKey,
    partRowsByMoldRowKey,
    followerRowsBySharedRowKey,
  }
})

const candidateTreeRoots = computed(() => candidateHierarchy.value.projectRows)

function toCandidateTreeFlatRow(row, level = 0) {
  const { children, ...rest } = row
  return {
    ...rest,
    level,
    childCount: Array.isArray(children) ? children.length : 0,
    rawChildren: Array.isArray(children) ? children : [],
  }
}

const candidateTreeFlatRows = computed(() => {
  const rows = []
  candidateTreeRoots.value.forEach((projectRow) => {
    rows.push(toCandidateTreeFlatRow(projectRow, 0))
    if (!candidateTreeIsExpanded(projectRow)) {
      return
    }
    const moldRows = candidateHierarchy.value.moldRowsByProjectKey.get(projectRow.rowKey) || []
    moldRows.forEach((moldRow) => {
      rows.push(toCandidateTreeFlatRow(moldRow, 1))
      if (!candidateTreeIsExpanded(moldRow)) {
        return
      }
      const partRows = candidateHierarchy.value.partRowsByMoldRowKey.get(moldRow.rowKey) || []
      partRows.forEach((partRow) => {
        rows.push(toCandidateTreeFlatRow(partRow, 2))
        if (partRow.rowType !== 'sharedMaster' || !candidateTreeIsExpanded(partRow)) {
          return
        }
        rows.push(...(candidateHierarchy.value.followerRowsBySharedRowKey.get(partRow.rowKey) || []).map((followerRow) => toCandidateTreeFlatRow(followerRow, 3)))
      })
    })
  })
  return rows
})

const candidateSelectableCount = computed(() => candidateList.value.filter((item) => item.selectable).length)
const candidateBlockedCount = computed(() => candidateList.value.filter((item) => !item.selectable).length)
const selectedTargetSummary = computed(() => {
  if (!candidateTargets.value.length) {
    return `当前未勾选，候选 ${candidateList.value.length} 个，可生成 ${candidateSelectableCount.value} 个`
  }
  const summary = { project: 0, mold: 0, part: 0 }
  candidateTargets.value.forEach((item) => {
    summary[item.targetType] = (summary[item.targetType] || 0) + 1
  })
  return `已勾选项目 ${summary.project} 个、模具 ${summary.mold} 个、零件 ${summary.part} 个，对应可生成零件 ${candidateIds.value.length} 个`
})
const candidateAlert = computed(() => {
  if (!candidateList.value.length) {
    return {
      title: '未查询到零件数据；如果按模具检索仍为空，请先确认该模具下是否已建立零件资料。',
      type: 'warning'
    }
  }

  const blockedSummary = {}
  candidateList.value.forEach((item) => {
    if (!item.selectable && item.blockReason) {
      blockedSummary[item.blockReason] = (blockedSummary[item.blockReason] || 0) + 1
    }
  })
  const reasonText = formatCandidateReasonSummary(blockedSummary)
  if (candidateSelectableCount.value === 0) {
    return {
      title: `当前没有可生成工单的零件：${reasonText}。`,
      type: 'warning'
    }
  }
  if (candidateBlockedCount.value === 0) {
    return {
      title: '当前查询结果全部可生成，可直接按项目、模具或零件勾选生成。',
      type: 'success'
    }
  }
  return {
    title: `当前结果中存在阻塞零件，可先处理缺料或重复工单问题。阻塞原因：${reasonText}。`,
    type: 'info'
  }
})
const candidateSummaryText = computed(() => {
  if (!candidateList.value.length && candidatePendingPoolTotal.value <= 0) {
    return ''
  }
  return `对账口径：可生成零件数 = ${candidateSelectableCount.value}；阻塞零件数 = ${candidateBlockedCount.value}；当前相关工单数 = ${candidatePendingPoolTotal.value}。`
})

const focusedMoldIds = computed(() => {
  const row = focusedRow.value
  if (!row) {
    return []
  }
  if (row.rowType === 'project') {
    return uniqueNumberList(row.moldIds || [])
  }
  if (row.moldId) {
    return [Number(row.moldId)]
  }
  return []
})
const focusedDetailKey = computed(() => detailKeyOf(focusedMoldIds.value))
const focusedPartId = computed(() => {
  if (focusedRow.value?.rowType !== 'part' || !focusedRow.value?.partId) {
    return undefined
  }
  return Number(focusedRow.value.partId)
})
const currentFocusLabel = computed(() => {
  if (!focusedRow.value) {
    return '未选择焦点'
  }
  if (focusedRow.value.rowType === 'project') {
    return `项目 ${formatDisplayValue(focusedRow.value.projectNo || focusedRow.value.displayProjectNo)}`
  }
  if (focusedRow.value.rowType === 'mold') {
    return `模具 ${formatDisplayValue(focusedRow.value.moldNo)}`
  }
  return `零件 ${formatDisplayValue(focusedRow.value.partNo)} / ${formatDisplayValue(focusedRow.value.partName)}`
})
const focusTypeLabel = computed(() => {
  if (!focusedRow.value) {
    return '--'
  }
  if (focusedRow.value.rowType === 'project') {
    return '项目'
  }
  if (focusedRow.value.rowType === 'mold') {
    return '模具'
  }
  return '零件'
})
const detailScopeHint = computed(() => {
  if (!focusedRow.value) {
    return ''
  }
  if (focusedRow.value.rowType === 'project') {
    return `当前汇总展示项目下 ${focusedMoldIds.value.length} 套模具的 BOM、采购和入库明细。`
  }
  if (focusedRow.value.rowType === 'mold') {
    return '当前展示该模具下全部 BOM、采购在途和最近入库记录。'
  }
  return '当前先展示该零件所属模具的 BOM、采购和入库全量明细，后续阶段再补充零件级释放模拟。'
})
const detailPanelSubtitle = computed(() => {
  if (!focusedRow.value) {
    return '请选择左侧分组'
  }
  return `围绕 ${currentFocusLabel.value} 联动展示 BOM、采购和入库信息`
})
const bomAllocationMap = computed(() => {
  return new Map(detailBomList.value.map((item) => [String(item.id ?? item.bomId), toNumber(item.allocatedQuantity)]))
})
const mergedPurchaseProgressList = computed(() => {
  return detailPurchaseProgressList.value.map((item) => {
    const shortageQuantity = toNumber(item.shortageQuantity)
    const openPurchaseQuantity = toNumber(item.openPurchaseQuantity)
    const coverageQuantity = shortageQuantity <= 0 ? 100 : Math.min((openPurchaseQuantity / shortageQuantity) * 100, 100)
    return {
      ...item,
      allocatedQuantity: bomAllocationMap.value.get(String(item.bomId ?? item.id)) ?? toNumber(item.allocatedQuantity),
      openPurchaseQuantity,
      unallocatedInboundQuantity: toNumber(item.unallocatedInboundQuantity),
      inTransitQuantity: toNumber(item.inTransitQuantity),
      pendingPurchaseQuantity: toNumber(item.pendingPurchaseQuantity),
      supplierDeliveryQuantity: toNumber(item.supplierDeliveryQuantity),
      supplierReceivedQuantity: toNumber(item.supplierReceivedQuantity),
      directDeliveryQuantity: toNumber(item.directDeliveryQuantity),
      directConfirmedQuantity: toNumber(item.directConfirmedQuantity),
      coverageRate: coverageQuantity,
    }
  })
})
const inTransitPurchaseList = computed(() => {
  return mergedPurchaseProgressList.value.filter((item) => toNumber(item.inTransitQuantity) > 0)
})
const purchaseProgressMap = computed(() => {
  return new Map(mergedPurchaseProgressList.value.map((item) => [String(item.bomId ?? item.id), item]))
})
const materialDemandDetailBaseList = computed(() => {
  return mergeMaterialDemandRows({
    bomRows: detailBomList.value,
    requirementRows: detailRequirementList.value,
    options: {
      moldMap: workspaceMoldOptionMap.value,
    },
  }).map((item) => ({
    ...item,
    summaryKey: item.summaryKey || `${item.moldId ?? ''}_${item.materialId ?? item.materialNo ?? item.materialName ?? item.materialDisplay ?? ''}`,
    specification: item.specification || item.specificationText,
    materialName: item.materialName || item.materialDisplay,
    requiredQuantity: toNumber(item.requiredQuantity ?? item.quantity),
    quantity: toNumber(item.quantity),
    stockQuantity: toNumber(item.stockQuantity),
    availableQuantity: toNumber(item.availableQuantity),
    shortageQuantity: toNumber(item.shortageQuantity),
    allocatedQuantity: toNumber(item.allocatedQuantity),
    unallocatedInboundQuantity: toNumber(item.unallocatedInboundQuantity),
    inboundQuantity: toNumber(item.inboundQuantity),
    requestedQuantity: toNumber(item.requestedQuantity),
    orderedQuantity: toNumber(item.orderedQuantity),
    pendingPurchaseQuantity: toNumber(item.pendingPurchaseQuantity),
    inTransitQuantity: toNumber(item.inTransitQuantity),
  }))
})
const mergedBomDetailList = computed(() => {
  return materialDemandDetailBaseList.value.map((item) => {
    if (item.sourceType === 'steel_requirement' || item.sourceType === 'material_requirement') {
      return {
        ...item,
        latestExpectedDate: item.latestExpectedDate || item.expectedDate,
        purchaseStatus: item.purchaseStatus || '-',
      }
    }
    const progress = purchaseProgressMap.value.get(String(item.id ?? item.bomId ?? item.sourceId)) || {}
    return {
      ...item,
      requestedQuantity: toNumber(progress.requestedQuantity),
      orderedQuantity: toNumber(progress.orderedQuantity),
      inboundQuantity: toNumber(progress.inboundQuantity),
      supplierDeliveryQuantity: toNumber(progress.supplierDeliveryQuantity),
      supplierReceivedQuantity: toNumber(progress.supplierReceivedQuantity),
      directDeliveryQuantity: toNumber(progress.directDeliveryQuantity),
      directConfirmedQuantity: toNumber(progress.directConfirmedQuantity),
      openPurchaseQuantity: toNumber(progress.openPurchaseQuantity),
      unallocatedInboundQuantity: toNumber(progress.unallocatedInboundQuantity),
      inTransitQuantity: toNumber(progress.inTransitQuantity),
      pendingPurchaseQuantity: toNumber(progress.pendingPurchaseQuantity),
      latestExpectedDate: progress.latestExpectedDate || item.latestExpectedDate || item.expectedDate,
      purchaseStatus: progress.purchaseStatus || resolvePurchaseStatus(item),
    }
  })
})
const bomSummaryProgressMap = computed(() => {
  const map = new Map()
  mergedPurchaseProgressList.value.forEach((item) => {
    const key = item.summaryKey || `${item.moldId ?? ''}_${item.materialId ?? item.materialNo ?? item.materialName ?? ''}`
    if (!map.has(key)) {
      map.set(key, {
        inboundQuantity: 0,
        supplierDeliveryQuantity: 0,
        supplierReceivedQuantity: 0,
        directDeliveryQuantity: 0,
        directConfirmedQuantity: 0,
        openPurchaseQuantity: 0,
        unallocatedInboundQuantity: 0,
        inTransitQuantity: 0,
        pendingPurchaseQuantity: 0,
        latestExpectedDate: '',
      })
    }
    const summary = map.get(key)
    summary.inboundQuantity += toNumber(item.inboundQuantity)
    summary.supplierDeliveryQuantity += toNumber(item.supplierDeliveryQuantity)
    summary.supplierReceivedQuantity += toNumber(item.supplierReceivedQuantity)
    summary.directDeliveryQuantity += toNumber(item.directDeliveryQuantity)
    summary.directConfirmedQuantity += toNumber(item.directConfirmedQuantity)
    summary.openPurchaseQuantity += toNumber(item.openPurchaseQuantity)
    summary.unallocatedInboundQuantity += toNumber(item.unallocatedInboundQuantity)
    summary.inTransitQuantity += toNumber(item.inTransitQuantity)
    summary.pendingPurchaseQuantity += toNumber(item.pendingPurchaseQuantity)
    summary.latestExpectedDate = laterDateOf(summary.latestExpectedDate, item.latestExpectedDate, item.expectedDate)
  })
  return map
})
const bomSummaryBaseList = computed(() => {
  if (detailBomSummaryList.value.length) {
    return detailBomSummaryList.value
  }
  if (materialDemandDetailBaseList.value.length) {
    return buildBomSummaryRows(materialDemandDetailBaseList.value)
  }
  return []
})
const mergedBomSummaryList = computed(() => {
  return bomSummaryBaseList.value.map((item) => {
    const key = item.summaryKey || `${item.moldId ?? ''}_${item.materialId ?? item.materialNo ?? item.materialName ?? ''}`
    const progress = bomSummaryProgressMap.value.get(key) || {}
    const requiredQuantity = toNumber(item.requiredQuantity)
    const baseAvailableQuantity = toNumber(item.availableQuantity)
    const unallocatedInboundQuantity = toNumber(progress.unallocatedInboundQuantity)
    const availableQuantity = baseAvailableQuantity + unallocatedInboundQuantity
    const shortageQuantity = item.trackShortage ? Math.max(0, requiredQuantity - availableQuantity) : 0
    return {
      ...item,
      availableQuantity,
      shortageQuantity,
      inboundQuantity: toNumber(progress.inboundQuantity),
      supplierDeliveryQuantity: toNumber(progress.supplierDeliveryQuantity),
      supplierReceivedQuantity: toNumber(progress.supplierReceivedQuantity),
      directDeliveryQuantity: toNumber(progress.directDeliveryQuantity),
      directConfirmedQuantity: toNumber(progress.directConfirmedQuantity),
      openPurchaseQuantity: toNumber(progress.openPurchaseQuantity),
      unallocatedInboundQuantity,
      inTransitQuantity: toNumber(progress.inTransitQuantity),
      pendingPurchaseQuantity: toNumber(progress.pendingPurchaseQuantity),
      latestExpectedDate: progress.latestExpectedDate || item.latestExpectedDate || item.expectedDate,
    }
  })
})
const detailShortageMaterialCount = computed(() => {
  return mergedBomSummaryList.value.filter((item) => toNumber(item.shortageQuantity) > 0).length
})
const detailTotalShortageQuantity = computed(() => {
  return mergedBomSummaryList.value.reduce((sum, item) => sum + Math.max(0, toNumber(item.shortageQuantity)), 0)
})
const detailMaterialSatisfiedRate = computed(() => {
  if (!mergedBomSummaryList.value.length) {
    return '0.0%'
  }
  const satisfiedCount = mergedBomSummaryList.value.filter((item) => toNumber(item.shortageQuantity) <= 0).length
  return formatPercent((satisfiedCount / mergedBomSummaryList.value.length) * 100)
})
const detailTotalInboundQuantity = computed(() => {
  return mergedPurchaseProgressList.value.reduce((sum, item) => sum + toNumber(item.inboundQuantity), 0)
})
const detailTotalUnallocatedInboundQuantity = computed(() => {
  return mergedPurchaseProgressList.value.reduce((sum, item) => sum + toNumber(item.unallocatedInboundQuantity), 0)
})
const detailTotalOpenPurchaseQuantity = computed(() => {
  return mergedPurchaseProgressList.value.reduce((sum, item) => sum + toNumber(item.openPurchaseQuantity), 0)
})
const detailTotalInTransitQuantity = computed(() => {
  return mergedPurchaseProgressList.value.reduce((sum, item) => sum + toNumber(item.inTransitQuantity), 0)
})
const detailTotalPendingPurchaseQuantity = computed(() => {
  return mergedPurchaseProgressList.value.reduce((sum, item) => sum + toNumber(item.pendingPurchaseQuantity), 0)
})
const detailPurchaseCoverageRate = computed(() => {
  if (detailTotalShortageQuantity.value <= 0) {
    return '100.0%'
  }
  const coveredQuantity = mergedPurchaseProgressList.value.reduce((sum, item) => {
    const shortageQuantity = toNumber(item.shortageQuantity)
    return sum + Math.min(shortageQuantity, toNumber(item.openPurchaseQuantity))
  }, 0)
  return formatPercent((coveredQuantity / detailTotalShortageQuantity.value) * 100)
})
const recentInboundPreview = computed(() => {
  return detailRecentInboundList.value.slice(0, 12)
})
const detailOverviewCards = computed(() => [
  {
    key: 'summary',
    label: 'BOM物料',
    value: mergedBomSummaryList.value.length,
    foot: `缺料 ${detailShortageMaterialCount.value} 项`
  },
  {
    key: 'shortage',
    label: '累计缺口',
    value: formatQuantity(detailTotalShortageQuantity.value),
    foot: `满足率 ${detailMaterialSatisfiedRate.value}`
  },
  {
    key: 'purchase',
    label: '已到库未分配',
    value: formatQuantity(detailTotalUnallocatedInboundQuantity.value),
    foot: `累计到库 ${formatQuantity(detailTotalInboundQuantity.value)}`
  },
  {
    key: 'inbound',
    label: '采购覆盖',
    value: formatQuantity(detailTotalOpenPurchaseQuantity.value),
    foot: `在途 ${formatQuantity(detailTotalInTransitQuantity.value)} / 待补采 ${formatQuantity(detailTotalPendingPurchaseQuantity.value)} / 覆盖率 ${detailPurchaseCoverageRate.value}`
  },
])

function resetCandidateTreeState() {
  expandedCandidateProjectKeys.value = new Set()
  expandedCandidateMoldKeys.value = new Set()
  expandedCandidateSharedKeys.value = new Set()
}

function candidateTreeCanExpand(row) {
  if (row?.rowType === 'project') {
    return (candidateHierarchy.value.moldRowsByProjectKey.get(row.rowKey) || []).length > 0
  }
  if (row?.rowType === 'mold') {
    return (candidateHierarchy.value.partRowsByMoldRowKey.get(row.rowKey) || []).length > 0
  }
  if (row?.rowType === 'sharedMaster') {
    return (candidateHierarchy.value.followerRowsBySharedRowKey.get(row.rowKey) || []).length > 0
  }
  return false
}

function candidateTreeIsExpanded(row) {
  if (row?.rowType === 'project') {
    return expandedCandidateProjectKeys.value.has(row.rowKey)
  }
  if (row?.rowType === 'mold') {
    return expandedCandidateMoldKeys.value.has(row.rowKey)
  }
  if (row?.rowType === 'sharedMaster') {
    return expandedCandidateSharedKeys.value.has(row.rowKey)
  }
  return false
}

function toggleCandidateTreeRow(row) {
  if (!candidateTreeCanExpand(row)) {
    return
  }
  if (row.rowType === 'project') {
    const next = new Set(expandedCandidateProjectKeys.value)
    const nextMolds = new Set(expandedCandidateMoldKeys.value)
    const nextShared = new Set(expandedCandidateSharedKeys.value)
    const expanded = next.has(row.rowKey)
    if (expanded) {
      next.delete(row.rowKey)
      const moldRows = candidateHierarchy.value.moldRowsByProjectKey.get(row.rowKey) || []
      moldRows.forEach((moldRow) => {
        nextMolds.delete(moldRow.rowKey)
        const partRows = candidateHierarchy.value.partRowsByMoldRowKey.get(moldRow.rowKey) || []
        partRows.forEach((partRow) => nextShared.delete(partRow.rowKey))
      })
    } else {
      next.add(row.rowKey)
    }
    expandedCandidateProjectKeys.value = next
    expandedCandidateMoldKeys.value = nextMolds
    expandedCandidateSharedKeys.value = nextShared
    if (expanded && !candidateTreeFlatRows.value.some((item) => item.rowKey === focusedRow.value?.rowKey)) {
      focusedRow.value = row
      nextTick(() => candidateTableRef.value?.setCurrentRow?.(row))
    }
    return
  }
  if (row.rowType === 'mold') {
    const next = new Set(expandedCandidateMoldKeys.value)
    const nextShared = new Set(expandedCandidateSharedKeys.value)
    const expanded = next.has(row.rowKey)
    if (expanded) {
      next.delete(row.rowKey)
      const partRows = candidateHierarchy.value.partRowsByMoldRowKey.get(row.rowKey) || []
      partRows.forEach((partRow) => nextShared.delete(partRow.rowKey))
    } else {
      next.add(row.rowKey)
    }
    expandedCandidateMoldKeys.value = next
    expandedCandidateSharedKeys.value = nextShared
    if (expanded && !candidateTreeFlatRows.value.some((item) => item.rowKey === focusedRow.value?.rowKey)) {
      focusedRow.value = row
      nextTick(() => candidateTableRef.value?.setCurrentRow?.(row))
    }
    return
  }
  if (row.rowType === 'sharedMaster') {
    const next = new Set(expandedCandidateSharedKeys.value)
    if (next.has(row.rowKey)) {
      next.delete(row.rowKey)
    } else {
      next.add(row.rowKey)
    }
    expandedCandidateSharedKeys.value = next
  }
}

function candidateTreeCountText(row) {
  const total = Number(row?.totalPartCount || 0)
  const selectable = Number(row?.selectablePartCount || 0)
  if (row?.rowType === 'project') {
    return `${total}个零件，可生成${selectable}个`
  }
  if (row?.rowType === 'mold') {
    return `${total}个零件，可生成${selectable}个`
  }
  return ''
}

function candidateSharedFollowerCountText(row = {}) {
  if (row.rowType !== 'sharedMaster') {
    return ''
  }
  const count = Number(row.childCount || row.children?.length || row.rawChildren?.length || 0)
  return count > 0 ? `${count} 个拼料板` : ''
}

function candidateDemandLabels(row = {}) {
  if (row.rowType === 'sharedMaster') {
    return ['共料主板']
  }
  if (row.rowType === 'sharedFollower') {
    return ['拼料板']
  }
  if (row.sharedGroupRole === 'master') {
    return ['共料主板']
  }
  if (row.sharedGroupRole === 'follower') {
    return ['拼料板']
  }
  const source = row.bomVersion || row.bomScopeLabel || ''
  return [...new Set(
    String(source)
      .split(/[,，、]/)
      .map((item) => normalizeCandidateDemandLabel(item.trim()))
      .filter(Boolean)
  )]
}

function normalizeCandidateDemandLabel(label) {
  const text = String(label || '').trim()
  if (text === '共料板') {
    return '共料主板'
  }
  if (text === '独占料' || text === '独料板') {
    return '独料'
  }
  return text
}

function demandTypeBadgeClass(label) {
  const text = String(label || '').trim()
  if (text === '共料板' || text === '共料主板' || text === '拼料板') {
    return 'is-shared'
  }
  if (text === '独占料' || text === '独料板' || text === '独料') {
    return 'is-exclusive'
  }
  return 'is-standard'
}

function candidateIsPartLike(row) {
  return ['part', 'sharedMaster', 'sharedFollower'].includes(row?.rowType)
}

function candidateIsSharedFollower(row) {
  return row?.rowType === 'sharedFollower'
}

function candidateTreeRowClassName({ row }) {
  return [
    'candidate-tree-row',
    row?.rowType ? `is-${row.rowType}` : '',
    row?.selectable ? 'is-selectable' : 'is-blocked',
  ].filter(Boolean).join(' ')
}

function candidateSelectable(row) {
  if (candidateIsSharedFollower(row)) {
    return false
  }
  if (candidateIsPartLike(row)) {
    return !!row.partId && !!row.selectable
  }
  return Number(row.selectablePartCount || 0) > 0
}

function handleCandidateSelectionChange(selection) {
  candidateIds.value = uniqueNumberList(selection.flatMap((item) => selectablePartIdsOf(item)))
  candidateTargets.value = selection.reduce((result, item) => {
    if (item.rowType === 'project' && item.projectNo) {
      result.push({ targetType: 'project', projectNo: item.projectNo })
      return result
    }
    if (item.rowType === 'mold' && item.moldId) {
      result.push({ targetType: 'mold', moldId: item.moldId })
      return result
    }
    if (candidateIsPartLike(item) && item.partId) {
      result.push({ targetType: 'part', partId: item.partId })
    }
    return result
  }, [])
}

function handleCurrentRowChange(row) {
  focusedRow.value = row || null
}

function normalizeRequirementLinkedParts(rows = []) {
  return (Array.isArray(rows) ? rows : []).map((item) => ({
    ...item,
    partId: item.partId ?? item.part_id,
    partNo: item.partNo ?? item.part_no ?? item.sourcePartCode ?? item.source_part_code,
    partName: item.partName ?? item.part_name ?? item.sourcePartName ?? item.source_part_name,
  }))
}

function normalizeLinkedRow(row, moldId) {
  const meta = moldMetaMap.value.get(String(moldId)) || {}
  return {
    ...row,
    id: row.id ?? row.bomId ?? row.bom_id,
    bomId: row.bomId ?? row.bom_id ?? row.id,
    moldId: Number(row.moldId ?? row.mold_id ?? moldId),
    moldNo: row.moldNo ?? row.mold_no ?? meta.moldNo ?? '',
    moldName: row.moldName ?? row.mold_name,
    projectNo: row.projectNo ?? row.project_no ?? meta.projectNo ?? '',
    materialId: row.materialId ?? row.material_id,
    materialNo: row.materialNo ?? row.material_no,
    materialName: row.materialName ?? row.material_name,
    specification: row.specification,
    unit: row.unit,
    partName: row.partName ?? row.part_name,
    partNo: row.partNo ?? row.part_no,
    assignedQuantity: toNumber(row.assignedQuantity ?? row.assigned_quantity ?? row.allocatedQuantity ?? row.allocated_quantity),
    shortageQuantity: toNumber(row.shortageQuantity ?? row.shortage_quantity),
    allocatedQuantity: toNumber(row.allocatedQuantity ?? row.allocated_quantity),
    inboundQuantity: toNumber(row.inboundQuantity ?? row.inbound_quantity),
    requiredQuantity: toNumber(
      row.requiredQuantity ?? row.required_quantity ?? row.totalQuantity ?? row.total_quantity ?? row.quantity
    ),
    availableQuantity: toNumber(row.availableQuantity ?? row.available_quantity ?? row.stockQuantity ?? row.stock_quantity),
    unassignedQuantity: toNumber(row.unassignedQuantity ?? row.unassigned_quantity),
    requestedQuantity: toNumber(row.requestedQuantity ?? row.requested_quantity),
    orderedQuantity: toNumber(row.orderedQuantity ?? row.ordered_quantity),
    supplierDeliveryQuantity: toNumber(row.supplierDeliveryQuantity ?? row.supplier_delivery_quantity),
    supplierReceivedQuantity: toNumber(row.supplierReceivedQuantity ?? row.supplier_received_quantity),
    directDeliveryQuantity: toNumber(row.directDeliveryQuantity ?? row.direct_delivery_quantity),
    directConfirmedQuantity: toNumber(row.directConfirmedQuantity ?? row.direct_confirmed_quantity),
    openPurchaseQuantity: toNumber(row.openPurchaseQuantity ?? row.open_purchase_quantity),
    unallocatedInboundQuantity: toNumber(row.unallocatedInboundQuantity ?? row.unallocated_inbound_quantity),
    inTransitQuantity: toNumber(row.inTransitQuantity ?? row.in_transit_quantity),
    pendingPurchaseQuantity: toNumber(row.pendingPurchaseQuantity ?? row.pending_purchase_quantity),
    quantity: toNumber(row.quantity),
    stockQuantity: toNumber(row.stockQuantity ?? row.stock_quantity),
    latestExpectedDate: row.latestExpectedDate ?? row.latest_expected_date,
    expectedDate: row.expectedDate ?? row.expected_date,
  }
}

function normalizeRequirementRow(row, moldId) {
  const meta = moldMetaMap.value.get(String(moldId)) || {}
  const linkedParts = normalizeRequirementLinkedParts(row.linkedParts ?? row.linked_parts)
  const firstLinkedPart = linkedParts[0] || {}
  const dimensionValues = [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '')
  return {
    ...row,
    id: `requirement_${row.id ?? ''}`,
    requirementId: row.id,
    sourceType: 'material_requirement',
    summaryKey:
      row.inventoryIdentityKey
      || row.inventory_identity_key
      || `${row.materialNo ?? row.material_no ?? row.materialName ?? row.material_name ?? ''}_${dimensionValues.join('x')}_${row.scopeType ?? row.scope_type ?? ''}`,
    moldId: Number(row.moldId ?? row.mold_id ?? moldId),
    moldNo: row.moldNo ?? row.mold_no ?? meta.moldNo ?? '',
    moldName: row.moldName ?? row.mold_name ?? meta.moldName ?? '',
    projectNo: row.projectNo ?? row.project_no ?? meta.projectNo ?? '',
    materialId: row.materialId ?? row.material_id,
    materialNo: row.materialNo ?? row.material_no,
    materialName: row.materialName ?? row.material_name,
    specification: row.materialSpecification ?? row.material_specification ?? dimensionValues.join(' x '),
    unit: row.unit,
    partId: row.partId ?? row.part_id ?? firstLinkedPart.partId,
    partNo: row.partNo ?? row.part_no ?? firstLinkedPart.partNo ?? row.boardPartCode ?? row.board_part_code,
    partName: row.partName ?? row.part_name ?? firstLinkedPart.partName ?? row.boardPartName ?? row.board_part_name,
    linkedParts,
    scopeType: row.scopeType ?? row.scope_type,
    assignedQuantity: toNumber(row.assignedQuantity ?? row.assigned_quantity ?? row.allocatedQuantity ?? row.allocated_quantity),
    shortageQuantity: toNumber(row.shortageQuantity ?? row.shortage_quantity),
    allocatedQuantity: toNumber(row.allocatedQuantity ?? row.allocated_quantity),
    inboundQuantity: toNumber(row.inboundQuantity ?? row.inbound_quantity),
    requiredQuantity: toNumber(row.requiredQuantity ?? row.required_quantity ?? row.quantity),
    availableQuantity: toNumber(row.availableQuantity ?? row.available_quantity),
    unassignedQuantity: toNumber(row.unassignedQuantity ?? row.unassigned_quantity),
    requestedQuantity: toNumber(row.requestedQuantity ?? row.requested_quantity),
    orderedQuantity: toNumber(row.orderedQuantity ?? row.ordered_quantity),
    supplierDeliveryQuantity: toNumber(row.supplierDeliveryQuantity ?? row.supplier_delivery_quantity),
    supplierReceivedQuantity: toNumber(row.supplierReceivedQuantity ?? row.supplier_received_quantity),
    directDeliveryQuantity: toNumber(row.directDeliveryQuantity ?? row.direct_delivery_quantity),
    directConfirmedQuantity: toNumber(row.directConfirmedQuantity ?? row.direct_confirmed_quantity),
    openPurchaseQuantity: toNumber(row.openPurchaseQuantity ?? row.open_purchase_quantity),
    unallocatedInboundQuantity: toNumber(row.unallocatedInboundQuantity ?? row.unallocated_inbound_quantity),
    inTransitQuantity: toNumber(row.inTransitQuantity ?? row.in_transit_quantity),
    pendingPurchaseQuantity: toNumber(row.pendingPurchaseQuantity ?? row.pending_purchase_quantity),
    quantity: toNumber(row.quantity),
    stockQuantity: toNumber(row.stockQuantity ?? row.stock_quantity),
    latestExpectedDate: row.latestExpectedDate ?? row.latest_expected_date,
    expectedDate: row.expectedDate ?? row.expected_date,
  }
}

function isBomRowMissingRelation(row = {}) {
  const moldText = row.moldNo ?? row.mold_no ?? row.moldName ?? row.mold_name
  const partNoText = row.partNo ?? row.part_no
  const partNameText = row.partName ?? row.part_name
  return !moldText || (!partNoText && !partNameText)
}

function buildBomSummaryRows(rows = []) {
  const summaryMap = new Map()
  rows.forEach((item) => {
    const key = item.summaryKey || `${item.moldId ?? ''}_${item.materialId ?? item.materialNo ?? item.materialName ?? ''}`
    if (!summaryMap.has(key)) {
      summaryMap.set(key, {
        summaryKey: key,
        moldId: item.moldId,
        moldNo: item.moldNo,
        moldName: item.moldName,
        materialId: item.materialId,
        materialNo: item.materialNo,
        materialName: item.materialName,
        specification: item.specification,
        unit: item.unit,
        bomCount: 0,
        requiredQuantity: 0,
        stockQuantity: toNumber(item.stockQuantity),
        assignedQuantity: 0,
        availableQuantity: 0,
        unassignedQuantity: 0,
        shortageQuantity: 0,
        allocatedQuantity: 0,
        latestExpectedDate: item.latestExpectedDate || item.expectedDate,
        expectedDate: item.expectedDate,
        purchaseStatus: resolvePurchaseStatus(item),
        trackShortage: item.sourceType !== 'material_requirement',
      })
    }
    const summary = summaryMap.get(key)
    summary.bomCount += 1
    summary.requiredQuantity += toNumber(item.requiredQuantity ?? item.quantity)
    summary.stockQuantity = Math.max(summary.stockQuantity, toNumber(item.stockQuantity))
    summary.assignedQuantity += toNumber(item.assignedQuantity ?? item.allocatedQuantity)
    summary.availableQuantity += toNumber(item.availableQuantity)
    summary.unassignedQuantity += toNumber(item.unassignedQuantity)
    summary.allocatedQuantity += toNumber(item.allocatedQuantity)
    summary.latestExpectedDate = laterDateOf(
      summary.latestExpectedDate,
      item.latestExpectedDate,
      item.expectedDate,
    )
  })
  return [...summaryMap.values()].map((item) => ({
    ...item,
    shortageQuantity: item.trackShortage ? Math.max(0, toNumber(item.requiredQuantity) - toNumber(item.availableQuantity)) : 0,
  }))
}

async function loadMultiMoldRows(moldIds, requestFactory, extractor) {
  const settled = await Promise.allSettled(moldIds.map((moldId) => requestFactory(moldId)))
  const rows = []
  settled.forEach((result, index) => {
    if (result.status !== 'fulfilled') {
      return
    }
    const moldId = moldIds[index]
    const nextRows = extractor(result.value)
    const normalizedRows = Array.isArray(nextRows) ? nextRows : []
    normalizedRows.forEach((item) => {
      rows.push(normalizeLinkedRow(item, moldId))
    })
  })
  return rows
}

async function loadRecentInboundRecords(moldIds) {
  const response = await listMaterialInbound({ pageNum: 1, pageSize: 24 })
  const inboundHeaders = rowsOf(response)
  if (!inboundHeaders.length) {
    return []
  }

  const moldIdSet = new Set(moldIds.map((item) => String(item)))
  const detailResponses = await Promise.allSettled(inboundHeaders.slice(0, 16).map((item) => getMaterialInbound(item.id)))
  const rows = []
  detailResponses.forEach((result) => {
    if (result.status !== 'fulfilled') {
      return
    }
    const inboundDetail = dataOf(result.value)
    const detailList = inboundDetail?.detailList || inboundDetail?.detail_list || []
    detailList.forEach((detail) => {
      const currentMoldId = String(detail?.moldId ?? detail?.mold_id ?? '')
      if (!moldIdSet.has(currentMoldId)) {
        return
      }
      const meta = moldMetaMap.value.get(currentMoldId) || {}
      rows.push({
        inboundId: inboundDetail?.id,
        inboundNo: inboundDetail?.inboundNo ?? inboundDetail?.inbound_no,
        inboundDate: inboundDetail?.inboundDate ?? inboundDetail?.inbound_date,
        warehouse: inboundDetail?.warehouse,
        moldId: Number(currentMoldId),
        moldNo: meta.moldNo ?? detail?.moldNo ?? detail?.mold_no ?? '',
        projectNo: meta.projectNo ?? '',
        bomId: detail?.bomId ?? detail?.bom_id,
        orderNo: detail?.orderNo ?? detail?.order_no ?? inboundDetail?.orderNo ?? inboundDetail?.order_no,
        materialNo: detail?.materialNo ?? detail?.material_no,
        materialName: detail?.materialName ?? detail?.material_name,
        batchNo: detail?.batchNo ?? detail?.batch_no,
        sourceType: detail?.supplierDeliveryId ?? detail?.supplier_delivery_id ? '供应商发货入库' : '采购入库',
        qualifiedQuantity: toNumber(detail?.qualifiedQuantity ?? detail?.qualified_quantity ?? detail?.inboundQuantity ?? detail?.inbound_quantity),
      })
    })
  })

  return rows.sort((a, b) => new Date(b.inboundDate || 0).getTime() - new Date(a.inboundDate || 0).getTime())
}

function applyEmptyFocusedDetails() {
  detailBomList.value = []
  detailRequirementList.value = []
  detailBomSummaryList.value = []
  detailPurchaseProgressList.value = []
  detailRecentInboundList.value = []
}

function applyFocusedOverview(payload = {}) {
  detailPurchaseProgressList.value = Array.isArray(payload.purchaseRows) ? payload.purchaseRows : []
}

function applyFocusedWorkspacePayload(payload = {}) {
  const bomRows = Array.isArray(payload.bomRows) ? payload.bomRows : []
  const requirementRows = Array.isArray(payload.requirementRows) ? payload.requirementRows : []
  detailBomList.value = bomRows
  detailRequirementList.value = requirementRows
  detailBomSummaryList.value = buildBomSummaryRows([...bomRows, ...requirementRows])
  detailPurchaseProgressList.value = Array.isArray(payload.purchaseRows) ? payload.purchaseRows : []
}

async function ensureFocusedWorkspaceDetailsLoaded(moldIds, requestKey) {
  const cacheKey = detailKeyOf(moldIds)
  const cached = detailWorkspacePayloadCache.get(cacheKey)
  if (cached) {
    if (requestKey === detailRequestKey) {
      applyFocusedWorkspacePayload(cached)
    }
    return
  }

  const response = await getWorkOrderWorkspaceFocusDetails({ moldIds: cacheKey })
  const responseData = dataOf(response) || {}
  const payload = {
    bomRows: Array.isArray(responseData.bomRows)
      ? responseData.bomRows.map((item) => normalizeLinkedRow(item, item.moldId ?? item.mold_id))
      : [],
    requirementRows: Array.isArray(responseData.requirementRows)
      ? responseData.requirementRows.map((item) => normalizeRequirementRow(item, item.moldId ?? item.mold_id))
      : [],
    purchaseRows: Array.isArray(responseData.purchaseRows)
      ? responseData.purchaseRows.map((item) => normalizeLinkedRow(item, item.moldId ?? item.mold_id))
      : [],
  }
  detailWorkspacePayloadCache.set(cacheKey, payload)
  if (requestKey === detailRequestKey) {
    applyFocusedWorkspacePayload(payload)
  }
}

async function ensureFocusedInboundLoaded(moldIds, requestKey) {
  const cacheKey = detailKeyOf(moldIds)
  const cached = detailInboundCache.get(cacheKey)
  if (cached) {
    if (requestKey === detailRequestKey) {
      detailRecentInboundList.value = cached
    }
    return
  }

  const inboundRows = await loadRecentInboundRecords(moldIds)
  detailInboundCache.set(cacheKey, inboundRows)
  if (requestKey === detailRequestKey) {
    detailRecentInboundList.value = inboundRows
  }
}

async function loadFocusedDetails() {
  const moldIds = focusedMoldIds.value
  const requestKey = ++detailRequestKey
  if (!moldIds.length) {
    applyEmptyFocusedDetails()
    return
  }

  detailLoading.value = true
  try {
    const cacheKey = detailKeyOf(moldIds)
    const cachedWorkspacePayload = detailWorkspacePayloadCache.get(cacheKey)
    const cachedInboundRows = detailInboundCache.get(cacheKey)

    if (cachedWorkspacePayload) {
      applyFocusedWorkspacePayload(cachedWorkspacePayload)
    } else {
      detailBomList.value = []
      detailRequirementList.value = []
      detailBomSummaryList.value = []
      detailPurchaseProgressList.value = []
    }

    if (cachedInboundRows) {
      detailRecentInboundList.value = cachedInboundRows
    } else if (detailTab.value !== 'inbound') {
      detailRecentInboundList.value = []
    }

    await ensureFocusedWorkspaceDetailsLoaded(moldIds, requestKey)
    if (requestKey !== detailRequestKey) {
      return
    }

    if (detailTab.value === 'inbound') {
      await ensureFocusedInboundLoaded(moldIds, requestKey)
    }
    if (requestKey !== detailRequestKey) {
      return
    }

    persistViewState()
  } finally {
    if (requestKey === detailRequestKey) {
      detailLoading.value = false
    }
  }
}

async function syncFocusedRow(rows) {
  if (!rows.length) {
    focusedRow.value = null
    return
  }
  const currentKey = focusedRow.value?.rowKey
  const nextRow = currentKey
    ? candidateTreeFlatRows.value.find((item) => item.rowKey === currentKey) || rows[0]
    : rows[0]
  focusedRow.value = nextRow
  await nextTick()
  candidateTableRef.value?.setCurrentRow?.(nextRow)
}

function flattenVisibleCandidateRows(rows = []) {
  return rows.length === candidateTreeRoots.value.length ? candidateTreeFlatRows.value : rows
}

async function getCandidateList() {
  candidateLoading.value = true
  candidateIds.value = []
  candidateTargets.value = []
  candidatePendingPoolTotal.value = 0
  detailWorkspacePayloadCache.clear()
  detailInboundCache.clear()
  try {
    const [candidateResponse, workOrderResponse] = await Promise.all([
      listWorkOrderCandidates(candidateQuery.value),
      listWorkOrder({
        pageNum: 1,
        pageSize: 1,
        moldNo: candidateQuery.value.moldNo || undefined,
        partNo: candidateQuery.value.partNo || undefined,
        partName: candidateQuery.value.partName || undefined,
      })
    ])
    candidateList.value = normalizeCandidateRows(dataOf(candidateResponse))
    candidatePendingPoolTotal.value = Number(workOrderResponse?.total ?? 0)
    resetCandidateTreeState()
    await syncFocusedRow(candidateTreeRoots.value)
    persistViewState()
  } finally {
    candidateLoading.value = false
  }
}

function resetCandidateQuery() {
  candidateQuery.value = {
    moldNo: '',
    partNo: '',
    partName: ''
  }
  getCandidateList()
}

async function submitGenerate() {
  submitting.value = true
  try {
    const response = await generateWorkOrder({
      partIds: candidateIds.value,
      targets: candidateTargets.value,
      candidateQuery: {
        moldNo: candidateQuery.value.moldNo || undefined,
        partNo: candidateQuery.value.partNo || undefined,
        partName: candidateQuery.value.partName || undefined,
      }
    })
    const generatedWorkOrderCount = Number(response?.data?.generatedWorkOrderCount || 0)
    const partialGeneratedPartCount = Number(response?.data?.partialGeneratedPartCount || 0)
    const skippedPartCount = Number(response?.data?.skippedPartCount || 0)
    const remoteSync = response?.data?.remoteSync || {}
    let successText = `生成成功，共生成 ${generatedWorkOrderCount} 张工单`
    if (partialGeneratedPartCount > 0) {
      successText += `，部分齐套零件 ${partialGeneratedPartCount} 个`
    }
    if (skippedPartCount > 0) {
      successText += `，未生成零件 ${skippedPartCount} 个`
    }
    if (remoteSync?.enabled === false && remoteSync?.message) {
      ElMessage.warning(`${successText}；${remoteSync.message}`)
    } else if (remoteSync?.attemptedCount > 0 && remoteSync?.message) {
      if (remoteSync?.success) {
        ElMessage.success(`${successText}；${remoteSync.message}`)
      } else {
        ElMessage.warning(`${successText}；${remoteSync.message}`)
      }
    } else {
      ElMessage.success(successText)
    }
    markViewStateDirty(WORK_ORDER_VIEW_CACHE_KEY)
    await getCandidateList()
    await loadFocusedDetails()
  } finally {
    submitting.value = false
  }
}

function openFocusedMoldDetail() {
  if (focusedMoldIds.value.length !== 1) {
    return
  }
  router.push(`/system/mold-detail/index/${focusedMoldIds.value[0]}`)
}

function openFocusedPartDetail() {
  if (!focusedPartId.value) {
    return
  }
  router.push(`/system/part-detail/index/${focusedPartId.value}`)
}

function goBack() {
  router.push('/production/workOrder')
}

watch(
  () => candidateTreeRoots.value,
  (rows) => {
    syncFocusedRow(rows)
  }
)

watch(
  () => focusedDetailKey.value,
  () => {
    if (skipNextFocusedDetailLoad) {
      skipNextFocusedDetailLoad = false
      return
    }
    loadFocusedDetails()
  }
)

watch(
  () => detailTab.value,
  () => {
    if (!focusedDetailKey.value) {
      return
    }
    loadFocusedDetails()
  }
)

onMounted(async () => {
  const nextQuery = buildRouteCandidateQuery()
  candidateQuery.value = nextQuery
  if (await restoreViewState(nextQuery)) {
    candidateLoading.value = false
    detailLoading.value = false
    if (shouldReloadFocusedDetailsAfterRestore()) {
      skipNextFocusedDetailLoad = false
      await loadFocusedDetails()
    }
    return
  }
  await getCandidateList()
})

onActivated(async () => {
  const nextQuery = buildRouteCandidateQuery()
  if (sameCandidateQuery(nextQuery, candidateQuery.value)) {
    const hasFreshCache = !!loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL })
    if (!hasFreshCache && !candidateLoading.value) {
      await getCandidateList()
    }
    return
  }
  candidateQuery.value = nextQuery
  if (await restoreViewState(nextQuery)) {
    candidateLoading.value = false
    detailLoading.value = false
    if (shouldReloadFocusedDetailsAfterRestore()) {
      skipNextFocusedDetailLoad = false
      await loadFocusedDetails()
    }
    return
  }
  await getCandidateList()
})
</script>

<style scoped>
.work-order-workspace {
  --workspace-radius: 16px;
  --workspace-border: rgba(15, 23, 42, 0.08);
  --workspace-shadow: 0 12px 40px rgba(15, 23, 42, 0.06);
  --workspace-bg: linear-gradient(135deg, rgba(245, 247, 250, 0.9), rgba(236, 242, 255, 0.9));
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  box-sizing: border-box;
  overflow: hidden;
}

.page-header {
  margin-bottom: 12px;
  flex-shrink: 0;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
}

.page-actions {
  display: flex;
  gap: 10px;
}

.workspace-filter-card,
.workspace-panel {
  --el-card-bg-color: #fff;
  border: 1px solid var(--workspace-border);
  border-radius: var(--workspace-radius);
  box-shadow: none !important;
  background-color: #fff !important;
}

.workspace-panel :deep(.el-card) {
  background-color: #fff !important;
}

.workspace-panel :deep(.el-card__header),
.workspace-panel :deep(.el-card__body) {
  background-color: #fff !important;
}

.detail-stat-card__label {
  display: block;
  font-size: 11px;
  color: #7b8794;
  margin-bottom: 6px;
}

.detail-stat-card__value {
  font-size: 20px;
  line-height: 1;
  font-weight: 700;
  color: #102a43;
}

.detail-stat-card__value.is-shortage {
  color: #f56c6c;
}

.detail-stat-card__value.is-available {
  color: #67c23a;
}

.shortage-quantity {
  font-weight: 600;
}

.shortage-quantity--danger {
  color: #f56c6c;
}

.workspace-filter-card {
  margin-bottom: 10px;
  flex-shrink: 0;
}

.workspace-filter-card :deep(.el-card__body) {
  padding: 10px 18px;
}

.workspace-filter-bar {
  display: flex;
  justify-content: flex-start;
  gap: 16px;
  align-items: center;
  flex-wrap: nowrap;
  min-height: 34px;
}

.workspace-filter-form {
  display: flex;
  flex: 1 1 auto;
  flex-wrap: nowrap;
  align-items: center;
  min-width: 0;
  gap: 18px;
}

.workspace-filter-form :deep(.el-form-item) {
  margin-bottom: 0;
  margin-right: 0;
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
}

.workspace-filter-form :deep(.el-form-item__label) {
  font-size: 14px;
  line-height: 32px;
  height: 32px;
  padding-right: 8px;
  font-weight: 600;
  color: #303133;
}

.workspace-filter-form :deep(.el-input__wrapper) {
  min-height: 32px;
  box-sizing: border-box;
}

.workspace-filter-form :deep(.el-input__inner) {
  height: 30px;
  line-height: 30px;
}

.workspace-filter-form :deep(.el-button) {
  font-size: 14px;
  height: 32px;
  padding: 0 13px;
}

.workspace-filter-stats {
  display: flex;
  margin-left: auto;
  gap: 8px;
  flex-shrink: 0;
  flex-wrap: nowrap;
  align-items: center;
}

.filter-stat {
  display: inline-flex;
  align-items: center;
  min-width: auto;
  height: 30px;
  padding: 0 10px;
  border-radius: 10px;
  background: #f8fbff;
  border: 1px solid rgba(59, 130, 246, 0.12);
  box-sizing: border-box;
}

.filter-stat__text {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  white-space: nowrap;
  font-size: 13px;
  line-height: 1.2;
  color: #52606d;
  font-weight: 600;
}

.filter-stat__value {
  font-size: inherit;
  line-height: inherit;
  font-weight: 700;
  color: #102a43;
}

.workspace-main-row {
  display: flex;
  flex: 1;
  min-height: 0;
  align-items: stretch;
  overflow: hidden;
  height: 100%;
}

.workspace-primary-col,
.workspace-side-col {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  height: 100%;
}

.workspace-primary-panel {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  max-height: 100%;
}

.workspace-primary-panel :deep(.el-card__body) {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  overflow: hidden;
}

.workspace-candidate-table-wrap {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  width: 100%;
}

.workspace-primary-panel :deep(.workspace-candidate-table) {
  flex: none;
  min-height: 0;
  height: 100% !important;
  background-color: #fff !important;
}

.workspace-primary-panel :deep(.el-table__inner-wrapper),
.workspace-primary-panel :deep(.el-table__header-wrapper),
.workspace-primary-panel :deep(.el-table__body-wrapper),
.workspace-primary-panel :deep(.el-table__empty-block) {
  background-color: #fff !important;
}

.workspace-primary-panel :deep(.workspace-candidate-table .el-table__header-wrapper th .cell),
.workspace-primary-panel :deep(.workspace-candidate-table .el-table__body-wrapper td .cell) {
  padding-left: 4px;
  padding-right: 4px;
  white-space: nowrap;
}

.workspace-primary-panel :deep(.workspace-candidate-table .el-table__header-wrapper th .cell) {
  font-size: 14px;
  font-weight: 600;
}

.workspace-primary-panel :deep(.workspace-candidate-table .el-table__body-wrapper td .cell) {
  font-size: 14px;
}

.workspace-primary-panel :deep(.workspace-candidate-table .el-tag) {
  font-size: 13px;
}

.workspace-primary-panel :deep(.workspace-candidate-table .candidate-mold-no-column .cell),
.workspace-primary-panel :deep(.workspace-candidate-table .candidate-project-no-column .cell),
.workspace-primary-panel :deep(.workspace-candidate-table .candidate-part-no-column .cell),
.workspace-primary-panel :deep(.workspace-candidate-table .candidate-part-name-column .cell) {
  padding-left: 2px;
  padding-right: 2px;
}

.workspace-primary-panel :deep(.workspace-candidate-table .candidate-generate-status-column .el-tag) {
  font-size: 12px;
}

.workspace-primary-panel :deep(.workspace-candidate-table .candidate-block-reason-column .cell) {
  white-space: normal;
  word-break: break-word;
  line-height: 1.4;
}

.workspace-primary-panel :deep(.workspace-candidate-table .candidate-tree-row .el-table__cell) {
  background: #fff;
}

.workspace-primary-panel :deep(.workspace-candidate-table .candidate-tree-row .cell) {
  min-height: 0;
}

.candidate-tree-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  row-gap: 2px;
  column-gap: 8px;
  min-width: 0;
  width: 100%;
  flex-wrap: wrap;
  box-sizing: border-box;
  padding-left: 24px;
  padding-right: 12px;
}

.candidate-tree-main,
.candidate-tree-count {
  flex-basis: 100%;
  text-align: center;
}

.candidate-tree-main {
  color: var(--el-text-color-primary);
  font-weight: 600;
  line-height: 1.2;
  word-break: break-word;
}

.candidate-tree-count {
  color: #55729a;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.2;
}

.candidate-shared-count {
  color: #55729a;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
}

.candidate-tree-toggle {
  position: absolute;
  left: 4px;
  width: 16px;
  min-width: 16px;
  height: 20px;
  padding: 0;
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
  vertical-align: middle;
}

.candidate-tree-toggle.is-text:not(.is-disabled):focus-visible,
.candidate-tree-toggle:focus,
.candidate-tree-toggle:hover,
.candidate-tree-toggle:active {
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-toggle-spacer {
  position: absolute;
  left: 4px;
  display: inline-block;
  width: 16px;
  height: 20px;
}

.candidate-tree-part-cell {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr) 14px;
  align-items: center;
  justify-items: center;
  column-gap: 0;
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}

.candidate-tree-part-cell.is-sharedFollower {
  color: #4b5563;
}

.candidate-tree-part-toggle {
  width: 14px;
  min-width: 14px;
  height: 20px;
  margin-left: -4px;
  padding: 0;
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-part-toggle.is-text:not(.is-disabled):focus-visible,
.candidate-tree-part-toggle:focus,
.candidate-tree-part-toggle:hover,
.candidate-tree-part-toggle:active {
  border: 0 !important;
  background: transparent !important;
  box-shadow: none !important;
  color: var(--el-text-color-secondary);
}

.candidate-tree-part-spacer {
  display: inline-block;
  width: 14px;
  height: 22px;
}

.candidate-demand-badges {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.demand-type-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 56px;
  height: 24px;
  padding: 0 10px;
  border-radius: 6px;
  border: 1px solid transparent;
  font-size: 12px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
}

.demand-type-badge.is-standard {
  color: #4f87ff;
  background: #edf4ff;
  border-color: #d9e7ff;
}

.demand-type-badge.is-exclusive {
  color: #79b64a;
  background: #eff8ea;
  border-color: #daeecb;
}

.demand-type-badge.is-shared {
  color: #d9822b;
  background: #fff3e6;
  border-color: #f3d2ad;
}

.workspace-side-col {
  gap: 12px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

.panel-title {
  font-size: 16px;
  font-weight: 700;
  color: #102a43;
}

.panel-subtitle {
  margin-top: 4px;
  font-size: 11px;
  color: #7b8794;
}

.panel-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.focus-panel {
  flex: 0 0 auto;
  margin-bottom: 0;
  overflow: hidden;
}

.focus-panel :deep(.focus-descriptions .el-descriptions__cell) {
  padding: 8px 10px;
  font-size: 13px;
}

.focus-panel :deep(.focus-descriptions .el-descriptions__label) {
  font-weight: 600;
  background-color: #fff !important;
}

.focus-panel :deep(.focus-descriptions .el-descriptions__content) {
  background-color: #fff !important;
}

.focus-panel :deep(.focus-descriptions .el-descriptions__table) {
  background-color: #fff !important;
}

.focus-panel :deep(.focus-descriptions .el-descriptions__body),
.focus-panel :deep(.focus-descriptions .el-descriptions__table tr),
.focus-panel :deep(.focus-descriptions .el-descriptions__table td),
.focus-panel :deep(.focus-descriptions .el-descriptions__table th),
.focus-panel :deep(.focus-descriptions .el-descriptions__cell.is-bordered-label) {
  background-color: #fff !important;
}

.detail-panel {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.detail-panel :deep(.el-card__body) {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow: auto;
  background-color: #fff !important;
}

.detail-stat-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 12px;
}

.detail-stat-card {
  padding: 10px 12px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid rgba(59, 130, 246, 0.12);
  position: relative;
}

.detail-stat-card::before,
.detail-stat-card::after {
  display: none !important;
  content: none !important;
}

.detail-stat-card__main {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.detail-stat-card__foot {
  margin-left: auto;
  font-size: 11px;
  color: #7b8794;
  line-height: 1.35;
  text-align: right;
}

.detail-tabs :deep(.el-tabs__header) {
  margin-bottom: 6px;
}

.detail-tabs :deep(.el-tabs__content) {
  padding-top: 0;
}

@media (max-width: 1200px) {
  .work-order-workspace {
    height: auto;
    overflow: visible;
  }

  .workspace-main-row {
    flex: none;
    overflow: visible;
  }

  .workspace-filter-bar {
    flex-direction: column;
    align-items: flex-start;
    flex-wrap: wrap;
  }

  .workspace-filter-form {
    flex-wrap: wrap;
    gap: 10px 14px;
  }

  .workspace-filter-stats {
    margin-left: 0;
    width: 100%;
    flex-wrap: wrap;
  }
}

@media (max-width: 768px) {
  .page-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .workspace-filter-stats,
  .detail-stat-grid {
    grid-template-columns: 1fr;
  }

  .workspace-filter-stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .filter-stat {
    justify-content: center;
  }

  .detail-stat-card__main {
    flex-wrap: wrap;
  }

  .detail-stat-card__foot {
    margin-left: 0;
    text-align: left;
  }
}
</style>

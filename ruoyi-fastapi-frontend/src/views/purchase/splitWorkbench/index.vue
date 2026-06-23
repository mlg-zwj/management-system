<template>
  <div class="purchase-workbench-page">
    <section class="list-card">
      <div class="list-card__header">
        <div>
          <div class="list-card__title">拆单分组列表</div>
          <div class="list-card__desc">一行一个申请单元，先看全局，再进入拆单分组工作区。</div>
        </div>
      </div>

      <el-table v-loading="rowsLoading" :data="splitRows" row-key="requestId" class="split-table">
        <el-table-column prop="moldNo" label="模具号" min-width="120" />
        <el-table-column prop="requestNo" label="申请单号" min-width="160" />
        <el-table-column label="交货送达日期" min-width="160">
          <template #default="{ row }">{{ parseTime(row.expectedDate, "{y}-{m}-{d}") || "-" }}</template>
        </el-table-column>
        <el-table-column prop="quantity" label="请购数量" min-width="100" />
        <el-table-column prop="pendingDetailCount" label="待拆明细数" min-width="110" />
        <el-table-column prop="priceSummary" label="价格状态" min-width="120">
          <template #default="{ row }">
            <el-tag v-if="row.priceSummary" :type="priceStatusTagType(row.actionType)">{{ row.priceSummary }}</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="processSummary" label="处理方式" min-width="130" />
        <el-table-column prop="splitStatusLabel" label="拆单状态" min-width="100">
          <template #default="{ row }">
            <el-tag :type="splitStatusTagType(row.actionType)">{{ row.splitStatusLabel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="250">
          <template #default="{ row }">
            <el-button link type="primary" @click="openSplitDrawer(row)">{{ row.actionLabel || "拆单处理" }}</el-button>
            <el-button link type="primary" @click="openRequestDetail(row)">查看详情</el-button>
            <el-button link type="primary" @click="openGeneratedOrders(row)">查看已生成订单</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!rowsLoading && !splitRows.length" description="当前没有待拆单申请" :image-size="88" />
    </section>

    <el-drawer
      v-model="splitDrawerOpen"
      :title="drawerTitle"
      size="74%"
      destroy-on-close
      class="split-drawer"
      @closed="resetDrawerState"
    >
      <div v-loading="drawerLoading" class="split-drawer__body">
        <template v-if="drawerData">
          <section class="split-drawer__summary">
            <div class="summary-item">
              <span class="summary-item__label">申请单号</span>
              <span class="summary-item__value">{{ drawerData.requestNo || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">待拆明细</span>
              <span class="summary-item__value">{{ drawerData.pendingDetails.length }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">当前分组</span>
              <span class="summary-item__value">{{ derivedGroups.length }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">已调整明细</span>
              <span class="summary-item__value">{{ stagedAssignmentCount }}</span>
            </div>
          </section>

          <section class="split-layout">
            <div class="pane pane--left">
              <div class="pane__header">
                <div>
                  <div class="pane__title">待拆明细</div>
                  <div class="pane__desc">先勾选明细，再选择中栏目标分组。</div>
                </div>
                <el-input v-model="detailKeyword" clearable placeholder="筛选物料/模具" class="pane__search" />
              </div>

              <div class="pane__toolbar">
                <el-button type="primary" plain :disabled="!selectedDetailIds.length || !activeGroupKey" @click="moveSelectedDetailsToActiveGroup">
                  移入当前分组
                </el-button>
                <span class="pane__hint">已选 {{ selectedDetailIds.length }} 条</span>
              </div>

              <el-table
                ref="detailTableRef"
                :data="filteredPendingDetails"
                row-key="requestDetailId"
                height="560"
                @selection-change="handleDetailSelectionChange"
              >
                <el-table-column type="selection" width="44" />
                <el-table-column label="物料" min-width="180" show-overflow-tooltip>
                  <template #default="{ row }">
                    <div class="detail-primary">{{ row.materialName || "-" }}</div>
                    <div class="detail-secondary">{{ row.materialNo || "-" }}</div>
                  </template>
                </el-table-column>
                <el-table-column prop="moldNo" label="模具" min-width="100" />
                <el-table-column label="图纸" min-width="120">
                  <template #default="{ row }">
                    <el-tag :type="drawingStatusTagType(row.drawingStatus)" size="small">{{ row.drawingStatusLabel || "-" }}</el-tag>
                    <el-button v-if="row.drawingPreviewUrl" link type="primary" icon="View" @click.stop="openDrawingPreview(row)">预览</el-button>
                  </template>
                </el-table-column>
                <el-table-column prop="remainingQuantity" label="剩余数量" min-width="90" />
                <el-table-column label="当前分组" min-width="120">
                  <template #default="{ row }">{{ getGroupLabelForDetail(row.requestDetailId) }}</template>
                </el-table-column>
              </el-table>
            </div>

            <div class="pane pane--middle">
              <div class="pane__header">
                <div>
                  <div class="pane__title">分组结果</div>
                  <div class="pane__desc">点击某组后，右栏会显示该组的子订单预览。</div>
                </div>
              </div>

              <div class="group-list">
                <button
                  v-for="group in derivedGroups"
                  :key="group.groupKey"
                  type="button"
                  class="group-card"
                  :class="{ 'group-card--active': group.groupKey === activeGroupKey }"
                  @click="activeGroupKey = group.groupKey"
                >
                  <div class="group-card__top">
                    <span class="group-card__supplier">{{ formatGroupTypeLabel(group) }}</span>
                    <span class="group-card__count">{{ group.detailIds.length }} 条</span>
                  </div>
                  <div v-if="group.priceStatusLabel || group.processTypeLabel" class="group-card__tags">
                    <el-tag v-if="group.priceStatusLabel" size="small" :type="group.processType === 'direct_order' ? 'success' : 'warning'">
                      {{ group.priceStatusLabel }}
                    </el-tag>
                    <el-tag v-if="group.processTypeLabel" size="small" effect="plain">
                      {{ group.processTypeLabel }}
                    </el-tag>
                  </div>
                  <div class="group-card__meta">模具：{{ group.moldNo || "-" }}</div>
                  <div class="group-card__meta">收货点：{{ group.receiveSiteName || "未选择" }}</div>
                  <div class="group-card__meta">数量：{{ group.totalQuantity }}</div>
                  <div class="group-card__meta">候选供应商：{{ formatCandidateSupplierSummary(group) }}</div>
                </button>
              </div>
            </div>

            <div class="pane pane--right">
              <div class="pane__header">
                <div>
                  <div class="pane__title">子订单预览</div>
                  <div class="pane__desc">拆单阶段确认分组和收货点；推荐供应商和金额在采购决策环节计算。</div>
                </div>
              </div>

              <template v-if="activeGroup">
                <div class="preview-card">
                  <div class="preview-card__row"><span>分组类型</span><strong>{{ formatGroupTypeLabel(activeGroup) }}</strong></div>
                  <div class="preview-card__row"><span>价格状态</span><strong>{{ activeGroup.priceStatusLabel || "-" }}</strong></div>
                  <div class="preview-card__row"><span>处理方式</span><strong>{{ activeGroup.processTypeLabel || "-" }}</strong></div>
                  <div class="preview-card__row"><span>模具</span><strong>{{ activeGroup.moldNo || "-" }}</strong></div>
<div class="preview-card__row"><span>收货方式</span><strong>{{ receiveModeDisplayLabel(activeGroup.receiveMode) }}</strong></div>
                  <div class="preview-card__row"><span>收货点</span><strong>{{ activeGroup.receiveSiteName || "-" }}</strong></div>
                  <div class="preview-card__row"><span>候选供应商</span><strong>{{ formatCandidateSupplierSummary(activeGroup) }}</strong></div>
                  <div class="preview-card__row"><span>明细数</span><strong>{{ activeGroup.detailIds.length }}</strong></div>
                  <div class="preview-card__row"><span>总数量</span><strong>{{ activeGroup.totalQuantity }}</strong></div>
                </div>

                <div class="preview-list">
                  <div class="preview-list__title">系统候选供应商</div>
                  <div v-if="activeGroup.candidateSuppliers.length" class="candidate-list">
                    <div
                      v-for="supplier in activeGroup.candidateSuppliers"
                      :key="candidateSupplierKey(supplier)"
                      class="candidate-list__item"
                    >
                      <div class="candidate-list__name">{{ supplier.supplierName || "-" }}</div>
                      <div class="candidate-list__meta">
                        排序 {{ supplier.rankNo || "-" }}
                        <span v-if="supplier.supplierPriorityNo"> / 供应商优先 {{ supplier.supplierPriorityNo }}</span>
                        <span v-if="supplier.sourceType"> / {{ candidateSourceLabel(supplier.sourceType) }}</span>
                      </div>
                      <div v-if="supplier.matchReason" class="candidate-list__reason">{{ supplier.matchReason }}</div>
                    </div>
                  </div>
                  <div v-else class="preview-list__empty">当前分组暂无系统候选供应商</div>
                </div>

                <div class="preview-list">
                  <div class="preview-list__title">收货点选择</div>
                  <el-select
                    v-model="activeGroupReceiveSiteId"
                    placeholder="请选择收货点"
                    style="width: 100%;"
                    clearable
                    @change="handleActiveGroupReceiveSiteChange"
                  >
                    <el-option
                      v-for="site in receiveSiteOptions"
                      :key="site.id"
                      :label="`${site.siteName} (${site.siteTypeLabel})`"
                      :value="site.id"
                    />
                  </el-select>
                </div>

                <div class="preview-list">
                  <div class="preview-list__title">组内明细</div>
                  <div v-for="detail in activeGroup.details" :key="detail.requestDetailId" class="preview-list__item">
                    <div class="detail-primary">{{ detail.materialName || "-" }}</div>
                    <div class="detail-secondary">
                      {{ detail.materialNo || "-" }} / 剩余 {{ formatNumber(detail.remainingQuantity) }} / 重量 {{ formatNumber(detail.weight) }}
                    </div>
                    <div class="detail-secondary">
                      图纸：<el-tag :type="drawingStatusTagType(detail.drawingStatus)" size="small">{{ detail.drawingStatusLabel || "-" }}</el-tag>
                      <span v-if="detail.drawingSource"> / {{ detail.drawingSource }}</span>
                      <el-button v-if="detail.drawingPreviewUrl" link type="primary" icon="View" @click.stop="openDrawingPreview(detail)">预览</el-button>
                    </div>
                  </div>
                </div>

                <div class="preview-actions">
                  <el-button type="primary" :loading="confirming" :disabled="!activeGroup.detailIds.length" @click="confirmSplitAndCreateOrders">
                    {{ confirmButtonLabel }}
                  </el-button>
                </div>
              </template>

              <el-empty v-else description="请选择一个分组查看预览" :image-size="80" />
            </div>
          </section>
        </template>
      </div>
    </el-drawer>
    <PurchaseDrawingPreviewDialog v-model="drawingPreviewOpen" :drawing="drawingPreviewRow || {}" />
  </div>
</template>

<script setup name="PurchaseSplitWorkbench">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { labelProcurementCategory } from "@/utils/procurementMeta";
import { listReceiveSite } from "@/api/purchase/receiveSite";
import PurchaseDrawingPreviewDialog from "../components/PurchaseDrawingPreviewDialog.vue";
import {
  confirmPurchaseWorkbenchSplit,
  getPurchaseWorkbenchSplitDetail,
  listPurchaseWorkbenchSplitRows,
} from "@/api/purchase/workbench";

const route = useRoute();
const router = useRouter();

const loading = ref(false);
const rowsLoading = ref(false);
const drawerLoading = ref(false);
const confirming = ref(false);
const splitDrawerOpen = ref(false);
const detailKeyword = ref("");
const detailTableRef = ref();
const receiveSiteOptions = ref([]);

const splitRows = ref([]);
const drawerData = ref(null);
const activeRow = ref(null);
const activeGroupKey = ref("");
const selectedDetailIds = ref([]);
const stagedAssignments = ref({});
const initialGroupMap = ref({});
const drawingPreviewOpen = ref(false);
const drawingPreviewRow = ref(null);

function normalizeSplitRow(item = {}) {
  return {
    requestId: Number(item.requestId ?? item.request_id ?? 0),
    requestNo: item.requestNo ?? item.request_no ?? "",
    moldNo: item.moldNo ?? item.mold_no ?? "",
    expectedDate: item.expectedDate ?? item.expected_date,
    quantity: Number(item.quantity || 0),
    pendingDetailCount: Number(item.pendingDetailCount ?? item.pending_detail_count ?? 0),
    splitStatusLabel: item.splitStatusLabel ?? item.split_status_label ?? "待拆单",
    priceSummary: item.priceSummary ?? item.price_summary ?? "",
    processSummary: item.processSummary ?? item.process_summary ?? "",
    actionType: item.actionType ?? item.action_type ?? "split",
    actionLabel: item.actionLabel ?? item.action_label ?? "拆单处理",
  };
}

function normalizePendingDetail(item = {}) {
  return {
    requestDetailId: Number(item.requestDetailId ?? item.request_detail_id ?? 0),
    requestId: Number(item.requestId ?? item.request_id ?? 0),
    requestNo: item.requestNo ?? item.request_no ?? "",
    materialNo: item.materialNo ?? item.material_no ?? "",
    materialName: item.materialName ?? item.material_name ?? "",
    specification: item.specification ?? "",
    moldId: item.moldId ?? item.mold_id,
    moldNo: item.moldNo ?? item.mold_no ?? "",
    bizType: item.bizType ?? item.biz_type ?? "",
    priceStatus: item.priceStatus ?? item.price_status ?? "",
    priceStatusLabel: item.priceStatusLabel ?? item.price_status_label ?? "",
    processType: item.processType ?? item.process_type ?? "",
    processTypeLabel: item.processTypeLabel ?? item.process_type_label ?? "",
    quantity: Number(item.quantity || 0),
    orderedQuantity: Number(item.orderedQuantity ?? item.ordered_quantity ?? 0),
    remainingQuantity: Number(item.remainingQuantity ?? item.remaining_quantity ?? 0),
    weight: Number(item.weight ?? 0),
    drawingStatus: item.drawingStatus ?? item.drawing_status ?? "",
    drawingStatusLabel: item.drawingStatusLabel ?? item.drawing_status_label ?? "",
    drawingSource: item.drawingSource ?? item.drawing_source ?? "",
    drawingPreviewUrl: item.drawingPreviewUrl ?? item.drawing_preview_url ?? "",
    drawingDownloadUrl: item.drawingDownloadUrl ?? item.drawing_download_url ?? "",
    drawingFileName: item.drawingFileName ?? item.drawing_file_name ?? "",
  };
}

function normalizeGroup(item = {}) {
  const moldId = item.moldId ?? item.mold_id;
  const receiveSiteId = item.receiveSiteId ?? item.receive_site_id;
  const candidateSuppliers = item.candidateSuppliers ?? item.candidate_suppliers ?? [];
  return {
    groupKey: item.groupKey ?? item.group_key ?? "",
    moldId: moldId === undefined || moldId === null || moldId === "" ? null : Number(moldId),
    moldNo: item.moldNo ?? item.mold_no ?? "",
    bizType: item.bizType ?? item.biz_type ?? "",
    categoryName: item.categoryName ?? item.category_name ?? "",
    splitStatus: item.splitStatus ?? item.split_status ?? "",
    splitStatusLabel: item.splitStatusLabel ?? item.split_status_label ?? "",
    groupStatus: item.groupStatus ?? item.group_status ?? "",
    priceStatus: item.priceStatus ?? item.price_status ?? "",
    priceStatusLabel: item.priceStatusLabel ?? item.price_status_label ?? "",
    processType: item.processType ?? item.process_type ?? "",
    processTypeLabel: item.processTypeLabel ?? item.process_type_label ?? "",
    actionType: item.actionType ?? item.action_type ?? "",
    actionLabel: item.actionLabel ?? item.action_label ?? "",
    receiveMode: item.receiveMode ?? item.receive_mode ?? "company_warehouse",
    receiveSiteId: receiveSiteId === undefined || receiveSiteId === null || receiveSiteId === "" ? null : Number(receiveSiteId),
    receiveSiteName: item.receiveSiteName ?? item.receive_site_name ?? "",
    receiveSiteType: item.receiveSiteType ?? item.receive_site_type ?? "",
    receiveAddressSnapshot: item.receiveAddressSnapshot ?? item.receive_address_snapshot ?? "",
    candidateSupplierSummary: item.candidateSupplierSummary ?? item.candidate_supplier_summary ?? "",
    candidateSuppliers: Array.isArray(candidateSuppliers)
      ? candidateSuppliers.map(source => normalizeCandidateSupplier(source))
      : [],
    detailCount: Number(item.detailCount ?? item.detail_count ?? 0),
    totalQuantity: Number(item.totalQuantity ?? item.total_quantity ?? 0),
    detailIds: (item.detailIds ?? item.detail_ids ?? []).map(value => Number(value)),
  };
}

function normalizeCandidateSupplier(item = {}) {
  const supplierId = item.supplierId ?? item.supplier_id ?? item.partnerId ?? item.partner_id;
  const supplierPriorityNo = item.supplierPriorityNo ?? item.supplier_priority_no;
  return {
    supplierId: supplierId === undefined || supplierId === null || supplierId === "" ? null : Number(supplierId),
    supplierName: item.supplierName ?? item.supplier_name ?? item.partnerName ?? item.partner_name ?? "",
    rankNo: Number(item.rankNo ?? item.rank_no ?? item.priority ?? 0),
    sourceType: item.sourceType ?? item.source_type ?? "",
    matchRuleId: item.matchRuleId ?? item.match_rule_id ?? null,
    matchReason: item.matchReason ?? item.match_reason ?? "",
    supplierPriorityNo:
      supplierPriorityNo === undefined || supplierPriorityNo === null || supplierPriorityNo === ""
        ? null
        : Number(supplierPriorityNo),
    rankingReason: item.rankingReason ?? item.ranking_reason ?? "",
  };
}

function normalizeDrawerData(source = {}) {
  return {
    requestId: Number(source.requestId ?? source.request_id ?? 0),
    requestNo: source.requestNo ?? source.request_no ?? "",
    pendingDetails: (source.pendingDetails ?? source.pending_details ?? []).map(item => normalizePendingDetail(item)),
    groups: (source.groups || []).map(item => normalizeGroup(item)),
  };
}

const drawerTitle = computed(() =>
  activeRow.value?.requestNo ? `拆单处理 · ${activeRow.value.requestNo}` : "拆单处理"
);

const stagedAssignmentCount = computed(() => Object.keys(stagedAssignments.value).length);

const filteredPendingDetails = computed(() => {
  const keyword = detailKeyword.value.trim().toLowerCase();
  const list = drawerData.value?.pendingDetails || [];
  if (!keyword) {
    return list;
  }
  return list.filter(item =>
    [item.materialName, item.materialNo, item.moldNo]
      .filter(Boolean)
      .some(text => String(text).toLowerCase().includes(keyword))
  );
});

const derivedGroups = computed(() => {
  const baseGroups = (drawerData.value?.groups || []).map(group => ({
    ...group,
    detailIds: [],
    details: [],
    totalQuantity: 0,
  }));
  const groupMap = new Map(baseGroups.map(group => [group.groupKey, group]));
  const details = drawerData.value?.pendingDetails || [];
  details.forEach(detail => {
    const initialGroupKey = initialGroupMap.value[detail.requestDetailId];
    const effectiveGroupKey = stagedAssignments.value[detail.requestDetailId] || initialGroupKey;
    const group = groupMap.get(effectiveGroupKey);
    if (!group) {
      return;
    }
    group.detailIds.push(detail.requestDetailId);
    group.details.push(detail);
    group.totalQuantity = Number((group.totalQuantity + Number(detail.remainingQuantity || 0)).toFixed(3));
  });
  return baseGroups;
});

const activeGroup = computed(() => derivedGroups.value.find(item => item.groupKey === activeGroupKey.value) || null);

const confirmButtonLabel = computed(() => {
  if (activeGroup.value?.processType === "direct_order") {
    return "确认下单分组";
  }
  if (activeGroup.value?.processType === "inquiry_required") {
    return "确认询价分组";
  }
  return "确认拆单";
});

const activeGroupReceiveSiteId = computed({
  get() {
    return activeGroup.value?.receiveSiteId ?? null;
  },
  set(value) {
    applyReceiveSiteToActiveGroup(value);
  }
});

function formatNumber(value) {
  const number = Number(value || 0);
  return Number.isInteger(number) ? String(number) : number.toFixed(3).replace(/\.?0+$/, "");
}

function priceStatusTagType(actionType) {
  if (actionType === "order") {
    return "success";
  }
  if (actionType === "inquiry") {
    return "warning";
  }
  return "info";
}

function splitStatusTagType(actionType) {
  if (actionType === "order") {
    return "success";
  }
  if (actionType === "inquiry") {
    return "warning";
  }
  return "warning";
}

function receiveModeLabel(receiveMode) {
  if (receiveMode === "direct_to_outsource") {
    return "鐩撮€佸澶?";
  }
  if (receiveMode === "company_warehouse") {
    return "鏈叕鍙镐粨搴?";
  }
  return "鏈煡";
}

function receiveModeDisplayLabel(receiveMode) {
  if (receiveMode === "direct_to_outsource") {
    return "直送委外加工商";
  }
  if (receiveMode === "company_warehouse") {
    return "本公司仓库";
  }
  return "待确认";
}

function normalizeReceiveSite(item = {}) {
  const siteType = item.siteType ?? item.site_type ?? "";
  return {
    id: Number(item.id || 0),
    siteCode: item.siteCode ?? item.site_code ?? "",
    siteName: item.siteName ?? item.site_name ?? "",
    siteType,
    siteTypeLabel: siteType === "outsource" ? "委外点" : siteType === "factory" ? "本厂" : siteType || "-",
    address: item.address ?? "",
  };
}

function formatGroupTypeLabel(group = {}) {
  return group.categoryName || labelProcurementCategory(group.bizType) || "未分类";
}

function formatCandidateSupplierSummary(group = {}) {
  if (group.candidateSupplierSummary) {
    return group.candidateSupplierSummary;
  }
  const names = (group.candidateSuppliers || [])
    .map(item => item.supplierName)
    .filter(Boolean)
    .slice(0, 3);
  return names.length ? names.join("、") : "-";
}

function drawingStatusTagType(status) {
  if (status === "has_drawing") return "success";
  if (status === "no_drawing") return "info";
  return "warning";
}

function openDrawingPreview(row = {}) {
  if (!row.drawingPreviewUrl) {
    ElMessage.warning("当前明细没有可预览的图纸地址");
    return;
  }
  drawingPreviewRow.value = row;
  drawingPreviewOpen.value = true;
}

function candidateSourceLabel(sourceType) {
  if (sourceType === "category_config") {
    return "分类配置";
  }
  if (sourceType === "supplier_master") {
    return "供应商主数据";
  }
  return sourceType || "-";
}

function candidateSupplierKey(supplier = {}) {
  return `${supplier.supplierId || supplier.supplierName || "supplier"}-${supplier.rankNo || 0}`;
}

function findFirstGroupMissingReceiveSite(groups = []) {
  return groups.find(group => group.detailIds.length > 0 && !group.receiveSiteId) || null;
}

function findDefaultReceiveSite() {
  const activeSites = receiveSiteOptions.value.filter(site => site.id);
  return (
    activeSites.find(site => site.siteCode === "FACTORY-DEFAULT") ||
    activeSites.find(site => site.siteType === "factory" && site.siteName === "青岛") ||
    activeSites.find(site => site.siteType === "factory" && site.siteName.includes("青岛")) ||
    null
  );
}

function applyDefaultReceiveSiteToMissingGroups() {
  const defaultSite = findDefaultReceiveSite();
  if (!defaultSite || !drawerData.value?.groups?.length) {
    return;
  }
  drawerData.value.groups.forEach(group => {
    if (!group.receiveSiteId) {
      applyReceiveSiteToGroup(group, defaultSite.id);
    }
  });
}

function getGroupLabelForDetail(requestDetailId) {
  const group = derivedGroups.value.find(item => item.detailIds.includes(requestDetailId));
  if (!group) {
    return "-";
  }
  return `${formatGroupTypeLabel(group)} / ${group.moldNo || "-"}`;
}

function applyReceiveSiteToGroup(group, receiveSiteId) {
  const matched = receiveSiteOptions.value.find(item => item.id === receiveSiteId);
  group.receiveSiteId = receiveSiteId ?? null;
  group.receiveSiteName = matched?.siteName || "";
  group.receiveSiteType = matched?.siteType || "";
  group.receiveAddressSnapshot = matched?.address || "";
}

function applyReceiveSiteToActiveGroup(receiveSiteId) {
  if (!activeGroup.value || !drawerData.value?.groups) {
    return;
  }
  const targetGroup = drawerData.value.groups.find(group => group.groupKey === activeGroup.value.groupKey);
  if (!targetGroup) {
    return;
  }
  applyReceiveSiteToGroup(targetGroup, receiveSiteId);
}

function handleActiveGroupReceiveSiteChange(value) {
  applyReceiveSiteToActiveGroup(value);
}

function handleDetailSelectionChange(rows) {
  selectedDetailIds.value = rows.map(item => item.requestDetailId);
}

function resetDrawerState() {
  drawerData.value = null;
  activeRow.value = null;
  activeGroupKey.value = "";
  selectedDetailIds.value = [];
  stagedAssignments.value = {};
  initialGroupMap.value = {};
  detailKeyword.value = "";
}

function buildInitialGroupMap(groups) {
  const map = {};
  groups.forEach(group => {
    group.detailIds.forEach(detailId => {
      map[detailId] = group.groupKey;
    });
  });
  return map;
}

function moveSelectedDetailsToActiveGroup() {
  if (!activeGroupKey.value || !selectedDetailIds.value.length) {
    return;
  }
  const nextAssignments = { ...stagedAssignments.value };
  selectedDetailIds.value.forEach(detailId => {
    const initialGroupKey = initialGroupMap.value[detailId];
    if (initialGroupKey === activeGroupKey.value) {
      delete nextAssignments[detailId];
    } else {
      nextAssignments[detailId] = activeGroupKey.value;
    }
  });
  stagedAssignments.value = nextAssignments;
  selectedDetailIds.value = [];
  detailTableRef.value?.clearSelection();
}

async function loadSplitRows() {
  rowsLoading.value = true;
  try {
    const response = await listPurchaseWorkbenchSplitRows();
    splitRows.value = (response.data || response || []).map(item => normalizeSplitRow(item));
  } finally {
    rowsLoading.value = false;
  }
}

async function loadReceiveSites() {
  const response = await listReceiveSite({ pageNum: 1, pageSize: 200, status: "active" });
  const rows = response?.rows || response?.data?.rows || response?.data || response || [];
  receiveSiteOptions.value = (rows || []).map(item => normalizeReceiveSite(item));
}

async function loadPage() {
  loading.value = true;
  try {
    await Promise.all([loadSplitRows(), loadReceiveSites()]);
  } catch (error) {
    ElMessage.error(error?.message || "加载采购工作台失败");
  } finally {
    loading.value = false;
  }
}

async function openSplitDrawer(row) {
  activeRow.value = row;
  splitDrawerOpen.value = true;
  drawerLoading.value = true;
  try {
    const response = await getPurchaseWorkbenchSplitDetail(row.requestId);
    drawerData.value = normalizeDrawerData(response.data || response || {});
    applyDefaultReceiveSiteToMissingGroups();
    initialGroupMap.value = buildInitialGroupMap(drawerData.value.groups);
    stagedAssignments.value = {};
    activeGroupKey.value = drawerData.value.groups[0]?.groupKey || "";
  } catch (error) {
    splitDrawerOpen.value = false;
    ElMessage.error(error?.message || "加载拆单工作区失败");
  } finally {
    drawerLoading.value = false;
  }
}

function openRequestDetail(row) {
  router.push({
    path: "/purchase/request",
    query: { requestId: String(row.requestId), focus: "split" },
  });
}

function openGeneratedOrders(row) {
  router.push({
    path: "/purchase/order",
    query: { requestId: String(row.requestId) },
  });
}

async function confirmSplitAndCreateOrders() {
  if (!drawerData.value) {
    return;
  }
  const missingGroup = findFirstGroupMissingReceiveSite(derivedGroups.value);
  if (missingGroup) {
    activeGroupKey.value = missingGroup.groupKey;
    ElMessage.warning("请先为所有拆单分组选择收货点");
    return;
  }
  const groupsForDecision = derivedGroups.value.filter(group => group.detailIds.length > 0);
  try {
    await ElMessageBox.confirm(
      `确认后会先为 ${drawerData.value.requestNo || "当前申请"} 保存拆单组，并进入采购决策页，是否继续？`,
      "确认拆单",
      { type: "warning", confirmButtonText: "进入决策", cancelButtonText: "取消" }
    );
  } catch {
    return;
  }

  confirming.value = true;
  try {
    const payload = {
      requestId: drawerData.value.requestId,
      assignments: groupsForDecision.flatMap(group =>
        group.detailIds.map(requestDetailId => ({
          requestDetailId: Number(requestDetailId),
          targetGroupKey: group.groupKey,
          receiveSiteId: group.receiveSiteId,
          receiveSiteName: group.receiveSiteName,
          receiveSiteType: group.receiveSiteType,
          receiveAddressSnapshot: group.receiveAddressSnapshot,
        }))
      ),
    };
    const response = await confirmPurchaseWorkbenchSplit(payload);
    ElMessage.success(response?.msg || "拆单已提交");
    splitDrawerOpen.value = false;
    await loadPage();
  } catch (error) {
    ElMessage.error(error?.message || "提交拆单结果失败");
  } finally {
    confirming.value = false;
  }
}

onMounted(async () => {
  await loadPage();
  const requestId = Number(route.query.requestId);
  if (!requestId) {
    return;
  }
  const matched = splitRows.value.find(item => Number(item.requestId) === requestId);
  if (matched) {
    await openSplitDrawer(matched);
  }
  const nextQuery = { ...route.query };
  delete nextQuery.requestId;
  await router.replace({
    path: route.path,
    query: nextQuery,
  });
});
</script>

<style scoped>
.purchase-workbench-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.list-card {
  padding: 20px;
  border-radius: 18px;
  border: 1px solid #e4e8f1;
  background: #fff;
}

.list-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.list-card__title {
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.list-card__desc {
  margin-top: 6px;
  color: #6b7280;
}

.split-table :deep(.el-table__cell) {
  padding-top: 10px;
  padding-bottom: 10px;
}

.split-drawer__body {
  min-height: 100%;
}

.split-drawer__summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.summary-item {
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid #e3e8f1;
  background: #f8fafc;
}

.summary-item__label {
  display: block;
  font-size: 12px;
  color: #6b7280;
}

.summary-item__value {
  display: block;
  margin-top: 8px;
  font-size: 18px;
  font-weight: 700;
  color: #111827;
}

.split-layout {
  display: grid;
  grid-template-columns: 1.35fr 0.95fr 1fr;
  gap: 16px;
  min-height: 620px;
}

.pane {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 16px;
  border-radius: 16px;
  border: 1px solid #e3e8f1;
  background: #fff;
}

.pane__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.pane__title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.pane__desc {
  margin-top: 6px;
  color: #6b7280;
  line-height: 1.5;
}

.pane__search {
  width: 200px;
}

.pane__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 14px 0;
}

.pane__hint {
  color: #6b7280;
  font-size: 13px;
}

.group-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 14px;
}

.group-card {
  width: 100%;
  padding: 14px;
  border-radius: 14px;
  border: 1px solid #dbe3f1;
  background: #f8fafc;
  text-align: left;
  cursor: pointer;
  transition: all 0.2s ease;
}

.group-card:hover,
.group-card--active {
  border-color: #3b82f6;
  background: #eff6ff;
  box-shadow: 0 0 0 1px rgba(59, 130, 246, 0.14);
}

.group-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.group-card__supplier {
  font-weight: 700;
  color: #111827;
}

.group-card__count,
.group-card__meta {
  color: #4b5563;
  font-size: 13px;
}

.group-card__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.group-card__meta {
  margin-top: 8px;
}

.preview-card {
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid #dbe3f1;
  background: #f8fafc;
}

.preview-card__row {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 0;
  color: #4b5563;
}

.preview-card__row strong {
  color: #111827;
}

.preview-list {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 14px;
  border: 1px solid #e3e8f1;
  background: #fff;
}

.preview-list__title {
  margin-bottom: 10px;
  font-size: 14px;
  font-weight: 700;
  color: #111827;
}

.preview-list__item + .preview-list__item {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #eef2f7;
}

.preview-list__empty {
  color: #6b7280;
  font-size: 13px;
}

.candidate-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.candidate-list__item {
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #e3e8f1;
  background: #f8fafc;
}

.candidate-list__name {
  color: #111827;
  font-weight: 600;
}

.candidate-list__meta,
.candidate-list__reason {
  margin-top: 4px;
  color: #6b7280;
  font-size: 12px;
  line-height: 1.5;
}

.preview-actions {
  margin-top: 16px;
}

.detail-primary {
  color: #111827;
  font-weight: 600;
}

.detail-secondary {
  margin-top: 4px;
  color: #6b7280;
  font-size: 12px;
}

@media (max-width: 1400px) {
  .split-layout {
    grid-template-columns: 1fr;
  }

  .split-drawer__summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .list-card,
  .pane {
    padding: 16px;
  }

  .split-drawer__summary {
    grid-template-columns: 1fr;
  }

  .pane__header {
    flex-direction: column;
  }

  .pane__search {
    width: 100%;
  }
}
</style>

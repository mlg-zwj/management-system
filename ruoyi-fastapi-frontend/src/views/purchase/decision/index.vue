<template>
  <div class="purchase-decision-page">
    <section class="search-panel">
      <el-form :model="queryParams" :inline="true">
        <el-form-item label="模具号">
          <el-input
            v-model="queryParams.moldNo"
            placeholder="请输入模具号"
            clearable
            style="width: 220px"
            @keyup.enter="handleQuery"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
    </section>

    <section class="list-card">
      <div class="list-card__header">
        <div>
          <div class="list-card__title">待决策拆单组</div>
          <div class="list-card__desc">一行一个拆单组，先看决策状态，再进入抽屉完成交期与定价确认。</div>
        </div>
      </div>

      <el-table v-loading="loading" :data="rows" row-key="groupId" class="decision-table">
        <el-table-column prop="groupNo" label="拆单组号" min-width="170" />
        <el-table-column prop="requestNo" label="来源申请单号" min-width="160" />
        <el-table-column prop="moldNo" label="模具号" min-width="120" />
        <el-table-column prop="supplierName" label="最终供应商" min-width="180" show-overflow-tooltip />
        <el-table-column label="交付时间" min-width="160">
          <template #default="{ row }">{{ parseTime(row.deliveryDate, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
        </el-table-column>
        <el-table-column prop="totalAmount" label="测算金额" min-width="120">
          <template #default="{ row }">{{ formatMoney(row.totalAmount) }}</template>
        </el-table-column>
        <el-table-column prop="finalConfirmedPrice" label="最终价格" min-width="120">
          <template #default="{ row }">{{ formatMoney(row.finalConfirmedPrice) }}</template>
        </el-table-column>
        <el-table-column prop="decisionStatusLabel" label="决策状态" min-width="130">
          <template #default="{ row }">
            <el-tag :type="decisionTagType(row.groupStatus)">{{ row.decisionStatusLabel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="240">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDecisionDrawer(row)">{{ decisionActionText(row) }}</el-button>
            <el-button
              link
              type="primary"
              :disabled="!canCreateOrder(row)"
              :title="row.orderCreateBlockReason || ''"
              @click="createOrder(row)"
            >
              生成采购订单
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && !rows.length" description="当前没有待决策拆单组" :image-size="88" />
    </section>

    <el-drawer
      v-model="drawerOpen"
      :title="drawerTitle"
      size="60%"
      destroy-on-close
      class="decision-drawer"
      @closed="resetDrawer"
    >
      <div v-loading="drawerLoading" class="decision-drawer__body">
        <template v-if="detail">
          <section class="summary-grid">
            <div class="summary-item">
              <span class="summary-item__label">拆单组号</span>
              <span class="summary-item__value">{{ detail.groupNo }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">来源申请</span>
              <span class="summary-item__value">{{ detail.requestNo || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">最终供应商</span>
              <span class="summary-item__value">{{ detail.supplierName || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">决策状态</span>
              <span class="summary-item__value">{{ detail.decisionStatusLabel }}</span>
            </div>
          </section>

          <section class="drawer-section">
            <div class="drawer-section__title">组内摘要</div>
<div class="summary-list">
              <div class="summary-list__row"><span>模具号</span><strong>{{ detail.moldNo || "-" }}</strong></div>
              <div class="summary-list__row"><span>收货方式</span><strong>{{ receiveModeLabel(detail.receiveMode) }}</strong></div>
              <div class="summary-list__row"><span>收货点</span><strong>{{ detail.receiveSiteName || "-" }}</strong></div>
              <div class="summary-list__row"><span>点类型</span><strong>{{ receiveSiteTypeLabel(detail.receiveSiteType) }}</strong></div>
              <div class="summary-list__row"><span>明细数</span><strong>{{ detail.detailCount }}</strong></div>
              <div class="summary-list__row"><span>总数量</span><strong>{{ detail.totalQuantity }}</strong></div>
            </div>
          </section>

          <section class="drawer-section">
            <div class="drawer-section__title">采购决策</div>
            <el-form :model="form" label-width="100px" class="decision-form">
              <el-form-item label="供应商确认">
                <el-select v-model="form.supplierId" placeholder="请选择候选供应商" style="width: 100%;" @change="handleSupplierChange">
                  <el-option
                    v-for="candidate in detail.candidates"
                    :key="candidate.partnerId"
                    :label="candidate.partnerName"
                    :value="candidate.partnerId"
                  />
                </el-select>
              </el-form-item>
              <el-form-item label="交付时间">
                <el-date-picker
                  v-model="form.deliveryDate"
                  type="datetime"
                  value-format="YYYY-MM-DD HH:mm:ss"
                  placeholder="请选择交付时间"
                  style="width: 100%;"
                />
              </el-form-item>
              <el-form-item label="定价方式">
                <el-select v-model="form.pricingMode" placeholder="请选择定价方式" style="width: 100%;">
                  <el-option label="固定总价" value="fixed_total" />
                  <el-option label="按重量估价" value="weight_based" />
                  <el-option label="按明细汇总" value="detail_sum" />
                </el-select>
              </el-form-item>
              <el-form-item label="建议价">
                <el-input-number v-model="form.suggestedPrice" :min="0" :precision="2" :step="100" disabled style="width: 100%;" />
              </el-form-item>
              <el-form-item label="最终价格">
                <el-input-number v-model="form.finalConfirmedPrice" :min="0" :precision="2" :step="100" style="width: 100%;" />
              </el-form-item>
              <el-form-item label="定价备注">
                <el-input v-model="form.pricingRemark" type="textarea" :rows="3" placeholder="请输入定价说明" />
              </el-form-item>
            </el-form>
          </section>

          <section class="drawer-section">
            <div class="drawer-section__title">候选供应商</div>
<el-table :data="detail.candidates" border size="small">
              <el-table-column prop="rankNo" label="排序" width="80" />
              <el-table-column prop="partnerName" label="供应商" min-width="160" show-overflow-tooltip />
              <el-table-column label="收货优先" width="100">
                <template #default="{ row }">{{ priorityDisplay(row.sitePriorityLevel) }}</template>
              </el-table-column>
              <el-table-column label="供应商优先" width="120">
                <template #default="{ row }">{{ priorityDisplay(row.supplierPriorityNo) }}</template>
              </el-table-column>
              <el-table-column label="价格优先" width="100">
                <template #default="{ row }">{{ formatMoney(row.price) }}</template>
              </el-table-column>
              <el-table-column prop="totalScore" label="总分" width="100">
                <template #default="{ row }">{{ formatScore(row.totalScore) }}</template>
              </el-table-column>
              <el-table-column label="操作" width="230" fixed="right">
                <template #default="{ row }">
                  <div class="candidate-actions">
                    <el-button link type="primary" @click="openCandidateConversation(row)">{{ hasCandidatePrice(row) ? "聊天" : "询价" }}</el-button>
                    <el-button
                      v-if="isHardwarePricingGroup(detail)"
                      link
                      type="warning"
                      @click="openCandidateInquiryTest(row)"
                    >
                      询价测试
                    </el-button>
                    <el-button
                      v-if="isHardwarePricingGroup(detail) || isSteelPricingGroup(detail)"
                      link
                      type="success"
                      @click="openCandidateTestConversation(row, 'direct_order')"
                    >
                      下单测试
                    </el-button>
                  </div>
                </template>
              </el-table-column>
            </el-table>
            <el-empty v-if="!detail.candidates.length" description="暂无组级候选供应商" :image-size="72" />
          </section>

          <section class="drawer-section">
            <div class="drawer-section__header">
              <div class="drawer-section__title">组内明细</div>
              <el-button type="primary" plain icon="Download" :disabled="!detail.details.length" @click="exportGroupDetailsExcel">
                导出 Excel
              </el-button>
            </div>
            <div class="detail-list">
              <div v-for="item in detail.details" :key="item.requestDetailId" class="detail-card">
                <div class="detail-card__title">{{ item.materialName || "-" }}</div>
                <div class="detail-card__meta">{{ item.materialNo || "-" }} / {{ item.specification || "-" }}</div>
                <div class="detail-card__meta">零件：{{ item.partName || "-" }}</div>
                <div class="detail-card__meta">材质：{{ item.materialMark || "-" }} / 分组总重：{{ formatNumber(item.splitWeight) }}</div>
                <div class="detail-card__meta">
                  图纸：<el-tag :type="drawingStatusTagType(item.drawingStatus)" size="small">{{ item.drawingStatusLabel || "-" }}</el-tag>
                  <span v-if="item.drawingSource"> / {{ item.drawingSource }}</span>
                  <el-button v-if="item.drawingPreviewUrl" link type="primary" icon="View" @click="openDrawingPreview(item)">预览</el-button>
                </div>
                <div class="detail-card__meta">分组数量：{{ item.groupQuantity }}</div>
                <div class="detail-card__meta">
                  单价：{{ formatMoney(item.unitPrice) }} /
                  基础价：{{ formatMoney(item.steelBaseAmount) }} /
                  长条费：{{ formatMoney(item.steelLongFeeAmount) }} /
                  总价：{{ formatMoney(item.totalPrice) }}
                </div>
              </div>
            </div>
          </section>

          <section class="drawer-actions">
            <el-button
              v-if="canSubmitHardwareQuote(detail)"
              type="warning"
              :loading="quoteSubmitting"
              @click="openHardwareQuoteDialog"
            >
              提交报价审批
            </el-button>
            <el-button
              type="primary"
              :disabled="isDecisionFinalized(detail.groupStatus) || canSubmitHardwareQuote(detail)"
              :loading="confirming"
              @click="submitDecision"
            >
              确认采购决策
            </el-button>
            <el-button
              :disabled="!canCreateOrder(detail)"
              :loading="creatingOrder"
              :title="detail.orderCreateBlockReason || ''"
              @click="createOrder(detail)"
            >
              生成采购订单
            </el-button>
          </section>
        </template>
      </div>
    </el-drawer>
    <el-dialog
      v-model="quoteDialogOpen"
      title="五金报价审批"
      width="760px"
      destroy-on-close
    >
      <el-form :model="quoteForm" label-width="88px">
        <el-form-item label="报价供应商">
          <el-select
            v-model="quoteForm.supplierId"
            placeholder="请选择报价供应商"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="supplier in hardwareSupplierOptions"
              :key="supplier.id"
              :label="supplier.partnerName"
              :value="supplier.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="报价明细">
          <el-table :data="quoteForm.lines" border size="small">
            <el-table-column prop="materialName" label="物料" min-width="160" show-overflow-tooltip />
            <el-table-column prop="specification" label="规格" min-width="140" show-overflow-tooltip />
            <el-table-column prop="groupQuantity" label="数量" width="90" />
            <el-table-column label="报价单价" width="180">
              <template #default="{ row }">
                <el-input-number
                  v-model="row.unitPrice"
                  :min="0"
                  :precision="2"
                  :step="1"
                  style="width: 150px;"
                />
              </template>
            </el-table-column>
          </el-table>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="quoteForm.remark" type="textarea" :rows="3" placeholder="请输入报价说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="quoteDialogOpen = false">取消</el-button>
        <el-button type="primary" :loading="quoteSubmitting" @click="submitHardwareQuote">提交审批</el-button>
      </template>
    </el-dialog>
    <PurchaseDrawingPreviewDialog v-model="drawingPreviewOpen" :drawing="drawingPreviewRow || {}" />
    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="purchase"
      title="采购供应商会话"
      :hide-session-list="true"
      :resolve-payload="conversationResolvePayload"
      :context-form="conversationContextForm"
      :list-params="conversationListParams"
      @supplier-order-confirmed="handleConversationOrderConfirmed"
    />
  </div>
</template>

<script setup name="PurchaseDecision">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import * as XLSX from "xlsx-js-style";
import { PURCHASE_GROUP_STATUS, decisionGroupTagType, isDecisionConfirmed, isDecisionFinalized } from "@/utils/purchaseFlow";
import { parseTime } from "@/utils/ruoyi";
import {
  createPurchaseDecisionOrder,
  confirmPurchaseDecision,
  getPurchaseDecisionDetail,
  listPurchaseDecisionGroups,
  sendPurchaseDecisionInquiry,
  submitHardwareQuoteApproval,
} from "@/api/purchase/decision";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";
import PurchaseDrawingPreviewDialog from "../components/PurchaseDrawingPreviewDialog.vue";

const route = useRoute();
const router = useRouter();

const loading = ref(false);
const drawerOpen = ref(false);
const drawerLoading = ref(false);
const confirming = ref(false);
const creatingOrder = ref(false);
const quoteDialogOpen = ref(false);
const quoteSubmitting = ref(false);
const rows = ref([]);
const queryParams = ref({
  moldNo: undefined,
});
const activeRow = ref(null);
const detail = ref(null);
const form = ref(createEmptyForm());
const supplierOptions = ref([]);
const quoteForm = ref(createEmptyQuoteForm());
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationContextForm = ref(null);
const conversationListParams = ref({});
const drawingPreviewOpen = ref(false);
const drawingPreviewRow = ref(null);

const detailExportColumns = [
  { label: "名称", key: "materialName", width: 22 },
  { label: "规格/型号", key: "specification", width: 24 },
  { label: "零件", key: "partName", width: 18 },
  { label: "材质", key: "materialMark", width: 14 },
  { label: "分组总重", key: "splitWeight", width: 14 },
  { label: "分组数量", key: "groupQuantity", width: 12 },
  { label: "单价", key: "unitPrice", width: 12 },
  { label: "基础价", key: "steelBaseAmount", width: 12 },
  { label: "长条费", key: "steelLongFeeAmount", width: 12 },
  { label: "价格", key: "totalPrice", width: 12 },
];

function createEmptyForm() {
  return {
    supplierId: undefined,
    deliveryDate: "",
    pricingMode: "",
    suggestedPrice: undefined,
    finalConfirmedPrice: undefined,
    pricingRemark: "",
  };
}

function createEmptyQuoteForm() {
  return {
    supplierId: undefined,
    remark: "",
    lines: [],
  };
}

function normalizeRow(item = {}) {
  return {
    groupId: Number(item.groupId ?? item.group_id ?? 0),
    groupNo: item.groupNo ?? item.group_no ?? "",
    requestId: Number(item.requestId ?? item.request_id ?? 0),
    requestNo: item.requestNo ?? item.request_no ?? "",
    bizType: item.bizType ?? item.biz_type ?? "",
    moldNo: item.moldNo ?? item.mold_no ?? "",
    receiveMode: item.receiveMode ?? item.receive_mode ?? "",
    receiveSiteId: item.receiveSiteId ?? item.receive_site_id,
    receiveSiteName: item.receiveSiteName ?? item.receive_site_name ?? "",
    receiveSiteType: item.receiveSiteType ?? item.receive_site_type ?? "",
    supplierName: item.supplierName ?? item.supplier_name ?? "",
    detailCount: Number(item.detailCount ?? item.detail_count ?? 0),
    totalQuantity: Number(item.totalQuantity ?? item.total_quantity ?? 0),
    totalAmount: Number(item.totalAmount ?? item.total_amount ?? 0),
    deliveryDate: item.deliveryDate ?? item.delivery_date ?? "",
    pricingMode: item.pricingMode ?? item.pricing_mode ?? "",
    finalConfirmedPrice: item.finalConfirmedPrice ?? item.final_confirmed_price,
    groupStatus: item.groupStatus ?? item.group_status ?? PURCHASE_GROUP_STATUS.PENDING_SUPPLIER_CONFIRM,
    decisionStatusLabel: item.decisionStatusLabel ?? item.decision_status_label ?? "待决策",
    abnormalReason: item.abnormalReason ?? item.abnormal_reason ?? "",
    orderId: item.orderId ?? item.order_id,
    orderNo: item.orderNo ?? item.order_no ?? "",
    canCreateOrder: item.canCreateOrder ?? item.can_create_order,
    orderCreateBlockReason: item.orderCreateBlockReason ?? item.order_create_block_reason ?? "",
  };
}

function normalizeDetail(source = {}) {
  return {
    groupId: Number(source.groupId ?? source.group_id ?? 0),
    groupNo: source.groupNo ?? source.group_no ?? "",
    orderId: source.orderId ?? source.order_id,
    orderNo: source.orderNo ?? source.order_no ?? "",
    requestId: Number(source.requestId ?? source.request_id ?? 0),
    requestNo: source.requestNo ?? source.request_no ?? "",
    bizType: source.bizType ?? source.biz_type ?? "",
    supplierId: source.supplierId ?? source.supplier_id,
    supplierName: source.supplierName ?? source.supplier_name ?? "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    receiveMode: source.receiveMode ?? source.receive_mode ?? "",
    receiveSiteId: source.receiveSiteId ?? source.receive_site_id,
    receiveSiteName: source.receiveSiteName ?? source.receive_site_name ?? "",
    receiveSiteType: source.receiveSiteType ?? source.receive_site_type ?? "",
    receiveAddressSnapshot: source.receiveAddressSnapshot ?? source.receive_address_snapshot ?? "",
    detailCount: Number(source.detailCount ?? source.detail_count ?? 0),
    totalQuantity: Number(source.totalQuantity ?? source.total_quantity ?? 0),
    totalAmount: Number(source.totalAmount ?? source.total_amount ?? 0),
    deliveryDate: source.deliveryDate ?? source.delivery_date ?? "",
    pricingMode: source.pricingMode ?? source.pricing_mode ?? "",
    suggestedPrice: source.suggestedPrice ?? source.suggested_price,
    finalConfirmedPrice: source.finalConfirmedPrice ?? source.final_confirmed_price,
    pricingRemark: source.pricingRemark ?? source.pricing_remark ?? "",
    groupStatus: source.groupStatus ?? source.group_status ?? PURCHASE_GROUP_STATUS.PENDING_SUPPLIER_CONFIRM,
    decisionStatusLabel: source.decisionStatusLabel ?? source.decision_status_label ?? "待决策",
    abnormalReason: source.abnormalReason ?? source.abnormal_reason ?? "",
    orderNo: source.orderNo ?? source.order_no ?? "",
    canCreateOrder: source.canCreateOrder ?? source.can_create_order,
    orderCreateBlockReason: source.orderCreateBlockReason ?? source.order_create_block_reason ?? "",
    candidates: (source.candidates || source.candidateList || source.candidate_list || []).map(item => ({
      id: Number(item.id || 0),
      partnerId: item.partnerId ?? item.partner_id,
      partnerName: item.partnerName ?? item.partner_name ?? "",
      rankNo: item.rankNo ?? item.rank_no,
      sitePriorityLevel: item.sitePriorityLevel ?? item.site_priority_level,
      supplierPriorityNo: item.supplierPriorityNo ?? item.supplier_priority_no,
      pricePriorityNo: item.pricePriorityNo ?? item.price_priority_no,
      sitePriorityType: item.sitePriorityType ?? item.site_priority_type ?? "",
      rankingReason: item.rankingReason ?? item.ranking_reason ?? "",
      price: item.price ?? null,
      totalScore: item.totalScore ?? item.total_score,
      status: item.status ?? "",
      matchReason: item.matchReason ?? item.match_reason ?? "",
    })),
    details: (source.details || []).map(item => ({
      requestDetailId: Number(item.requestDetailId ?? item.request_detail_id ?? 0),
      materialNo: item.materialNo ?? item.material_no ?? "",
      materialName: item.materialName ?? item.material_name ?? "",
      specification: item.specification ?? "",
      materialMark: item.materialMark ?? item.material_mark ?? "",
      partName: item.partName ?? item.part_name ?? "",
      groupQuantity: Number(item.groupQuantity ?? item.group_quantity ?? 0),
      weight: item.weight ?? null,
      splitWeight: item.splitWeight ?? item.split_weight ?? item.weight ?? null,
      unitPrice: item.unitPrice ?? item.unit_price,
      totalPrice: Number(item.totalPrice ?? item.total_price ?? 0),
      steelBaseUnitPrice: item.steelBaseUnitPrice ?? item.steel_base_unit_price,
      steelBaseAmount: item.steelBaseAmount ?? item.steel_base_amount ?? null,
      steelLongFeeRuleId: item.steelLongFeeRuleId ?? item.steel_long_fee_rule_id,
      steelLongFeePrice: item.steelLongFeePrice ?? item.steel_long_fee_price,
      steelLongFeeAmount: item.steelLongFeeAmount ?? item.steel_long_fee_amount ?? null,
      drawingStatus: item.drawingStatus ?? item.drawing_status ?? "",
      drawingStatusLabel: item.drawingStatusLabel ?? item.drawing_status_label ?? "",
      drawingSource: item.drawingSource ?? item.drawing_source ?? "",
      drawingPreviewUrl: item.drawingPreviewUrl ?? item.drawing_preview_url ?? "",
      drawingDownloadUrl: item.drawingDownloadUrl ?? item.drawing_download_url ?? "",
      drawingFileName: item.drawingFileName ?? item.drawing_file_name ?? "",
    })),
  };
}

const drawerTitle = computed(() => activeRow.value?.groupNo ? `采购决策 · ${activeRow.value.groupNo}` : "采购决策");
const hardwareSupplierOptions = computed(() => {
  const merged = new Map();
  (detail.value?.candidates || []).forEach(item => {
    if (item.partnerId) {
      merged.set(String(item.partnerId), { id: item.partnerId, partnerName: item.partnerName });
    }
  });
  supplierOptions.value.forEach(item => {
    if (item.id) {
      merged.set(String(item.id), { id: item.id, partnerName: item.partnerName });
    }
  });
  return [...merged.values()];
});

function decisionTagType(status) {
  return decisionGroupTagType(status);
}

function canCreateOrder(row = {}) {
  if (row.canCreateOrder !== undefined && row.canCreateOrder !== null) {
    return Boolean(row.canCreateOrder);
  }
  return isDecisionConfirmed(row.groupStatus) && !row.orderNo;
}

function isHardwarePricingGroup(row = {}) {
  return String(row.bizType || row.biz_type || "").trim().startsWith("hardware");
}

function hasDetailPrice(item = {}) {
  const unitPrice = Number(item.unitPrice ?? item.unit_price ?? 0);
  const totalPrice = Number(item.totalPrice ?? item.total_price ?? 0);
  return unitPrice > 0 || totalPrice > 0;
}

function hasAvailableHardwarePrice(row = {}) {
  const details = row.details || [];
  return (
    (details.length > 0 && details.every(item => hasDetailPrice(item))) ||
    (row.candidates || []).some(item => hasCandidatePrice(item))
  );
}

function canSubmitHardwareQuote(row = {}) {
  return (
    isHardwarePricingGroup(row) &&
    !isDecisionFinalized(row.groupStatus) &&
    !hasAvailableHardwarePrice(row) &&
    (
      row.groupStatus === PURCHASE_GROUP_STATUS.PENDING_PRICING_CONFIRM ||
      row.abnormalReason === "hardware_price_missing"
    )
  );
}

function decisionActionText(row = {}) {
  return isDecisionFinalized(row.groupStatus) ? "查看决策" : "决策处理";
}

function receiveModeLabel(receiveMode) {
  if (receiveMode === "direct_to_outsource") {
    return "直送委外";
  }
  if (receiveMode === "company_warehouse") {
    return "本公司仓库";
  }
  return "决策阶段选择";
}

function receiveSiteTypeLabel(receiveSiteType) {
  if (receiveSiteType === "factory") {
    return "本厂";
  }
  if (receiveSiteType === "outsource") {
    return "委外点";
  }
  return receiveSiteType || "-";
}

function rankingReasonLabel(rankingReason) {
  if (rankingReason === "receive_site_priority") {
    return "收货点优先级";
  }
  if (rankingReason === "same_city") {
    return "同城";
  }
  if (rankingReason === "same_province") {
    return "同省";
  }
  if (rankingReason === "cross_province") {
    return "跨省";
  }
  if (rankingReason === "existing_rank") {
    return "沿用原始排序";
  }
  return rankingReason || "-";
}

function candidateStatusLabel(status) {
  if (status === "pending") {
    return "待确认";
  }
  if (status === "selected") {
    return "已选中";
  }
  if (status === "rejected") {
    return "已淘汰";
  }
  return status || "-";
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

function priorityDisplay(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return String(value);
}

function formatMoney(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return Number(value).toFixed(2);
}

function formatScore(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return Number(value).toFixed(2);
}

function formatNumber(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const number = Number(value || 0);
  return Number.isInteger(number) ? String(number) : number.toFixed(3).replace(/\.?0+$/, "");
}

function normalizeExportCell(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  return value;
}

function buildGroupDetailsExportRows(items = []) {
  return items.map(item => detailExportColumns.map(column => normalizeExportCell(item[column.key])));
}

function buildGroupDetailsExportFilename(currentDetail = {}) {
  const groupNo = currentDetail.groupNo || "未命名拆单组";
  return `采购决策组内明细_${groupNo}_${parseTime(new Date(), "{y}{m}{d}{h}{i}")}.xlsx`;
}

function exportGroupDetailsExcel() {
  if (!detail.value?.details?.length) {
    ElMessage.warning("当前拆单组没有可导出的组内明细");
    return;
  }
  const data = [
    [`拆单组号：${detail.value.groupNo || "-"}  来源申请：${detail.value.requestNo || "-"}`],
    detailExportColumns.map(column => column.label),
    ...buildGroupDetailsExportRows(detail.value.details),
  ];
  const worksheet = XLSX.utils.aoa_to_sheet(data);
  worksheet["!merges"] = [{ s: { r: 0, c: 0 }, e: { r: 0, c: detailExportColumns.length - 1 } }];
  worksheet["!cols"] = detailExportColumns.map(column => ({ wch: column.width }));
  const headerStyle = { font: { bold: true }, alignment: { horizontal: "center", vertical: "center" } };
  detailExportColumns.forEach((_, columnIndex) => {
    const headerCell = worksheet[XLSX.utils.encode_cell({ r: 1, c: columnIndex })];
    if (headerCell) {
      headerCell.s = headerStyle;
    }
  });
  const workbook = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(workbook, worksheet, "组内明细");
  XLSX.writeFile(workbook, buildGroupDetailsExportFilename(detail.value));
}

function isSteelPricingGroup(row = {}) {
  return ["steel", "steel_plate"].includes(String(row.bizType || row.biz_type || "").trim());
}

function hasCandidatePrice(candidate = {}) {
  if (candidate.price === undefined || candidate.price === null || candidate.price === "") {
    return false;
  }
  return Number(candidate.price) > 0;
}

function defaultSupplierId(detail = {}) {
  if (isHardwarePricingGroup(detail)) {
    return detail.candidates?.[0]?.partnerId ?? detail.supplierId;
  }
  const candidateIds = new Set((detail.candidates || []).map(item => String(item.partnerId)));
  if (detail.supplierId !== undefined && detail.supplierId !== null && candidateIds.has(String(detail.supplierId))) {
    return detail.supplierId;
  }
  return detail.candidates?.find(item => hasCandidatePrice(item))?.partnerId;
}

function defaultConfirmedPrice(detail = {}, supplierId) {
  const candidate = detail.candidates?.find(item => String(item.partnerId) === String(supplierId));
  if (hasCandidatePrice(candidate)) {
    return Number(candidate.price);
  }
  return isSteelPricingGroup(detail) && detail.totalAmount > 0 ? detail.totalAmount : undefined;
}

function defaultPricingMode(detail = {}, fallback = "") {
  if (isHardwarePricingGroup(detail)) {
    return "detail_sum";
  }
  return detail.pricingMode || fallback || (isSteelPricingGroup(detail) ? "weight_based" : "");
}

function createDecisionFormDefaults(detail = {}) {
  const supplierId = defaultSupplierId(detail);
  const defaultDecisionPrice = defaultConfirmedPrice(detail, supplierId);
  return {
    supplierId,
    deliveryDate: detail.deliveryDate || "",
    pricingMode: defaultPricingMode(detail),
    suggestedPrice: detail.suggestedPrice ?? defaultDecisionPrice,
    finalConfirmedPrice: detail.finalConfirmedPrice ?? defaultDecisionPrice,
    pricingRemark: detail.pricingRemark || "",
  };
}

function preserveDecisionFormSelection(nextDetail, previousForm = form.value) {
  const supplierId = nextDetail.supplierId ?? previousForm.supplierId;
  const defaultDecisionPrice = defaultConfirmedPrice(nextDetail, supplierId);
  return {
    ...previousForm,
    supplierId,
    pricingMode: defaultPricingMode(nextDetail, previousForm.pricingMode),
    suggestedPrice: nextDetail.suggestedPrice ?? defaultDecisionPrice,
    finalConfirmedPrice: nextDetail.finalConfirmedPrice ?? defaultDecisionPrice,
  };
}

async function loadRows() {
  const response = await listPurchaseDecisionGroups(queryParams.value);
  rows.value = (response.data || response || []).map(item => normalizeRow(item));
}

async function loadPage() {
  loading.value = true;
  try {
    await loadRows();
  } catch (error) {
    ElMessage.error(error?.message || "加载采购决策列表失败");
  } finally {
    loading.value = false;
  }
}

async function handleConversationOrderConfirmed() {
  const currentGroupId = detail.value?.groupId;
  await loadRows();
  if (!currentGroupId) {
    return;
  }
  const refreshedRow = rows.value.find(item => Number(item.groupId) === Number(currentGroupId));
  await openDecisionDrawer(refreshedRow || normalizeRow({ ...activeRow.value, groupId: currentGroupId }));
  if (detail.value?.orderNo) {
    ElMessage.success(`采购订单 ${detail.value.orderNo} 已生成`);
  }
}

function resetDrawer() {
  activeRow.value = null;
  detail.value = null;
  form.value = createEmptyForm();
  quoteForm.value = createEmptyQuoteForm();
  quoteDialogOpen.value = false;
  conversationResolvePayload.value = null;
  conversationContextForm.value = null;
  conversationListParams.value = {};
}

async function openDecisionDrawer(row) {
  activeRow.value = row;
  drawerOpen.value = true;
  drawerLoading.value = true;
  try {
    const response = await getPurchaseDecisionDetail(row.groupId);
    const initialDetail = normalizeDetail(response.data || response || {});
    const defaultForm = createDecisionFormDefaults(initialDetail);
    detail.value = initialDetail;
    form.value = defaultForm;
    if (defaultForm.supplierId) {
      await refreshDecisionDetailPricing(defaultForm.supplierId, defaultForm);
    }
  } catch (error) {
    drawerOpen.value = false;
    ElMessage.error(error?.message || "加载采购决策详情失败");
  } finally {
    drawerLoading.value = false;
  }
}

async function refreshDecisionDetailPricing(supplierId, previousForm = form.value) {
  if (!detail.value || !supplierId) {
    return;
  }
  const response = await getPurchaseDecisionDetail(detail.value.groupId, { supplierId });
  const nextDetail = normalizeDetail(response.data || response || {});
  detail.value = nextDetail;
  form.value = preserveDecisionFormSelection(nextDetail, { ...previousForm, supplierId });
}

async function handleSupplierChange(supplierId) {
  if (!detail.value || !supplierId) {
    return;
  }
  drawerLoading.value = true;
  try {
    await refreshDecisionDetailPricing(supplierId, form.value);
  } catch (error) {
    ElMessage.error(error?.message || "重新计算供应商价格失败");
  } finally {
    drawerLoading.value = false;
  }
}

async function loadSupplierOptions() {
  if (supplierOptions.value.length) {
    return;
  }
  const response = await listProcureSupplier({ pageNum: 1, pageSize: 1000, status: "active" });
  supplierOptions.value = response.rows || response.data?.rows || [];
}

async function openHardwareQuoteDialog() {
  if (!detail.value) {
    return;
  }
  try {
    await loadSupplierOptions();
    quoteForm.value = {
      supplierId: detail.value.supplierId ?? detail.value.candidates?.[0]?.partnerId,
      remark: detail.value.pricingRemark || "",
      lines: detail.value.details.map(item => ({
        requestDetailId: item.requestDetailId,
        materialName: item.materialName,
        specification: item.specification,
        groupQuantity: item.groupQuantity,
        unitPrice: item.unitPrice ?? undefined,
      })),
    };
    quoteDialogOpen.value = true;
  } catch (error) {
    ElMessage.error(error?.message || "加载供应商失败");
  }
}

async function submitHardwareQuote() {
  if (!detail.value) {
    return;
  }
  if (!quoteForm.value.supplierId) {
    ElMessage.warning("请选择报价供应商");
    return;
  }
  const invalidLine = quoteForm.value.lines.find(item => !item.unitPrice || Number(item.unitPrice) <= 0);
  if (invalidLine) {
    ElMessage.warning("请填写所有报价明细的单价");
    return;
  }
  quoteSubmitting.value = true;
  try {
    const response = await submitHardwareQuoteApproval(detail.value.groupId, {
      supplierId: quoteForm.value.supplierId,
      remark: quoteForm.value.remark,
      lines: quoteForm.value.lines.map(item => ({
        requestDetailId: item.requestDetailId,
        unitPrice: item.unitPrice,
      })),
    });
    ElMessage.success(response?.msg || "五金报价已提交审批");
    quoteDialogOpen.value = false;
    await loadRows();
    await openDecisionDrawer(normalizeRow({ ...activeRow.value, groupId: detail.value.groupId, groupNo: detail.value.groupNo }));
  } catch (error) {
    ElMessage.error(error?.message || "提交五金报价审批失败");
  } finally {
    quoteSubmitting.value = false;
  }
}

function openCandidateConversation(candidate = {}) {
  openCandidateConversationByType(candidate, hasCandidatePrice(candidate) ? "direct_order" : "inquiry");
}

function openCandidateTestConversation(candidate = {}, type = "inquiry") {
  openCandidateConversationByType(candidate, type === "direct_order" ? "direct_order" : "inquiry");
}

async function openCandidateInquiryTest(candidate = {}) {
  if (!detail.value?.groupId || !candidate.partnerId) {
    ElMessage.warning("缺少采购分组或供应商信息");
    return;
  }
  try {
    const currentGroupId = detail.value.groupId;
    const currentGroupNo = detail.value.groupNo;
    const response = await sendPurchaseDecisionInquiry(currentGroupId, { supplierId: candidate.partnerId });
    ElMessage.success(response?.msg || "询价已发送给供应商");
    await loadRows();
    if (detail.value?.groupId === currentGroupId) {
      await openDecisionDrawer(normalizeRow({ ...activeRow.value, groupId: currentGroupId, groupNo: currentGroupNo }));
    }
  } catch (error) {
    ElMessage.error(error?.message || "发送询价失败");
  }
}

function openCandidateConversationByType(candidate = {}, type = "inquiry") {
  if (!detail.value?.groupId || !candidate.partnerId) {
    ElMessage.warning("缺少采购分组或供应商信息");
    return;
  }
  conversationResolvePayload.value = null;
  conversationContextForm.value = null;
  conversationListParams.value = {};
  const groupLocked = [PURCHASE_GROUP_STATUS.DECISION_CONFIRMED, PURCHASE_GROUP_STATUS.ORDERED].includes(detail.value.groupStatus);
  const isSelectedSupplier = String(candidate.partnerId) === String(detail.value.supplierId || "");
  if (detail.value.groupStatus === PURCHASE_GROUP_STATUS.ORDERED && isSelectedSupplier && detail.value.orderId) {
    conversationResolvePayload.value = {
      bizStage: "order",
      orderId: detail.value.orderId,
    };
    conversationListParams.value = { orderId: detail.value.orderId };
    conversationOpen.value = true;
    return;
  }
  if (groupLocked && !isSelectedSupplier) {
    conversationResolvePayload.value = null;
    conversationListParams.value = {
      groupId: detail.value.groupId,
      supplierId: candidate.partnerId,
    };
    conversationOpen.value = true;
    return;
  }
  const bizStage = type === "direct_order" ? "direct_order" : "decision";
  conversationResolvePayload.value = {
    bizStage,
    groupId: detail.value.groupId,
    supplierId: candidate.partnerId,
  };
  conversationContextForm.value = buildConversationContextForm(candidate, bizStage === "direct_order");
  conversationListParams.value = { groupId: detail.value.groupId, supplierId: candidate.partnerId };
  conversationOpen.value = true;
}

function buildConversationContextForm(candidate = {}, hasPrice = false) {
  const currentDetail = detail.value || {};
  const isSteelOrder = hasPrice && isSteelPricingGroup(currentDetail);
  return {
    type: hasPrice ? "direct_order" : "inquiry",
    title: hasPrice ? "供应商接单确认通知" : "采购询价信息",
    groupNo: currentDetail.groupNo || "",
    orderNo: currentDetail.orderNo || "",
    requestNo: currentDetail.requestNo || "",
    bizType: currentDetail.bizType || "",
    moldNo: currentDetail.moldNo || "",
    totalAmount: hasPrice ? (form.value.finalConfirmedPrice ?? currentDetail.finalConfirmedPrice ?? currentDetail.totalAmount) : undefined,
    supplierId: candidate.partnerId,
    supplierName: candidate.partnerName || "",
    deliveryDueAt: form.value.deliveryDate || currentDetail.deliveryDate || "",
    remark: hasPrice ? "请确认是否接单，并反馈预计发货安排。" : "请按明细反馈单价、交期和报价有效期。",
    items: (currentDetail.details || []).map((item, index) => ({
      lineNo: String(index + 1),
      materialNo: item.materialNo || "",
      partName: item.materialName || item.partName || item.materialNo || `物料${index + 1}`,
      spec: item.specification || item.materialMark || "",
      quantity: item.groupQuantity || 1,
      unit: "件",
      unitPrice: hasPrice ? item.unitPrice : undefined,
      weight: isSteelOrder ? item.splitWeight : undefined,
      steelBaseAmount: isSteelOrder ? item.steelBaseAmount : undefined,
      steelLongFeeAmount: isSteelOrder ? item.steelLongFeeAmount : undefined,
      totalPrice: hasPrice ? item.totalPrice : undefined,
    })),
  };
}

function handleQuery() {
  loadPage();
}

function resetQuery() {
  queryParams.value.moldNo = undefined;
  handleQuery();
}

async function submitDecision() {
  if (!detail.value) {
    return;
  }
  if (canSubmitHardwareQuote(detail.value)) {
    ElMessage.warning("无有效价需要先发起询价");
    return;
  }
  if (!form.value.supplierId || !form.value.deliveryDate || !form.value.pricingMode || form.value.finalConfirmedPrice === undefined || form.value.finalConfirmedPrice === null) {
    ElMessage.warning("请先补齐供应商、交付时间、定价方式和最终价格");
    return;
  }
  confirming.value = true;
  try {
    const response = await confirmPurchaseDecision(detail.value.groupId, { ...form.value });
    ElMessage.success(response?.msg || "采购决策已确认");
    await loadRows();
    await openDecisionDrawer(normalizeRow({ ...activeRow.value, groupId: detail.value.groupId, groupNo: detail.value.groupNo }));
  } catch (error) {
    ElMessage.error(error?.message || "确认采购决策失败");
  } finally {
    confirming.value = false;
  }
}

async function createOrder(rowLike) {
  const groupId = Number(rowLike.groupId || rowLike.group_id || 0);
  if (!groupId) {
    return;
  }
  if (!canCreateOrder(rowLike)) {
    ElMessage.warning(rowLike.orderCreateBlockReason || "当前分组不能生成采购订单");
    return;
  }
  creatingOrder.value = true;
  try {
    const response = await createPurchaseDecisionOrder(groupId);
    const orderNo = response?.data?.orders?.[0]?.orderNo ?? response?.data?.orders?.[0]?.order_no ?? "";
    ElMessage.success(response?.msg || (orderNo ? `采购订单 ${orderNo} 已生成` : "采购订单已生成"));
    await loadRows();
    if (detail.value && detail.value.groupId === groupId) {
      await openDecisionDrawer(normalizeRow({ ...activeRow.value, groupId }));
    }
  } catch (error) {
    ElMessage.error(error?.message || "生成采购订单失败");
  } finally {
    creatingOrder.value = false;
  }
}

onMounted(async () => {
  await loadPage();
  const groupId = Number(route.query.groupId);
  if (!groupId) {
    return;
  }
  const matched = rows.value.find(item => item.groupId === groupId);
  if (matched) {
    await openDecisionDrawer(matched);
  }
  const nextQuery = { ...route.query };
  delete nextQuery.groupId;
  await router.replace({
    path: route.path,
    query: nextQuery,
  });
});
</script>

<style scoped>
.purchase-decision-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.list-card {
  margin-top: 18px;
  padding: 20px;
  border-radius: 18px;
  border: 1px solid #e4e8f1;
  background: #fff;
}

.search-panel {
  padding: 18px 20px 0;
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

.decision-table :deep(.el-table__cell) {
  padding-top: 10px;
  padding-bottom: 10px;
}

.decision-drawer__body {
  min-height: 100%;
}

.candidate-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 8px;
}

.candidate-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.summary-grid {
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

.drawer-section + .drawer-section {
  margin-top: 18px;
}

.drawer-section {
  padding: 16px;
  border-radius: 16px;
  border: 1px solid #e3e8f1;
  background: #fff;
}

.drawer-section__title {
  margin-bottom: 14px;
  font-size: 16px;
  font-weight: 700;
  color: #111827;
}

.drawer-section__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.drawer-section__header .drawer-section__title {
  margin-bottom: 0;
}

.summary-list__row {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 8px 0;
  color: #4b5563;
}

.summary-list__row strong {
  color: #111827;
}

.detail-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.detail-card {
  padding: 14px;
  border-radius: 14px;
  border: 1px solid #dbe3f1;
  background: #f8fafc;
}

.detail-card__title {
  font-weight: 700;
  color: #111827;
}

.detail-card__meta {
  margin-top: 6px;
  color: #4b5563;
  font-size: 13px;
}

.drawer-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 18px;
}

@media (max-width: 1200px) {
  .summary-grid,
  .detail-list {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .list-card,
  .drawer-section {
    padding: 16px;
  }
}
</style>

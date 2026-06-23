<template>
  <div class="app-container design-order-page">
    <div class="design-order-toolbar">
      <el-input
        v-model="queryParams.keyword"
        placeholder="搜索模具号 / 订单号"
        clearable
        class="design-order-toolbar__keyword"
        @keyup.enter="handleQuery"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-select
        v-model="queryParams.status"
        placeholder="全部状态"
        clearable
        class="design-order-toolbar__status"
        @change="handleQuery"
      >
        <el-option label="待下单" value="待下单" />
        <el-option label="跟单催货" value="跟单催货" />
        <el-option label="发货物流" value="发货物流" />
        <el-option label="收货验收" value="收货验收" />
        <el-option label="完工入库" value="完工入库" />
        <el-option label="已取消" value="已取消" />
      </el-select>
      <el-button type="primary" @click="handleQuery">查询</el-button>
      <el-button @click="resetQuery">重置</el-button>
    </div>

    <div class="design-order-table-wrap">
      <el-table v-loading="loading" :data="orderList">
        <el-table-column label="订单号" min-width="170">
          <template #default="scope">
            <span class="design-order-page__order-no">{{ scope.row.orderNo || "-" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="模具号" prop="moldNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="类型" width="100">
          <template #default="scope">
            <span>{{ scope.row.typeLabel || "-" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="物料数" width="90">
          <template #default="scope">
            <span>{{ scope.row.itemCount ?? 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column label="来源" width="140">
          <template #default="scope">
            <span :class="['design-source-tag', sourceClassName(scope.row.sourceType)]">
              {{ scope.row.sourceLabel || "-" }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="scope">
            <span :class="['design-status-tag', statusClassName(scope.row.statusLabel)]">
              {{ scope.row.statusLabel || "-" }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="100" align="center">
          <template #default="scope">
            <span>{{ scope.row.amountDisplay || "-" }}</span>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="150">
          <template #default="scope">
            <span class="design-order-page__time">{{ formatCreatedAt(scope.row.createdAt) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="openDetail(scope.row)">详情</el-button>
            <el-button
              type="danger"
              link
              :loading="String(deletingRequestId || '') === String(scope.row.requestId ?? scope.row.id)"
              @click="handleDelete(scope.row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-show="total > 0"
        :total="total"
        v-model:page="queryParams.pageNum"
        v-model:limit="queryParams.pageSize"
        @pagination="getList"
      />
    </div>

    <el-dialog
      v-model="detailOpen"
      width="min(1560px, 96vw)"
      destroy-on-close
      align-center
      class="design-order-detail-dialog"
    >
      <template #header>
        <div class="detail-header">
          <div>
            <div class="detail-header__title">{{ detailData?.orderNo || "-" }}</div>
            <div class="detail-header__sub">
              单号：{{ detailData?.orderNo || "-" }} / {{ detailData?.moldNo || "-" }} / {{ detailData?.sourceLabel || "-" }}
            </div>
          </div>
          <div class="detail-header__status">{{ detailData?.currentStatusLabel || "-" }}</div>
        </div>
      </template>

      <div v-loading="detailLoading" class="detail-body">
        <template v-if="detailData">
          <section class="detail-section">
            <div class="detail-section__title">采购流程进度</div>
            <div class="progress-track">
              <div v-for="node in detailData.nodes" :key="node.code" class="progress-track__item">
                <div :class="['progress-track__circle', `is-${node.status}`]">
                  <span v-if="node.status === 'completed'">OK</span>
                  <span v-else>{{ node.step }}</span>
                </div>
                <div :class="['progress-track__label', `is-${node.status}`]">{{ node.label }}</div>
              </div>
            </div>
          </section>

          <section class="detail-section">
            <div class="detail-section__title">物料状态分布</div>
            <div class="summary-pills">
              <div class="summary-pill is-completed">已入库 {{ detailData.summary.completedCount }} 项</div>
              <div class="summary-pill is-tracking">跟单中 {{ detailData.summary.trackingCount }} 项</div>
              <div class="summary-pill is-arrived">已到货 {{ detailData.summary.arrivedCount }} 项</div>
              <div class="summary-pill is-pending">待下单 {{ detailData.summary.pendingOrderCount }} 项</div>
            </div>
          </section>

          <section class="detail-section">
            <div class="detail-section__title">物料明细</div>
            <div class="detail-table-wrap">
              <el-table :data="detailData.items" max-height="520" fit>
                <el-table-column label="序号" width="64" align="center" prop="seq" />
                <el-table-column label="编码" min-width="110" prop="materialNo" show-overflow-tooltip />
                <el-table-column label="名称" min-width="120" prop="materialName" show-overflow-tooltip />
                <el-table-column label="材质" width="110">
                  <template #default="{ row }">
                    <el-input
                      v-if="isEditingRow(row)"
                      v-model="editDraft.materialMark"
                      placeholder="请输入材质"
                    />
                    <span v-else>{{ row.materialMark || "-" }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="规格" min-width="220" show-overflow-tooltip>
                  <template #default="{ row }">
                    <el-input
                      v-if="isEditingRow(row)"
                      v-model="editDraft.specification"
                      placeholder="请输入规格"
                    />
                    <span v-else>{{ row.specification || "-" }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="数量" width="72" align="center" prop="quantity" />
                <el-table-column label="闲置匹配" width="130" align="center">
                  <template #default="{ row }">
                    <el-popover
                      v-if="row.scrapMatchAvailable && !['active', 'skipped'].includes(String(row.scrapDecisionStatus || ''))"
                      placement="left"
                      width="360"
                      trigger="hover"
                    >
                      <div class="scrap-match-popover">
                        <div class="scrap-match-popover__summary">{{ row.scrapMatchSummary }}</div>
                        <div
                          v-for="candidate in row.scrapMatchCandidates"
                          :key="candidate.id"
                          class="scrap-match-popover__item"
                        >
                          <div class="scrap-match-popover__title">
                            {{ candidate.scrapNo || "-" }} / 可用 {{ candidate.availableQuantity ?? 0 }}
                          </div>
                          <div>{{ formatScrapCandidate(candidate) }}</div>
                          <div class="scrap-match-popover__note">{{ candidate.matchNote || "" }}</div>
                          <div v-if="canOperateDesignOrder" class="scrap-match-popover__actions">
                            <el-button
                              type="primary"
                              link
                              :disabled="Number(candidate.availableQuantity || 0) < Number(row.quantity || 0)"
                              @click="saveIdleDecision(row, candidate, 'use')"
                            >
                              使用
                            </el-button>
                            <el-button type="primary" link @click="saveIdleDecision(row, candidate, 'partial')">
                              部分使用
                            </el-button>
                          </div>
                        </div>
                        <div v-if="canOperateDesignOrder" class="scrap-match-popover__footer">
                          <el-button type="info" link @click="skipIdleDecision(row)">不使用闲置料</el-button>
                        </div>
                      </div>
                      <template #reference>
                        <el-tag type="warning" effect="light">
                          {{ row.scrapDecisionLabel || "有可用闲置料" }}
                        </el-tag>
                      </template>
                    </el-popover>
                    <div v-else-if="row.scrapDecisionLabel" class="idle-decision-state">
                      <el-tag :type="row.scrapDecision === 'skip' ? 'info' : 'success'" effect="light">
                        {{ row.scrapDecisionLabel }}
                      </el-tag>
                    </div>
                    <span v-else>-</span>
                    <el-button
                      v-if="canOperateDesignOrder && row.scrapDecisionStatus === 'active'"
                      type="primary"
                      link
                      class="idle-release-link"
                      @click="releaseIdleDecision(row)"
                    >
                      释放
                    </el-button>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="100" align="center">
                  <template #default="{ row }">
                    <span :class="['detail-item-status', itemStatusClassName(row.statusLabel)]">
                      {{ row.statusLabel || "-" }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column label="供应商" width="120" prop="supplierName" show-overflow-tooltip />
                <el-table-column label="修改原因" min-width="150" show-overflow-tooltip>
                  <template #default="{ row }">
                    <el-input
                      v-if="isEditingRow(row)"
                      v-model="editDraft.modifyReason"
                      type="textarea"
                      :rows="2"
                      placeholder="请填写修改原因"
                    />
                    <span v-else>{{ row.modifyReason || "-" }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="110" align="center">
                  <template #default="{ row }">
                    <div class="detail-actions">
                      <template v-if="isEditingRow(row)">
                        <el-button
                          type="primary"
                          link
                          :loading="savingItemId === row.id"
                          @click="saveRowEdit(row)"
                        >
                          保存
                        </el-button>
                        <el-button link @click="cancelRowEdit">取消</el-button>
                      </template>
                      <template v-else-if="row.editable">
                        <el-button type="primary" link @click="startRowEdit(row)">修改</el-button>
                      </template>
                      <template v-else-if="isSupplierCommunicationBlocked(row)">
                        <el-tooltip :content="row.editBlockedReason || '当前阶段请先联系供应商沟通修改'" placement="top">
                          <el-button link type="primary" @click="showEditBlockedMessage(row)">
                            <el-icon><ChatDotRound /></el-icon>
                          </el-button>
                        </el-tooltip>
                      </template>
                      <span v-else class="detail-actions__disabled">{{ row.editBlockedReason || "禁止修改" }}</span>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </section>

          <div class="detail-footer">
            <span>创建：{{ formatFullTime(detailData.createdAt) }}</span>
            <div class="detail-footer__actions">
              <el-button
                v-if="detailData.canDesignApprove"
                type="primary"
                :loading="approving"
                @click="handleApproveDesignOrder"
              >
                审批通过
              </el-button>
              <el-button
                v-if="canResubmitDetail"
                type="primary"
                :loading="resubmitting"
                @click="handleResubmitDesignOrder"
              >
                重新提交
              </el-button>
            </div>
          </div>
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup name="DesignOrder">
import { ChatDotRound, Search } from "@element-plus/icons-vue";
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { checkPermi, checkRole } from "@/utils/permission";
import useUserStore from "@/store/modules/user";
import {
  approveDesignOrder,
  deleteDesignOrder,
  getDesignOrderDetail,
  listDesignOrder,
  releaseDesignOrderDraftItemScrapDecision,
  releaseDesignOrderItemScrapDecision,
  resubmitDesignOrder,
  saveDesignOrderDraftItemScrapDecision,
  saveDesignOrderItemScrapDecision,
  updateDesignOrderItem
} from "@/api/design/order";

const loading = ref(false);
const detailLoading = ref(false);
const detailOpen = ref(false);
const total = ref(0);
const orderList = ref([]);
const detailData = ref(null);
const userStore = useUserStore();
const editingItemId = ref(null);
const savingItemId = ref(null);
const deletingRequestId = ref(null);
const approving = ref(false);
const resubmitting = ref(false);
const currentDetailRequestId = ref(null);
const editDraft = reactive({
  materialMark: "",
  specification: "",
  modifyReason: "",
});
const queryParams = ref({
  pageNum: 1,
  pageSize: 20,
  keyword: "",
  status: "",
});

const canOperateDesignOrder = computed(() => {
  return isDesignManagerUser() || checkPermi(["design:order:approve", "design:order:edit"]);
});

const canResubmitDetail = computed(() => {
  if (!detailData.value) return false;
  const approvalStatus = String(detailData.value.approvalStatus || "").trim();
  return approvalStatus === "rejected" && checkPermi(["design:order:edit"]);
});

function isDesignManagerUser() {
  return checkRole(["design_manager"]);
}

function normalizeOrder(source = {}) {
  return {
    id: source.id,
    requestId: source.requestId ?? source.request_id ?? source.id,
    orderNo: source.orderNo ?? source.order_no ?? source.requestNo ?? source.request_no ?? "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    typeLabel: source.typeLabel ?? source.type_label ?? "",
    itemCount: Number(source.itemCount ?? source.item_count ?? 0),
    sourceType: source.sourceType ?? source.source_type ?? "",
    sourceLabel: source.sourceLabel ?? source.source_label ?? "",
    statusLabel: source.statusLabel ?? source.status_label ?? "",
    amountDisplay: source.amountDisplay ?? source.amount_display ?? "-",
    createdAt: source.createdAt ?? source.created_at ?? "",
  };
}

function normalizeDetail(source = {}) {
  return {
    requestId: source.requestId ?? source.request_id,
    orderNo: source.orderNo ?? source.order_no ?? "",
    moldNo: source.moldNo ?? source.mold_no ?? "",
    typeLabel: source.typeLabel ?? source.type_label ?? "",
    sourceLabel: source.sourceLabel ?? source.source_label ?? "",
    currentStatusLabel: source.currentStatusLabel ?? source.current_status_label ?? "",
    currentStageCode: source.currentStageCode ?? source.current_stage_code ?? "",
    currentStageLabel: source.currentStageLabel ?? source.current_stage_label ?? "",
    approvalStatus: source.approvalStatus ?? source.approval_status ?? "",
    canDesignApprove: Boolean(source.canDesignApprove ?? source.can_design_approve),
    createdAt: source.createdAt ?? source.created_at ?? "",
    summary: {
      completedCount: Number(source.summary?.completedCount ?? source.summary?.completed_count ?? 0),
      trackingCount: Number(source.summary?.trackingCount ?? source.summary?.tracking_count ?? 0),
      arrivedCount: Number(source.summary?.arrivedCount ?? source.summary?.arrived_count ?? 0),
      pendingOrderCount: Number(source.summary?.pendingOrderCount ?? source.summary?.pending_order_count ?? 0),
      totalCount: Number(source.summary?.totalCount ?? source.summary?.total_count ?? 0),
    },
    nodes: (source.nodes || []).map((item) => ({
      code: item.code,
      label: item.label,
      step: Number(item.step ?? 0),
      status: item.status,
      finishedAt: item.finishedAt ?? item.finished_at ?? "",
      hint: item.hint ?? "",
    })),
    items: (source.items || []).map((item) => ({
      id: item.id,
      seq: Number(item.seq ?? 0),
      materialNo: item.materialNo ?? item.material_no ?? "",
      materialName: item.materialName ?? item.material_name ?? "",
      materialMark: item.materialMark ?? item.material_mark ?? "",
      specification: item.specification ?? "",
      materialCategory: item.materialCategory ?? item.material_category ?? "",
      length: item.length,
      width: item.width,
      height: item.height,
      quantity: item.quantity ?? 0,
      statusLabel: item.statusLabel ?? item.status_label ?? "",
      supplierName: item.supplierName ?? item.supplier_name ?? "",
      editable: Boolean(item.editable),
      editBlockedReason: item.editBlockedReason ?? item.edit_blocked_reason ?? "",
      modifyReason: item.modifyReason ?? item.modify_reason ?? "",
      requestStageCode: item.requestStageCode ?? item.request_stage_code ?? "",
      scrapMatchAvailable: Boolean(item.scrapMatchAvailable ?? item.scrap_match_available),
      scrapMatchSummary: item.scrapMatchSummary ?? item.scrap_match_summary ?? "",
      scrapMatchCandidates: item.scrapMatchCandidates ?? item.scrap_match_candidates ?? [],
      scrapDecisionId: item.scrapDecisionId ?? item.scrap_decision_id,
      scrapDecision: item.scrapDecision ?? item.scrap_decision ?? "",
      scrapDecisionStatus: item.scrapDecisionStatus ?? item.scrap_decision_status ?? "",
      scrapDecisionLabel: item.scrapDecisionLabel ?? item.scrap_decision_label ?? "",
      scrapInventoryId: item.scrapInventoryId ?? item.scrap_inventory_id,
      scrapReservedQuantity: item.scrapReservedQuantity ?? item.scrap_reserved_quantity ?? 0,
      purchaseQuantityAfterDeduction: item.purchaseQuantityAfterDeduction ?? item.purchase_quantity_after_deduction,
      isDraftItem: Boolean(item.isDraftItem ?? item.is_draft_item),
    })),
  };
}

function sourceClassName(sourceType = "") {
  const value = String(sourceType || "").trim();
  if (value === "首批") return "is-first-batch";
  if (value === "追加") return "is-append";
  if (value === "客户设变") return "is-customer-ecn";
  if (value === "制程改善") return "is-process-improve";
  return "is-abnormal";
}

function statusClassName(statusLabel = "") {
  const value = String(statusLabel || "").trim();
  if (["跟单催货", "跟单中"].includes(value)) return "is-tracking";
  if (["完工入库", "已入库"].includes(value)) return "is-completed";
  if (value === "已取消") return "is-cancelled";
  if (value === "已用闲置") return "is-completed";
  return "is-pending";
}

function itemStatusClassName(statusLabel = "") {
  const value = String(statusLabel || "").trim();
  if (value === "已入库") return "is-completed";
  if (["已收货", "已发货"].includes(value)) return "is-arrived";
  if (["跟单中", "异常中"].includes(value)) return "is-tracking";
  return "is-pending";
}

function formatCreatedAt(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  const hour = `${date.getHours()}`.padStart(2, "0");
  const minute = `${date.getMinutes()}`.padStart(2, "0");
  return `${month}/${day} ${hour}:${minute}`;
}

function formatFullTime(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  const hour = `${date.getHours()}`.padStart(2, "0");
  const minute = `${date.getMinutes()}`.padStart(2, "0");
  return `${year}/${month}/${day} ${hour}:${minute}`;
}

function formatScrapCandidate(candidate = {}) {
  return [
    candidate.materialNo,
    candidate.materialName,
    candidate.materialMark,
    candidate.specification,
    candidate.size && candidate.size !== "-" ? `尺寸 ${candidate.size}` : "",
  ].filter(Boolean).join(" / ") || "-";
}

function toNumber(value) {
  const numberValue = Number(value ?? 0);
  return Number.isFinite(numberValue) ? numberValue : 0;
}

async function saveRowScrapDecision(row = {}, payload = {}) {
  if (row.isDraftItem) {
    return saveDesignOrderDraftItemScrapDecision(detailData.value?.requestId, row.seq, payload);
  }
  return saveDesignOrderItemScrapDecision(row.id, payload);
}

async function releaseRowScrapDecision(row = {}) {
  if (row.isDraftItem) {
    return releaseDesignOrderDraftItemScrapDecision(detailData.value?.requestId, row.seq);
  }
  return releaseDesignOrderItemScrapDecision(row.id);
}

function resetEditDraft() {
  editingItemId.value = null;
  editDraft.materialMark = "";
  editDraft.specification = "";
  editDraft.modifyReason = "";
}

function isEditingRow(row = {}) {
  return editingItemId.value === row.id;
}

function isSupplierCommunicationBlocked(row = {}) {
  return !row.editable && String(row.requestStageCode || "").trim() !== "" && /联系供应商/.test(String(row.editBlockedReason || ""));
}

function startRowEdit(row = {}) {
  if (!row?.id) return;
  if (editingItemId.value && editingItemId.value !== row.id) {
    ElMessage.warning("请先完成当前正在编辑的明细");
    return;
  }
  editingItemId.value = row.id;
  editDraft.materialMark = row.materialMark || "";
  editDraft.specification = row.specification || "";
  editDraft.modifyReason = row.modifyReason || "";
}

function cancelRowEdit() {
  resetEditDraft();
}

function showEditBlockedMessage(row = {}) {
  ElMessage.warning(row.editBlockedReason || "当前阶段请先联系供应商沟通修改");
}

async function getList() {
  loading.value = true;
  try {
    const response = await listDesignOrder(queryParams.value);
    orderList.value = (response.rows || []).map((item) => normalizeOrder(item));
    total.value = Number(response.total || 0);
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryParams.value.keyword = "";
  queryParams.value.status = "";
  queryParams.value.pageNum = 1;
  getList();
}

async function loadDetail(requestId) {
  const response = await getDesignOrderDetail(requestId);
  detailData.value = normalizeDetail(response.data || response || {});
}

async function refreshCurrentDetail() {
  if (currentDetailRequestId.value) {
    detailLoading.value = true;
    try {
      await loadDetail(currentDetailRequestId.value);
    } finally {
      detailLoading.value = false;
    }
  }
}

async function openDetail(row = {}) {
  const requestId = row.requestId ?? row.id;
  if (!requestId) return;
  detailOpen.value = true;
  detailLoading.value = true;
  detailData.value = null;
  currentDetailRequestId.value = requestId;
  resetEditDraft();
  try {
    await loadDetail(requestId);
  } catch (error) {
    detailOpen.value = false;
    ElMessage.error(error?.message || "加载设计订单详情失败");
  } finally {
    detailLoading.value = false;
  }
}

async function handleDelete(row = {}) {
  const requestId = row.requestId ?? row.id;
  if (!requestId || deletingRequestId.value) return;
  try {
    await ElMessageBox.confirm(
      "确认删除该设计订单？删除后会释放已占用的闲置料，并从设计订单和采购审批中移除。",
      "删除设计订单",
      {
        type: "warning",
        confirmButtonText: "确认删除",
        cancelButtonText: "取消",
      }
    );
    deletingRequestId.value = requestId;
    await deleteDesignOrder(requestId);
    ElMessage.success("删除成功");
    if (String(currentDetailRequestId.value || "") === String(requestId)) {
      detailOpen.value = false;
      detailData.value = null;
      currentDetailRequestId.value = null;
    }
    await getList();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error?.message || "删除失败");
  } finally {
    deletingRequestId.value = null;
  }
}

async function handleApproveDesignOrder() {
  const requestId = detailData.value?.requestId || currentDetailRequestId.value;
  if (!requestId || approving.value) return;
  try {
    await ElMessageBox.confirm(
      "确认通过当前设计审批？通过后将进入后续采购审批流程。",
      "设计审批",
      {
        type: "warning",
        confirmButtonText: "审批通过",
        cancelButtonText: "取消",
      }
    );
    approving.value = true;
    await approveDesignOrder(requestId);
    ElMessage.success("设计审批已通过");
    await Promise.all([refreshCurrentDetail(), getList()]);
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error?.message || "审批失败");
  } finally {
    approving.value = false;
  }
}

async function handleResubmitDesignOrder() {
  const requestId = detailData.value?.requestId || currentDetailRequestId.value;
  if (!requestId || resubmitting.value) return;
  try {
    await ElMessageBox.confirm(
      "确认补充资料后重新提交当前设计订单审批？",
      "重新提交设计订单",
      {
        type: "warning",
        confirmButtonText: "重新提交",
        cancelButtonText: "取消",
      }
    );
    resubmitting.value = true;
    await resubmitDesignOrder(requestId);
    ElMessage.success("重新提交成功");
    await Promise.all([refreshCurrentDetail(), getList()]);
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error?.message || "重新提交失败");
  } finally {
    resubmitting.value = false;
  }
}

async function saveRowEdit(row = {}) {
  const materialMark = String(editDraft.materialMark || "").trim();
  const specification = String(editDraft.specification || "").trim();
  const modifyReason = String(editDraft.modifyReason || "").trim();
  if (!modifyReason) {
    ElMessage.warning("请填写修改原因");
    return;
  }
  if (materialMark === String(row.materialMark || "").trim() && specification === String(row.specification || "").trim()) {
    ElMessage.warning("未检测到变更");
    return;
  }
  savingItemId.value = row.id;
  try {
    await updateDesignOrderItem(row.id, {
      materialMark,
      specification,
      modifyReason,
    });
    ElMessage.success("修改成功");
    if (currentDetailRequestId.value) {
      await loadDetail(currentDetailRequestId.value);
    }
    resetEditDraft();
  } catch (error) {
    ElMessage.error(error?.message || "修改失败");
  } finally {
    savingItemId.value = null;
  }
}

async function saveIdleDecision(row = {}, candidate = {}, decision = "use") {
  const detailId = row.id;
  const draftId = detailData.value?.requestId;
  const scrapInventoryId = candidate.id;
  if ((!detailId && !row.isDraftItem) || (row.isDraftItem && !draftId) || !scrapInventoryId) return;

  const demandQuantity = toNumber(row.quantity);
  const availableQuantity = toNumber(candidate.availableQuantity);
  if (demandQuantity <= 0) {
    ElMessage.warning("明细数量必须大于0");
    return;
  }
  if (availableQuantity <= 0) {
    ElMessage.warning("当前闲置库存可用数量不足");
    return;
  }

  let usedQuantity = demandQuantity;
  if (decision === "partial") {
    const defaultQuantity = Math.min(
      toNumber(candidate.suggestedQuantity || candidate.availableQuantity),
      demandQuantity,
      availableQuantity
    );
    try {
      const { value } = await ElMessageBox.prompt("请输入本次使用的闲置料数量", "部分使用闲置料", {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        inputValue: defaultQuantity > 0 ? String(defaultQuantity) : "",
        inputType: "number",
        inputValidator: (value) => {
          const numberValue = toNumber(value);
          if (numberValue <= 0) return "使用数量必须大于0";
          if (numberValue > demandQuantity) return "使用数量不能超过需求数量";
          if (numberValue > availableQuantity) return "使用数量不能超过闲置库存可用数量";
          return true;
        }
      });
      usedQuantity = toNumber(value);
    } catch (error) {
      if (error === "cancel" || error === "close") return;
      throw error;
    }
  } else if (availableQuantity < demandQuantity) {
    ElMessage.warning("闲置库存数量不足，不能完全使用");
    return;
  }

  try {
    const payload = {
      decision,
      scrapInventoryId,
      usedQuantity,
      matchNote: candidate.matchNote || ""
    };
    if (row.isDraftItem) {
      await saveDesignOrderDraftItemScrapDecision(draftId, row.seq, payload);
    } else {
      await saveDesignOrderItemScrapDecision(detailId, payload);
    }
    ElMessage.success(decision === "partial" ? "已部分使用闲置料" : "已使用闲置料");
    await refreshCurrentDetail();
  } catch (error) {
    ElMessage.error(error?.message || "保存闲置料决策失败");
  }
}

async function skipIdleDecision(row = {}) {
  const draftId = detailData.value?.requestId;
  if (!row.id || (row.isDraftItem && !draftId)) return;
  try {
    await ElMessageBox.confirm("确认本明细不使用闲置料，继续正常下单？", "不使用闲置料", {
      type: "warning",
      confirmButtonText: "确定",
      cancelButtonText: "取消"
    });
    await saveRowScrapDecision(row, {
      decision: "skip",
      matchNote: "不使用闲置料"
    });
    ElMessage.success("已标记不使用闲置料");
    await refreshCurrentDetail();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error?.message || "保存闲置料决策失败");
  }
}

async function releaseIdleDecision(row = {}) {
  const draftId = detailData.value?.requestId;
  if (!row.id || (row.isDraftItem && !draftId)) return;
  try {
    await ElMessageBox.confirm("确认释放当前明细占用的闲置料？", "释放闲置料", {
      type: "warning",
      confirmButtonText: "确定",
      cancelButtonText: "取消"
    });
    await releaseRowScrapDecision(row);
    ElMessage.success("已释放闲置料");
    await refreshCurrentDetail();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error?.message || "释放闲置料失败");
  }
}

onMounted(() => {
  getList();
});
</script>

<style scoped>
.design-order-page {
  padding-bottom: 24px;
}

.design-order-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.design-order-toolbar__keyword {
  width: 320px;
  max-width: 100%;
}

.design-order-toolbar__status {
  width: 160px;
}

.design-order-table-wrap {
  border-radius: 16px;
  border: 1px solid #ebeef5;
  background: #ffffff;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.04);
}

.design-order-page__order-no {
  color: #f97316;
  font-weight: 600;
}

.design-order-page__time {
  color: #909399;
}

.design-source-tag,
.design-status-tag,
.detail-item-status {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 58px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 12px;
  line-height: 1.4;
  white-space: nowrap;
}

.design-source-tag.is-first-batch {
  color: #16a34a;
  background: #ebf9ef;
}

.design-source-tag.is-append {
  color: #2563eb;
  background: #ebf3ff;
}

.design-source-tag.is-customer-ecn {
  color: #ea580c;
  background: #fff2e8;
}

.design-source-tag.is-process-improve {
  color: #7c3aed;
  background: #f4edff;
}

.design-source-tag.is-abnormal {
  color: #dc2626;
  background: #feecec;
}

.design-status-tag.is-pending,
.detail-item-status.is-pending {
  color: #2563eb;
  background: #ebf3ff;
}

.design-status-tag.is-tracking,
.detail-item-status.is-tracking {
  color: #7c3aed;
  background: #f4edff;
}

.design-status-tag.is-completed,
.detail-item-status.is-completed {
  color: #16a34a;
  background: #ebf9ef;
}

.design-status-tag.is-cancelled {
  color: #dc2626;
  background: #feecec;
}

.detail-item-status.is-arrived {
  color: #ea580c;
  background: #fff2e8;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.detail-header__title {
  font-size: 28px;
  font-weight: 700;
  color: #f97316;
}

.detail-header__sub {
  margin-top: 6px;
  color: #7c8599;
  font-size: 13px;
}

.detail-header__status {
  padding-top: 8px;
  color: #1f2937;
  font-size: 16px;
  font-weight: 600;
}

:deep(.design-order-detail-dialog) {
  max-width: calc(100vw - 32px);
}

:deep(.design-order-detail-dialog .el-dialog__body) {
  max-height: calc(100vh - 132px);
  overflow: hidden;
}

.detail-body {
  padding-top: 4px;
}

.detail-section {
  margin-bottom: 22px;
}

.detail-section__title {
  margin-bottom: 14px;
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.progress-track {
  display: grid;
  grid-template-columns: repeat(9, minmax(0, 1fr));
  gap: 10px;
}

.progress-track__item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  text-align: center;
}

.progress-track__circle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 999px;
  border: 1px solid #d4d8e5;
  color: #9aa3b2;
  background: #f7f8fb;
  font-weight: 700;
}

.progress-track__circle.is-completed {
  border-color: #16a34a;
  color: #ffffff;
  background: #16a34a;
}

.progress-track__circle.is-current {
  border-color: #f97316;
  color: #ffffff;
  background: #f97316;
}

.progress-track__label {
  font-size: 12px;
  color: #98a2b3;
  line-height: 1.4;
}

.progress-track__label.is-completed {
  color: #16a34a;
}

.progress-track__label.is-current {
  color: #f97316;
  font-weight: 600;
}

.summary-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.summary-pill {
  padding: 8px 12px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
}

.summary-pill.is-completed {
  color: #16a34a;
  background: #ebf9ef;
}

.summary-pill.is-tracking {
  color: #7c3aed;
  background: #f4edff;
}

.summary-pill.is-arrived {
  color: #ea580c;
  background: #fff2e8;
}

.summary-pill.is-pending {
  color: #2563eb;
  background: #ebf3ff;
}

.detail-table-wrap {
  border: 1px solid #ebeef5;
  border-radius: 14px;
  overflow: hidden;
}

.detail-table-wrap :deep(.el-table__cell) {
  padding: 8px 0;
}

.detail-table-wrap :deep(.cell) {
  padding: 0 8px;
  line-height: 20px;
}

.detail-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.detail-actions__disabled {
  font-size: 12px;
  color: #909399;
}

.scrap-match-popover {
  display: grid;
  gap: 10px;
  color: #374151;
  font-size: 13px;
}

.scrap-match-popover__summary {
  color: #b45309;
  font-weight: 600;
}

.scrap-match-popover__item {
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}

.scrap-match-popover__title {
  margin-bottom: 4px;
  color: #111827;
  font-weight: 600;
}

.scrap-match-popover__note {
  margin-top: 4px;
  color: #6b7280;
}

.scrap-match-popover__actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 6px;
}

.scrap-match-popover__footer {
  display: flex;
  justify-content: flex-end;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}

.idle-decision-state {
  display: inline-flex;
  align-items: center;
}

.idle-release-link {
  margin-left: 4px;
}

.detail-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: #909399;
  font-size: 13px;
  flex-wrap: wrap;
}

.detail-footer__actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-left: auto;
}

@media (max-width: 768px) {
  .design-order-toolbar {
    align-items: stretch;
  }

  .design-order-toolbar__keyword,
  .design-order-toolbar__status {
    width: 100%;
  }

  .progress-track {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .detail-header {
    flex-direction: column;
  }
}
</style>

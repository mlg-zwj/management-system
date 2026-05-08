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
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="openDetail(scope.row)">详情</el-button>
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
      width="880px"
      destroy-on-close
      align-center
      class="design-order-detail-dialog"
    >
      <template #header>
        <div class="detail-header">
          <div>
            <div class="detail-header__title">{{ detailData?.orderNo || "-" }}</div>
            <div class="detail-header__sub">
              单号：{{ detailData?.orderNo || "-" }} · {{ detailData?.moldNo || "-" }} · {{ detailData?.sourceLabel || "-" }}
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
              <div
                v-for="node in detailData.nodes"
                :key="node.code"
                class="progress-track__item"
              >
                <div :class="['progress-track__circle', `is-${node.status}`]">
                  <span v-if="node.status === 'completed'">✓</span>
                  <span v-else>{{ node.step }}</span>
                </div>
                <div :class="['progress-track__label', `is-${node.status}`]">{{ node.label }}</div>
              </div>
            </div>
          </section>

          <section class="detail-section">
            <div class="detail-section__title">物料状态分布</div>
            <div class="summary-pills">
              <div class="summary-pill is-completed">已收货: {{ detailData.summary.completedCount }}项</div>
              <div class="summary-pill is-tracking">跟单中: {{ detailData.summary.trackingCount }}项</div>
              <div class="summary-pill is-arrived">已到货: {{ detailData.summary.arrivedCount }}项</div>
              <div class="summary-pill is-pending">待下单: {{ detailData.summary.pendingOrderCount }}项</div>
            </div>
          </section>

          <section class="detail-section">
            <div class="detail-section__title">物料明细</div>
            <div class="detail-table-wrap">
              <el-table :data="detailData.items" max-height="360">
                <el-table-column label="序号" width="70" align="center" prop="seq" />
                <el-table-column label="编码" min-width="110" prop="materialNo" />
                <el-table-column label="名称" min-width="120" prop="materialName" show-overflow-tooltip />
                <el-table-column label="材质" width="100" prop="materialMark" />
                <el-table-column label="规格" min-width="160" prop="specification" show-overflow-tooltip />
                <el-table-column label="数量" width="80" align="center" prop="quantity" />
                <el-table-column label="状态" width="110" align="center">
                  <template #default="{ row }">
                    <span :class="['detail-item-status', itemStatusClassName(row.statusLabel)]">
                      {{ row.statusLabel || "-" }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column label="供应商" min-width="110" prop="supplierName" show-overflow-tooltip />
              </el-table>
            </div>
          </section>

          <div class="detail-footer">
            创建：{{ formatFullTime(detailData.createdAt) }}
          </div>
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup name="DesignOrder">
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { getDesignOrderDetail, listDesignOrder } from "@/api/design/order";

const loading = ref(false);
const detailLoading = ref(false);
const detailOpen = ref(false);
const total = ref(0);
const orderList = ref([]);
const detailData = ref(null);
const queryParams = ref({
  pageNum: 1,
  pageSize: 20,
  keyword: "",
  status: "",
});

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
      quantity: item.quantity ?? 0,
      statusLabel: item.statusLabel ?? item.status_label ?? "",
      supplierName: item.supplierName ?? item.supplier_name ?? "",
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

async function openDetail(row = {}) {
  const requestId = row.requestId ?? row.id;
  if (!requestId) return;
  detailOpen.value = true;
  detailLoading.value = true;
  detailData.value = null;
  try {
    const response = await getDesignOrderDetail(requestId);
    detailData.value = normalizeDetail(response.data || response || {});
  } catch (error) {
    detailOpen.value = false;
    ElMessage.error(error?.message || "加载设计订单详情失败");
  } finally {
    detailLoading.value = false;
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

.detail-footer {
  display: flex;
  justify-content: flex-end;
  color: #909399;
  font-size: 13px;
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

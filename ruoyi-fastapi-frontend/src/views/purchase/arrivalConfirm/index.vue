<template>
  <div class="purchase-arrival-page">
    <section class="page-header">
      <div>
        <h1 class="page-title">到货确认</h1>
      </div>
      <div class="page-actions">
        <el-button type="primary" icon="Refresh" :loading="loading" @click="getList">刷新</el-button>
      </div>
    </section>

    <section class="search-card">
      <el-form ref="queryRef" :model="queryParams" :inline="true">
        <el-form-item label="发货单号" prop="deliveryNo">
          <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="采购订单" prop="purchaseOrderNo">
          <el-input v-model="queryParams.purchaseOrderNo" placeholder="请输入采购订单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="供应商" prop="partnerId">
          <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable filterable style="width: 220px">
            <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="到货状态" prop="arrivalStatus">
          <el-select v-model="queryParams.arrivalStatus" placeholder="请选择状态" clearable style="width: 180px">
            <el-option label="待到货确认" value="pending_arrival_confirm" />
            <el-option label="部分到货确认" value="partial_arrival_confirmed" />
            <el-option label="到货确认完成" value="arrival_confirmed" />
          </el-select>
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
          <div class="list-card__title">到货确认列表</div>
          <div class="list-card__desc">一行一张发货单，先确认到货数量，再进入入库确认页处理合格入库。</div>
        </div>
      </div>

      <el-table v-loading="loading" :data="arrivalList" class="arrival-table">
        <el-table-column prop="deliveryNo" label="发货单号" min-width="170" />
        <el-table-column prop="purchaseOrderNo" label="采购来源" min-width="170" show-overflow-tooltip />
        <el-table-column prop="partnerName" label="供应商" min-width="160" show-overflow-tooltip />
        <el-table-column prop="deliveryQty" label="发货总数量" min-width="110" />
        <el-table-column prop="arrivalConfirmedQty" label="已确认到货" min-width="120" />
        <el-table-column prop="arrivalExceptionQty" label="到货异常量" min-width="120" />
        <el-table-column prop="pendingArrivalQty" label="待确认数量" min-width="120" />
        <el-table-column prop="pendingInboundQty" label="待入库数量" min-width="120" />
        <el-table-column label="预计到货" min-width="140">
          <template #default="{ row }">{{ parseTime(row.expectedArrivalTime, "{y}-{m}-{d}") || "-" }}</template>
        </el-table-column>
        <el-table-column label="到货状态" min-width="130">
          <template #default="{ row }">
            <el-tag :type="arrivalTagType(row.arrivalStatus)">{{ row.arrivalStatusLabel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="220">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDrawer(row)">到货确认</el-button>
            <el-button link type="primary" :disabled="Number(row.pendingInboundQty || 0) <= 0" @click="openInbound(row)">进入入库</el-button>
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
    </section>

    <el-drawer v-model="drawerOpen" :title="drawerTitle" size="68%" destroy-on-close @closed="resetDrawer">
      <div v-loading="drawerLoading" class="drawer-body">
        <template v-if="detail">
          <section class="summary-grid">
            <div class="summary-item">
              <span class="summary-item__label">发货单号</span>
              <span class="summary-item__value">{{ detail.deliveryNo }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">供应商</span>
              <span class="summary-item__value">{{ detail.partnerName || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">发货总数量</span>
              <span class="summary-item__value">{{ detail.deliveryQty }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">物流单号</span>
              <span class="summary-item__value">{{ detail.logisticsNo || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">发货时间</span>
              <span class="summary-item__value">{{ parseTime(detail.deliveryTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">预计到货</span>
              <span class="summary-item__value">{{ parseTime(detail.expectedArrivalTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">到货状态</span>
              <span class="summary-item__value">{{ detail.arrivalStatusLabel }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">已入库</span>
              <span class="summary-item__value">{{ detail.receivedQty }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">已退回</span>
              <span class="summary-item__value">{{ detail.returnQty }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">待入库</span>
              <span class="summary-item__value">{{ detail.pendingInboundQty }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">异常记录数</span>
              <span class="summary-item__value">{{ detail.exceptionCount }}</span>
            </div>
          </section>

          <el-form :model="form" label-width="100px" class="arrival-form">
            <el-form-item label="确认备注">
              <el-input v-model="form.remark" placeholder="请输入到货说明，可留空" />
            </el-form-item>
          </el-form>

          <el-table :data="form.confirmDetails" border class="detail-table" max-height="520">
            <el-table-column prop="purchaseOrderNo" label="采购单号" min-width="170" show-overflow-tooltip />
            <el-table-column prop="moldNo" label="模具号" min-width="120" show-overflow-tooltip />
            <el-table-column prop="materialNo" label="零件号" min-width="120" show-overflow-tooltip />
            <el-table-column prop="materialName" label="物料" min-width="160" show-overflow-tooltip />
            <el-table-column prop="deliveryQty" label="发货数量" width="100" />
            <el-table-column prop="arrivalConfirmedQty" label="累计到货" width="100" />
            <el-table-column prop="arrivalExceptionQty" label="累计异常" width="100" />
            <el-table-column prop="pendingArrivalQty" label="待确认" width="100" />
            <el-table-column prop="receivedQty" label="已入库" width="100" />
            <el-table-column prop="returnQty" label="已退回" width="100" />
            <el-table-column prop="pendingInboundQty" label="待入库" width="100" />
            <el-table-column label="本次到货" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.confirmedArrivalQty" :precision="3" :min="0" :max="Number(row.pendingArrivalQty || 0)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="缺失数量" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.missingQty" :precision="3" :min="0" :max="Number(row.pendingArrivalQty || 0)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="破损数量" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.damagedQty" :precision="3" :min="0" :max="Number(row.pendingArrivalQty || 0)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="备注" min-width="180">
              <template #default="{ row }">
                <el-input v-model="row.remark" placeholder="可填写缺失/破损说明" />
              </template>
            </el-table-column>
          </el-table>

          <div class="drawer-actions">
            <el-button type="primary" :loading="confirming" @click="submitArrival">提交到货确认</el-button>
            <el-button :disabled="Number(detail.pendingInboundQty || 0) <= 0" @click="openInbound(detail)">进入入库</el-button>
          </div>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script setup name="PurchaseArrivalConfirm">
import { computed, getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { listPartner } from "@/api/system/partner";
import {
  confirmPurchaseArrival,
  getPurchaseArrivalConfirmDetail,
  listPurchaseArrivalConfirm,
} from "@/api/purchase/arrivalConfirm";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const loading = ref(false);
const total = ref(0);
const arrivalList = ref([]);
const partnerOptions = ref([]);
const drawerOpen = ref(false);
const drawerLoading = ref(false);
const confirming = ref(false);
const activeRow = ref(null);
const detail = ref(null);
const form = ref(createEmptyForm());
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  deliveryNo: undefined,
  purchaseOrderId: undefined,
  purchaseOrderNo: undefined,
  partnerId: undefined,
  arrivalStatus: undefined,
});

function createEmptyForm() {
  return {
    remark: "",
    confirmDetails: [],
  };
}

function normalizeRow(source = {}) {
  return {
    id: Number(source.id || 0),
    deliveryNo: source.deliveryNo ?? source.delivery_no ?? "",
    purchaseOrderNo: source.purchaseOrderNo ?? source.purchase_order_no ?? "",
    partnerName: source.partnerName ?? source.partner_name ?? "",
    deliveryTime: source.deliveryTime ?? source.delivery_time,
    expectedArrivalTime: source.expectedArrivalTime ?? source.expected_arrival_time,
    deliveryQty: Number(source.deliveryQty ?? source.delivery_qty ?? 0),
    arrivalConfirmedQty: Number(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty ?? 0),
    arrivalExceptionQty: Number(source.arrivalExceptionQty ?? source.arrival_exception_qty ?? 0),
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0),
    receivedQty: Number(source.receivedQty ?? source.received_qty ?? 0),
    returnQty: Number(source.returnQty ?? source.return_qty ?? 0),
    pendingInboundQty: Number(source.pendingInboundQty ?? source.pending_inbound_qty ?? 0),
    arrivalStatus: source.arrivalStatus ?? source.arrival_status ?? "pending_arrival_confirm",
    arrivalStatusLabel: source.arrivalStatusLabel ?? source.arrival_status_label ?? "待到货确认",
  };
}

function normalizeDetail(source = {}) {
  return {
    id: Number(source.id || 0),
    deliveryNo: source.deliveryNo ?? source.delivery_no ?? "",
    purchaseOrderNo: source.purchaseOrderNo ?? source.purchase_order_no ?? "",
    partnerName: source.partnerName ?? source.partner_name ?? "",
    logisticsNo: source.logisticsNo ?? source.logistics_no ?? "",
    deliveryTime: source.deliveryTime ?? source.delivery_time,
    expectedArrivalTime: source.expectedArrivalTime ?? source.expected_arrival_time,
    deliveryQty: Number(source.deliveryQty ?? source.delivery_qty ?? 0),
    arrivalConfirmedQty: Number(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty ?? 0),
    arrivalExceptionQty: Number(source.arrivalExceptionQty ?? source.arrival_exception_qty ?? 0),
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0),
    receivedQty: Number(source.receivedQty ?? source.received_qty ?? 0),
    returnQty: Number(source.returnQty ?? source.return_qty ?? 0),
    pendingInboundQty: Number(source.pendingInboundQty ?? source.pending_inbound_qty ?? 0),
    arrivalStatus: source.arrivalStatus ?? source.arrival_status ?? "pending_arrival_confirm",
    arrivalStatusLabel: source.arrivalStatusLabel ?? source.arrival_status_label ?? "待到货确认",
    exceptionCount: Number(source.exceptionCount ?? source.exception_count ?? 0),
    details: (source.details || []).map(item => ({
      deliveryId: Number(source.id || 0),
      deliveryDetailId: Number(item.id || 0),
      purchaseOrderNo: item.purchaseOrderNo ?? item.purchase_order_no ?? "",
      moldNo: item.moldNo ?? item.mold_no ?? "",
      partNo: item.partNo ?? item.part_no ?? "",
      materialName: item.materialName ?? item.material_name ?? "",
      materialNo: item.materialNo ?? item.material_no ?? "",
      specification: item.specification ?? "",
      deliveryQty: Number(item.deliveryQty ?? item.delivery_qty ?? 0),
      arrivalConfirmedQty: Number(item.arrivalConfirmedQty ?? item.arrival_confirmed_qty ?? 0),
      arrivalExceptionQty: Number(item.arrivalExceptionQty ?? item.arrival_exception_qty ?? 0),
      pendingArrivalQty: Number(item.pendingArrivalQty ?? item.pending_arrival_qty ?? 0),
      receivedQty: Number(item.receivedQty ?? item.received_qty ?? 0),
      returnQty: Number(item.returnQty ?? item.return_qty ?? 0),
      pendingInboundQty: Number(item.pendingInboundQty ?? item.pending_inbound_qty ?? 0),
      confirmedArrivalQty: 0,
      missingQty: 0,
      damagedQty: 0,
      remark: "",
    })),
  };
}

const drawerTitle = computed(() => activeRow.value?.deliveryNo ? `到货确认 · ${activeRow.value.deliveryNo}` : "到货确认");

function arrivalTagType(status) {
  const map = {
    pending_arrival_confirm: "warning",
    partial_arrival_confirmed: "warning",
    arrival_confirmed: "success",
    cancelled: "info",
  };
  return map[status] || "info";
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 2 });
  partnerOptions.value = response.rows || [];
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseArrivalConfirm(queryParams.value);
    arrivalList.value = (response.rows || []).map(item => normalizeRow(item));
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.purchaseOrderId = undefined;
  queryParams.value.purchaseOrderNo = undefined;
  handleQuery();
}

function resetDrawer() {
  activeRow.value = null;
  detail.value = null;
  form.value = createEmptyForm();
}

async function openDrawer(row) {
  activeRow.value = row;
  drawerOpen.value = true;
  drawerLoading.value = true;
  try {
    const response = await getPurchaseArrivalConfirmDetail(row.id);
    detail.value = normalizeDetail(response.data || response || {});
    form.value = {
      remark: "",
      confirmDetails: detail.value.details,
    };
  } catch (error) {
    drawerOpen.value = false;
    ElMessage.error(error?.message || "加载到货确认详情失败");
  } finally {
    drawerLoading.value = false;
  }
}

async function submitArrival() {
  const confirmDetails = form.value.confirmDetails.filter(item => Number(item.confirmedArrivalQty || 0) > 0 || Number(item.missingQty || 0) > 0 || Number(item.damagedQty || 0) > 0);
  if (!confirmDetails.length) {
    ElMessage.warning("请至少填写一条到货确认数量");
    return;
  }
  const invalidItem = confirmDetails.find(item => Number(item.confirmedArrivalQty || 0) + Number(item.missingQty || 0) + Number(item.damagedQty || 0) > Number(item.pendingArrivalQty || 0));
  if (invalidItem) {
    ElMessage.warning(`物料 ${invalidItem.materialName || invalidItem.deliveryDetailId} 的本次确认数量不能超过待确认数量`);
    return;
  }
  confirming.value = true;
  try {
    const response = await confirmPurchaseArrival(activeRow.value.id, {
      remark: form.value.remark,
      confirmDetails: confirmDetails.map(item => ({
        deliveryDetailId: item.deliveryDetailId,
        confirmedArrivalQty: Number(item.confirmedArrivalQty || 0),
        missingQty: Number(item.missingQty || 0),
        damagedQty: Number(item.damagedQty || 0),
        remark: item.remark,
      })),
    });
    ElMessage.success(response?.msg || "到货确认成功");
    await getList();
    await openDrawer(activeRow.value);
  } catch (error) {
    ElMessage.error(error?.message || "提交到货确认失败");
  } finally {
    confirming.value = false;
  }
}

function openInbound(row = {}) {
  const deliveryId = row.deliveryId ?? row.id ?? activeRow.value?.id;
  if (!deliveryId) {
    ElMessage.warning("缺少发货单ID，无法进入入库");
    return;
  }
  router.push({
    path: "/warehouse/inbound",
    query: {
      supplierEntry: "1",
      deliveryId: String(deliveryId),
      t: String(Date.now()),
    },
  });
}

function applyWorkbenchFocus() {
  const focus = String(route.query.focus || "").trim();
  if (focus !== "arrival") {
    return;
  }
  if (!route.query.deliveryId) {
    queryParams.value.arrivalStatus = "pending_arrival_confirm";
  }
  if (route.query.deliveryNo) {
    queryParams.value.deliveryNo = String(route.query.deliveryNo);
  }
  ElMessage.info("当前从采购工作台进入，请优先确认在途发货单的到货情况。");
}

function applyOrderFocus() {
  if (route.query.orderId && !queryParams.value.purchaseOrderId) {
    queryParams.value.purchaseOrderId = Number(route.query.orderId);
  }
  if (route.query.orderNo && !queryParams.value.purchaseOrderNo) {
    queryParams.value.purchaseOrderNo = String(route.query.orderNo);
  }
}

onMounted(async () => {
  await getPartnerOptions();
  applyOrderFocus();
  applyWorkbenchFocus();
  await getList();
  const deliveryId = Number(route.query.deliveryId);
  if (!deliveryId) {
    return;
  }
  const matched = arrivalList.value.find(item => item.id === deliveryId);
  if (matched) {
    await openDrawer(matched);
  }
});
</script>

<style scoped>
.purchase-arrival-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.page-header,
.search-card,
.list-card {
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
}

.page-eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.page-title {
  margin: 10px 0 12px;
  font-size: 30px;
  line-height: 1.1;
  color: #111827;
}

.page-desc {
  margin: 0;
  max-width: 840px;
  color: #4b5563;
  line-height: 1.7;
}

.search-card,
.list-card {
  margin-top: 18px;
  padding: 20px;
}

.list-card__header {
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

.arrival-table :deep(.el-table__cell) {
  padding-top: 10px;
  padding-bottom: 10px;
}

.drawer-body {
  min-height: 100%;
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

.arrival-form {
  margin-bottom: 16px;
}

.drawer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 16px;
}

@media (max-width: 1200px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .page-header {
    flex-direction: column;
    padding: 16px;
  }

  .search-card,
  .list-card {
    padding: 16px;
  }
}
</style>

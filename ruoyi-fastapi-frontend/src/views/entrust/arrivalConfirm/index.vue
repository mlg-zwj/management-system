<template>
  <div class="entrust-arrival-page">
    <section class="search-card">
      <el-form ref="queryRef" :model="queryParams" :inline="true">
        <el-form-item label="发货单号" prop="shipmentNo">
          <el-input v-model="queryParams.shipmentNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="委外工单" prop="orderNo">
          <el-input v-model="queryParams.orderNo" placeholder="请输入委外工单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="加工方" prop="supplierId">
          <el-select v-model="queryParams.supplierId" placeholder="请选择加工方" clearable filterable style="width: 220px">
            <el-option v-for="item in supplierOptions" :key="item.id" :label="item.name" :value="item.id" />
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
          <div class="list-card__title">委外成品到货确认</div>
          <div class="list-card__desc">采购人员先确认到货数量，再由仓储人员入库确认（与采购到货确认流程一致）。</div>
        </div>
      </div>

      <el-table v-loading="loading" :data="arrivalList" class="arrival-table">
        <el-table-column prop="shipmentNo" label="发货单号" min-width="170" />
        <el-table-column prop="orderNo" label="委外工单" min-width="170" show-overflow-tooltip />
        <el-table-column prop="supplierName" label="加工方" min-width="160" show-overflow-tooltip />
        <el-table-column prop="outsourceTypeLabel" label="委外类型" min-width="110" />
        <el-table-column prop="deliveryQty" label="发货总数量" min-width="110" />
        <el-table-column prop="arrivalConfirmedQty" label="已确认到货" min-width="120" />
        <el-table-column prop="arrivalExceptionQty" label="到货异常量" min-width="120" />
        <el-table-column prop="pendingArrivalQty" label="待确认数量" min-width="120" />
        <el-table-column prop="pendingInboundQty" label="待入库数量" min-width="120" />
        <el-table-column label="发货时间" min-width="140">
          <template #default="{ row }">{{ parseTime(row.deliveryTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
        </el-table-column>
        <el-table-column label="到货状态" min-width="130">
          <template #default="{ row }">
            <el-tag :type="arrivalTagType(row.arrivalStatus)">{{ row.arrivalStatusLabel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="220">
          <template #default="{ row }">
            <el-button link type="primary" :disabled="!canConfirmArrival(row)" @click="openDrawer(row)">到货确认</el-button>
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

    <el-drawer v-model="drawerOpen" :title="drawerTitle" size="72%" destroy-on-close @closed="resetDrawer">
      <div v-loading="drawerLoading" class="drawer-body">
        <template v-if="detail">
          <section class="summary-grid">
            <div class="summary-item">
              <span class="summary-item__label">发货单号</span>
              <span class="summary-item__value">{{ detail.shipmentNo }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">加工方</span>
              <span class="summary-item__value">{{ detail.supplierName || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">委外类型</span>
              <span class="summary-item__value">{{ detail.outsourceTypeLabel || "-" }}</span>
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
              <span class="summary-item__label">到货状态</span>
              <span class="summary-item__value">{{ detail.arrivalStatusLabel }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">已入库</span>
              <span class="summary-item__value">{{ detail.inboundReceivedQty }}</span>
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
              <span class="summary-item__label">异常总数量</span>
              <span class="summary-item__value">{{ detail.arrivalExceptionQty }}</span>
            </div>
          </section>

          <el-form :model="form" label-width="100px" class="arrival-form">
            <el-form-item label="确认备注">
              <el-input v-model="form.remark" placeholder="请输入到货说明，可留空" />
            </el-form-item>
          </el-form>

          <el-table :data="form.confirmDetails" border class="detail-table" max-height="520">
            <el-table-column prop="orderNo" label="委外工单" min-width="150" show-overflow-tooltip />
            <el-table-column prop="moldNo" label="模具号" min-width="120" show-overflow-tooltip />
            <el-table-column prop="partNo" label="零件编号" min-width="120" show-overflow-tooltip />
            <el-table-column prop="partName" label="零件名称" min-width="160" show-overflow-tooltip />
            <el-table-column prop="isEndOperationLabel" label="末道工序" width="90" />
            <el-table-column prop="deliveryQty" label="发货数量" width="100" />
            <el-table-column prop="arrivalConfirmedQty" label="累计收货" width="100" />
            <el-table-column prop="pendingArrivalQty" label="待确认" width="100" />
            <el-table-column prop="returnQty" label="已退回" width="100" />
            <el-table-column prop="pendingInboundQty" label="待入库" width="100" />
            <el-table-column label="本次到货" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.confirmedArrivalQty" :min="0" :max="Number(row.pendingArrivalQty || 0)" :disabled="!canConfirmArrival(detail)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="缺失数量" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.missingQty" :min="0" :max="Number(row.pendingArrivalQty || 0)" :disabled="!canConfirmArrival(detail)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="破损数量" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.damagedQty" :min="0" :max="Number(row.pendingArrivalQty || 0)" :disabled="!canConfirmArrival(detail)" style="width: 100%" />
              </template>
            </el-table-column>
            <el-table-column label="备注" min-width="180">
              <template #default="{ row }">
                <el-input v-model="row.remark" placeholder="可填写缺失/破损说明" :disabled="!canConfirmArrival(detail)" />
              </template>
            </el-table-column>
          </el-table>

          <div class="drawer-actions">
            <el-button type="primary" :loading="confirming" :disabled="!canConfirmArrival(detail)" @click="submitArrival">提交到货确认</el-button>
            <el-button :disabled="Number(detail.pendingInboundQty || 0) <= 0" @click="openInbound(detail)">进入入库</el-button>
          </div>
        </template>
      </div>
    </el-drawer>

    <el-drawer v-model="inboundOpen" :title="inboundTitle" size="68%" destroy-on-close @closed="resetInbound">
      <div v-loading="inboundLoading" class="drawer-body">
        <template v-if="inboundDetail">
          <section class="summary-grid">
            <div class="summary-item">
              <span class="summary-item__label">发货单号</span>
              <span class="summary-item__value">{{ inboundDetail.shipmentNo }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">委外类型</span>
              <span class="summary-item__value">{{ inboundDetail.outsourceTypeLabel || "-" }}</span>
            </div>
            <div class="summary-item">
              <span class="summary-item__label">待入库总量</span>
              <span class="summary-item__value">{{ inboundDetail.pendingInboundQty }}</span>
            </div>
          </section>

          <el-table :data="inboundForm.inboundDetails" border max-height="520">
            <el-table-column prop="partNo" label="零件编号" min-width="120" />
            <el-table-column prop="partName" label="零件名称" min-width="160" />
            <el-table-column prop="isEndOperationLabel" label="末道工序" width="90" />
            <el-table-column prop="arrivalConfirmedQty" label="已确认到货" width="110" />
            <el-table-column prop="inboundReceivedQty" label="已入库" width="90" />
            <el-table-column prop="pendingInboundQty" label="待入库" width="90" />
            <el-table-column label="本次入库" width="120">
              <template #default="{ row }">
                <el-input-number v-model="row.inboundQty" :min="0" :max="Number(row.pendingInboundQty || 0)" style="width: 100%" />
              </template>
            </el-table-column>
          </el-table>

          <div class="drawer-actions">
            <el-button type="primary" :loading="inboundConfirming" @click="submitInbound">提交入库确认</el-button>
          </div>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script setup name="EntrustArrivalConfirm">
import { computed, getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useRoute } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import {
  confirmEntrustArrival,
  confirmEntrustInbound,
  getEntrustArrivalConfirmDetail,
  listEntrustArrivalConfirm,
  listEntrustArrivalSuppliers,
} from "@/api/entrust/arrivalConfirm";

const { proxy } = getCurrentInstance();
const route = useRoute();

const loading = ref(false);
const total = ref(0);
const arrivalList = ref([]);
const supplierOptions = ref([]);
const drawerOpen = ref(false);
const drawerLoading = ref(false);
const confirming = ref(false);
const activeRow = ref(null);
const detail = ref(null);
const form = ref(createEmptyForm());

const inboundOpen = ref(false);
const inboundLoading = ref(false);
const inboundConfirming = ref(false);
const inboundDetail = ref(null);
const inboundForm = ref({ inboundDetails: [] });

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  shipmentNo: undefined,
  orderNo: undefined,
  supplierId: undefined,
  arrivalStatus: undefined,
});

function createEmptyForm() {
  return { remark: "", confirmDetails: [] };
}

function normalizeRow(source = {}) {
  return {
    id: Number(source.id || 0),
    shipmentNo: source.shipmentNo ?? source.shipment_no ?? "",
    orderNo: source.orderNo ?? source.order_no ?? "",
    supplierName: source.supplierName ?? source.supplier_name ?? "",
    outsourceTypeLabel: source.outsourceTypeLabel ?? source.outsource_type_label ?? "",
    deliveryQty: Number(source.deliveryQty ?? source.delivery_qty ?? 0),
    arrivalConfirmedQty: Number(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty ?? 0),
    arrivalExceptionQty: Number(source.arrivalExceptionQty ?? source.arrival_exception_qty ?? 0),
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0),
    pendingInboundQty: Number(source.pendingInboundQty ?? source.pending_inbound_qty ?? 0),
    deliveryTime: source.deliveryTime ?? source.delivery_time,
    arrivalStatus: source.arrivalStatus ?? source.arrival_status,
    arrivalStatusLabel: source.arrivalStatusLabel ?? source.arrival_status_label ?? "待到货确认",
  };
}

function normalizeDetail(source = {}) {
  return {
    id: Number(source.id || 0),
    shipmentNo: source.shipmentNo ?? source.shipment_no ?? "",
    orderNo: source.orderNo ?? source.order_no ?? "",
    supplierName: source.supplierName ?? source.supplier_name ?? "",
    outsourceTypeLabel: source.outsourceTypeLabel ?? source.outsource_type_label ?? "",
    logisticsNo: source.logisticsNo ?? source.logistics_no ?? "",
    deliveryTime: source.deliveryTime ?? source.delivery_time,
    deliveryQty: Number(source.deliveryQty ?? source.delivery_qty ?? 0),
    arrivalConfirmedQty: Number(source.arrivalConfirmedQty ?? source.arrival_confirmed_qty ?? 0),
    arrivalExceptionQty: Number(source.arrivalExceptionQty ?? source.arrival_exception_qty ?? 0),
    pendingArrivalQty: Number(source.pendingArrivalQty ?? source.pending_arrival_qty ?? 0),
    pendingInboundQty: Number(source.pendingInboundQty ?? source.pending_inbound_qty ?? 0),
    inboundReceivedQty: Number(source.inboundReceivedQty ?? source.inbound_received_qty ?? 0),
    returnQty: Number(source.returnQty ?? source.return_qty ?? 0),
    arrivalStatus: source.arrivalStatus ?? source.arrival_status,
    arrivalStatusLabel: source.arrivalStatusLabel ?? source.arrival_status_label ?? "待到货确认",
    details: (source.details || []).map(item => ({
      shipmentLineId: Number(item.id || 0),
      orderNo: item.orderNo ?? item.order_no ?? source.orderNo ?? "",
      moldNo: item.moldNo ?? item.mold_no ?? "",
      partNo: item.partNo ?? item.part_no ?? "",
      partName: item.partName ?? item.part_name ?? "",
      isEndOperationLabel: item.isEndOperationLabel ?? item.is_end_operation_label ?? "-",
      deliveryQty: Number(item.deliveryQty ?? item.delivery_qty ?? 0),
      arrivalConfirmedQty: Number(item.arrivalConfirmedQty ?? item.arrival_confirmed_qty ?? 0),
      arrivalExceptionQty: Number(item.arrivalExceptionQty ?? item.arrival_exception_qty ?? 0),
      pendingArrivalQty: Number(item.pendingArrivalQty ?? item.pending_arrival_qty ?? 0),
      inboundReceivedQty: Number(item.inboundReceivedQty ?? item.inbound_received_qty ?? 0),
      returnQty: Number(item.returnQty ?? item.return_qty ?? 0),
      pendingInboundQty: Number(item.pendingInboundQty ?? item.pending_inbound_qty ?? 0),
      confirmedArrivalQty: 0,
      missingQty: 0,
      damagedQty: 0,
      remark: "",
    })),
  };
}

const drawerTitle = computed(() => activeRow.value?.shipmentNo ? `到货确认 · ${activeRow.value.shipmentNo}` : "到货确认");
const inboundTitle = computed(() => inboundDetail.value?.shipmentNo ? `仓储入库 · ${inboundDetail.value.shipmentNo}` : "仓储入库");

function arrivalTagType(status) {
  const map = {
    pending_arrival_confirm: "warning",
    partial_arrival_confirmed: "warning",
    arrival_confirmed: "success",
  };
  return map[status] || "info";
}

function canConfirmArrival(row = {}) {
  return row.arrivalStatus !== "arrival_confirmed" && Number(row.pendingArrivalQty || 0) > 0;
}

async function getSupplierOptions() {
  const response = await listEntrustArrivalSuppliers();
  supplierOptions.value = response.data || [];
}

async function getList() {
  loading.value = true;
  try {
    const response = await listEntrustArrivalConfirm(queryParams.value);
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
  handleQuery();
}

function resetDrawer() {
  activeRow.value = null;
  detail.value = null;
  form.value = createEmptyForm();
}

function resetInbound() {
  inboundDetail.value = null;
  inboundForm.value = { inboundDetails: [] };
}

async function openDrawer(row) {
  activeRow.value = row;
  drawerOpen.value = true;
  drawerLoading.value = true;
  try {
    const response = await getEntrustArrivalConfirmDetail(row.id);
    detail.value = normalizeDetail(response.data || response || {});
    form.value = { remark: "", confirmDetails: detail.value.details };
  } catch (error) {
    drawerOpen.value = false;
    ElMessage.error(error?.message || "加载到货确认详情失败");
  } finally {
    drawerLoading.value = false;
  }
}

async function submitArrival() {
  if (!canConfirmArrival(detail.value)) {
    ElMessage.warning("当前发货单已完成到货确认");
    return;
  }
  const confirmDetails = form.value.confirmDetails.filter(
    item => Number(item.confirmedArrivalQty || 0) > 0 || Number(item.missingQty || 0) > 0 || Number(item.damagedQty || 0) > 0
  );
  if (!confirmDetails.length) {
    ElMessage.warning("请至少填写一条到货确认数量");
    return;
  }
  confirming.value = true;
  try {
    const response = await confirmEntrustArrival(activeRow.value.id, {
      remark: form.value.remark,
      confirmDetails: confirmDetails.map(item => ({
        shipmentLineId: item.shipmentLineId,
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

async function openInbound(row = {}) {
  const shipmentId = row.id ?? activeRow.value?.id;
  if (!shipmentId) {
    ElMessage.warning("缺少发货单ID");
    return;
  }
  inboundOpen.value = true;
  inboundLoading.value = true;
  try {
    const response = await getEntrustArrivalConfirmDetail(shipmentId);
    inboundDetail.value = normalizeDetail(response.data || response || {});
    inboundForm.value = {
      inboundDetails: inboundDetail.value.details
        .filter(item => Number(item.pendingInboundQty || 0) > 0)
        .map(item => ({
          shipmentLineId: item.shipmentLineId,
          partNo: item.partNo,
          partName: item.partName,
          isEndOperationLabel: item.isEndOperationLabel,
          arrivalConfirmedQty: item.arrivalConfirmedQty,
          inboundReceivedQty: item.inboundReceivedQty,
          pendingInboundQty: item.pendingInboundQty,
          inboundQty: 0,
        })),
    };
  } catch (error) {
    inboundOpen.value = false;
    ElMessage.error(error?.message || "加载入库详情失败");
  } finally {
    inboundLoading.value = false;
  }
}

async function submitInbound() {
  const shipmentId = inboundDetail.value?.id;
  const inboundDetails = (inboundForm.value.inboundDetails || []).filter(item => Number(item.inboundQty || 0) > 0);
  if (!shipmentId || !inboundDetails.length) {
    ElMessage.warning("请至少填写一条入库数量");
    return;
  }
  inboundConfirming.value = true;
  try {
    const response = await confirmEntrustInbound(shipmentId, {
      inboundDetails: inboundDetails.map(item => ({
        shipmentLineId: item.shipmentLineId,
        inboundQty: Number(item.inboundQty || 0),
      })),
    });
    ElMessage.success(response?.msg || "入库确认成功");
    inboundOpen.value = false;
    await getList();
    if (drawerOpen.value && activeRow.value) {
      await openDrawer(activeRow.value);
    }
  } catch (error) {
    ElMessage.error(error?.message || "提交入库确认失败");
  } finally {
    inboundConfirming.value = false;
  }
}

onMounted(async () => {
  await getSupplierOptions();
  if (route.query.shipmentNo) {
    queryParams.value.shipmentNo = String(route.query.shipmentNo);
  }
  await getList();
  const shipmentId = Number(route.query.shipmentId);
  if (shipmentId) {
    const matched = arrivalList.value.find(item => item.id === shipmentId);
    if (matched) {
      if (route.query.mode === "inbound") {
        await openInbound(matched);
      } else {
        await openDrawer(matched);
      }
    }
  }
});
</script>

<style scoped>
.entrust-arrival-page {
  min-height: calc(100vh - 84px);
  padding: 20px;
  background: linear-gradient(180deg, #f7f8fb 0%, #eef2f7 100%);
}

.search-card,
.list-card {
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.search-card {
  padding: 20px;
}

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
</style>

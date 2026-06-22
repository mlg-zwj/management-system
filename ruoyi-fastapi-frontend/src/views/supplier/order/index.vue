<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="订单号" prop="orderNo">
        <el-input v-model="queryParams.orderNo" placeholder="请输入订单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="接单状态" prop="supplierConfirmStatus">
        <el-select v-model="queryParams.supplierConfirmStatus" placeholder="请选择" clearable style="width: 160px">
          <el-option label="待接单" :value="0" />
          <el-option label="已接单" :value="1" />
          <el-option label="已拒绝" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="orderList">
      <el-table-column label="订单号" align="center" prop="orderNo" width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
      <el-table-column label="预计到货" align="center" prop="expectedDate" width="120">
        <template #default="scope">{{ parseTime(scope.row.expectedDate, "{y}-{m}-{d}") }}</template>
      </el-table-column>
      <el-table-column label="金额" align="center" prop="totalAmount" width="110" />
      <el-table-column label="已发" align="center" width="90">
        <template #default="scope">{{ formatNumber(scope.row.deliveryQuantity ?? scope.row.delivery_quantity) }}</template>
      </el-table-column>
      <el-table-column label="待发" align="center" width="90">
        <template #default="scope">{{ formatNumber(scope.row.pendingDeliveryQuantity ?? scope.row.pending_delivery_quantity) }}</template>
      </el-table-column>
      <el-table-column label="接单状态" align="center" prop="supplierConfirmStatus" width="120">
        <template #default="scope">
          <el-tag v-if="isAcceptedOrder(scope.row)" type="success">已接单</el-tag>
          <el-tag v-else-if="Number(scope.row.supplierConfirmStatus ?? scope.row.supplier_confirm_status ?? 0) === 2" type="danger">已拒绝</el-tag>
          <el-tag v-else type="warning">待接单</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="承诺交期" align="center" prop="supplierPromisedDeliveryDate" width="120">
        <template #default="scope">{{ parseTime(scope.row.supplierPromisedDeliveryDate, "{y}-{m}-{d}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="撤单确认" align="center" width="160">
        <template #default="scope">
          <el-tooltip v-if="scope.row.hasPendingCancelConfirm" :content="scope.row.pendingProcessRequestReason || '采购发起撤单确认'" placement="top">
            <el-tag type="warning">待确认</el-tag>
          </el-tooltip>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="备注" align="center" prop="supplierConfirmRemark" min-width="160" show-overflow-tooltip />
      <el-table-column label="操作" align="center" width="430" fixed="right">
        <template #default="scope">
          <el-button link type="primary" @click="openDetail(scope.row)">详情/进度</el-button>
          <el-button v-if="isAcceptedOrder(scope.row)" link type="success" @click="openShipmentFromOrder(scope.row)">发货</el-button>
          <el-button link type="primary" @click="openOrderConversation(scope.row)">会话</el-button>
          <template v-if="scope.row.hasPendingCancelConfirm">
            <el-button link type="success" @click="handleProcessConfirm(scope.row, 'not_processed')">未加工，可撤单</el-button>
            <el-button link type="danger" @click="handleProcessConfirm(scope.row, 'processed')">已加工，不可撤</el-button>
          </template>
          <el-button v-if="Number(scope.row.supplierConfirmStatus ?? scope.row.supplier_confirm_status ?? 0) === 0" link type="success" @click="handleAccept(scope.row)">确认接单</el-button>
          <el-button v-if="Number(scope.row.supplierConfirmStatus ?? scope.row.supplier_confirm_status ?? 0) === 0" link type="danger" @click="handleReject(scope.row)">拒绝</el-button>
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

    <el-dialog title="采购订单详情" v-model="detailOpen" width="1120px" append-to-body>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="订单号">{{ detailForm.orderNo }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.partnerName }}</el-descriptions-item>
        <el-descriptions-item label="预计到货">{{ parseTime(detailForm.expectedDate, "{y}-{m}-{d}") }}</el-descriptions-item>
        <el-descriptions-item label="承诺交期">{{ parseTime(detailForm.supplierPromisedDeliveryDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
      </el-descriptions>
      <div class="order-detail-actions">
        <el-button
          v-if="isAcceptedOrder(detailForm)"
          type="success"
          :disabled="selectedDetailRows.length === 0"
          @click="openShipmentFromSelectedDetails"
        >
          发货所选明细
        </el-button>
      </div>
      <el-button v-if="isAcceptedOrder(detailForm)" type="warning" @click="openExceptionDialog">提交异常/延期</el-button>
      <el-table
        ref="detailTableRef"
        :data="detailList"
        border
        style="margin-top: 12px"
        @selection-change="handleDetailSelectionChange"
      >
        <el-table-column
          v-if="isAcceptedOrder(detailForm)"
          type="selection"
          width="48"
          :selectable="isDetailSelectable"
        />
        <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
        <el-table-column label="零件号" align="center" prop="partNo" min-width="180" show-overflow-tooltip />
        <el-table-column label="物料" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格" align="center" prop="specification" width="140" show-overflow-tooltip />
        <el-table-column label="数量" align="center" prop="quantity" width="90" />
        <el-table-column label="已入库" align="center" prop="receivedQuantity" width="90" />
        <el-table-column label="已发" align="center" prop="supplierDeliveryQuantity" width="90" />
        <el-table-column label="已退回" align="center" prop="supplierReturnQuantity" width="90" />
        <el-table-column label="待供" align="center" prop="supplyRemainingQuantity" width="90" />
        <el-table-column label="完成度" align="center" prop="supplierProgressPercent" width="100">
          <template #default="scope">{{ Number(scope.row.supplierProgressPercent || 0) }}%</template>
        </el-table-column>
        <el-table-column label="预计完成" align="center" prop="supplierEstFinishTime" width="140">
          <template #default="scope">{{ parseTime(scope.row.supplierEstFinishTime, "{y}-{m}-{d}") }}</template>
        </el-table-column>
        <el-table-column label="最新到货" align="center" prop="latestExpectedDate" width="140">
          <template #default="scope">{{ parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") }}</template>
        </el-table-column>
        <el-table-column label="延期" align="center" prop="delayFlag" width="80">
          <template #default="scope">
            <el-tag v-if="scope.row.delayFlag === 1" type="danger">延期</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="120">
          <template #default="scope">
            <el-button link type="primary" @click="openProgress(scope.row)">更新进度</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog title="按订单明细发货" v-model="shipmentOpen" width="1080px" append-to-body>
      <el-form ref="shipmentRef" :model="shipmentForm" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="物流单号">
              <el-input v-model="shipmentForm.logisticsNo" placeholder="请输入物流单号或送货单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货">
              <el-date-picker v-model="shipmentForm.expectedArrivalTime" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="送货去向">
              <el-select v-model="selectedDestinationKey" placeholder="请选择本次发货的收货去向" filterable style="width: 100%">
                <el-option
                  v-for="item in shipmentDestinationOptions"
                  :key="item.key"
                  :label="destinationLabel(item)"
                  :value="item.key"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-table v-loading="shipmentLoading" :data="filteredShipmentDetailList" border max-height="420">
          <el-table-column label="订单号" prop="orderNo" width="160" show-overflow-tooltip />
          <el-table-column label="模具号" prop="moldNo" width="130" show-overflow-tooltip />
          <el-table-column label="零件/物料号" prop="materialNo" min-width="160" show-overflow-tooltip />
          <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" width="130" show-overflow-tooltip />
          <el-table-column label="订单数量" prop="quantity" width="90" />
          <el-table-column label="已发" prop="deliveredQuantity" width="90" />
          <el-table-column label="剩余可发" prop="remainingQuantity" width="100" />
          <el-table-column label="本次发货" width="150">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.deliveryQty"
                :precision="3"
                :min="0"
                :max="Number(scope.row.remainingQuantity || 0)"
                style="width: 100%"
              />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="shipmentLoading" @click="submitShipment">确定发货</el-button>
        <el-button @click="shipmentOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog title="更新物料进度" v-model="progressOpen" width="520px" append-to-body>
      <el-form ref="progressRef" :model="progressForm" label-width="120px">
        <el-form-item label="完成度">
          <el-input-number v-model="progressForm.supplierProgressPercent" :min="0" :max="100" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="预计完成时间">
          <el-date-picker v-model="progressForm.supplierEstFinishTime" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="最新到货时间">
          <el-date-picker v-model="progressForm.latestExpectedDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="延期原因">
          <el-input v-model="progressForm.delayReason" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="progressForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitProgress">确定</el-button>
        <el-button @click="progressOpen = false">取消</el-button>
      </template>
    </el-dialog>
    <el-dialog title="确认接单" v-model="acceptOpen" width="520px" append-to-body>
      <el-form ref="acceptRef" :model="acceptForm" :rules="acceptRules" label-width="120px">
        <el-form-item label="采购订单">
          <el-input :model-value="acceptOrder.orderNo" disabled />
        </el-form-item>
        <el-form-item label="要求交期">
          <el-input :model-value="parseTime(acceptOrder.expectedDate, '{y}-{m}-{d}') || '-'" disabled />
        </el-form-item>
        <el-form-item label="承诺交期" prop="promisedDeliveryDate">
          <el-date-picker
            v-model="acceptForm.promisedDeliveryDate"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="acceptForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="acceptLoading" @click="submitAccept">确定接单</el-button>
        <el-button @click="acceptOpen = false">取消</el-button>
      </template>
    </el-dialog>
    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="supplier"
      title="采购订单会话"
      :resolve-payload="conversationResolvePayload"
      :list-params="conversationListParams"
      @supplier-order-confirmed="getList"
    />
  </div>
</template>

<script setup name="SupplierOrder">
import { computed, getCurrentInstance, nextTick, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";
import { confirmSupplierProcess } from "@/api/supplierProcessConfirm";
import {
  addSupplierDelivery,
  listSupplierDeliveryAvailableDestinations,
  listSupplierDeliveryAvailableDetails,
} from "@/api/supplier/delivery";
import {
  acceptSupplierPurchaseOrder,
  getSupplierPurchaseOrder,
  listSupplierPurchaseOrder,
  rejectSupplierPurchaseOrder,
  updateSupplierPurchaseOrderProgress,
} from "@/api/supplier/order";

const { proxy } = getCurrentInstance();

const loading = ref(false);
const showSearch = ref(true);
const orderList = ref([]);
const detailList = ref([]);
const total = ref(0);
const detailOpen = ref(false);
const progressOpen = ref(false);
const shipmentOpen = ref(false);
const shipmentLoading = ref(false);
const acceptOpen = ref(false);
const acceptLoading = ref(false);
const detailTableRef = ref(null);
const acceptRef = ref(null);
const detailForm = ref({});
const progressForm = ref({});
const acceptOrder = ref({});
const acceptForm = ref({ promisedDeliveryDate: "", remark: "" });
const shipmentForm = ref(createShipmentForm());
const currentDetailId = ref(undefined);
const selectedDetailRows = ref([]);
const selectedDestinationKey = ref("");
const shipmentDestinationList = ref([]);
const shipmentDetailList = ref([]);
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationListParams = ref({});
const queryParams = ref({ pageNum: 1, pageSize: 10, orderNo: undefined, supplierConfirmStatus: undefined });
const acceptRules = {
  promisedDeliveryDate: [{ required: true, message: "请选择供应商承诺交期", trigger: "change" }],
};

const shipmentDestinationOptions = computed(() =>
  shipmentDestinationList.value.map(item => ({
    ...item,
    key: buildDestinationKey(item),
  }))
);

const filteredShipmentDetailList = computed(() => {
  if (!selectedDestinationKey.value) {
    return [];
  }
  return shipmentDetailList.value.filter(item => buildDestinationKey(item) === selectedDestinationKey.value);
});

function createShipmentForm() {
  return {
    logisticsNo: "",
    expectedArrivalTime: "",
  };
}

function numberValue(value, fallback = 0) {
  const result = Number(value);
  return Number.isFinite(result) ? result : fallback;
}

function formatNumber(value) {
  return Number(numberValue(value, 0).toFixed(3)).toString();
}

function isAcceptedOrder(row = {}) {
  return Number(row.supplierConfirmStatus ?? row.supplier_confirm_status ?? 0) === 1;
}

function isDetailSelectable(row = {}) {
  return isAcceptedOrder(detailForm.value) && numberValue(row.supplyRemainingQuantity ?? row.supply_remaining_quantity) > 0;
}

function handleDetailSelectionChange(rows) {
  selectedDetailRows.value = rows || [];
}

function normalizeDetail(source = {}) {
  return {
    ...source,
    id: source.id ?? source.orderDetailId ?? source.order_detail_id,
    moldNo: source.moldNo ?? source.mold_no,
    partNo: source.materialNo ?? source.material_no ?? source.partNo ?? source.part_no,
    materialName: source.materialName ?? source.material_name,
    receivedQuantity: source.receivedQuantity ?? source.received_quantity ?? source.inboundQuantity ?? source.inbound_quantity,
    supplierDeliveryQuantity: source.supplierDeliveryQuantity ?? source.supplier_delivery_quantity ?? 0,
    supplierReturnQuantity: source.supplierReturnQuantity ?? source.supplier_return_quantity ?? 0,
    supplyRemainingQuantity: source.supplyRemainingQuantity ?? source.supply_remaining_quantity ?? 0,
    supplierProgressPercent: source.supplierProgressPercent ?? source.supplier_progress_percent,
    supplierEstFinishTime: source.supplierEstFinishTime ?? source.supplier_est_finish_time,
    latestExpectedDate: source.latestExpectedDate ?? source.latest_expected_date,
    delayFlag: source.delayFlag ?? source.delay_flag,
  };
}

function normalizeAvailableDetail(item = {}) {
  const remainingQuantity = numberValue(item.remainingQuantity ?? item.remaining_quantity);
  return {
    id: item.orderDetailId ?? item.order_detail_id,
    orderId: item.orderId ?? item.order_id,
    orderNo: item.orderNo ?? item.order_no,
    moldNo: item.moldNo ?? item.mold_no,
    materialNo: item.materialNo ?? item.material_no ?? item.partNo ?? item.part_no,
    materialName: item.materialName ?? item.material_name,
    specification: item.specification,
    sourceDirectDeliveryId: item.sourceDirectDeliveryId ?? item.source_direct_delivery_id,
    receiveMode: item.receiveMode ?? item.receive_mode,
    receiveSiteId: item.receiveSiteId ?? item.receive_site_id,
    receiveSiteName: item.receiveSiteName ?? item.receive_site_name,
    receiveSiteType: item.receiveSiteType ?? item.receive_site_type,
    receiverPartnerId: item.receiverPartnerId ?? item.receiver_partner_id,
    receiverPartnerName: item.receiverPartnerName ?? item.receiver_partner_name,
    receiverAddress: item.receiverAddress ?? item.receiver_address,
    quantity: numberValue(item.quantity),
    deliveredQuantity: numberValue(item.deliveredQuantity ?? item.delivered_quantity),
    returnedQuantity: numberValue(item.returnedQuantity ?? item.returned_quantity),
    remainingQuantity,
    deliveryQty: remainingQuantity,
  };
}

function buildDestinationKey(item = {}) {
  if (item.key) return item.key;
  if (item.destinationKey) return item.destinationKey;
  const receiveMode = item.receiveMode ?? "";
  const receiveSiteId = item.receiveSiteId ?? 0;
  if (receiveMode === "direct_to_outsource" && !receiveSiteId) {
    const receiverKey = item.receiverPartnerId ? `partner:${item.receiverPartnerId}` : item.receiverPartnerName || item.receiverAddress || "";
    if (receiverKey) {
      return `${receiveMode}:external:${receiverKey}`;
    }
  }
  return `${receiveMode}:${receiveSiteId || 0}`;
}

function destinationLabel(item = {}) {
  const receiveModeMap = {
    company_warehouse: "本厂收货",
    direct_to_outsource: "委外直发",
  };
  const receiveModeLabel = receiveModeMap[item.receiveMode] || item.receiveMode || "未设置方式";
  const receiverLabel = item.receiveSiteName || item.receiverPartnerName || item.receiverAddress || "未设置收货方";
  return `${receiveModeLabel} / ${receiverLabel} / ${item.receiverAddress || "未设置地址"}`;
}

function ensureSelectedDestination() {
  const options = shipmentDestinationOptions.value;
  if (options.some(item => item.key === selectedDestinationKey.value)) {
    return;
  }
  selectedDestinationKey.value = options[0]?.key || "";
}

async function getList() {
  loading.value = true;
  try {
    const response = await listSupplierPurchaseOrder(queryParams.value);
    orderList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function openDetail(row) {
  const response = await getSupplierPurchaseOrder(row.id);
  detailForm.value = response.data || {};
  detailList.value = (detailForm.value.detailList || detailForm.value.detail_list || []).map(item => normalizeDetail(item));
  selectedDetailRows.value = [];
  detailOpen.value = true;
  await nextTick();
  detailTableRef.value?.clearSelection?.();
}

async function loadShipmentOptions(orderId, selectedIds = []) {
  shipmentLoading.value = true;
  try {
    const query = { orderId, limit: 500 };
    const [destinationResponse, detailResponse] = await Promise.all([
      listSupplierDeliveryAvailableDestinations(query),
      listSupplierDeliveryAvailableDetails(query),
    ]);
    const selectedIdSet = new Set(selectedIds.map(item => String(item)));
    shipmentDetailList.value = (detailResponse.rows || [])
      .map(item => normalizeAvailableDetail(item))
      .filter(item => selectedIdSet.size === 0 || selectedIdSet.has(String(item.id)))
      .filter(item => numberValue(item.remainingQuantity) > 0);
    const availableDestinationKeys = new Set(shipmentDetailList.value.map(item => buildDestinationKey(item)));
    shipmentDestinationList.value = (destinationResponse.rows || []).filter(item =>
      availableDestinationKeys.has(buildDestinationKey(item))
    );
    ensureSelectedDestination();
  } finally {
    shipmentLoading.value = false;
  }
}

async function openShipmentFromOrder(row) {
  if (!isAcceptedOrder(row)) {
    ElMessage.warning("供应商接单后才能发货");
    return;
  }
  if (!detailForm.value.id || Number(detailForm.value.id) !== Number(row.id)) {
    await openDetail(row);
  }
  const selectableIds = detailList.value
    .filter(item => numberValue(item.supplyRemainingQuantity) > 0)
    .map(item => item.id);
  await openShipmentDialog(row.id, selectableIds);
}

async function openShipmentFromSelectedDetails() {
  if (!isAcceptedOrder(detailForm.value)) {
    ElMessage.warning("供应商接单后才能发货");
    return;
  }
  const selectedIds = selectedDetailRows.value.map(item => item.id).filter(Boolean);
  if (!selectedIds.length) {
    ElMessage.warning("请选择需要发货的明细");
    return;
  }
  await openShipmentDialog(detailForm.value.id, selectedIds);
}

async function openShipmentDialog(orderId, selectedIds = []) {
  shipmentForm.value = createShipmentForm();
  selectedDestinationKey.value = "";
  shipmentDestinationList.value = [];
  shipmentDetailList.value = [];
  shipmentOpen.value = true;
  await loadShipmentOptions(orderId, selectedIds);
  if (!shipmentDetailList.value.length) {
    ElMessage.warning("当前所选明细没有剩余可发数量");
  }
}

function openOrderConversation(row = {}) {
  const orderId = row.id ?? row.orderId ?? row.order_id;
  if (!orderId) {
    ElMessage.warning("缺少采购订单信息");
    return;
  }
  conversationResolvePayload.value = {
    bizStage: "order",
    orderId,
  };
  conversationListParams.value = { orderId };
  conversationOpen.value = true;
}

async function handleAccept(row) {
  acceptOrder.value = row;
  acceptForm.value = {
    promisedDeliveryDate: row.expectedDate ? parseTime(row.expectedDate, "{y}-{m}-{d}") : "",
    remark: "",
  };
  acceptOpen.value = true;
  await nextTick();
  acceptRef.value?.clearValidate?.();
}

async function submitAccept() {
  await acceptRef.value?.validate?.();
  acceptLoading.value = true;
  try {
    await acceptSupplierPurchaseOrder(acceptOrder.value.id, acceptForm.value);
    ElMessage.success("接单成功");
    acceptOpen.value = false;
    await getList();
  } finally {
    acceptLoading.value = false;
  }
}

async function handleReject(row) {
  const { value } = await ElMessageBox.prompt(`请输入拒绝 "${row.orderNo}" 的原因`, "拒绝接单", {
    inputType: "textarea",
    inputValidator: (text) => Boolean(String(text || "").trim()) || "请填写拒单原因",
  });
  await rejectSupplierPurchaseOrder(row.id, { remark: String(value || "").trim() });
  ElMessage.success("已拒绝");
  getList();
}

async function handleProcessConfirm(row, processedResult) {
  const confirmId = row.pendingProcessConfirmId ?? row.pending_process_confirm_id;
  if (!confirmId) {
    ElMessage.warning("未找到待确认的撤单任务，请刷新后重试");
    return;
  }
  const actionText = processedResult === "not_processed" ? "未加工，可撤单" : "已加工，不可撤单";
  await ElMessageBox.confirm(`确认提交“${actionText}”？`, "撤单确认", { type: "warning" });
  await confirmSupplierProcess({
    confirmId,
    processedResult,
    supplierRemark: actionText,
  });
  ElMessage.success("确认成功");
  getList();
}

function openProgress(row) {
  currentDetailId.value = row.id;
  progressForm.value = {
    supplierProgressPercent: row.supplierProgressPercent ?? 0,
    supplierEstFinishTime: row.supplierEstFinishTime,
    latestExpectedDate: row.latestExpectedDate,
    delayReason: row.delayReason,
    remark: row.remark,
  };
  progressOpen.value = true;
}

async function submitProgress() {
  await updateSupplierPurchaseOrderProgress(currentDetailId.value, progressForm.value);
  ElMessage.success("更新成功");
  progressOpen.value = false;
  if (detailForm.value.id) await openDetail(detailForm.value);
}

function getSelectedDestination() {
  return shipmentDestinationOptions.value.find(item => item.key === selectedDestinationKey.value) || null;
}

async function submitShipment() {
  const destination = getSelectedDestination();
  if (!destination) {
    ElMessage.warning("请先选择送货去向");
    return;
  }
  const selectedDetails = filteredShipmentDetailList.value.filter(item => numberValue(item.deliveryQty) > 0);
  if (!selectedDetails.length) {
    ElMessage.warning("请填写本次发货数量");
    return;
  }
  const invalidDetail = selectedDetails.find(item => numberValue(item.deliveryQty) > numberValue(item.remainingQuantity));
  if (invalidDetail) {
    ElMessage.warning(`物料 ${invalidDetail.materialName || invalidDetail.materialNo} 的发货数量不能超过剩余可发数量`);
    return;
  }
  shipmentLoading.value = true;
  try {
    await addSupplierDelivery({
      ...shipmentForm.value,
      receiveMode: destination.receiveMode,
      receiveSiteId: destination.receiveSiteId,
      receiveSiteName: destination.receiveSiteName,
      receiveSiteType: destination.receiveSiteType,
      receiverPartnerId: destination.receiverPartnerId,
      receiverPartnerName: destination.receiverPartnerName,
      receiverAddress: destination.receiverAddress,
      detailList: selectedDetails.map(item => ({
        purchaseOrderId: item.orderId,
        purchaseOrderDetailId: item.id,
        receiveMode: item.receiveMode || destination.receiveMode,
        receiveSiteId: item.receiveSiteId ?? destination.receiveSiteId,
        sourceDirectDeliveryId: item.sourceDirectDeliveryId,
        deliveryQty: numberValue(item.deliveryQty),
      })),
    });
    ElMessage.success("发货成功");
    shipmentOpen.value = false;
    if (detailForm.value.id) {
      await openDetail(detailForm.value);
    }
    await getList();
  } finally {
    shipmentLoading.value = false;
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

getList();
</script>

<style scoped>
.order-detail-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>

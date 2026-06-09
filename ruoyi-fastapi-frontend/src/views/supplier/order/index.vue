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
      <el-table-column label="接单状态" align="center" prop="supplierConfirmStatus" width="120">
        <template #default="scope">
          <el-tag v-if="scope.row.supplierConfirmStatus === 1" type="success">已接单</el-tag>
          <el-tag v-else-if="scope.row.supplierConfirmStatus === 2" type="danger">已拒绝</el-tag>
          <el-tag v-else type="warning">待接单</el-tag>
        </template>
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
          <el-button link type="primary" @click="openOrderConversation(scope.row)">会话</el-button>
          <template v-if="scope.row.hasPendingCancelConfirm">
            <el-button link type="success" @click="handleProcessConfirm(scope.row, 'not_processed')">未加工，可撤单</el-button>
            <el-button link type="danger" @click="handleProcessConfirm(scope.row, 'processed')">已加工，不可撤</el-button>
          </template>
          <el-button v-if="scope.row.supplierConfirmStatus === 0" link type="success" @click="handleAccept(scope.row)">确认接单</el-button>
          <el-button v-if="scope.row.supplierConfirmStatus === 0" link type="danger" @click="handleReject(scope.row)">拒绝</el-button>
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
      </el-descriptions>
      <el-table :data="detailList" border style="margin-top: 16px">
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
import { getCurrentInstance, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";
import { confirmSupplierProcess } from "@/api/supplierProcessConfirm";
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
const detailForm = ref({});
const progressForm = ref({});
const currentDetailId = ref(undefined);
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationListParams = ref({});
const queryParams = ref({ pageNum: 1, pageSize: 10, orderNo: undefined, supplierConfirmStatus: undefined });

function normalizeDetail(source = {}) {
  return {
    ...source,
    moldNo: source.moldNo ?? source.mold_no,
    partNo: source.materialNo ?? source.material_no ?? source.partNo ?? source.part_no,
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
  detailOpen.value = true;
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
  await ElMessageBox.confirm(`确认接单 "${row.orderNo}" 吗？`, "提示", { type: "warning" });
  await acceptSupplierPurchaseOrder(row.id, { remark: "" });
  ElMessage.success("接单成功");
  getList();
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

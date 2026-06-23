<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="订单号" prop="orderNo">
        <el-input v-model="queryParams.orderNo" placeholder="请输入订单号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable style="width: 200px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="接单状态" prop="supplierConfirmStatus">
        <el-select v-model="queryParams.supplierConfirmStatus" placeholder="请选择接单状态" clearable style="width: 150px">
          <el-option label="待接单" :value="0" />
          <el-option label="已接单" :value="1" />
          <el-option label="已拒绝" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item label="订单状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择订单状态" clearable style="width: 150px">
          <el-option label="待接单" :value="0" />
          <el-option label="执行中" :value="1" />
          <el-option label="到货中" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item label="交期" prop="dateRange">
        <el-date-picker
          v-model="dateRange"
          value-format="YYYY-MM-DD"
          type="daterange"
          range-separator="-"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          style="width: 240px"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="orderList">
      <el-table-column label="订单号" align="center" prop="orderNo" width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" width="150" show-overflow-tooltip />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="180" show-overflow-tooltip />
      <el-table-column label="收货方式" align="center" prop="receiveMode" width="130">
        <template #default="scope">
          <el-tag v-if="scope.row.receiveMode === 'direct_to_outsource'" type="warning">直送委外</el-tag>
          <el-tag v-else>本公司仓库</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="收货方" align="center" prop="receivePartyName" min-width="160" show-overflow-tooltip>
        <template #default="scope">{{ scope.row.receivePartyName || "本公司" }}</template>
      </el-table-column>
      <el-table-column label="供应商接单" align="center" prop="supplierConfirmStatus" width="120">
        <template #default="scope">
          <el-tag v-if="scope.row.supplierConfirmStatus === 1" type="success">已接单</el-tag>
          <el-tag v-else-if="scope.row.supplierConfirmStatus === 2" type="danger">已拒绝</el-tag>
          <el-tag v-else type="warning">待接单</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="撤单反馈" align="center" width="150">
        <template #default="scope">
          <el-tooltip v-if="scope.row.hasCancelConfirm" :content="cancelConfirmTooltip(scope.row)" placement="top">
            <el-tag :type="cancelConfirmTagType(scope.row)">
              {{ scope.row.cancelConfirmStatusLabel || "-" }}
            </el-tag>
          </el-tooltip>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="执行阶段" align="center" prop="currentStageLabel" width="120">
        <template #default="scope">
          <el-tag :type="executionStageTagType(scope.row.currentStageCode)">{{ scope.row.currentStageLabel || "-" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="执行数量" align="center" min-width="260">
        <template #default="scope">
          <div class="execution-quantity">
            <span>订 {{ formatQuantity(scope.row.orderedQuantity) }}</span>
            <span>本厂：发 {{ formatQuantity(orderFactoryDelivery(scope.row)) }} / 到 {{ formatQuantity(orderFactoryArrival(scope.row)) }} / 入 {{ formatQuantity(orderFactoryInbound(scope.row)) }} / 退 {{ formatQuantity(orderSupplierReturn(scope.row)) }}</span>
            <span>委外：发 {{ formatQuantity(orderOutsourceDelivery(scope.row)) }} / 外协收 {{ formatQuantity(orderOutsourceProcessor(scope.row)) }} / 公司确 {{ formatQuantity(orderOutsourceCompany(scope.row)) }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="订单金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="预计到货" align="center" prop="expectedDate" width="120">
        <template #default="scope"><span>{{ parseTime(scope.row.expectedDate, "{y}-{m}-{d}") }}</span></template>
      </el-table-column>
      <el-table-column label="交期风险" align="center" width="130">
        <template #default="scope">
          <el-tag :type="deliveryRiskTagType(scope.row.deliveryRiskStatus)">
            {{ scope.row.deliveryRiskLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="交期变化" align="center" width="150">
        <template #default="scope">
          <el-tag v-if="Number(scope.row.delayFlag || 0) === 1" type="danger">
            延期至 {{ parseTime(scope.row.latestExpectedDate, "{m}-{d}") || "--" }}
          </el-tag>
          <span v-else>{{ scope.row.latestExpectedDate ? parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") : "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="采购员" align="center" prop="buyerName" width="100" />
      <el-table-column label="联系方式" align="center" prop="buyerPhone" width="140" />
      <el-table-column label="操作" align="center" width="290" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="openDetail(scope.row)" v-hasPermi="['purchase:order:list']" />
          </el-tooltip>
          <el-tooltip content="供应商会话" placement="top">
            <el-button link type="primary" icon="ChatDotRound" @click="openOrderConversation(scope.row)" />
          </el-tooltip>
          <el-tooltip v-if="canHandleRejectTransfer(scope.row)" content="处理拒单" placement="top">
            <el-button link type="danger" icon="Switch" @click="openRejectTransfer(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip v-if="canTrackExecution(scope.row)" content="执行跟进" placement="top">
            <el-button link type="primary" icon="Right" @click="openExecution(scope.row)" v-hasPermi="['purchase:order:list']" />
          </el-tooltip>
          <el-tooltip v-if="Number(scope.row.supplierConfirmStatus ?? scope.row.supplier_confirm_status ?? 0) !== 0" content="申请撤单" placement="top">
            <el-button link type="warning" icon="DocumentRemove" @click="requestCancelConfirm(scope.row)" v-hasPermi="['supplierProcessConfirm:create']" />
          </el-tooltip>
          <el-tooltip content="执行撤单" placement="top">
            <el-button link type="danger" icon="CircleClose" @click="executeCancel(scope.row)" v-hasPermi="['supplierProcessConfirm:cancel']" />
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="处理供应商拒单" v-model="rejectTransferOpen" width="900px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="原订单">{{ rejectTransferForm.sourceOrderNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="拒单供应商">{{ rejectTransferForm.rejectedSupplierName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="拒单原因">{{ rejectTransferForm.rejectReason || "-" }}</el-descriptions-item>
        <el-descriptions-item label="推荐供应商">{{ rejectTransferForm.recommendedSupplierName || "无可用备选" }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="rejectTransferForm.details || []" border style="margin-top: 16px">
        <el-table-column label="物料编码" prop="materialNo" width="140" />
        <el-table-column label="物料名称" prop="materialName" min-width="160" />
        <el-table-column label="规格" prop="specification" min-width="160" />
        <el-table-column label="数量" prop="transferQuantity" width="100" />
      </el-table>
      <el-form label-width="110px" style="margin-top: 16px">
        <el-form-item label="转单供应商">
          <el-select v-model="rejectTransferSubmit.supplierId" filterable style="width: 100%">
            <el-option
              v-for="item in rejectTransferForm.candidates || []"
              :key="item.supplierId"
              :label="`${item.rankNo || '-'} / ${item.supplierName}`"
              :value="item.supplierId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="rejectTransferSubmit.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :disabled="!rejectTransferSubmit.supplierId" @click="submitRejectTransfer">确认转单</el-button>
        <el-button @click="rejectTransferOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog title="采购订单详情" v-model="detailOpen" width="1180px" top="6vh" class="purchase-order-detail-dialog" append-to-body>
      <el-skeleton :loading="detailLoading" animated>
        <template #default>
          <el-descriptions :column="3" border class="detail-summary">
            <el-descriptions-item label="订单号">{{ detailForm.orderNo || "-" }}</el-descriptions-item>
            <el-descriptions-item label="采购申请号">{{ detailForm.requestNo || "-" }}</el-descriptions-item>
            <el-descriptions-item label="合同号">{{ detailForm.contractNo || "-" }}</el-descriptions-item>
            <el-descriptions-item label="项目号">{{ detailForm.projectNo || "-" }}</el-descriptions-item>
            <el-descriptions-item label="模具号">{{ detailForm.moldNo || "-" }}</el-descriptions-item>
            <el-descriptions-item label="供应商">{{ detailForm.partnerName || "-" }}</el-descriptions-item>
            <el-descriptions-item label="收货方式">{{ detailForm.receiveModeLabel || "-" }}</el-descriptions-item>
            <el-descriptions-item label="收货方">{{ detailForm.receivePartyName || "-" }}</el-descriptions-item>
            <el-descriptions-item label="供应商接单">{{ detailForm.supplierConfirmStatusLabel || "-" }}</el-descriptions-item>
            <el-descriptions-item label="接单时间">{{ parseTime(detailForm.supplierConfirmTime, "{y}-{m}-{d} {h}:{i}") || "-" }}</el-descriptions-item>
            <el-descriptions-item label="接单人">{{ detailForm.supplierConfirmUserName || "-" }}</el-descriptions-item>
            <el-descriptions-item label="当前阶段">{{ detailForm.currentStageLabel || "-" }}</el-descriptions-item>
            <el-descriptions-item label="采购员">{{ detailForm.buyerName || "-" }}</el-descriptions-item>
            <el-descriptions-item label="联系方式">{{ detailForm.buyerPhone || "-" }}</el-descriptions-item>
            <el-descriptions-item label="下单日期">{{ parseTime(detailForm.orderDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
            <el-descriptions-item label="预计到货">{{ parseTime(detailForm.expectedDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
            <el-descriptions-item label="最新交期">{{ parseTime(detailForm.latestExpectedDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
            <el-descriptions-item label="交期风险">
              <el-tag :type="deliveryRiskTagType(detailForm.deliveryRiskStatus)">{{ detailForm.deliveryRiskLabel || "-" }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="订单金额">{{ detailForm.totalAmount ?? "-" }}</el-descriptions-item>
            <el-descriptions-item label="供应商反馈" :span="3">{{ detailForm.supplierConfirmRemark || "-" }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="3">{{ detailForm.remark || "-" }}</el-descriptions-item>
          </el-descriptions>

          <el-table :data="detailRows" border style="margin-top: 16px" max-height="420">
            <el-table-column type="index" label="序号" width="60" align="center" />
            <el-table-column label="物料编码" prop="materialNo" width="140" show-overflow-tooltip />
            <el-table-column label="物料名称" prop="materialName" min-width="160" show-overflow-tooltip />
            <el-table-column label="材质" prop="materialMark" width="120" show-overflow-tooltip />
            <el-table-column label="规格型号" prop="specification" width="160" show-overflow-tooltip />
            <el-table-column label="单位" prop="unit" width="80" />
            <el-table-column label="订购数量" width="110">
              <template #default="scope">{{ formatQuantity(scope.row.quantity) }}</template>
            </el-table-column>
            <el-table-column label="执行数量" min-width="260">
              <template #default="scope">
                <div class="execution-quantity execution-quantity--detail">
                  <span>本厂：发 {{ formatQuantity(scope.row.factoryDeliveryQuantity) }} / 到 {{ formatQuantity(scope.row.factoryArrivalQuantity) }} / 入 {{ formatQuantity(scope.row.factoryInboundQuantity) }} / 退 {{ formatQuantity(scope.row.supplierReturnQuantity) }}</span>
                  <span>委外：发 {{ formatQuantity(scope.row.outsourceDeliveryQuantity) }} / 外协收 {{ formatQuantity(scope.row.outsourceProcessorQuantity) }} / 公司确 {{ formatQuantity(scope.row.outsourceCompanyQuantity) }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="单价" prop="unitPrice" width="120" />
            <el-table-column label="小计" prop="totalPrice" width="120" />
            <el-table-column label="供应商完成度" width="120">
              <template #default="scope">{{ Number(scope.row.supplierProgressPercent || 0) }}%</template>
            </el-table-column>
            <el-table-column label="供应商预计完成" width="150">
              <template #default="scope">{{ parseTime(scope.row.supplierEstFinishTime, "{y}-{m}-{d}") || "-" }}</template>
            </el-table-column>
            <el-table-column label="最新预计到货" width="150">
              <template #default="scope">{{ parseTime(scope.row.latestExpectedDate, "{y}-{m}-{d}") || "-" }}</template>
            </el-table-column>
            <el-table-column label="图纸" width="130">
              <template #default="scope">
                <el-tag :type="drawingStatusTagType(scope.row.drawingStatus)" size="small">{{ scope.row.drawingStatusLabel || "-" }}</el-tag>
                <el-button v-if="scope.row.drawingPreviewUrl" link type="primary" icon="View" @click="openDrawingPreview(scope.row)">预览</el-button>
              </template>
            </el-table-column>
            <el-table-column label="是否延期" width="100">
              <template #default="scope">
                <el-tag v-if="Number(scope.row.delayFlag || 0) === 1" type="danger">延期</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="延期原因" prop="delayReason" min-width="160" show-overflow-tooltip />
            <el-table-column label="备注" prop="remark" min-width="160" show-overflow-tooltip />
            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openDeliveryPlan(row)">送货计划</el-button>
              </template>
            </el-table-column>
          </el-table>
        </template>
      </el-skeleton>
    </el-dialog>
    <PurchaseDrawingPreviewDialog v-model="drawingPreviewOpen" :drawing="drawingPreviewRow || {}" />
    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="purchase"
      title="采购订单供应商会话"
      :resolve-payload="conversationResolvePayload"
      :list-params="conversationListParams"
    />
  </div>
</template>

<script setup name="PurchaseOrder">
import { getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import { getPurchaseOrder, getPurchaseOrderDetailList, listPurchaseOrder } from "@/api/purchase/order";
import { confirmRejectTransfer, getRejectTransferTask, listRejectTransferTask } from "@/api/purchase/rejectTransfer";
import { createSupplierProcessConfirm, executeSupplierProcessCancel, listSupplierProcessConfirm } from "@/api/supplierProcessConfirm";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";
import PurchaseDrawingPreviewDialog from "../components/PurchaseDrawingPreviewDialog.vue";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const orderList = ref([]);
const partnerOptions = ref([]);
const detailRows = ref([]);
const loading = ref(true);
const detailLoading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const detailOpen = ref(false);
const detailForm = ref({});
const rejectTransferOpen = ref(false);
const rejectTransferForm = ref({});
const rejectTransferSubmit = ref({ supplierId: undefined, remark: undefined });
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationListParams = ref({});
const dateRange = ref([]);
const drawingPreviewOpen = ref(false);
const drawingPreviewRow = ref(null);
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  orderNo: undefined,
  moldNo: undefined,
  partnerId: undefined,
  supplierConfirmStatus: undefined,
  status: undefined,
  requestId: undefined,
});

function formatQuantity(value) {
  const numeric = Number(value || 0);
  return Number.isInteger(numeric) ? String(numeric) : numeric.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
}

function quantityValue(source = {}, keys = [], fallback = 0) {
  for (const key of keys) {
    const value = source[key];
    if (value !== undefined && value !== null) return Number(value || 0);
  }
  return Number(fallback || 0);
}

function orderReceiveMode(row = {}) {
  return row.receiveMode ?? row.receive_mode;
}

function orderFactoryDelivery(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? 0 : row.deliveryQuantity ?? row.delivery_quantity;
  return quantityValue(row, ["factoryDeliveryQuantity", "factory_delivery_quantity"], fallback);
}

function orderFactoryArrival(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? 0 : row.arrivalConfirmedQuantity ?? row.arrival_confirmed_quantity;
  return quantityValue(row, ["factoryArrivalQuantity", "factory_arrival_quantity"], fallback);
}

function orderFactoryInbound(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? 0 : row.inboundQuantity ?? row.inbound_quantity;
  return quantityValue(row, ["factoryInboundQuantity", "factory_inbound_quantity"], fallback);
}

function orderSupplierReturn(row = {}) {
  return quantityValue(row, ["supplierReturnQuantity", "supplier_return_quantity"], 0);
}

function orderOutsourceDelivery(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? row.deliveryQuantity ?? row.delivery_quantity : 0;
  return quantityValue(row, ["outsourceDeliveryQuantity", "outsource_delivery_quantity"], fallback);
}

function orderOutsourceProcessor(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? row.arrivalConfirmedQuantity ?? row.arrival_confirmed_quantity : 0;
  return quantityValue(row, ["outsourceProcessorQuantity", "outsource_processor_quantity"], fallback);
}

function orderOutsourceCompany(row = {}) {
  const fallback = orderReceiveMode(row) === "direct_to_outsource" ? row.inboundQuantity ?? row.inbound_quantity : 0;
  return quantityValue(row, ["outsourceCompanyQuantity", "outsource_company_quantity"], fallback);
}

function executionStageTagType(stageCode) {
  const map = {
    place_order: "info",
    follow_up: "warning",
    shipping_logistics: "primary",
    receiving_inspection: "warning",
    finish_inbound: "success",
    cancelled: "danger",
  };
  return map[stageCode] || "info";
}

function cancelConfirmTagType(row = {}) {
  if (row.isCancelRejectedBySupplier || row.cancelProcessedResult === "processed") return "danger";
  if (row.isCancelAllowedBySupplier || row.cancelProcessedResult === "not_processed") return "success";
  if (row.hasPendingCancelConfirm || row.cancelConfirmStatus === "pending") return "warning";
  return "info";
}

function cancelConfirmTooltip(row = {}) {
  const parts = [];
  if (row.cancelProcessedResultLabel) parts.push(row.cancelProcessedResultLabel);
  if (row.cancelSupplierRemark) parts.push(`供应商备注：${row.cancelSupplierRemark}`);
  if (row.cancelRequestReason) parts.push(`申请原因：${row.cancelRequestReason}`);
  return parts.join("；") || row.cancelConfirmStatusLabel || "撤单确认";
}

function deliveryRiskTagType(status) {
  const map = {
    overdue: "danger",
    due_today: "danger",
    due_soon: "warning",
    normal: "success",
    completed: "success",
    cancelled: "info",
  };
  return map[status] || "info";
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

function canHandleRejectTransfer(row = {}) {
  const hasOpenTask = row?.hasOpenRejectTransferTask ?? row?.has_open_reject_transfer_task;
  if (hasOpenTask !== undefined && hasOpenTask !== null) return Boolean(hasOpenTask);
  return Number(row?.supplierConfirmStatus ?? row?.supplier_confirm_status ?? 0) === 2;
}

function canTrackExecution(row = {}) {
  const status = Number(row?.status ?? -1);
  const supplierConfirmStatus = Number(row?.supplierConfirmStatus ?? row?.supplier_confirm_status ?? 0);
  return supplierConfirmStatus === 1 && (status === 1 || status === 2 || status === 3);
}

function normalizePurchaseOrderDetail(source = {}) {
  const receiveMode = detailForm.value.receiveMode;
  const supplierDeliveryQuantity = Number(source.supplierDeliveryQuantity ?? source.supplier_delivery_quantity ?? 0);
  const arrivalConfirmedQuantity = Number(source.arrivalConfirmedQuantity ?? source.arrival_confirmed_quantity ?? source.arrivalConfirmedQty ?? source.arrival_confirmed_qty ?? 0);
  const inboundQuantity = Number(source.inboundQuantity ?? source.inbound_quantity ?? source.receivedQuantity ?? source.received_quantity ?? 0);
  const supplierReturnQuantity = Number(source.supplierReturnQuantity ?? source.supplier_return_quantity ?? 0);
  return {
    id: source.id,
    requestDetailId: source.requestDetailId ?? source.request_detail_id,
    requestNo: source.requestNo ?? source.request_no,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    materialMark: source.materialMark ?? source.material_mark,
    specification: source.specification,
    unit: source.unit,
    quantity: Number(source.quantity ?? 0),
    supplierDeliveryQuantity,
    arrivalConfirmedQuantity,
    inboundQuantity,
    supplierReturnQuantity,
    factoryDeliveryQuantity: quantityValue(source, ["factoryDeliveryQuantity", "factory_delivery_quantity"], receiveMode === "direct_to_outsource" ? 0 : supplierDeliveryQuantity),
    factoryArrivalQuantity: quantityValue(source, ["factoryArrivalQuantity", "factory_arrival_quantity"], receiveMode === "direct_to_outsource" ? 0 : arrivalConfirmedQuantity),
    factoryInboundQuantity: quantityValue(source, ["factoryInboundQuantity", "factory_inbound_quantity"], receiveMode === "direct_to_outsource" ? 0 : inboundQuantity),
    outsourceDeliveryQuantity: quantityValue(source, ["outsourceDeliveryQuantity", "outsource_delivery_quantity"], receiveMode === "direct_to_outsource" ? supplierDeliveryQuantity : 0),
    outsourceProcessorQuantity: quantityValue(source, ["outsourceProcessorQuantity", "outsource_processor_quantity"], receiveMode === "direct_to_outsource" ? arrivalConfirmedQuantity : 0),
    outsourceCompanyQuantity: quantityValue(source, ["outsourceCompanyQuantity", "outsource_company_quantity"], receiveMode === "direct_to_outsource" ? inboundQuantity : 0),
    unitPrice: Number(source.unitPrice ?? source.unit_price ?? 0),
    totalPrice: Number(source.totalPrice ?? source.total_price ?? 0),
    supplierProgressPercent: Number(source.supplierProgressPercent ?? source.supplier_progress_percent ?? 0),
    supplierEstFinishTime: source.supplierEstFinishTime ?? source.supplier_est_finish_time,
    latestExpectedDate: source.latestExpectedDate ?? source.latest_expected_date,
    delayFlag: source.delayFlag ?? source.delay_flag ?? 0,
    delayReason: source.delayReason ?? source.delay_reason,
    drawingStatus: source.drawingStatus ?? source.drawing_status ?? "",
    drawingStatusLabel: source.drawingStatusLabel ?? source.drawing_status_label ?? "",
    drawingSource: source.drawingSource ?? source.drawing_source ?? "",
    drawingPreviewUrl: source.drawingPreviewUrl ?? source.drawing_preview_url ?? "",
    drawingDownloadUrl: source.drawingDownloadUrl ?? source.drawing_download_url ?? "",
    drawingFileName: source.drawingFileName ?? source.drawing_file_name ?? "",
    remark: source.remark,
  };
}

function supplierConfirmStatusLabel(value) {
  const status = Number(value ?? 0);
  if (status === 1) return "已接单";
  if (status === 2) return "已拒绝";
  return "待接单";
}

function receiveModeLabel(value) {
  return value === "direct_to_outsource" ? "直送委外" : "本公司仓库";
}

function normalizeDetailForm(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    requestNo: source.requestNo ?? source.request_no,
    contractNo: source.contractNo ?? source.contract_no,
    projectNo: source.projectNo ?? source.project_no,
    moldNo: source.moldNo ?? source.mold_no,
    partnerName: source.partnerName ?? source.partner_name,
    receiveMode: source.receiveMode ?? source.receive_mode,
    receiveModeLabel: receiveModeLabel(source.receiveMode ?? source.receive_mode),
    receivePartyName: source.receivePartyName ?? source.receive_party_name ?? "本公司",
    supplierConfirmStatus: source.supplierConfirmStatus ?? source.supplier_confirm_status,
    supplierConfirmStatusLabel: supplierConfirmStatusLabel(source.supplierConfirmStatus ?? source.supplier_confirm_status),
    supplierConfirmTime: source.supplierConfirmTime ?? source.supplier_confirm_time,
    supplierConfirmUserName: source.supplierConfirmUserName ?? source.supplier_confirm_user_name,
    supplierConfirmRemark: source.supplierConfirmRemark ?? source.supplier_confirm_remark,
    currentStageLabel: source.currentStageLabel ?? source.current_stage_label,
    buyerName: source.buyerName ?? source.buyer_name,
    buyerPhone: source.buyerPhone ?? source.buyer_phone,
    orderDate: source.orderDate ?? source.order_date,
    expectedDate: source.expectedDate ?? source.expected_date,
    latestExpectedDate: source.latestExpectedDate ?? source.latest_expected_date,
    remainingDays: source.remainingDays ?? source.remaining_days,
    deliveryRiskStatus: source.deliveryRiskStatus ?? source.delivery_risk_status,
    deliveryRiskLabel: source.deliveryRiskLabel ?? source.delivery_risk_label,
    totalAmount: source.totalAmount ?? source.total_amount,
    remark: source.remark,
  };
}

async function getPartnerOptions() {
  const response = await listProcureSupplier({ pageSize: 1000 });
  partnerOptions.value = response.rows || [];
}

function openOrderConversation(row = {}) {
  const orderId = row.id ?? row.orderId ?? row.order_id;
  const supplierId = row.partnerId ?? row.partner_id;
  if (!orderId || !supplierId) {
    ElMessage.warning("缺少采购订单或供应商信息");
    return;
  }
  conversationResolvePayload.value = {
    bizStage: "order",
    orderId,
    supplierId,
  };
  conversationListParams.value = { orderId };
  conversationOpen.value = true;
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseOrder(proxy.addDateRange(queryParams.value, dateRange.value));
    orderList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function openDetail(row = {}) {
  if (!row?.id) return;
  detailLoading.value = true;
  detailOpen.value = true;
  try {
    const response = await getPurchaseOrder(row.id);
    const orderData = response.data || response || {};
    detailForm.value = normalizeDetailForm(orderData);
    if (orderData.detailList || orderData.detail_list) {
      detailRows.value = (orderData.detailList || orderData.detail_list || []).map(item => normalizePurchaseOrderDetail(item));
      return;
    }
    const detailResponse = await getPurchaseOrderDetailList(row.id);
    detailRows.value = (detailResponse.data || []).map(item => normalizePurchaseOrderDetail(item));
  } finally {
    detailLoading.value = false;
  }
}

async function openRejectTransfer(row) {
  const taskId = row?.rejectTransferTaskId ?? row?.reject_transfer_task_id;
  let resolvedTaskId = taskId;
  if (!resolvedTaskId) {
    const listResponse = await listRejectTransferTask({
      pageNum: 1,
      pageSize: 1,
      sourceOrderNo: row.orderNo,
    });
    const task = (listResponse.rows || [])[0];
    resolvedTaskId = task?.id;
  }
  if (!resolvedTaskId) {
    ElMessage.warning("未找到待转单任务，请刷新后重试");
    return;
  }
  const detailResponse = await getRejectTransferTask(resolvedTaskId);
  rejectTransferForm.value = detailResponse.data || {};
  rejectTransferSubmit.value = {
    supplierId: rejectTransferForm.value.recommendedSupplierId,
    remark: undefined,
  };
  rejectTransferOpen.value = true;
}

async function submitRejectTransfer() {
  await confirmRejectTransfer(rejectTransferForm.value.id, rejectTransferSubmit.value);
  ElMessage.success("转单成功");
  rejectTransferOpen.value = false;
  getList();
}

async function requestCancelConfirm(row = {}) {
  if (!row?.id) return;
  if (Number(row.supplierConfirmStatus ?? row.supplier_confirm_status ?? 0) === 0) {
    ElMessage.info("供应商待接单，可直接执行撤单");
    return;
  }
  const result = await ElMessageBox.prompt("请输入撤单原因", `申请撤单：${row.orderNo || row.id}`, {
    confirmButtonText: "提交",
    cancelButtonText: "取消",
    inputType: "textarea",
    inputValidator: value => Boolean(String(value || "").trim()),
    inputErrorMessage: "请填写撤单原因",
  });
  await createSupplierProcessConfirm({
    sourceType: "purchase_order",
    sourceId: row.id,
    operationType: "cancel",
    requestReason: result.value,
  });
  ElMessage.success("已发起供应商确认");
}

async function findLatestConfirmedCancel(row = {}) {
  const response = await listSupplierProcessConfirm({
    pageNum: 1,
    pageSize: 1,
    sourceType: "purchase_order",
    sourceId: row.id,
    operationType: "cancel",
    confirmStatus: "confirmed",
  });
  return (response.rows || [])[0];
}

async function executeCancel(row = {}) {
  if (!row?.id) return;
  if (Number(row.supplierConfirmStatus ?? row.supplier_confirm_status ?? 0) === 0) {
    await ElMessageBox.confirm(`供应商尚未接单，确认直接撤销采购单“${row.orderNo || row.id}”？`, "提示", { type: "warning" });
    await executeSupplierProcessCancel({
      sourceType: "purchase_order",
      sourceId: row.id,
    });
    ElMessage.success("撤单成功");
    getList();
    return;
  }
  const confirm = await findLatestConfirmedCancel(row);
  if (!confirm) {
    ElMessage.warning("未找到已确认的供应商撤单确认任务");
    return;
  }
  if (confirm.processedResult === "processed") {
    ElMessage.warning("供应商已加工，不允许撤单");
    return;
  }
  await ElMessageBox.confirm(`确认撤销采购单“${row.orderNo || row.id}”？`, "提示", { type: "warning" });
  await executeSupplierProcessCancel({
    sourceType: "purchase_order",
    sourceId: row.id,
    confirmId: confirm.id,
  });
  ElMessage.success("撤单成功");
  getList();
}

function openDeliveryPlan(row) {
  router.push({
    path: "/purchase/deliveryPlan",
    query: {
      orderId: row.orderId || row.purchaseOrderId,
      orderDetailId: row.id,
    },
  });
}

function openExecution(row = {}) {
  if (!canTrackExecution(row) || !row?.id) return;
  if (row.receiveMode === "direct_to_outsource") {
    router.push({
      path: "/purchase/directDelivery/index",
      query: {
        orderId: String(row.id),
        orderNo: String(row.orderNo || ""),
      },
    });
    return;
  }
  router.push({
    path: "/purchase/arrival-confirm/index",
    query: {
      orderId: String(row.id),
      orderNo: String(row.orderNo || ""),
    },
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  dateRange.value = [];
  proxy.resetForm("queryRef");
  handleQuery();
}

onMounted(async () => {
  await getPartnerOptions();
  if (route.query.orderNo && !queryParams.value.orderNo) {
    queryParams.value.orderNo = String(route.query.orderNo);
  }
  if (route.query.requestId && !queryParams.value.requestId) {
    queryParams.value.requestId = Number(route.query.requestId);
  }
  getList();
  if (route.query.fromRequest === "1") {
    ElMessage.warning("采购申请已不再直接转采购订单，请先完成拆单分组与采购决策。");
    router.replace({ path: "/purchase/order", query: route.query.orderNo ? { orderNo: String(route.query.orderNo) } : {} });
  }
});
</script>

<style scoped>
.execution-quantity {
  display: flex;
  gap: 4px;
  justify-content: center;
  align-items: center;
  flex-wrap: wrap;
  flex-direction: column;
  line-height: 1.55;
  white-space: nowrap;
}

.execution-quantity--detail {
  align-items: flex-start;
}

.purchase-order-detail-dialog :deep(.el-dialog) {
  max-width: calc(100vw - 32px);
}

.purchase-order-detail-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 180px);
  overflow-y: auto;
}

.detail-summary {
  margin-bottom: 4px;
}
</style>

<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 160px">
          <el-option label="已发货" value="shipping" />
          <el-option label="部分收货" value="partial_received" />
          <el-option label="收货完成" value="received" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5"><el-button type="primary" plain icon="Plus" @click="handleAdd">新增发货</el-button></el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="deliveryList">
      <el-table-column label="发货单号" align="center" prop="deliveryNo" width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
      <el-table-column label="物料号" align="center" prop="materialNo" min-width="180" show-overflow-tooltip />
      <el-table-column label="发货数量" align="center" prop="deliveryQty" width="100" />
      <el-table-column label="已入库" align="center" prop="receivedQty" width="100" />
      <el-table-column label="已退回" align="center" prop="returnQty" width="100" />
      <el-table-column label="物流单号" align="center" prop="logisticsNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="发货时间" align="center" prop="deliveryTime" width="150">
        <template #default="scope">{{ parseTime(scope.row.deliveryTime, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
      <el-table-column label="预计到货" align="center" prop="expectedArrivalTime" width="130">
        <template #default="scope">{{ parseTime(scope.row.expectedArrivalTime, "{y}-{m}-{d}") }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.modifyConfirmStatus === 'pending'" type="warning">修改待确认</el-tag>
          <el-tag v-else-if="scope.row.status === 'received'" type="success">收货完成</el-tag>
          <el-tag v-else-if="scope.row.status === 'partial_received'" type="warning">部分收货</el-tag>
          <el-tag v-else-if="scope.row.status === 'cancelled'" type="info">已取消</el-tag>
          <el-tag v-else type="primary">已发货</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="240">
        <template #default="scope">
          <el-button link type="primary" @click="openDetail(scope.row)">详情</el-button>
          <el-button
            v-if="scope.row.modifyConfirmStatus === 'pending'"
            link
            type="warning"
            @click="openModifyRequest(scope.row)"
          >
            确认修改
          </el-button>
          <el-button
            v-if="scope.row.modifyConfirmStatus !== 'pending' && Number(scope.row.receivedQty || 0) <= 0 && Number(scope.row.returnQty || 0) <= 0 && scope.row.status !== 'cancelled'"
            link
            type="danger"
            @click="handleCancel(scope.row)"
          >
            取消
          </el-button>
          <el-button
            v-if="scope.row.modifyConfirmStatus !== 'pending' && Number(scope.row.receivedQty || 0) <= 0 && Number(scope.row.returnQty || 0) <= 0"
            link
            type="danger"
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

    <el-dialog title="发货详情" v-model="detailOpen" width="980px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="发货单号">{{ detailForm.deliveryNo }}</el-descriptions-item>
        <el-descriptions-item label="物流单号">{{ detailForm.logisticsNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="送货去向" :span="2">{{ destinationDisplay }}</el-descriptions-item>
      </el-descriptions>
      <div class="delivery-qr-panel">
        <div class="delivery-qr-box">
          <img v-if="qrCodeDataUrl" :src="qrCodeDataUrl" alt="delivery qr code" class="delivery-qr-image" />
          <el-empty v-else description="二维码生成中" :image-size="72" />
        </div>
        <div class="delivery-qr-meta">
          <div>二维码版本：{{ detailForm.qrVersion || "-" }}</div>
          <div>二维码地址：{{ detailForm.qrCodeUrl || "-" }}</div>
          <el-button size="small" icon="Printer" @click="printDeliveryQr">打印二维码</el-button>
        </div>
      </div>
      <el-table :data="historyDetailList" border style="margin-top: 16px">
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
        <el-table-column label="发货数量" prop="deliveryQty" width="100" />
        <el-table-column label="已入库" prop="receivedQty" width="100" />
        <el-table-column label="已退回" prop="returnQty" width="100" />
        <el-table-column label="待收货" prop="pendingQty" width="100" />
      </el-table>
      <div v-if="historyModifyRequestList.length" class="detail-section-title">发货单修改详情</div>
      <div v-for="item in historyModifyRequestList" :key="item.id" class="modify-request-block">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="申请单号">{{ item.requestNo || "-" }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="modifyStatusType(item.status)">{{ modifyStatusLabel(item.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="发起时间">{{ parseTime(item.requestedAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</el-descriptions-item>
          <el-descriptions-item label="修改原因" :span="3">{{ item.changeReason || "-" }}</el-descriptions-item>
          <el-descriptions-item label="供应商备注" :span="3">{{ item.supplierRemark || "-" }}</el-descriptions-item>
        </el-descriptions>
        <el-table :data="buildModifyCompareRows(item)" border size="small" style="margin-top: 10px">
          <el-table-column label="物料" prop="materialName" min-width="150" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" min-width="140" show-overflow-tooltip />
          <el-table-column label="原发货数量" prop="beforeQty" width="110" />
          <el-table-column label="修改后数量" prop="afterQty" width="110" />
          <el-table-column label="原备注" prop="beforeRemark" min-width="160" show-overflow-tooltip />
          <el-table-column label="修改后备注" prop="afterRemark" min-width="160" show-overflow-tooltip />
        </el-table>
      </div>
      <div v-if="historyExceptionList.length" class="detail-section-title">退回/异常记录</div>
      <el-table v-if="historyExceptionList.length" :data="historyExceptionList" border style="margin-top: 12px">
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="退回数量" prop="exceptionQty" width="100" />
        <el-table-column label="异常类型" prop="exceptionType" width="140" />
        <el-table-column label="异常说明" prop="remark" min-width="220" show-overflow-tooltip />
        <el-table-column label="记录时间" prop="createdAt" width="170">
          <template #default="scope">{{ parseTime(scope.row.createdAt, "{y}-{m}-{d} {h}:{i}") }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-else description="当前没有退回或异常记录" style="margin-top: 16px" />
      <template #footer>
        <el-button
          v-if="canEditDetail"
          type="primary"
          @click="openEditFromDetail"
        >
          修改发货数量
        </el-button>
        <el-button @click="detailOpen = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog title="修改发货数量" v-model="editOpen" width="700px" append-to-body>
      <el-table :data="editDetailList" border>
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
        <el-table-column label="原数量" prop="originalQty" width="100" />
        <el-table-column label="修改数量" width="160">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.deliveryQty"
              :precision="0"
              :step="1"
              :min="0"
              style="width: 100%"
            />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button type="primary" @click="submitEdit">确定</el-button>
        <el-button @click="editOpen = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog title="发货单修改确认" v-model="modifyRequestOpen" width="980px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="申请单号">{{ modifyRequest.requestNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="发货单号">{{ modifyRequest.deliveryNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="修改原因" :span="2">{{ modifyRequest.changeReason || "-" }}</el-descriptions-item>
        <el-descriptions-item label="发起人">{{ modifyRequest.requestedByName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="发起时间">{{ parseTime(modifyRequest.requestedAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="modifyCompareRows" border style="margin-top: 16px">
        <el-table-column label="明细ID" prop="id" width="90" />
        <el-table-column label="原数量" prop="beforeQty" width="110" />
        <el-table-column label="修改后数量" prop="afterQty" width="120" />
        <el-table-column label="原备注" prop="beforeRemark" min-width="180" show-overflow-tooltip />
        <el-table-column label="修改后备注" prop="afterRemark" min-width="180" show-overflow-tooltip />
      </el-table>
      <el-form label-width="90px" style="margin-top: 16px">
        <el-form-item label="供应商备注">
          <el-input v-model="modifyActionForm.supplierRemark" type="textarea" :rows="3" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="modifyActionLoading" @click="submitModifyConfirm">确认修改</el-button>
        <el-button type="danger" plain :loading="modifyActionLoading" @click="submitModifyReject">驳回修改</el-button>
        <el-button @click="modifyRequestOpen = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog title="新增发货单" v-model="open" width="1180px" append-to-body>
      <el-form ref="deliveryRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="物流单号" prop="logisticsNo">
              <el-input v-model="form.logisticsNo" placeholder="请输入物流单号或送货单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货" prop="expectedArrivalTime">
              <el-date-picker v-model="form.expectedArrivalTime" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="送货去向">
              <el-select
                v-model="selectedDestinationKey"
                placeholder="请选择本次发货的收货去向"
                clearable
                filterable
                style="width: 100%"
              >
                <el-option
                  v-for="item in destinationOptions"
                  :key="item.key"
                  :label="destinationLabel(item)"
                  :value="item.key"
                />
              </el-select>
              <div class="delivery-query-tip">
                请先选择本次发货的收货去向，同一张发货单只允许包含同一地址下的清单。
              </div>
              <div v-if="destinationOptions.length === 0" class="delivery-query-tip delivery-query-tip--warning">
                当前没有可用送货去向。需要先有待发货送货计划，供应商发货页才会带出地址和清单。
              </div>
              <div v-if="filteredPlanList.length" class="delivery-plan-strip">
                <el-tag v-for="item in filteredPlanList.slice(0, 6)" :key="item.planNo" effect="plain">
                  {{ item.planNo }} · {{ item.materialName || item.materialNo }} · {{ item.plannedQuantity }}
                </el-tag>
              </div>
            </el-form-item>
          </el-col>
        </el-row>
        <el-table :data="filteredDetailList" border max-height="480">
          <el-table-column label="模具号" prop="moldNo" width="140" show-overflow-tooltip />
          <el-table-column label="物料号" prop="materialNo" min-width="180" show-overflow-tooltip />
          <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
          <el-table-column label="订单数量" prop="quantity" width="100" />
          <el-table-column label="已发数量" prop="deliveredQuantity" width="100" />
          <el-table-column label="已退回" prop="returnedQuantity" width="100" />
          <el-table-column label="剩余可发" prop="remainingQuantity" width="100" />
          <el-table-column label="本次发货" width="160">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.deliveryQty"
                :precision="0"
                :step="1"
                :min="0"
                :max="toPieceQty(scope.row.remainingQuantity || scope.row.quantity)"
                style="width: 100%"
              />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitForm">确定</el-button>
        <el-button @click="open = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="SupplierDelivery">
import { computed, getCurrentInstance, onMounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import QRCode from "qrcode";
import { parseTime } from "@/utils/ruoyi";
import {
  addSupplierDelivery,
  cancelSupplierDelivery,
  confirmSupplierDeliveryModifyRequest,
  deleteSupplierDelivery,
  getSupplierDelivery,
  getSupplierDeliveryModifyRequest,
  listSupplierDelivery,
  listSupplierDeliveryAvailableDestinations,
  listSupplierDeliveryAvailableDetails,
  rejectSupplierDeliveryModifyRequest,
  updateSupplierDelivery,
  listSupplierDeliveryAvailablePlans,
} from "@/api/supplier/delivery";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const showSearch = ref(true);
const open = ref(false);
const detailOpen = ref(false);
const total = ref(0);
const deliveryList = ref([]);
const detailList = ref([]);
const availableDestinationList = ref([]);
const availablePlanList = ref([]);
const detailForm = ref({});
const qrCodeDataUrl = ref("");
const historyDetailList = ref([]);
const historyExceptionList = ref([]);
const historyModifyRequestList = ref([]);
const editOpen = ref(false);
const editDetailList = ref([]);
const modifyRequestOpen = ref(false);
const modifyRequest = ref({});
const modifyActionForm = ref({ supplierRemark: undefined });
const modifyActionLoading = ref(false);
const queryParams = ref({ pageNum: 1, pageSize: 10, deliveryNo: undefined, status: undefined });
const form = ref({});
const selectedDestinationKey = ref("");
const rules = {};

function toPieceQty(value) {
  const qty = Number(value || 0);
  return Number.isFinite(qty) ? Math.max(Math.trunc(qty), 0) : 0;
}

const destinationOptions = computed(() => {
  return availableDestinationList.value.map(item => ({
    ...item,
    key: buildDestinationKey(item),
  }));
});

const filteredDetailList = computed(() => {
  if (!selectedDestinationKey.value) {
    return [];
  }
  return detailList.value.map(item => ({
    ...item,
    deliveryQty: Math.min(toPieceQty(item.deliveryQty), toPieceQty(item.remainingQuantity)),
  }));
});

function normalizeModifyRequest(item = {}) {
  return {
    ...item,
    id: item.id,
    requestNo: item.requestNo ?? item.request_no,
    deliveryNo: item.deliveryNo ?? item.delivery_no,
    changeReason: item.changeReason ?? item.change_reason,
    supplierRemark: item.supplierRemark ?? item.supplier_remark,
    requestedByName: item.requestedByName ?? item.requested_by_name,
    requestedAt: item.requestedAt ?? item.requested_at,
    confirmedAt: item.confirmedAt ?? item.confirmed_at,
    beforeData: item.beforeData ?? item.before_data,
    afterData: item.afterData ?? item.after_data,
    status: item.status,
  };
}

function buildModifyCompareRows(request = {}) {
  const beforeDetails = request.beforeData?.details || request.before_data?.details || [];
  const afterDetails = request.afterData?.details || request.after_data?.details || [];
  const beforeMap = new Map(beforeDetails.map(item => [Number(item.id), item]));
  return afterDetails.map(item => {
    const before = beforeMap.get(Number(item.id)) || {};
    return {
      id: item.id,
      materialName: item.material_name ?? item.materialName ?? before.material_name ?? before.materialName ?? "-",
      specification: item.specification ?? before.specification ?? "-",
      beforeQty: before.delivery_qty ?? before.deliveryQty ?? "-",
      afterQty: item.delivery_qty ?? item.deliveryQty ?? "-",
      beforeRemark: before.remark || "-",
      afterRemark: item.remark || "-",
    };
  });
}

const modifyCompareRows = computed(() => {
  return buildModifyCompareRows(modifyRequest.value);
});

function modifyStatusLabel(status) {
  const map = {
    pending: "待确认",
    confirmed: "已确认",
    rejected: "已驳回",
    closed: "已关闭",
  };
  return map[status] || status || "-";
}

function modifyStatusType(status) {
  const map = {
    pending: "warning",
    confirmed: "success",
    rejected: "danger",
    closed: "info",
  };
  return map[status] || "info";
}

const filteredPlanList = computed(() => {
  if (!selectedDestinationKey.value) {
    return [];
  }
  return availablePlanList.value.filter(item => buildDestinationKey(item) === selectedDestinationKey.value);
});

async function getList() {
  loading.value = true;
  try {
    const response = await listSupplierDelivery(queryParams.value);
    deliveryList.value = (response.rows || []).map(item => ({
      ...item,
      deliveryQty: toPieceQty(item.deliveryQty ?? item.delivery_qty),
      receivedQty: toPieceQty(item.receivedQty ?? item.received_qty),
      returnQty: toPieceQty(item.returnQty ?? item.return_qty),
      modifyConfirmStatus: item.modifyConfirmStatus ?? item.modify_confirm_status,
      pendingModifyRequestId: item.pendingModifyRequestId ?? item.pending_modify_request_id,
    }));
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

function normalizeAvailableDetail(item, currentDetail = undefined) {
  const remainingQuantity = toPieceQty(item.remainingQuantity ?? item.remaining_quantity);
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
    quantity: toPieceQty(item.quantity),
    deliveredQuantity: toPieceQty(item.deliveredQuantity ?? item.delivered_quantity),
    returnedQuantity: toPieceQty(item.returnedQuantity ?? item.returned_quantity),
    remainingQuantity,
    deliveryQty: currentDetail ? toPieceQty(currentDetail.deliveryQty) : 0,
  };
}

function normalizeAvailablePlan(item = {}) {
  return {
    id: item.id,
    planNo: item.planNo ?? item.plan_no,
    purchaseOrderId: item.purchaseOrderId ?? item.purchase_order_id,
    purchaseOrderNo: item.purchaseOrderNo ?? item.purchase_order_no,
    purchaseOrderDetailId: item.purchaseOrderDetailId ?? item.purchase_order_detail_id,
    materialNo: item.materialNo ?? item.material_no,
    materialName: item.materialName ?? item.material_name,
    plannedQuantity: Number(item.plannedQuantity ?? item.planned_quantity ?? 0),
    receiveMode: item.receiveMode ?? item.receive_mode,
    receiveSiteId: item.receiveSiteId ?? item.receive_site_id,
    receiveSiteName: item.receiveSiteName ?? item.receive_site_name,
    receiveSiteType: item.receiveSiteType ?? item.receive_site_type,
    receiverPartnerId: item.receiverPartnerId ?? item.receiver_partner_id,
    receiverPartnerName: item.receiverPartnerName ?? item.receiver_partner_name,
    receiverAddress: item.receiverAddress ?? item.receiver_address,
    addressSnapshot: item.addressSnapshot ?? item.address_snapshot,
  };
}

function normalizeDeliveryDetail(item = {}) {
  const deliveryQty = toPieceQty(item.deliveryQty ?? item.delivery_qty);
  const receivedQty = toPieceQty(item.receivedQty ?? item.received_qty);
  const returnQty = toPieceQty(item.returnQty ?? item.return_qty);
  return {
    id: item.id,
    purchaseOrderNo: item.purchaseOrderNo ?? item.purchase_order_no,
    materialName: item.materialName ?? item.material_name,
    specification: item.specification,
    deliveryQty,
    receivedQty,
    returnQty,
    pendingQty: Math.max(deliveryQty - receivedQty - returnQty, 0),
  };
}

function buildDestinationKey(item = {}) {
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
  const addressLabel = item.addressSnapshot || "未设置地址";
  return `${receiveModeLabel} / ${receiverLabel} / ${item.receiverAddress || addressLabel}`;
}

function ensureSelectedDestination() {
  const optionList = destinationOptions.value;
  if (optionList.some(item => item.key === selectedDestinationKey.value)) {
    return;
  }
  selectedDestinationKey.value = optionList[0]?.key || "";
}

async function loadAvailableDetails() {
  const currentDetailMap = new Map(detailList.value.map(item => [String(item.id), item]));
  const response = await listSupplierDeliveryAvailableDetails({
    destinationKey: selectedDestinationKey.value || undefined,
    limit: 500,
  });
  detailList.value = (response.rows || []).map(item =>
    normalizeAvailableDetail(item, currentDetailMap.get(String(item.orderDetailId ?? item.order_detail_id)))
  );
}

function loadAvailableDestinations() {
  return listSupplierDeliveryAvailableDestinations({ limit: 500 }).then(response => {
    availableDestinationList.value = response.rows || [];
    ensureSelectedDestination();
  });
}

function loadAvailablePlans() {
  return listSupplierDeliveryAvailablePlans({ pageSize: 500 }).then(response => {
    availablePlanList.value = (response.rows || []).map(item => normalizeAvailablePlan(item));
  });
}

async function openDetail(row) {
  const response = await getSupplierDelivery(row.id);
  detailForm.value = response.data || {};
  await refreshQrCode();
  historyDetailList.value = (detailForm.value.detailList || detailForm.value.detail_list || []).map(item => normalizeDeliveryDetail(item));
  historyExceptionList.value = detailForm.value.exceptionList || detailForm.value.exception_list || [];
  const modifyRequestList = detailForm.value.modifyRequestList || detailForm.value.modify_request_list || [];
  const latestModifyRequest = detailForm.value.latestModifyRequest || detailForm.value.latest_modify_request;
  historyModifyRequestList.value = (modifyRequestList.length ? modifyRequestList : latestModifyRequest ? [latestModifyRequest] : [])
    .map(item => normalizeModifyRequest(item));
  detailOpen.value = true;
}

function qrContentFromDetail() {
  const d = detailForm.value || {};
  return d.qrCodeUrl ?? d.qr_code_url ?? d.qrToken ?? d.qr_token ?? "";
}

async function refreshQrCode() {
  const content = qrContentFromDetail();
  qrCodeDataUrl.value = "";
  if (!content) {
    return;
  }
  try {
    qrCodeDataUrl.value = await QRCode.toDataURL(String(content), {
      width: 180,
      margin: 1,
      errorCorrectionLevel: "M",
    });
  } catch {
    qrCodeDataUrl.value = "";
  }
}

function printDeliveryQr() {
  if (!qrCodeDataUrl.value) {
    ElMessage.warning("二维码尚未生成");
    return;
  }
  const popup = window.open("", "_blank", "width=420,height=520");
  if (!popup) {
    ElMessage.warning("浏览器拦截了打印窗口");
    return;
  }
  const deliveryNo = detailForm.value.deliveryNo || "-";
  popup.document.write(`
    <html>
      <head><title>${deliveryNo}</title></head>
      <body style="font-family: Arial, sans-serif; text-align: center; padding: 24px;">
        <h3 style="margin: 0 0 12px;">${deliveryNo}</h3>
        <img src="${qrCodeDataUrl.value}" style="width: 220px; height: 220px;" />
        <p style="font-size: 12px; word-break: break-all;">${qrContentFromDetail()}</p>
      </body>
    </html>
  `);
  popup.document.close();
  popup.focus();
  popup.print();
}

async function openModifyRequest(row) {
  const requestId = row.pendingModifyRequestId ?? row.pending_modify_request_id;
  if (!requestId) {
    ElMessage.warning("未找到待确认的修改申请，请刷新后重试");
    return;
  }
  const response = await getSupplierDeliveryModifyRequest(requestId);
  modifyRequest.value = normalizeModifyRequest(response.data || {});
  modifyActionForm.value = { supplierRemark: undefined };
  modifyRequestOpen.value = true;
}

const destinationDisplay = computed(() => {
  const d = detailForm.value || {};
  const parts = [];
  const mode = d.receiveMode ?? d.receive_mode ?? '';
  if (mode === 'direct_to_outsource') {
    parts.push('委外直发');
  } else if (mode === 'company_warehouse') {
    parts.push('本厂收货');
  }
  const name = d.receiverPartnerName ?? d.receiver_partner_name;
  const site = d.receiveSiteName ?? d.receive_site_name;
  const addr = d.receiverAddress ?? d.receiver_address;
  if (name) parts.push(name);
  else if (site) parts.push(site);
  if (addr) parts.push(addr);
  return parts.join(' · ') || '-';
});

const canEditDetail = computed(() => {
  const d = detailForm.value || {};
  const receivedQty = Number(d.receivedQty || 0);
  const returnQty = Number(d.returnQty || 0);
  const status = d.status ?? '';
  const modifyStatus = d.modifyConfirmStatus ?? d.modify_confirm_status;
  return modifyStatus !== 'pending' && receivedQty <= 0 && returnQty <= 0 && status !== 'cancelled';
});

function openEditFromDetail() {
  editDetailList.value = historyDetailList.value.map(item => ({
    ...item,
    originalQty: item.deliveryQty,
    deliveryQty: toPieceQty(item.deliveryQty),
  }));
  editOpen.value = true;
}

async function submitEdit() {
  const details = editDetailList.value;
  if (!details.length) return;
  const hasChange = details.some(item => toPieceQty(item.deliveryQty) !== toPieceQty(item.originalQty));
  if (!hasChange) {
    ElMessage.warning('未修改任何数量');
    return;
  }
  const payload = {
    detailList: details.map(item => ({
      id: item.id,
      deliveryQty: toPieceQty(item.deliveryQty),
    })),
  };
  await updateSupplierDelivery(detailForm.value.id, payload);
  ElMessage.success('修改成功');
  editOpen.value = false;
  detailOpen.value = false;
  getList();
}

async function submitModifyConfirm() {
  if (!modifyRequest.value.id) return;
  await ElMessageBox.confirm("确认后发货单将按修改后的内容生效，仓库可继续按该发货单入库。是否确认？", "提示", { type: "warning" });
  modifyActionLoading.value = true;
  try {
    await confirmSupplierDeliveryModifyRequest(modifyRequest.value.id, {
      supplierRemark: modifyActionForm.value.supplierRemark,
    });
    ElMessage.success("已确认发货单修改");
    modifyRequestOpen.value = false;
    getList();
  } finally {
    modifyActionLoading.value = false;
  }
}

async function submitModifyReject() {
  if (!modifyRequest.value.id) return;
  await ElMessageBox.confirm("驳回后原发货单保持不变，仓库可按原发货单继续入库。是否驳回？", "提示", { type: "warning" });
  modifyActionLoading.value = true;
  try {
    await rejectSupplierDeliveryModifyRequest(modifyRequest.value.id, {
      supplierRemark: modifyActionForm.value.supplierRemark,
    });
    ElMessage.success("已驳回发货单修改");
    modifyRequestOpen.value = false;
    getList();
  } finally {
    modifyActionLoading.value = false;
  }
}

async function handleAdd() {
  form.value = {
    logisticsNo: undefined,
    expectedArrivalTime: undefined,
  };
  detailList.value = [];
  availableDestinationList.value = [];
  availablePlanList.value = [];
  selectedDestinationKey.value = "";
  await Promise.all([loadAvailableDestinations(), loadAvailablePlans()]);
  await loadAvailableDetails();
  open.value = true;
}

function getSelectedDestination() {
  return destinationOptions.value.find(item => item.key === selectedDestinationKey.value) || null;
}

async function submitForm() {
  try {
    await proxy.$refs.deliveryRef.validate();
  } catch {
    return;
  }
  if (!selectedDestinationKey.value) {
    return ElMessage.warning("请先选择送货去向");
  }
  const selectedDetails = filteredDetailList.value.filter(item => toPieceQty(item.deliveryQty) > 0);
  if (!selectedDetails.length) return ElMessage.warning("请填写本次发货数量");
  const destination = getSelectedDestination();
  const internalCreatePayload = {
    ...form.value,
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
      deliveryQty: toPieceQty(item.deliveryQty),
    })),
  };
  const response = await addSupplierDelivery(internalCreatePayload);
  ElMessage.success("发货成功");
  open.value = false;
  const createdDelivery = response.data || response.dictContent || {};
  const createdId = createdDelivery.id || createdDelivery.deliveryId || createdDelivery.delivery_id;
  if (createdId) {
    await openDetail({ id: createdId });
  }
  getList();
}

async function handleCancel(row) {
  await ElMessageBox.confirm(`是否取消发货单"${row.deliveryNo}"？`, "提示", { type: "warning" });
  await cancelSupplierDelivery(row.id);
  ElMessage.success("取消成功");
  getList();
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`是否删除发货单 "${row.deliveryNo}"？已入库或已退回的发货单不能删除。`, "提示", {
    type: "warning",
  });
  await deleteSupplierDelivery(row.id);
  ElMessage.success("删除成功");
  getList();
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

onMounted(async () => {
  await getList();
});

watch(selectedDestinationKey, async (newValue, oldValue) => {
  if (!open.value || newValue === oldValue) return;
  detailList.value = [];
  await loadAvailableDetails();
});
</script>

<style scoped>
.delivery-query-tip {
  margin-top: 8px;
  color: #909399;
  font-size: 12px;
  line-height: 1.5;
}

.delivery-plan-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.detail-section-title {
  margin-top: 16px;
  font-weight: 600;
  color: #303133;
}

.modify-request-block {
  margin-top: 12px;
}

.delivery-qr-panel {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  padding: 12px;
  border: 1px solid #dcdfe6;
}

.delivery-qr-box {
  width: 180px;
  min-height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 180px;
}

.delivery-qr-image {
  width: 180px;
  height: 180px;
}

.delivery-qr-meta {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: #606266;
  font-size: 13px;
  word-break: break-all;
}
</style>

<template>
  <div class="app-container">
    <section class="page-header-card">
      <div>
        <div class="page-header-card__eyebrow">发货处理</div>
        <h1 class="page-header-card__title">发货处理</h1>
        <p class="page-header-card__desc">
          这里负责查看供应商发货执行情况，不直接替代到货确认和入库确认。
          到货后请进入“到货确认”，入库只在“入库确认”页继续处理。
        </p>
      </div>
    </section>

    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable filterable style="width: 220px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 160px">
          <el-option label="待处理" value="shipping" />
          <el-option label="部分处理" value="partial_received" />
          <el-option label="全部处理" value="received" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="deliveryList">
      <el-table-column label="发货单号" align="center" prop="deliveryNo" width="170" />
      <el-table-column label="采购来源" align="center" prop="purchaseOrderNo" width="170" show-overflow-tooltip />
      <el-table-column label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="零件号" align="center" prop="partNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="160" show-overflow-tooltip />
      <el-table-column label="发货数量" align="center" prop="deliveryQty" width="100" />
      <el-table-column label="已入库" align="center" prop="receivedQty" width="100" />
      <el-table-column label="已退回" align="center" prop="returnQty" width="100" />
      <el-table-column label="物流单号" align="center" prop="logisticsNo" width="150" show-overflow-tooltip />
      <el-table-column label="预计到货" align="center" prop="expectedArrivalTime" width="130">
        <template #default="scope">{{ parseTime(scope.row.expectedArrivalTime, "{y}-{m}-{d}") }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'received'" type="success">全部处理</el-tag>
          <el-tag v-else-if="scope.row.status === 'partial_received'" type="warning">部分处理</el-tag>
          <el-tag v-else-if="scope.row.status === 'cancelled'" type="info">已取消</el-tag>
          <el-tag v-else type="primary">待处理</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="220" fixed="right">
        <template #default="scope">
          <el-button link type="primary" @click="openDetail(scope.row)">详情</el-button>
          <el-button
            v-if="scope.row.status !== 'cancelled'"
            link
            type="primary"
            @click="openArrival(scope.row)"
          >
            到货确认
          </el-button>
          <el-button
            v-if="scope.row.status !== 'received' && scope.row.status !== 'cancelled'"
            link
            type="success"
            @click="openProcess(scope.row)"
          >
            发货处理
          </el-button>
          <el-button
            v-if="Number(scope.row.receivedQty || 0) <= 0 && Number(scope.row.returnQty || 0) <= 0"
            link
            type="danger"
            @click="handleDelete(scope.row)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="供应商发货详情" v-model="detailOpen" width="980px" append-to-body>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="发货单号">{{ detailForm.deliveryNo }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.partnerName }}</el-descriptions-item>
        <el-descriptions-item label="物流单号">{{ detailForm.logisticsNo }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="detailList" border style="margin-top: 16px">
        <el-table-column label="采购单号" prop="purchaseOrderNo" width="170" show-overflow-tooltip />
        <el-table-column label="模具号" prop="moldNo" width="150" show-overflow-tooltip />
        <el-table-column label="零件号" prop="partNo" width="150" show-overflow-tooltip />
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
        <el-table-column label="发货数量" prop="deliveryQty" width="100" />
        <el-table-column label="已入库" prop="receivedQty" width="100" />
        <el-table-column label="已退回" prop="returnQty" width="100" />
        <el-table-column label="待处理" prop="pendingQty" width="100" />
      </el-table>
      <div v-if="exceptionList.length" class="detail-section-title">异常记录</div>
      <el-table v-if="exceptionList.length" :data="exceptionList" border style="margin-top: 12px">
        <el-table-column label="采购单号" prop="purchaseOrderNo" width="170" show-overflow-tooltip />
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="退回数量" prop="exceptionQty" width="100" />
        <el-table-column label="异常类型" prop="exceptionType" width="140" />
        <el-table-column label="异常说明" prop="remark" min-width="220" show-overflow-tooltip />
        <el-table-column label="记录时间" prop="createdAt" width="170">
          <template #default="scope">{{ parseTime(scope.row.createdAt, "{y}-{m}-{d} {h}:{i}") }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-else description="当前没有退回或异常记录" style="margin-top: 16px" />
    </el-dialog>

    <el-dialog title="处理供应商发货" v-model="processOpen" width="1220px" append-to-body>
      <el-form ref="processRef" :model="processForm" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="发货单号">
              <el-input :model-value="processForm.deliveryNo" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="供应商">
              <el-input :model-value="processForm.partnerName" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="入库仓库">
              <el-select v-model="processForm.warehouse" placeholder="请选择入库仓库" clearable filterable style="width: 100%">
                <el-option v-for="item in warehouseOptions" :key="item.id" :label="item.warehouseName" :value="item.warehouseName" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="入库日期">
              <el-date-picker v-model="processForm.inboundDate" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="16">
            <el-form-item label="备注">
              <el-input v-model="processForm.remark" placeholder="处理说明，可留空" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-table :data="processDetailList" border max-height="460">
          <el-table-column label="采购单号" prop="purchaseOrderNo" width="170" show-overflow-tooltip />
          <el-table-column label="模具号" prop="moldNo" width="150" show-overflow-tooltip />
          <el-table-column label="零件号" prop="partNo" width="150" show-overflow-tooltip />
          <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
          <el-table-column label="发货数量" prop="deliveryQty" width="100" />
          <el-table-column label="已入库" prop="receivedQty" width="100" />
          <el-table-column label="已退回" prop="returnQty" width="100" />
          <el-table-column label="待处理" prop="pendingQty" width="100" />
          <el-table-column label="合格入库" width="120">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.inboundQuantity"
                :precision="3"
                :min="0"
                :max="Number(scope.row.pendingQty || 0)"
                style="width: 100%"
              />
            </template>
          </el-table-column>
          <el-table-column label="退回数量" width="120">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.returnQuantity"
                :precision="3"
                :min="0"
                :max="Number(scope.row.pendingQty || 0)"
                style="width: 100%"
              />
            </template>
          </el-table-column>
          <el-table-column label="异常类型" width="160">
            <template #default="scope">
              <el-select v-model="scope.row.exceptionType" placeholder="无退回可留空" clearable style="width: 100%">
                <el-option v-for="item in exceptionTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="异常说明" min-width="200">
            <template #default="scope">
              <el-input v-model="scope.row.exceptionRemark" placeholder="可填写数量不符、包装破损等说明" />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitProcess">提交处理</el-button>
        <el-button @click="processOpen = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseSupplierDelivery">
import { getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { useRoute, useRouter } from "vue-router";
import { listPartner } from "@/api/system/partner";
import { listWarehouse } from "@/api/master/warehouse";
import {
  delPurchaseSupplierDelivery,
  getPurchaseSupplierDelivery,
  listPurchaseSupplierDelivery,
  processPurchaseSupplierDelivery,
} from "@/api/purchase/supplierDelivery";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const detailOpen = ref(false);
const processOpen = ref(false);
const deliveryList = ref([]);
const partnerOptions = ref([]);
const warehouseOptions = ref([]);
const detailForm = ref({});
const detailList = ref([]);
const exceptionList = ref([]);
const processForm = ref({});
const processDetailList = ref([]);
const queryParams = ref({ pageNum: 1, pageSize: 10, deliveryNo: undefined, partnerId: undefined, status: undefined });
const exceptionTypeOptions = [
  { label: "数量不符", value: "quantity_mismatch" },
  { label: "包装破损", value: "package_damage" },
  { label: "材质问题", value: "material_issue" },
  { label: "质检不合格", value: "quality_ng" },
  { label: "其他", value: "other" },
];

function toNumber(value, fallback = 0) {
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : fallback;
}

function normalizeDeliveryDetail(item = {}) {
  const deliveryQty = toNumber(item.deliveryQty ?? item.delivery_qty);
  const receivedQty = toNumber(item.receivedQty ?? item.received_qty);
  const returnQty = toNumber(item.returnQty ?? item.return_qty);
  return {
    id: item.id,
    purchaseOrderNo: item.purchaseOrderNo ?? item.purchase_order_no,
    purchaseOrderDetailId: item.purchaseOrderDetailId ?? item.purchase_order_detail_id,
    moldNo: item.moldNo ?? item.mold_no,
    partNo: item.partNo ?? item.part_no,
    materialName: item.materialName ?? item.material_name,
    specification: item.specification,
    deliveryQty,
    receivedQty,
    returnQty,
    pendingQty: Math.max(deliveryQty - receivedQty - returnQty, 0),
  };
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseSupplierDelivery(queryParams.value);
    deliveryList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 2 });
  partnerOptions.value = response.rows || [];
}

async function getWarehouseOptions() {
  const response = await listWarehouse({ pageNum: 1, pageSize: 1000 });
  warehouseOptions.value = response.rows || [];
}

async function openDetail(row) {
  const response = await getPurchaseSupplierDelivery(row.id);
  detailForm.value = response.data || {};
  detailList.value = (detailForm.value.detailList || detailForm.value.detail_list || []).map(item => normalizeDeliveryDetail(item));
  exceptionList.value = detailForm.value.exceptionList || detailForm.value.exception_list || [];
  detailOpen.value = true;
}

async function openProcess(row) {
  const response = await getPurchaseSupplierDelivery(row.id);
  const delivery = response.data || {};
  processForm.value = {
    deliveryId: delivery.id,
    deliveryNo: delivery.deliveryNo ?? delivery.delivery_no,
    partnerName: delivery.partnerName ?? delivery.partner_name,
    warehouse: undefined,
    inboundDate: undefined,
    remark: undefined,
  };
  processDetailList.value = (delivery.detailList || delivery.detail_list || [])
    .map(item => normalizeDeliveryDetail(item))
    .filter(item => item.pendingQty > 0)
    .map(item => ({
      ...item,
      inboundQuantity: item.pendingQty,
      returnQuantity: 0,
      exceptionType: undefined,
      exceptionRemark: undefined,
    }));
  if (!processDetailList.value.length) {
    ElMessage.warning("该发货单没有剩余待处理数量");
    return;
  }
  processOpen.value = true;
}

function openArrival(row) {
  router.push({
    path: "/purchase/arrival-confirm/index",
    query: {
      deliveryId: String(row.id),
      focus: "arrival",
    },
  });
}

async function submitProcess() {
  const validDetails = processDetailList.value.filter(item => toNumber(item.inboundQuantity) > 0 || toNumber(item.returnQuantity) > 0);
  if (!validDetails.length) return ElMessage.warning("请至少填写一条处理数量");
  const invalidRow = validDetails.find(item => {
    const inboundQty = toNumber(item.inboundQuantity);
    const returnQty = toNumber(item.returnQuantity);
    return inboundQty < 0 || returnQty < 0 || inboundQty + returnQty > toNumber(item.pendingQty);
  });
  if (invalidRow) {
    return ElMessage.warning(`物料 ${invalidRow.materialName || invalidRow.id} 的处理数量不能超过待处理数量`);
  }
  const missingExceptionRow = validDetails.find(item => toNumber(item.returnQuantity) > 0 && !item.exceptionType);
  if (missingExceptionRow) {
    return ElMessage.warning(`物料 ${missingExceptionRow.materialName || missingExceptionRow.id} 存在退回数量，请选择异常类型`);
  }
  const hasInboundQty = validDetails.some(item => toNumber(item.inboundQuantity) > 0);
  if (hasInboundQty && !processForm.value.warehouse) {
    return ElMessage.warning("存在合格入库数量时必须选择入库仓库");
  }

  await ElMessageBox.confirm(`是否提交发货单 "${processForm.value.deliveryNo}" 的处理结果？`, "提示", { type: "warning" });
  const response = await processPurchaseSupplierDelivery(processForm.value.deliveryId, {
    warehouse: processForm.value.warehouse,
    inboundDate: processForm.value.inboundDate,
    remark: processForm.value.remark,
    detailList: validDetails.map(item => ({
      deliveryDetailId: item.id,
      inboundQuantity: toNumber(item.inboundQuantity),
      returnQuantity: toNumber(item.returnQuantity),
      exceptionType: item.exceptionType,
      exceptionRemark: item.exceptionRemark,
    })),
  });
  const inboundNo = response?.data?.inboundNo ?? response?.inboundNo;
  const exceptionCount = response?.data?.exceptionCount ?? response?.exceptionCount ?? 0;
  ElMessage.success(inboundNo ? `处理成功，已生成并确认入库单 ${inboundNo}${exceptionCount ? `，退回 ${exceptionCount} 条异常` : ""}` : "处理成功");
  processOpen.value = false;
  getList();
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`是否删除发货单 "${row.deliveryNo}"？已入库或已退回的发货单不能删除。`, "提示", {
    type: "warning",
  });
  await delPurchaseSupplierDelivery(row.id);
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

function applyWorkbenchFocus() {
  const focus = String(route.query.focus || "").trim();
  if (focus !== "arrival") {
    return;
  }
  if (!queryParams.value.status) {
    queryParams.value.status = "shipping";
  }
  if (route.query.deliveryNo && !queryParams.value.deliveryNo) {
    queryParams.value.deliveryNo = String(route.query.deliveryNo);
  }
  ElMessage.info("当前从采购工作台进入，请先核对发货执行情况；到货后请进入到货确认。");
}

onMounted(async () => {
  await Promise.all([getPartnerOptions(), getWarehouseOptions()]);
  applyWorkbenchFocus();
  getList();
});
</script>

<style scoped>
.page-header-card {
  margin-bottom: 16px;
  padding: 20px 24px;
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.page-header-card__eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.page-header-card__title {
  margin: 10px 0 12px;
  font-size: 28px;
  line-height: 1.1;
  color: #111827;
}

.page-header-card__desc {
  margin: 0;
  max-width: 860px;
  color: #4b5563;
  line-height: 1.7;
}

.detail-section-title {
  margin-top: 16px;
  font-weight: 600;
  color: #303133;
}
</style>

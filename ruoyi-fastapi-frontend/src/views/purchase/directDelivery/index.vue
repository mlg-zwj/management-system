<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="直送单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入直送单号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 180px">
          <el-option label="物料商已发货" value="shipping" />
          <el-option label="委外已确认" value="processor_confirmed" />
          <el-option label="本公司已确认" value="company_confirmed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:directDelivery:add']">新增直送委外</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="deliveryList">
      <el-table-column label="直送单号" align="center" prop="deliveryNo" width="170" />
      <el-table-column label="采购订单" align="center" prop="purchaseOrderNo" width="170" />
      <el-table-column label="物料供应商" align="center" prop="materialSupplierName" min-width="160" show-overflow-tooltip />
      <el-table-column label="委外加工商" align="center" prop="outsourceProcessorName" min-width="160" show-overflow-tooltip />
      <el-table-column label="物料" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
      <el-table-column label="规格" align="center" prop="specification" width="140" show-overflow-tooltip />
      <el-table-column label="发货数量" align="center" prop="deliveryQty" width="100" />
      <el-table-column label="委外确认" align="center" prop="processorConfirmedQty" width="100" />
      <el-table-column label="本公司确认" align="center" prop="companyConfirmedQty" width="110" />
      <el-table-column label="状态" align="center" prop="status" width="130">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'shipping'" type="warning">物料商已发货</el-tag>
          <el-tag v-else-if="scope.row.status === 'processor_confirmed'" type="primary">委外已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 'company_confirmed'" type="success">本公司已确认</el-tag>
          <el-tag v-else type="info">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="物流单号" align="center" prop="logisticsNo" width="140" show-overflow-tooltip />
      <el-table-column label="发货时间" align="center" prop="supplierDeliveryTime" width="160">
        <template #default="scope">{{ parseTime(scope.row.supplierDeliveryTime, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="240" fixed="right">
        <template #default="scope">
          <el-button v-if="scope.row.status === 'shipping'" link type="primary" @click="openProcessorConfirm(scope.row)" v-hasPermi="['purchase:directDelivery:edit']">委外确认</el-button>
          <el-button v-if="scope.row.status === 'processor_confirmed'" link type="primary" @click="openCompanyConfirm(scope.row)" v-hasPermi="['purchase:directDelivery:edit']">本公司确认</el-button>
          <el-button v-if="scope.row.status !== 'company_confirmed' && scope.row.status !== 'cancelled'" link type="danger" @click="handleCancel(scope.row)" v-hasPermi="['purchase:directDelivery:edit']">取消</el-button>
          <el-button v-if="scope.row.status !== 'company_confirmed'" link type="danger" @click="handleDelete(scope.row)" v-hasPermi="['purchase:directDelivery:remove']">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="720px" append-to-body>
      <el-form ref="deliveryRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="采购订单" prop="purchaseOrderId">
          <el-select v-model="form.purchaseOrderId" placeholder="请选择直送委外采购订单" filterable style="width: 100%" @change="handleOrderChange">
            <el-option v-for="item in orderOptions" :key="item.id" :label="orderOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="采购明细" prop="purchaseOrderDetailId">
          <el-select v-model="form.purchaseOrderDetailId" placeholder="请选择采购明细" filterable style="width: 100%" @change="handleOrderDetailChange">
            <el-option v-for="item in orderDetailOptions" :key="item.id" :label="detailOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="委外加工商">
          <el-input v-model="form.outsourceProcessorName" disabled />
        </el-form-item>
        <el-form-item label="发货数量" prop="deliveryQty">
          <el-input-number v-model="form.deliveryQty" :precision="3" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="物流单号" prop="logisticsNo">
          <el-input v-model="form.logisticsNo" placeholder="请输入物流单号或送货单号" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="open = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="confirmTitle" v-model="confirmOpen" width="520px" append-to-body>
      <el-form ref="confirmRef" :model="confirmForm" :rules="confirmRules" label-width="110px">
        <el-form-item label="确认数量" prop="confirmQty">
          <el-input-number v-model="confirmForm.confirmQty" :precision="3" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="异常说明">
          <el-input v-model="confirmForm.exceptionRemark" type="textarea" :rows="3" placeholder="没有异常可留空" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="confirmForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitConfirm">确定</el-button>
          <el-button @click="confirmOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseDirectDelivery">
import { getCurrentInstance, onMounted, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { getPurchaseOrderDetailList, listPurchaseOrder } from "@/api/purchase/order";
import {
  addPurchaseDirectDelivery,
  cancelPurchaseDirectDelivery,
  companyConfirmPurchaseDirectDelivery,
  delPurchaseDirectDelivery,
  listPurchaseDirectDelivery,
  processorConfirmPurchaseDirectDelivery,
} from "@/api/purchase/directDelivery";

const { proxy } = getCurrentInstance();
const route = useRoute();

const deliveryList = ref([]);
const orderOptions = ref([]);
const orderDetailOptions = ref([]);
const loading = ref(false);
const showSearch = ref(true);
const open = ref(false);
const confirmOpen = ref(false);
const total = ref(0);
const title = ref("");
const confirmTitle = ref("");
const currentConfirmType = ref("");
const currentDelivery = ref(null);

const data = reactive({
  queryParams: { pageNum: 1, pageSize: 10, deliveryNo: undefined, purchaseOrderId: undefined, status: undefined },
  form: {},
  confirmForm: {},
  rules: {
    purchaseOrderId: [{ required: true, message: "请选择采购订单", trigger: "change" }],
    purchaseOrderDetailId: [{ required: true, message: "请选择采购明细", trigger: "change" }],
    deliveryQty: [{ required: true, message: "请输入发货数量", trigger: "blur" }],
  },
  confirmRules: {
    confirmQty: [{ required: true, message: "请输入确认数量", trigger: "blur" }],
  },
});

const { queryParams, form, rules, confirmForm, confirmRules } = toRefs(data);

function orderOptionLabel(item = {}) {
  return [item.orderNo, item.partnerName, item.receivePartyName].filter(Boolean).join(" / ");
}

function detailOptionLabel(item = {}) {
  const remaining = Number(item.remainingQuantity ?? item.remaining_quantity ?? item.quantity ?? 0);
  return [item.materialName, item.materialNo, item.specification, `可发 ${remaining}`].filter(Boolean).join(" / ");
}

function normalizeOrder(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    partnerName: source.partnerName ?? source.partner_name,
    receivePartyId: source.receivePartyId ?? source.receive_party_id,
    receivePartyName: source.receivePartyName ?? source.receive_party_name,
    status: source.status,
  };
}

function normalizeDetail(source = {}) {
  return {
    id: source.id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    quantity: Number(source.quantity ?? 0),
    remainingQuantity: Number(source.remainingQuantity ?? source.remaining_quantity ?? source.quantity ?? 0),
  };
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseDirectDelivery(queryParams.value);
    deliveryList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function getOrderOptions() {
  const response = await listPurchaseOrder({ pageNum: 1, pageSize: 1000, receiveMode: "direct_to_outsource" });
  orderOptions.value = (response.rows || []).filter(item => Number(item.status) !== 0 && Number(item.status) !== 4).map(item => normalizeOrder(item));
}

async function handleOrderChange(orderId) {
  form.value.purchaseOrderDetailId = undefined;
  orderDetailOptions.value = [];
  const order = orderOptions.value.find(item => item.id === orderId);
  form.value.outsourceProcessorId = order?.receivePartyId;
  form.value.outsourceProcessorName = order?.receivePartyName;
  if (!orderId) return;
  const response = await getPurchaseOrderDetailList(orderId);
  orderDetailOptions.value = (response.data || []).map(item => normalizeDetail(item)).filter(item => Number(item.remainingQuantity || 0) > 0);
}

function handleOrderDetailChange(detailId) {
  const detail = orderDetailOptions.value.find(item => item.id === detailId);
  if (detail) form.value.deliveryQty = Number(detail.remainingQuantity || detail.quantity || 0);
}

function reset() {
  form.value = { purchaseOrderId: undefined, purchaseOrderDetailId: undefined, deliveryQty: 0, logisticsNo: undefined, remark: undefined };
  orderDetailOptions.value = [];
  proxy.resetForm("deliveryRef");
}

async function handleAdd() {
  reset();
  await getOrderOptions();
  title.value = "新增直送委外单";
  open.value = true;
}

async function submitForm() {
  try { await proxy.$refs.deliveryRef.validate(); } catch { return; }
  if (Number(form.value.deliveryQty || 0) <= 0) return ElMessage.warning("发货数量必须大于0");
  await addPurchaseDirectDelivery(form.value);
  ElMessage.success("新增成功");
  open.value = false;
  getList();
}

function openProcessorConfirm(row) {
  currentDelivery.value = row;
  currentConfirmType.value = "processor";
  confirmTitle.value = "委外加工商确认到货";
  confirmForm.value = { confirmQty: Number(row.deliveryQty || 0), exceptionFlag: 0, exceptionRemark: undefined, remark: undefined };
  confirmOpen.value = true;
}

function openCompanyConfirm(row) {
  currentDelivery.value = row;
  currentConfirmType.value = "company";
  confirmTitle.value = "本公司确认到货";
  confirmForm.value = { confirmQty: Number(row.processorConfirmedQty || row.deliveryQty || 0), exceptionFlag: 0, exceptionRemark: undefined, remark: undefined };
  confirmOpen.value = true;
}

async function submitConfirm() {
  try { await proxy.$refs.confirmRef.validate(); } catch { return; }
  if (!currentDelivery.value?.id) return;
  const payload = {
    ...confirmForm.value,
    exceptionFlag: confirmForm.value.exceptionRemark ? 1 : 0,
  };
  if (currentConfirmType.value === "processor") {
    await processorConfirmPurchaseDirectDelivery(currentDelivery.value.id, payload);
    ElMessage.success("委外确认成功");
  } else {
    await companyConfirmPurchaseDirectDelivery(currentDelivery.value.id, payload);
    ElMessage.success("本公司确认成功");
  }
  confirmOpen.value = false;
  getList();
}

async function handleCancel(row) {
  await ElMessageBox.confirm(`是否取消直送单 "${row.deliveryNo}"？`, "提示", { type: "warning" });
  await cancelPurchaseDirectDelivery(row.id);
  ElMessage.success("取消成功");
  getList();
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`是否删除直送单 "${row.deliveryNo}"？`, "提示", { type: "warning" });
  await delPurchaseDirectDelivery(row.id);
  ElMessage.success("删除成功");
  getList();
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.purchaseOrderId = undefined;
  handleQuery();
}

function applyOrderFocus() {
  if (route.query.orderId && !queryParams.value.purchaseOrderId) {
    queryParams.value.purchaseOrderId = Number(route.query.orderId);
  }
}

onMounted(async () => {
  await getOrderOptions();
  applyOrderFocus();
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
</style>

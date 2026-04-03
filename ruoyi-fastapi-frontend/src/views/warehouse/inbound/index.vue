<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="入库单号" prop="inboundNo">
        <el-input
          v-model="queryParams.inboundNo"
          placeholder="请输入入库单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable style="width: 200px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待入库" :value="0" />
          <el-option label="已入库" :value="1" />
          <el-option label="已取消" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['material:inbound:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['material:inbound:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Select" :disabled="single" @click="handleConfirm" v-hasPermi="['material:inbound:edit']">确认入库</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['material:inbound:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="inboundList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
      <el-table-column label="采购订单号" align="center" prop="orderNo" width="180" />
      <el-table-column label="供应商" align="center" prop="partnerName" :show-overflow-tooltip="true" />
      <el-table-column label="入库类型" align="center" prop="inboundType" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.inboundType === 1 ? 'primary' : 'info'" size="small">
            {{ scope.row.inboundType === 1 ? '采购入库' : scope.row.inboundType === 2 ? '退货入库' : '其他入库' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="入库数量" align="center" prop="totalQuantity" width="100" />
      <el-table-column label="入库金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="入库仓库" align="center" prop="warehouse" width="120" />
      <el-table-column label="入库日期" align="center" prop="inboundDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.inboundDate, "{y}-{m}-{d}") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待入库</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="success">已入库</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="检验结果" align="center" prop="inspectResult" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.inspectResult === 0" type="info">待检</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 1" type="success">合格</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 2" type="danger">不合格</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="下一步动作" align="center" width="150">
        <template #default="scope">
          <el-tag :type="nextStepType(scope.row)" effect="plain">
            {{ nextStepLabel(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="320" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-button link type="primary" @click="handleOpenNextStep(scope.row)">下一步</el-button>
          <el-button link type="warning" @click="handleViewOrder(scope.row)">采购订单</el-button>
          <el-button link type="success" @click="handleViewAllocation(scope.row)">分配</el-button>
          <el-tooltip v-if="scope.row.status === 0" content="确认入库" placement="top">
            <el-button link type="primary" icon="Select" @click="handleConfirm(scope.row)" v-hasPermi="['material:inbound:edit']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['material:inbound:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['material:inbound:remove']" />
          </el-tooltip>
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

    <el-dialog :title="title" v-model="open" width="1280px" class="material-inbound-dialog" append-to-body>
      <el-form ref="inboundRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="采购订单" prop="orderId">
              <el-select v-model="form.orderId" placeholder="请选择采购订单" style="width: 100%" clearable @change="handleOrderChange">
                <el-option v-for="item in purchaseOrderOptions" :key="item.id" :label="item.orderNo" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="partnerId">
              <el-select v-model="form.partnerId" placeholder="请选择供应商" style="width: 100%">
                <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库类型" prop="inboundType">
              <el-select v-model="form.inboundType" placeholder="请选择" style="width: 100%">
                <el-option label="采购入库" :value="1" />
                <el-option label="退货入库" :value="2" />
                <el-option label="其他入库" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="入库仓库" prop="warehouse">
              <el-select v-model="form.warehouse" placeholder="请选择入库仓库" style="width: 100%" clearable>
                <el-option v-for="item in warehouseOptions" :key="item.id" :label="item.warehouseName" :value="item.warehouseName" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="入库日期" prop="inboundDate">
              <el-date-picker clearable v-model="form.inboundDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="检验结果" prop="inspectResult">
              <el-select v-model="form.inspectResult" placeholder="请选择" style="width: 100%">
                <el-option label="待检" :value="0" />
                <el-option label="合格" :value="1" />
                <el-option label="不合格" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>

        <el-form-item label="入库明细">
          <el-table :data="detailList" border style="width: 100%" max-height="400">
            <el-table-column label="物料编号" align="center" prop="materialNo" width="120" />
            <el-table-column label="物料名称" align="center" prop="materialName" :show-overflow-tooltip="true" />
            <el-table-column label="规格型号" align="center" prop="specification" width="140" />
            <el-table-column label="单位" align="center" prop="unit" width="80" />
            <el-table-column label="订单数量" align="center" prop="orderQuantity" width="100" />
            <el-table-column label="已入库" align="center" prop="receivedQuantity" width="100" />
            <el-table-column label="剩余可入库" align="center" prop="remainingQuantity" width="120" />
            <el-table-column label="本次入库数量" align="center" prop="inboundQuantity" width="120">
              <template #default="scope">
                <div class="editable-cell" @dblclick="startCellEdit(scope.row, 'inboundQuantity')">
                  <el-input
                    v-if="scope.row._editingField === 'inboundQuantity'"
                    v-model="scope.row._inboundQuantityDraft"
                    class="editable-cell-input"
                    size="small"
                    @blur="confirmCellEdit(scope.row, 'inboundQuantity')"
                    @keyup.enter="confirmCellEdit(scope.row, 'inboundQuantity')"
                    @keyup.esc="cancelCellEdit(scope.row, 'inboundQuantity')"
                  />
                  <span v-else class="editable-cell-text">{{ formatCellNumber(scope.row.inboundQuantity, 3) }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="单价" align="center" prop="unitPrice" width="100">
              <template #default="scope">
                <span>{{ formatCellNumber(scope.row.unitPrice, 2) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="总价" align="center" prop="totalPrice" width="120">
              <template #default="scope">
                <span>{{ scope.row.totalPrice || 0 }}</span>
              </template>
            </el-table-column>
          </el-table>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialInbound">
import { ref, reactive, toRefs, getCurrentInstance, nextTick } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { useRoute, useRouter } from "vue-router";
import {
  listMaterialInbound,
  getMaterialInbound,
  delMaterialInbound,
  addMaterialInbound,
  updateMaterialInbound,
  confirmMaterialInbound
} from "@/api/material/inbound";
import { listPurchaseOrder, getPurchaseOrderDetailList } from "@/api/purchase/order";
import { listPartner } from "@/api/system/partner";
import { listWarehouse } from "@/api/master/warehouse";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const inboundList = ref([]);
const partnerOptions = ref([]);
const purchaseOrderOptions = ref([]);
const warehouseOptions = ref([]);
const detailList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inboundNo: undefined,
    orderId: undefined,
    partnerId: undefined,
    status: undefined
  },
  rules: {
    orderId: [{
      validator: (_rule, value, callback) => {
        if (Number(form.value.inboundType) === 1 && !value) {
          callback(new Error("采购入库必须选择采购订单"));
          return;
        }
        callback();
      },
      trigger: "change"
    }],
    partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    inboundType: [{ required: true, message: "入库类型不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function toNumber(value, precision = 3) {
  const numberValue = Number(value ?? 0);
  if (Number.isNaN(numberValue)) {
    return 0;
  }
  return Number(numberValue.toFixed(precision));
}

function withDetailUiState(detail = {}) {
  return {
    ...detail,
    _editingField: undefined,
    _inboundQuantityDraft: detail.inboundQuantity ?? detail.inbound_quantity ?? 0
  };
}

function formatCellNumber(value, precision = 2) {
  const numberValue = Number(value ?? 0);
  if (Number.isNaN(numberValue)) {
    return "0";
  }
  return numberValue.toFixed(precision).replace(/\.?0+$/, "") || "0";
}

function normalizePurchaseOrder(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    status: source.status
  };
}

function normalizeInboundForm(source = {}) {
  return {
    id: source.id,
    inboundNo: source.inboundNo ?? source.inbound_no,
    orderId: source.orderId ?? source.order_id,
    orderNo: source.orderNo ?? source.order_no,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    inboundType: source.inboundType ?? source.inbound_type,
    totalQuantity: source.totalQuantity ?? source.total_quantity ?? 0,
    totalAmount: source.totalAmount ?? source.total_amount ?? 0,
    status: source.status,
    inboundDate: source.inboundDate ?? source.inbound_date,
    warehouse: source.warehouse,
    inspectorId: source.inspectorId ?? source.inspector_id,
    inspectorName: source.inspectorName ?? source.inspector_name,
    inspectTime: source.inspectTime ?? source.inspect_time,
    inspectResult: source.inspectResult ?? source.inspect_result,
    remark: source.remark,
    detailList: source.detailList ?? source.detail_list ?? []
  };
}

function normalizeInboundDetail(source = {}) {
  return withDetailUiState({
    id: source.id,
    orderDetailId: source.orderDetailId ?? source.order_detail_id,
    bomId: source.bomId ?? source.bom_id,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    unit: source.unit,
    moldId: source.moldId ?? source.mold_id,
    moldNo: source.moldNo ?? source.mold_no,
    partId: source.partId ?? source.part_id,
    partName: source.partName ?? source.part_name,
    orderQuantity: toNumber(source.orderQuantity ?? source.order_quantity, 3),
    receivedQuantity: toNumber(source.receivedQuantity ?? source.received_quantity, 3),
    remainingQuantity: toNumber(source.remainingQuantity ?? source.remaining_quantity, 3),
    inboundQuantity: toNumber(source.inboundQuantity ?? source.inbound_quantity, 3),
    unitPrice: toNumber(source.unitPrice ?? source.unit_price, 2),
    totalPrice: toNumber(source.totalPrice ?? source.total_price, 2),
    remark: source.remark
  });
}

function normalizePurchaseOrderDetail(source = {}, currentDetail = undefined) {
  const orderQuantity = toNumber(source.quantity, 3);
  const totalInboundQuantity = toNumber(source.inboundQuantity ?? source.inbound_quantity, 3);
  const currentInboundQuantity = toNumber(currentDetail?.inboundQuantity ?? currentDetail?.inbound_quantity, 3);
  const receivedQuantity = Math.max(toNumber(totalInboundQuantity - currentInboundQuantity, 3), 0);
  const remainingQuantity = Math.max(toNumber(orderQuantity - receivedQuantity, 3), 0);
  const inboundQuantity = currentDetail ? currentInboundQuantity : remainingQuantity;
  const unitPrice = toNumber(source.unitPrice ?? source.unit_price ?? currentDetail?.unitPrice ?? currentDetail?.unit_price, 2);
  return withDetailUiState({
    id: currentDetail?.id,
    orderDetailId: source.id,
    bomId: source.bomId ?? source.bom_id ?? currentDetail?.bomId ?? currentDetail?.bom_id,
    materialId: source.materialId ?? source.material_id,
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    specification: source.specification,
    unit: source.unit,
    moldId: source.moldId ?? source.mold_id ?? currentDetail?.moldId ?? currentDetail?.mold_id,
    moldNo: source.moldNo ?? source.mold_no ?? currentDetail?.moldNo ?? currentDetail?.mold_no,
    partId: source.partId ?? source.part_id ?? currentDetail?.partId ?? currentDetail?.part_id,
    partName: source.partName ?? source.part_name ?? currentDetail?.partName ?? currentDetail?.part_name,
    orderQuantity,
    receivedQuantity,
    remainingQuantity,
    inboundQuantity,
    unitPrice,
    totalPrice: toNumber(currentDetail?.totalPrice ?? currentDetail?.total_price ?? inboundQuantity * unitPrice, 2),
    remark: currentDetail?.remark ?? source.remark
  });
}

function calculateRowTotal(row) {
  const maxQuantity = Number(row.remainingQuantity ?? row.orderQuantity ?? 0);
  if (Number(row.inboundQuantity || 0) > maxQuantity) {
    row.inboundQuantity = maxQuantity;
    ElMessage.warning(`物料${row.materialName || row.materialNo}的入库数量不能超过剩余可入库数量`);
  }
  row.inboundQuantity = toNumber(row.inboundQuantity, 3);
  row.unitPrice = toNumber(row.unitPrice, 2);
  row.totalPrice = toNumber(row.inboundQuantity * row.unitPrice, 2);
  calculateTotal();
}

function calculateTotal() {
  let totalQuantity = 0;
  let totalAmount = 0;
  detailList.value.forEach(row => {
    totalQuantity += Number(row.inboundQuantity || 0);
    totalAmount += Number(row.totalPrice || 0);
  });
  form.value.totalQuantity = toNumber(totalQuantity, 3);
  form.value.totalAmount = toNumber(totalAmount, 2);
}

function nextStepLabel(row = {}) {
  const status = Number(row.status);
  if (status === 0) {
    return Number(row.inspectResult) === 1 ? "确认入库" : "先检验后入库";
  }
  if (status === 1) {
    return "去做入库分配";
  }
  return "入库单已取消";
}

function nextStepType(row = {}) {
  const status = Number(row.status);
  if (status === 0) {
    return Number(row.inspectResult) === 1 ? "warning" : "info";
  }
  if (status === 1) {
    return "success";
  }
  return "info";
}

function startCellEdit(row, field) {
  finalizeAllDetailEdits();
  if (!row) {
    return;
  }
  row._editingField = field;
  row._inboundQuantityDraft = row.inboundQuantity ?? 0;
  nextTick(() => {
    const input = document.querySelector(".material-inbound-dialog .editable-cell-input input");
    input?.focus();
    input?.select();
  });
}

function confirmCellEdit(row, field) {
  if (!row || row._editingField !== field) {
    return;
  }
  if (field === "inboundQuantity") {
    row.inboundQuantity = toNumber(row._inboundQuantityDraft, 3);
    row._inboundQuantityDraft = row.inboundQuantity;
    row._editingField = undefined;
    calculateRowTotal(row);
  }
}

function cancelCellEdit(row, field) {
  if (!row || row._editingField !== field) {
    return;
  }
  if (field === "inboundQuantity") {
    row._inboundQuantityDraft = row.inboundQuantity ?? 0;
  }
  row._editingField = undefined;
}

function finalizeAllDetailEdits() {
  detailList.value.forEach(row => {
    if (row?._editingField === "inboundQuantity") {
      confirmCellEdit(row, "inboundQuantity");
    }
  });
}

async function loadOrderDetailList(orderId, currentDetails = []) {
  if (!orderId) {
    detailList.value = [];
    calculateTotal();
    return;
  }
  const currentDetailMap = new Map(
    currentDetails
      .filter(item => item?.orderDetailId)
      .map(item => [item.orderDetailId, normalizeInboundDetail(item)])
  );
  const response = await getPurchaseOrderDetailList(orderId);
  const mappedDetails = (response.data || [])
    .map(item => normalizePurchaseOrderDetail(item, currentDetailMap.get(item.id)))
    .filter(item => item.remainingQuantity > 0 || item.inboundQuantity > 0);
  detailList.value = mappedDetails;
  calculateTotal();
  if (!mappedDetails.length) {
    ElMessage.warning("该采购订单暂无可入库明细");
  }
}

async function getList() {
  loading.value = true;
  try {
    const response = await listMaterialInbound(queryParams.value);
    inboundList.value = (response.rows || []).map(item => normalizeInboundForm(item));
    total.value = response.total;
  } finally {
    loading.value = false;
  }
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000 });
  partnerOptions.value = response.rows || [];
}

async function getPurchaseOrderOptions() {
  const response = await listPurchaseOrder({ pageSize: 1000 });
  purchaseOrderOptions.value = (response.rows || [])
    .map(item => normalizePurchaseOrder(item))
    .filter(item => [1, 2].includes(Number(item.status)));
}

async function getWarehouseOptions() {
  const response = await listWarehouse({ pageSize: 1000 });
  warehouseOptions.value = response.rows || [];
}

async function handleOrderChange(orderId) {
  const order = purchaseOrderOptions.value.find(item => item.id === orderId);
  if (!order) {
    form.value.orderNo = undefined;
    form.value.partnerId = undefined;
    form.value.partnerName = undefined;
    detailList.value = [];
    calculateTotal();
    return;
  }
  form.value.orderNo = order.orderNo;
  form.value.partnerId = order.partnerId;
  form.value.partnerName = order.partnerName;
  await loadOrderDetailList(orderId);
}

async function handleAddFromOrder(orderId) {
  reset();
  open.value = true;
  title.value = "从采购订单创建入库单";
  form.value.inboundType = 1;
  form.value.orderId = orderId;
  await handleOrderChange(orderId);
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.orderId = undefined;
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "添加物料入库";
}

async function handleUpdate(row) {
  reset();
  const inboundId = row.id || ids.value;
  const response = await getMaterialInbound(inboundId);
  form.value = normalizeInboundForm(response.data || response);
  if (form.value.orderId && !purchaseOrderOptions.value.find(item => item.id === form.value.orderId)) {
    purchaseOrderOptions.value.unshift({
      id: form.value.orderId,
      orderNo: form.value.orderNo,
      partnerId: form.value.partnerId,
      partnerName: form.value.partnerName,
      status: 2
    });
  }
  const existingDetailList = (form.value.detailList || []).map(item => normalizeInboundDetail(item));
  if (form.value.orderId) {
    await loadOrderDetailList(form.value.orderId, existingDetailList);
  } else {
    detailList.value = existingDetailList;
    calculateTotal();
  }
  open.value = true;
  title.value = "修改物料入库";
}

async function handleRouteAutoOpen() {
  if (route.query.autoOpen !== "1") {
    return;
  }
  const inboundId = Number(route.query.inboundId);
  if (!inboundId) {
    return;
  }
  await handleUpdate({ id: inboundId });
  const nextQuery = {};
  if (route.query.orderId) {
    nextQuery.orderId = String(route.query.orderId);
  }
  await router.replace({
    path: "/warehouse/inbound",
    query: nextQuery,
  });
}

async function submitForm() {
  finalizeAllDetailEdits();
  try {
    await proxy.$refs.inboundRef.validate();
  } catch {
    return;
  }

  if (!detailList.value.length) {
    ElMessage.warning("请先选择采购订单并带出入库明细");
    return;
  }
  const validDetails = detailList.value.filter(item => Number(item.inboundQuantity || 0) > 0);
  if (!validDetails.length) {
    ElMessage.warning("请至少填写一条大于0的入库数量");
    return;
  }
  const invalidDetail = validDetails.find(item => Number(item.inboundQuantity || 0) > Number(item.remainingQuantity || item.orderQuantity || 0));
  if (invalidDetail) {
    ElMessage.warning(`物料${invalidDetail.materialName || invalidDetail.materialNo}的入库数量超过剩余可入库数量`);
    return;
  }

  const payload = {
    ...form.value,
    detailList: validDetails.map(item => ({
      id: item.id,
      orderDetailId: item.orderDetailId,
      bomId: item.bomId,
      materialId: item.materialId,
      materialNo: item.materialNo,
      materialName: item.materialName,
      specification: item.specification,
      unit: item.unit,
      orderQuantity: item.orderQuantity,
      moldId: item.moldId,
      moldNo: item.moldNo,
      partId: item.partId,
      partName: item.partName,
      inboundQuantity: item.inboundQuantity,
      unitPrice: item.unitPrice,
      totalPrice: item.totalPrice,
      remark: item.remark
    }))
  };

  if (form.value.id !== undefined) {
    await updateMaterialInbound(payload);
    ElMessage.success("修改成功");
  } else {
    await addMaterialInbound(payload);
    ElMessage.success("新增成功");
  }
  open.value = false;
  getList();
}

function reset() {
  form.value = {
    id: undefined,
    orderId: undefined,
    orderNo: undefined,
    partnerId: undefined,
    partnerName: undefined,
    inboundType: 1,
    warehouse: undefined,
    inboundDate: undefined,
    inspectResult: 0,
    totalQuantity: 0,
    totalAmount: 0,
    remark: undefined
  };
  detailList.value = [];
  proxy.resetForm("inboundRef");
}

async function handleConfirm(row) {
  const currentRow = row || inboundList.value.find(item => item.id === ids.value[0]);
  const inboundId = currentRow?.id || ids.value[0];
  if (!inboundId) {
    ElMessage.warning("请选择入库单");
    return;
  }
  if (Number(currentRow?.status) !== 0) {
    ElMessage.warning("只有待入库状态的入库单才能确认");
    return;
  }
  if (Number(currentRow?.inspectResult) !== 1) {
    ElMessage.warning("请先将检验结果设置为合格，再确认入库");
    return;
  }
  await ElMessageBox.confirm(`是否确认入库单"${currentRow?.inboundNo || inboundId}"？`, "提示", {
    type: "warning"
  });
  await confirmMaterialInbound(inboundId);
  ElMessage.success("确认成功");
  getList();
}

function handleViewOrder(row) {
  if (!row?.orderId) {
    ElMessage.warning("当前入库单未关联采购订单");
    return;
  }
  router.push({
    path: "/purchase/order",
    query: {
      orderId: String(row.orderId),
      autoOpen: "1",
      t: String(Date.now())
    }
  });
}

function handleViewAllocation(row) {
  router.push({
    path: "/warehouse/inboundAllocation",
    query: {
      inboundNo: row.inboundNo || undefined,
      t: String(Date.now())
    }
  });
}

async function handleOpenNextStep(row) {
  const status = Number(row?.status);
  if (status === 0) {
    await handleConfirm(row);
    return;
  }
  if (status === 1) {
    handleViewAllocation(row);
    return;
  }
  ElMessage.info("当前入库单已取消");
}

async function handleDelete(row) {
  const inboundIds = row.id || ids.value;
  await ElMessageBox.confirm(`是否确认删除物料入库编号为"${inboundIds}"的数据项？`, "提示", {
    type: "warning"
  });
  await delMaterialInbound(inboundIds);
  ElMessage.success("删除成功");
  getList();
}

function cancel() {
  open.value = false;
  reset();
}

async function init() {
  await Promise.all([getPartnerOptions(), getPurchaseOrderOptions(), getWarehouseOptions()]);

  if (route.query.inboundNo) {
    queryParams.value.inboundNo = String(route.query.inboundNo);
  }
  if (route.query.orderId) {
    const orderId = Number(route.query.orderId);
    if (orderId) {
      queryParams.value.orderId = orderId;
    }
  }

  await getList();
  await handleRouteAutoOpen();

  if (route.query.fromOrder === "1" && route.query.autoOpen === "1" && route.query.orderId) {
    const orderId = Number(route.query.orderId);
    if (orderId) {
      await handleAddFromOrder(orderId);
      await router.replace({
        path: "/warehouse/inbound",
        query: queryParams.value.orderId ? { orderId: String(queryParams.value.orderId) } : {}
      });
    }
  }
}

init();
</script>

<style scoped>
.editable-cell {
  min-height: 30px;
  padding: 0 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: text;
}

.editable-cell-text {
  width: 100%;
  padding: 0 4px;
  line-height: 30px;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.editable-cell-input {
  width: 100%;
}

.editable-cell-input :deep(.el-input__wrapper) {
  padding: 0 8px;
}

.editable-cell-input :deep(.el-input__inner) {
  text-align: center;
}
</style>

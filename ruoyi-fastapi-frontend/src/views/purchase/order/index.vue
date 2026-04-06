<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="订单号" prop="orderNo">
        <el-input
          v-model="queryParams.orderNo"
          placeholder="请输入订单号"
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
          <el-option label="待确认" :value="0" />
          <el-option label="已确认" :value="1" />
          <el-option label="部分入库" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:order:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['purchase:order:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Select" :disabled="single" @click="handleConfirm" v-hasPermi="['purchase:order:edit']">确认</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['purchase:order:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="orderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="订单号" align="center" prop="orderNo" width="160" />
      <el-table-column label="供应商" align="center" prop="partnerName" :show-overflow-tooltip="true" />
      <el-table-column label="联系人" align="center" prop="contactPerson" width="100" />
      <el-table-column label="联系电话" align="center" prop="contactPhone" width="120" />
      <el-table-column label="订单金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="下单日期" align="center" prop="orderDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.orderDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="到货日期" align="center" prop="expectedDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待确认</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">部分入库</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="采购员" align="center" prop="buyerName" width="100" />
      <el-table-column label="联系方式" align="center" prop="buyerPhone" width="140" />
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip v-if="scope.row.status === 0" content="确认" placement="top">
            <el-button link type="primary" icon="Select" @click="handleConfirm(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:order:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:order:remove']" />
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

    <el-dialog :title="title" v-model="open" width="1280px" top="5vh" class="purchase-order-dialog" append-to-body>
      <el-form ref="orderRef" :model="form" :rules="rules" label-width="96px" class="purchase-order-form">
        <section class="purchase-order-section">
          <div class="purchase-order-section-header">
            <div>
              <div class="purchase-order-section-title">基础信息</div>
              <div class="purchase-order-section-desc">先确认订单来源、供应商和采购信息</div>
            </div>
          </div>

          <el-row :gutter="16" class="purchase-order-grid">
            <el-col :xs="24" :sm="12" :lg="form.requestNo ? 8 : 12">
              <el-form-item label="订单号" prop="orderNo">
                <el-input v-model="form.orderNo" placeholder="请输入订单号" />
              </el-form-item>
            </el-col>
            <el-col v-if="form.requestNo" :xs="24" :sm="12" :lg="8">
              <el-form-item label="申请单号">
                <el-input v-model="form.requestNo" disabled>
                  <template #prepend>
                    <el-link type="primary" :href="`/purchase/request`" target="_blank">查看申请</el-link>
                  </template>
                </el-input>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="form.requestNo ? 8 : 12">
              <el-form-item label="供应商" prop="partnerId">
                <el-select v-model="form.partnerId" placeholder="请选择供应商" style="width: 100%" @change="handlePartnerChange">
                  <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
                </el-select>
              </el-form-item>
            </el-col>

            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="联系人" prop="contactPerson">
                <el-input v-model="form.contactPerson" placeholder="请输入联系人" />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="联系电话" prop="contactPhone">
                <el-input v-model="form.contactPhone" placeholder="请输入联系电话" />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="订单金额" prop="totalAmount">
                <el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>

            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="采购部门" prop="buyerDeptId">
                <el-tree-select
                  v-model="form.buyerDeptId"
                  :data="buyerDeptOptions"
                  :props="{ value: 'id', label: 'label', children: 'children' }"
                  value-key="id"
                  placeholder="请选择采购部门"
                  clearable
                  check-strictly
                  @change="handleBuyerDeptChange"
                />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="采购员" prop="buyerId">
                <el-select
                  v-model="form.buyerId"
                  placeholder="请先选择采购部门"
                  style="width: 100%"
                  clearable
                  filterable
                  :disabled="!form.buyerDeptId"
                  @change="handleBuyerChange"
                >
                  <el-option v-for="item in buyerOptions" :key="item.userId" :label="formatBuyerOptionLabel(item)" :value="item.userId" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="联系方式" prop="buyerPhone">
                <el-input v-model="form.buyerPhone" placeholder="选择采购员后自动带出" disabled />
              </el-form-item>
            </el-col>

            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="下单日期" prop="orderDate">
                <el-date-picker
                  clearable
                  v-model="form.orderDate"
                  type="date"
                  value-format="YYYY-MM-DD"
                  placeholder="请选择"
                  style="width: 100%"
                  :disabled-date="disabledOrderDate"
                />
              </el-form-item>
            </el-col>
            <el-col :xs="24" :sm="12" :lg="8">
              <el-form-item label="预计到货" prop="expectedDate">
                <el-date-picker
                  clearable
                  v-model="form.expectedDate"
                  type="date"
                  value-format="YYYY-MM-DD"
                  placeholder="请选择"
                  style="width: 100%"
                  :disabled-date="disabledExpectedDate"
                />
              </el-form-item>
            </el-col>
          </el-row>
        </section>

        <section class="purchase-order-section">
          <div class="purchase-order-section-header">
            <div>
              <div class="purchase-order-section-title">补充说明</div>
              <div class="purchase-order-section-desc">记录订单说明、交付要求或特殊备注</div>
            </div>
          </div>
          <el-form-item label="备注" prop="remark" class="purchase-order-remark-item">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
          </el-form-item>
        </section>

        <section class="purchase-order-section purchase-order-detail-panel">
          <el-form-item class="purchase-order-detail-form-item" label-width="0">
            <div class="purchase-order-detail-section">
              <div class="purchase-order-detail-header">
                <div>
                  <div class="purchase-order-section-title">采购明细</div>
                  <div class="purchase-order-detail-hint">双击数量、单价和备注可直接编辑</div>
                </div>
                <el-button type="primary" link icon="Plus" @click="addDetail">添加明细</el-button>
              </div>
              <el-table :data="detailList" border class="purchase-order-detail-table" max-height="360">
              <el-table-column type="index" label="序号" width="60" align="center" />
              <el-table-column label="物料选择" align="center" width="180">
                <template #default="scope">
                  <el-select
                    v-model="scope.row.materialId"
                    placeholder="请选择物料"
                    style="width: 100%"
                    clearable
                    @change="handleMaterialChange(scope.$index, scope.row.materialId)"
                  >
                    <el-option v-for="item in materialOptions" :key="item.id" :label="item.materialName" :value="item.id" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="物料编号" align="center" prop="materialNo" width="110" />
              <el-table-column label="申请单号" align="center" prop="requestNo" width="160" :show-overflow-tooltip="true" />
              <el-table-column label="物料名称" align="center" prop="materialName" :show-overflow-tooltip="true" />
              <el-table-column label="规格型号" align="center" prop="specification" width="140" />
              <el-table-column label="设变影响" align="center" width="100">
                <template #default="scope">
                  <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger" size="small">待复核</el-tag>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="单位" align="center" prop="unit" width="80" />
              <el-table-column label="数量" align="center" width="110">
                <template #default="scope">
                  <div class="editable-cell" @dblclick="startCellEdit(scope.$index, 'quantity')">
                    <el-input
                      v-if="scope.row._editingField === 'quantity'"
                      v-model="scope.row._quantityDraft"
                      class="editable-cell-input"
                      size="small"
                      @blur="confirmCellEdit(scope.$index, 'quantity')"
                      @keyup.enter="confirmCellEdit(scope.$index, 'quantity')"
                      @keyup.esc="cancelCellEdit(scope.$index, 'quantity')"
                    />
                    <span v-else class="editable-cell-text">{{ formatCellNumber(scope.row.quantity, 3) }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="单价" align="center" width="110">
                <template #default="scope">
                  <div class="editable-cell" @dblclick="startCellEdit(scope.$index, 'unitPrice')">
                    <el-input
                      v-if="scope.row._editingField === 'unitPrice'"
                      v-model="scope.row._unitPriceDraft"
                      class="editable-cell-input"
                      size="small"
                      @blur="confirmCellEdit(scope.$index, 'unitPrice')"
                      @keyup.enter="confirmCellEdit(scope.$index, 'unitPrice')"
                      @keyup.esc="cancelCellEdit(scope.$index, 'unitPrice')"
                    />
                    <span v-else class="editable-cell-text">{{ formatCellNumber(scope.row.unitPrice, 2) }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="总价" align="center" prop="totalPrice" width="110">
                <template #default="scope">
                  <span>{{ scope.row.totalPrice || 0 }}</span>
                </template>
              </el-table-column>
              <el-table-column label="备注" align="center" prop="remark" width="140">
                <template #default="scope">
                  <div class="editable-cell editable-cell-remark" @dblclick="startCellEdit(scope.$index, 'remark')">
                    <el-input
                      v-if="scope.row._editingField === 'remark'"
                      v-model="scope.row._remarkDraft"
                      class="editable-cell-input"
                      size="small"
                      @blur="confirmCellEdit(scope.$index, 'remark')"
                      @keyup.enter="confirmCellEdit(scope.$index, 'remark')"
                      @keyup.esc="cancelCellEdit(scope.$index, 'remark')"
                    />
                    <span v-else class="editable-cell-text editable-cell-text-left">{{ scope.row.remark || '备注' }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="操作" align="center" width="80">
                <template #default="scope">
                  <el-button type="danger" link icon="Delete" @click="removeDetail(scope.$index)" />
                </template>
              </el-table-column>
            </el-table>
            </div>
          </el-form-item>
        </section>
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

<script setup name="PurchaseOrder">
import { ref, reactive, toRefs, getCurrentInstance, onMounted, nextTick } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useRoute, useRouter } from "vue-router";
import { parseTime } from "@/utils/ruoyi";
import { getInfo } from "@/api/login";
import { listPartner } from "@/api/system/partner";
import { deptTreeSelect, getUser, listUser } from "@/api/system/user";
import { listMaterial } from "@/api/master/material";
import {
  listPurchaseOrder,
  getPurchaseOrder,
  delPurchaseOrder,
  addPurchaseOrder,
  updatePurchaseOrder,
  confirmPurchaseOrder,
  getPurchaseOrderDetailList
} from "@/api/purchase/order";
import { getPurchaseRequest, listPurchaseRequestDetail } from "@/api/purchase/request";

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const orderList = ref([]);
const partnerOptions = ref([]);
const materialOptions = ref([]);
const buyerDeptOptions = ref([]);
const buyerOptions = ref([]);
const detailList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const currentBuyer = ref({});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    orderNo: undefined,
    partnerId: undefined,
    status: undefined
  },
  rules: {
    orderNo: [{ required: true, message: "订单号不能为空", trigger: "blur" }],
    partnerId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
    buyerId: [{ required: true, message: "采购员不能为空", trigger: "change" }],
    expectedDate: [{
      validator: (_rule, value, callback) => {
        const orderDate = parseDateValue(form.value.orderDate);
        const expectedDate = parseDateValue(value);
        if (orderDate && expectedDate && expectedDate.getTime() < orderDate.getTime()) {
          callback(new Error("预计到货日期不能早于下单日期"));
          return;
        }
        callback();
      },
      trigger: "change"
    }]
  }
});

const { queryParams, form, rules } = toRefs(data);

function createDefaultDetail() {
  return withDetailUiState({
    id: undefined,
    requestDetailId: undefined,
    requestNo: undefined,
    bomId: undefined,
    materialId: undefined,
    materialNo: undefined,
    materialName: undefined,
    specification: undefined,
    unit: undefined,
    moldId: undefined,
    moldNo: undefined,
    partId: undefined,
    partName: undefined,
    quantity: 0,
    unitPrice: 0,
    totalPrice: 0,
    remark: undefined
  });
}

function withDetailUiState(detail = {}) {
  return {
    ...detail,
    _editingField: undefined,
    _quantityDraft: detail.quantity ?? 0,
    _unitPriceDraft: detail.unitPrice ?? 0,
    _remarkDraft: detail.remark ?? ""
  };
}

function getDraftKey(field) {
  if (field === "quantity") {
    return "_quantityDraft";
  }
  if (field === "unitPrice") {
    return "_unitPriceDraft";
  }
  return "_remarkDraft";
}

function formatCellNumber(value, precision = 2) {
  const numberValue = Number(value ?? 0);
  if (Number.isNaN(numberValue)) {
    return "0";
  }
  return numberValue.toFixed(precision).replace(/\.?0+$/, "") || "0";
}

function parseCellNumber(value, precision = 2) {
  const numberValue = Number(String(value ?? "").trim());
  if (Number.isNaN(numberValue) || numberValue < 0) {
    return 0;
  }
  return Number(numberValue.toFixed(precision));
}

function getRequestDetailRemainingQuantity(detail = {}) {
  const requestQuantity = Number(detail.quantity ?? 0);
  const orderedQuantity = Number(detail.orderedQuantity ?? detail.ordered_quantity ?? 0);
  if (Number.isNaN(requestQuantity) || requestQuantity <= 0) {
    return 0;
  }
  if (Number.isNaN(orderedQuantity) || orderedQuantity <= 0) {
    return Number(requestQuantity.toFixed(3));
  }
  return Number(Math.max(requestQuantity - orderedQuantity, 0).toFixed(3));
}

function buildOrderDetailFromRequestDetail(detail = {}, requestNo) {
  const quantity = getRequestDetailRemainingQuantity(detail);
  const unitPrice = Number(detail.unitPrice ?? detail.unit_price ?? 0);
  const materialId = detail.materialId ?? detail.material_id;
  const matchedMaterial = materialOptions.value.find(item => item.id === materialId);
  return withDetailUiState({
    requestDetailId: detail.id,
    requestNo,
    bomId: detail.bomId ?? detail.bom_id,
    materialId,
    materialNo: detail.materialNo ?? detail.material_no ?? matchedMaterial?.materialNo,
    materialName: detail.materialName ?? detail.material_name ?? matchedMaterial?.materialName,
    specification: detail.specification ?? matchedMaterial?.specification,
    unit: detail.unit ?? matchedMaterial?.unit,
    moldId: detail.moldId ?? detail.mold_id,
    moldNo: detail.moldNo ?? detail.mold_no,
    partId: detail.partId ?? detail.part_id,
    partName: detail.partName ?? detail.part_name,
    quantity,
    unitPrice,
    totalPrice: Number((quantity * unitPrice).toFixed(2)),
    remark: detail.remark
  });
}

function startCellEdit(index, field) {
  finalizeAllDetailEdits();
  const row = detailList.value[index];
  if (!row) {
    return;
  }
  row._editingField = field;
  row[getDraftKey(field)] = row[field] ?? (field === "remark" ? "" : 0);
  nextTick(() => {
    const input = document.querySelector(".purchase-order-dialog .editable-cell-input input");
    input?.focus();
    input?.select();
  });
}

function confirmCellEdit(index, field) {
  const row = detailList.value[index];
  if (!row || row._editingField !== field) {
    return;
  }
  const draftKey = getDraftKey(field);
  if (field === "remark") {
    row.remark = String(row[draftKey] ?? "").trim();
    row[draftKey] = row.remark;
    row._editingField = undefined;
    return;
  }
  const precision = field === "quantity" ? 3 : 2;
  row[field] = parseCellNumber(row[draftKey], precision);
  row[draftKey] = row[field];
  row._editingField = undefined;
  calculateRowTotal(index);
}

function cancelCellEdit(index, field) {
  const row = detailList.value[index];
  if (!row) {
    return;
  }
  const draftKey = getDraftKey(field);
  row[draftKey] = row[field] ?? (field === "remark" ? "" : 0);
  row._editingField = undefined;
}

function finalizeAllDetailEdits() {
  detailList.value.forEach((row, index) => {
    if (row._editingField) {
      confirmCellEdit(index, row._editingField);
    }
  });
}

function parseDateValue(value) {
  if (!value) {
    return null;
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  date.setHours(0, 0, 0, 0);
  return date;
}

function disabledOrderDate(date) {
  const expectedDate = parseDateValue(form.value.expectedDate);
  if (!expectedDate) {
    return false;
  }
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() > expectedDate.getTime();
}

function disabledExpectedDate(date) {
  const orderDate = parseDateValue(form.value.orderDate);
  if (!orderDate) {
    return false;
  }
  const current = new Date(date);
  current.setHours(0, 0, 0, 0);
  return current.getTime() < orderDate.getTime();
}

function normalizeOrderForm(source = {}) {
  return {
    id: source.id,
    orderNo: source.orderNo ?? source.order_no,
    requestId: source.requestId ?? source.request_id,
    requestNo: source.requestNo ?? source.request_no,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    contactPerson: source.contactPerson ?? source.contact_person,
    contactPhone: source.contactPhone ?? source.contact_phone,
    totalAmount: source.totalAmount ?? source.total_amount ?? 0,
    status: source.status,
    orderDate: source.orderDate ?? source.order_date,
    expectedDate: source.expectedDate ?? source.expected_date,
    paymentStatus: source.paymentStatus ?? source.payment_status,
    paymentAmount: source.paymentAmount ?? source.payment_amount,
    buyerDeptId: undefined,
    buyerId: source.buyerId ?? source.buyer_id,
    buyerName: source.buyerName ?? source.buyer_name,
    buyerPhone: source.buyerPhone ?? source.buyer_phone,
    remark: source.remark
  };
}

function normalizePurchaseOrderDetail(source = {}) {
  return withDetailUiState({
    id: source.id,
    requestDetailId: source.requestDetailId ?? source.request_detail_id,
    requestNo: source.requestNo ?? source.request_no,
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
    designChangeImpactFlag: source.designChangeImpactFlag ?? source.design_change_impact_flag ?? 0,
    designChangeImpactNote: source.designChangeImpactNote ?? source.design_change_impact_note,
    quantity: source.quantity ?? 0,
    unitPrice: source.unitPrice ?? source.unit_price ?? 0,
    totalPrice: source.totalPrice ?? source.total_price ?? 0,
    remark: source.remark
  });
}

function normalizeUser(source = {}) {
  return {
    userId: source.userId ?? source.user_id,
    userName: source.userName ?? source.user_name,
    nickName: source.nickName ?? source.nick_name,
    phonenumber: source.phonenumber,
    deptId: source.deptId ?? source.dept_id ?? source.dept?.deptId ?? source.dept?.dept_id
  };
}

function formatBuyerOptionLabel(item = {}) {
  return [item.nickName, item.userName].filter(Boolean).join(" / ");
}

function applyBuyerInfo(user) {
  if (!user) {
    form.value.buyerId = undefined;
    form.value.buyerName = undefined;
    form.value.buyerPhone = undefined;
    return;
  }
  form.value.buyerId = user.userId;
  form.value.buyerName = user.nickName || user.userName;
  form.value.buyerPhone = user.phonenumber;
}

async function loadBuyerDeptOptions() {
  const response = await deptTreeSelect();
  buyerDeptOptions.value = response.data || [];
}

async function loadBuyerOptions(deptId = form.value.buyerDeptId) {
  buyerOptions.value = [];
  if (!deptId) {
    return;
  }
  const response = await listUser({ pageNum: 1, pageSize: 1000, deptId, status: "0" });
  buyerOptions.value = (response.rows || []).map(item => normalizeUser(item));
}

async function fillCurrentBuyerFields() {
  const buyer = normalizeUser(currentBuyer.value);
  if (!buyer.userId) {
    return;
  }
  form.value.buyerDeptId = buyer.deptId;
  if (buyer.deptId) {
    await loadBuyerOptions(buyer.deptId);
  }
  const matchedBuyer = buyerOptions.value.find(item => item.userId === buyer.userId);
  applyBuyerInfo(matchedBuyer || buyer);
}

async function restoreBuyerSelection(userId = form.value.buyerId) {
  if (!userId) {
    return;
  }
  const response = await getUser(userId);
  const buyer = normalizeUser(response.data || response);
  form.value.buyerDeptId = buyer.deptId;
  if (buyer.deptId) {
    await loadBuyerOptions(buyer.deptId);
  }
  const matchedBuyer = buyerOptions.value.find(item => item.userId === buyer.userId);
  if (!matchedBuyer && buyer.userId) {
    buyerOptions.value.unshift(buyer);
  }
  applyBuyerInfo(matchedBuyer || buyer);
}

function handlePartnerChange(partnerId) {
  const partner = partnerOptions.value.find(item => item.id === partnerId);
  if (!partner) {
    return;
  }
  form.value.partnerName = partner.partnerName;
  if (!form.value.contactPerson) {
    form.value.contactPerson = partner.contactName;
  }
  if (!form.value.contactPhone) {
    form.value.contactPhone = partner.contactPhone;
  }
}

async function handleBuyerDeptChange(deptId) {
  form.value.buyerDeptId = deptId;
  buyerOptions.value = [];
  applyBuyerInfo(undefined);
  if (deptId) {
    await loadBuyerOptions(deptId);
  }
}

function handleBuyerChange(userId) {
  const buyer = buyerOptions.value.find(item => item.userId === userId);
  applyBuyerInfo(buyer);
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseOrder(queryParams.value);
    orderList.value = response.rows;
    total.value = response.total;
  } finally {
    loading.value = false;
  }
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000 });
  partnerOptions.value = response.rows || [];
}

async function getMaterialOptions() {
  const response = await listMaterial({ pageSize: 1000 });
  materialOptions.value = response.rows || [];
}

function addDetail() {
  detailList.value.push(createDefaultDetail());
}

function removeDetail(index) {
  detailList.value.splice(index, 1);
  calculateTotal();
}

function handleMaterialChange(index, materialId) {
  const row = detailList.value[index];
  const material = materialOptions.value.find(item => item.id === materialId);
  if (!material) {
    detailList.value[index] = {
      ...row,
      materialId: undefined,
      materialNo: undefined,
      materialName: undefined,
      specification: undefined,
      unit: undefined,
      unitPrice: 0,
      totalPrice: 0,
      _unitPriceDraft: 0
    };
    calculateTotal();
    return;
  }
  detailList.value[index] = {
    ...row,
    materialId: material.id,
    materialNo: material.materialNo,
    materialName: material.materialName,
    specification: material.specification,
    unit: material.unit,
    unitPrice: material.purchasePrice || 0,
    _unitPriceDraft: material.purchasePrice || 0
  };
  calculateRowTotal(index);
}

function calculateRowTotal(index) {
  const row = detailList.value[index];
  row.totalPrice = Number((Number(row.quantity || 0) * Number(row.unitPrice || 0)).toFixed(2));
  calculateTotal();
}

function calculateTotal() {
  let totalAmount = 0;
  detailList.value.forEach(row => {
    totalAmount += Number(row.totalPrice || 0);
  });
  form.value.totalAmount = Number(totalAmount.toFixed(2));
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

async function handleAdd() {
  reset();
  form.value.orderNo = generateOrderNo();
  await fillCurrentBuyerFields();
  open.value = true;
  title.value = "添加采购订单";
}

async function handleAddFromRequest(requestId) {
  await openOrderFromRequests([requestId]);
}

async function handleAddFromRequests(requestIds = []) {
  await openOrderFromRequests(requestIds);
  return;
  reset();
  form.value.orderNo = generateOrderNo();
  await fillCurrentBuyerFields();
  
  try {
    const normalizedRequestIds = [...new Set(
      requestIds
        .map(item => Number(item))
        .filter(item => Number.isInteger(item) && item > 0)
    )];
    
    if (!normalizedRequestIds.length) {
      ElMessage.warning("请选择采购申请");
      router.replace({ path: '/purchase/order' });
      return;
    }
    
    const requestEntries = await Promise.all(
      normalizedRequestIds.map(async requestId => {
        const requestResponse = await getPurchaseRequest(requestId);
        const requestData = requestResponse.data || requestResponse;
        const detailResponse = await listPurchaseRequestDetail({
          requestId,
          pageNum: 1,
          pageSize: 1000
        });
        return {
          requestData,
          requestDetails: detailResponse.rows || []
        };
      })
    );
    const invalidRequest = requestEntries.find(({ requestData }) => ![1, 2].includes(Number(requestData.status)));
    if (invalidRequest) {
      ElMessage.warning("只有已审批或采购中的采购申请才能转采购订单");
      router.replace({ path: '/purchase/order' });
      return;
    }
    const availableDetails = requestEntries.flatMap(({ requestData, requestDetails }) =>
      requestDetails
        .filter(item => getRequestDetailRemainingQuantity(item) > 0)
        .map(item => buildOrderDetailFromRequestDetail(item, requestData.requestNo))
    );
    if (!availableDetails.length) {
      ElMessage.warning("å½“å‰é‡‡è´­ç”³è¯·æ²¡æœ‰å‰©ä½™å¯ä¸‹å•æ˜Žç»†");
      router.replace({ path: '/purchase/order' });
      return;
    }

    form.value.requestId = normalizedRequestIds.length === 1 ? normalizedRequestIds[0] : undefined;
    form.value.requestNo = requestEntries.map(item => item.requestData.requestNo).join("、");
    form.value.expectedDate = normalizedRequestIds.length === 1 ? requestEntries[0]?.requestData?.expectedDate : undefined;
    detailList.value = availableDetails;
    calculateTotal();
    open.value = true;
    title.value = normalizedRequestIds.length === 1 ? "从采购申请创建订单" : "从采购申请批量创建订单";
    
    router.replace({ path: '/purchase/order' });
  } catch (error) {
    console.error("加载采购申请失败:", error);
    ElMessage.error("加载采购申请失败");
    router.replace({ path: '/purchase/order' });
  }
}

async function openOrderFromRequests(requestIds = []) {
  reset();
  form.value.orderNo = generateOrderNo();
  await fillCurrentBuyerFields();

  try {
    const normalizedRequestIds = [...new Set(
      requestIds
        .map(item => Number(item))
        .filter(item => Number.isInteger(item) && item > 0)
    )];

    if (!normalizedRequestIds.length) {
      ElMessage.warning("请选择采购申请");
      router.replace({ path: "/purchase/order" });
      return;
    }

    const requestEntries = await Promise.all(
      normalizedRequestIds.map(async requestId => {
        const requestResponse = await getPurchaseRequest(requestId);
        const requestData = requestResponse.data || requestResponse;
        const detailResponse = await listPurchaseRequestDetail({
          requestId,
          pageNum: 1,
          pageSize: 1000
        });
        return {
          requestData,
          requestDetails: detailResponse.rows || []
        };
      })
    );

    const invalidRequest = requestEntries.find(({ requestData }) => ![1, 2].includes(Number(requestData.status)));
    if (invalidRequest) {
      ElMessage.warning("只有已审批或采购中的采购申请才能转采购订单");
      router.replace({ path: "/purchase/order" });
      return;
    }

    const availableDetails = requestEntries.flatMap(({ requestData, requestDetails }) =>
      requestDetails
        .filter(item => getRequestDetailRemainingQuantity(item) > 0)
        .map(item => buildOrderDetailFromRequestDetail(item, requestData.requestNo))
    );

    if (!availableDetails.length) {
      ElMessage.warning("当前选中的采购申请没有剩余可下单明细");
      router.replace({ path: "/purchase/order" });
      return;
    }

    form.value.requestId = normalizedRequestIds.length === 1 ? normalizedRequestIds[0] : undefined;
    form.value.requestNo = requestEntries
      .map(item => item.requestData.requestNo)
      .filter(Boolean)
      .join("、");
    form.value.expectedDate = normalizedRequestIds.length === 1 ? requestEntries[0]?.requestData?.expectedDate : undefined;
    detailList.value = availableDetails;
    calculateTotal();
    open.value = true;
    title.value = normalizedRequestIds.length === 1 ? "从采购申请创建订单" : "从采购申请批量创建订单";

    router.replace({ path: "/purchase/order" });
  } catch (error) {
    console.error("加载采购申请失败:", error);
    ElMessage.error("加载采购申请失败");
    router.replace({ path: "/purchase/order" });
  }
}

async function handleUpdate(row) {
  reset();
  const orderId = row.id || ids.value;
  const response = await getPurchaseOrder(orderId);
  const orderData = response.data || response;
  form.value = normalizeOrderForm(orderData);
  if (form.value.buyerId) {
    await restoreBuyerSelection(form.value.buyerId);
  }
  if (orderData.detailList || orderData.detail_list) {
    detailList.value = (orderData.detailList || orderData.detail_list || []).map(item => normalizePurchaseOrderDetail(item));
  } else {
    const detailResponse = await getPurchaseOrderDetailList(orderId);
    detailList.value = (detailResponse.data || []).map(item => normalizePurchaseOrderDetail(item));
  }
  calculateTotal();
  open.value = true;
  title.value = "修改采购订单";
}

async function handleConfirm(row) {
  const currentRow = row || orderList.value.find(item => item.id === ids.value[0]);
  const orderId = currentRow?.id || ids.value[0];
  if (!orderId) {
    ElMessage.warning("请选择采购订单");
    return;
  }
  if (Number(currentRow?.status) !== 0) {
    ElMessage.warning("只有待确认状态的采购订单才能确认");
    return;
  }

  await ElMessageBox.confirm(`是否确认采购订单"${currentRow?.orderNo || orderId}"？`, "提示", {
    type: "warning"
  });
  await confirmPurchaseOrder(orderId);
  ElMessage.success("确认成功");
  getList();
}

function generateOrderNo() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  const hours = String(now.getHours()).padStart(2, "0");
  const minutes = String(now.getMinutes()).padStart(2, "0");
  const seconds = String(now.getSeconds()).padStart(2, "0");
  return `PO${year}${month}${day}${hours}${minutes}${seconds}`;
}

async function submitForm() {
  finalizeAllDetailEdits();
  try {
    await proxy.$refs.orderRef.validate();
  } catch {
    return;
  }

  handlePartnerChange(form.value.partnerId);
  const payload = {
    ...form.value,
    detailList: detailList.value.map(({ _editingField, _quantityDraft, _unitPriceDraft, _remarkDraft, ...detail }) => detail)
  };
  delete payload.buyerDeptId;

  if (form.value.id !== undefined) {
    await updatePurchaseOrder(payload);
    ElMessage.success("修改成功");
  } else {
    await addPurchaseOrder(payload);
    ElMessage.success("新增成功");
  }

  open.value = false;
  getList();
}

function reset() {
  form.value = {
    id: undefined,
    orderNo: undefined,
    requestId: undefined,
    requestNo: undefined,
    partnerId: undefined,
    partnerName: undefined,
    contactPerson: undefined,
    contactPhone: undefined,
    totalAmount: 0,
    status: 0,
    orderDate: undefined,
    expectedDate: undefined,
    paymentStatus: 0,
    paymentAmount: 0,
    buyerDeptId: undefined,
    buyerId: undefined,
    buyerName: undefined,
    buyerPhone: undefined,
    remark: undefined
  };
  buyerOptions.value = [];
  detailList.value = [];
  proxy.resetForm("orderRef");
}

async function getCurrentBuyerInfo() {
  try {
    const response = await getInfo();
    currentBuyer.value = normalizeUser(response.user || {});
  } catch {
    currentBuyer.value = {};
  }
}

async function handleDelete(row) {
  const orderIds = row?.id || ids.value;
  const orderNos = row?.orderNo || row?.order_no || orderIds;
  await ElMessageBox.confirm(`是否确认删除采购订单编号为"${orderNos}"的数据项？`, "提示", {
    type: "warning"
  });
  await delPurchaseOrder(orderIds);
  ElMessage.success("删除成功");
  getList();
}

function cancel() {
  open.value = false;
  reset();
}

onMounted(async () => {
  await Promise.all([
    getCurrentBuyerInfo(),
    getPartnerOptions(),
    getMaterialOptions(),
    loadBuyerDeptOptions()
  ]);
  getList();
  
  if (route.query.fromRequest === '1') {
    if (route.query.requestIds) {
      const requestIds = String(route.query.requestIds)
        .split(',')
        .map(item => Number(item))
        .filter(item => Number.isInteger(item) && item > 0);
      if (requestIds.length) {
        await openOrderFromRequests(requestIds);
      }
    } else if (route.query.requestId) {
      const requestId = Number(route.query.requestId);
      if (requestId) {
        await handleAddFromRequest(requestId);
      }
    }
  }
});
</script>

<style scoped>
.purchase-order-dialog :deep(.el-dialog) {
  max-width: calc(100vw - 32px);
}

.purchase-order-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 180px);
  overflow-y: auto;
  background: #f7f9fc;
}

.purchase-order-form {
  padding: 6px 4px 0;
}

.purchase-order-section {
  margin-bottom: 16px;
  padding: 18px 20px;
  border: 1px solid #e6ebf5;
  border-radius: 12px;
  background: linear-gradient(180deg, #ffffff 0%, #fbfcff 100%);
  box-shadow: 0 8px 20px rgba(31, 45, 61, 0.04);
}

.purchase-order-section-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.purchase-order-section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.purchase-order-section-desc,
.purchase-order-detail-hint {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-secondary);
}

.purchase-order-grid :deep(.el-form-item) {
  margin-bottom: 16px;
}

.purchase-order-grid :deep(.el-input-number),
.purchase-order-grid :deep(.el-select),
.purchase-order-grid :deep(.el-date-editor.el-input),
.purchase-order-grid :deep(.el-date-editor.el-input__wrapper),
.purchase-order-grid :deep(.el-tree-select) {
  width: 100%;
}

.purchase-order-remark-item {
  margin-bottom: 0;
}

.purchase-order-remark-item :deep(textarea) {
  min-height: 88px;
}

.purchase-order-detail-section {
  width: 100%;
  overflow-x: auto;
}

.purchase-order-detail-form-item :deep(.el-form-item__content) {
  width: 100%;
  margin-left: 0 !important;
}

.purchase-order-detail-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.purchase-order-detail-title {
  flex-shrink: 0;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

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

.editable-cell-remark {
  justify-content: flex-start;
}

.editable-cell-text-left {
  text-align: left;
}

.purchase-order-detail-table {
  width: 100%;
  min-width: 1080px;
}

.purchase-order-detail-table :deep(col:nth-child(7)),
.purchase-order-detail-table :deep(col:nth-child(8)),
.purchase-order-detail-table :deep(th:nth-child(7)),
.purchase-order-detail-table :deep(th:nth-child(8)),
.purchase-order-detail-table :deep(td:nth-child(7)),
.purchase-order-detail-table :deep(td:nth-child(8)) {
  width: 92px !important;
  min-width: 92px !important;
}

@media (max-width: 768px) {
  .purchase-order-section {
    padding: 16px;
    border-radius: 10px;
  }

  .purchase-order-dialog :deep(.el-dialog__body) {
    padding: 16px;
  }
}
</style>

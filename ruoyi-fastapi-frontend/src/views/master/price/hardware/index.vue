<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="物料编码" prop="materialNo">
        <el-input v-model="queryParams.materialNo" placeholder="请输入物料编码" clearable style="width: 160px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="物料名称" prop="materialName">
        <el-input v-model="queryParams.materialName" placeholder="请输入物料名称" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="supplierName">
        <el-input v-model="queryParams.supplierName" placeholder="请输入供应商" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="有效状态" prop="effectiveStatus">
        <el-select v-model="queryParams.effectiveStatus" placeholder="请选择" clearable style="width: 120px">
          <el-option label="启用" value="active" />
          <el-option label="停用" value="inactive" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5"><el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['master:hardwarePrice:add']">新增</el-button></el-col>
      <el-col :span="1.5"><el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['master:hardwarePrice:edit']">修改</el-button></el-col>
      <el-col :span="1.5"><el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['master:hardwarePrice:remove']">删除</el-button></el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="rows" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="#" type="index" width="60" align="center" />
      <el-table-column label="物料编码" prop="materialNo" width="140" />
      <el-table-column label="物料名称" prop="materialName" min-width="140" show-overflow-tooltip />
      <el-table-column label="规格/品牌" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">{{ specBrandLabel(row.specification, row.brand) }}</template>
      </el-table-column>
      <el-table-column label="价格" prop="unitPrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.unitPrice) }}</template>
      </el-table-column>
      <el-table-column label="单位" prop="unit" width="80" />
      <el-table-column label="币种" prop="currency" width="90">
        <template #default="{ row }">{{ currencyLabel(row.currency) }}</template>
      </el-table-column>
      <el-table-column label="税率" prop="taxRate" width="90" align="right">
        <template #default="{ row }">{{ taxRateLabel(row.taxRate) }}</template>
      </el-table-column>
      <el-table-column label="含税" prop="taxIncluded" width="80">
        <template #default="{ row }">{{ taxIncludedLabel(row.taxIncluded) }}</template>
      </el-table-column>
      <el-table-column label="供应商" prop="supplierName" min-width="220" show-overflow-tooltip />
      <el-table-column label="审批状态" prop="approvalStatus" width="100">
        <template #default="{ row }"><el-tag :type="row.approvalStatus === 'approved' ? 'success' : row.approvalStatus === 'rejected' ? 'danger' : 'warning'">{{ approvalLabel(row.approvalStatus) }}</el-tag></template>
      </el-table-column>
      <el-table-column label="有效状态" prop="effectiveStatus" width="100">
        <template #default="{ row }">{{ effectiveStatusLabel(row.effectiveStatus) }}</template>
      </el-table-column>
      <el-table-column label="异常" width="100">
        <template #default="{ row }">{{ exceptionLabel(row.exceptionLevel, row.exceptionCount) }}</template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="140" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['master:hardwarePrice:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['master:hardwarePrice:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="820px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="物料编码" prop="materialNo"><el-input v-model="form.materialNo" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="物料名称" prop="materialName"><el-input v-model="form.materialName" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="规格" prop="specification"><el-input v-model="form.specification" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="品牌" prop="brand"><el-input v-model="form.brand" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="价格" prop="unitPrice"><el-input-number v-model="form.unitPrice" :min="0" :precision="4" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="单位" prop="unit"><el-input v-model="form.unit" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="币种" prop="currency"><el-input v-model="form.currency" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="税率" prop="taxRate"><el-input-number v-model="form.taxRate" :min="0" :max="100" :precision="2" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="8">
            <el-form-item label="含税" prop="taxIncluded">
              <el-select v-model="form.taxIncluded" style="width: 100%">
                <el-option label="含税" :value="1" />
                <el-option label="未税" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="有效状态" prop="effectiveStatus">
              <el-select v-model="form.effectiveStatus" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="审批状态" prop="approvalStatus">
              <el-select v-model="form.approvalStatus" style="width: 100%">
                <el-option label="已通过" value="approved" />
                <el-option label="待审批" value="pending" />
                <el-option label="已驳回" value="rejected" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="供应商编码"><el-input :model-value="form.supplierCode" disabled /></el-form-item></el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="supplierId">
              <el-select v-model="form.supplierId" placeholder="请选择供应商" filterable clearable style="width: 100%" @change="handleSupplierChange">
                <el-option v-for="item in dialogSupplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark"><el-input v-model="form.remark" type="textarea" :rows="3" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitForm">确定</el-button>
        <el-button @click="cancel">取消</el-button>
      </template>
    </el-dialog>

  </div>
</template>

<script setup name="MasterHardwarePrice">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addHardwarePrice,
  delHardwarePrice,
  getHardwarePrice,
  listHardwarePrice,
  updateHardwarePrice,
} from "@/api/master/price/hardware";
import { listProcureSupplier } from "@/api/master/procureSupplier";

const queryRef = ref();
const formRef = ref();
const loading = ref(false);
const showSearch = ref(true);
const open = ref(false);
const title = ref("");
const rows = ref([]);
const total = ref(0);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const supplierOptions = ref([]);
const queryParams = ref(newQuery());
const form = ref(newForm());
const rules = {
  materialNo: [{ required: true, message: "物料编码不能为空", trigger: "blur" }],
  materialName: [{ required: true, message: "物料名称不能为空", trigger: "blur" }],
  unitPrice: [{ required: true, message: "价格不能为空", trigger: "blur" }],
  supplierId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
};

function newQuery() {
  return { pageNum: 1, pageSize: 10, materialNo: undefined, materialName: undefined, supplierName: undefined, effectiveStatus: undefined };
}

function newForm() {
  return {
    id: undefined,
    materialNo: undefined,
    materialName: undefined,
    specification: undefined,
    brand: undefined,
    unitPrice: undefined,
    unit: "PCS",
    currency: "CNY",
    taxRate: 13,
    taxIncluded: 1,
    supplierId: undefined,
    supplierCode: undefined,
    supplierName: undefined,
    effectiveStatus: "active",
    approvalStatus: "approved",
    remark: undefined,
  };
}

function normalizeSupplier(item) {
  return {
    id: item?.id,
    partnerCode: item?.partnerCode ?? item?.partner_code,
    partnerName: item?.partnerName ?? item?.partner_name,
  };
}

function withSelectedSupplierFallback(options, supplierId, supplierName, supplierCode) {
  if (!supplierId || !supplierName) {
    return options;
  }
  const exists = options.some((item) => String(item.id) === String(supplierId));
  if (exists) {
    return options;
  }
  return [{ id: supplierId, partnerCode: supplierCode, partnerName: supplierName }, ...options];
}

const dialogSupplierOptions = computed(() =>
  withSelectedSupplierFallback(
    supplierOptions.value,
    form.value.supplierId,
    form.value.supplierName,
    form.value.supplierCode
  )
);

function dataOf(res) { return res?.data ?? res ?? {}; }
function money(value) { return value === undefined || value === null || value === "" ? "-" : Number(value).toFixed(4); }
function specBrandLabel(specification, brand) { return [specification || "-", brand || "-"].join("/"); }
function currencyLabel(value) { return value || "-"; }
function taxRateLabel(value) { return value === undefined || value === null || value === "" ? "-" : `${Number(value).toFixed(2)}%`; }
function taxIncludedLabel(value) { return Number(value) === 1 ? "含税" : "未税"; }
function approvalLabel(value) { return { approved: "已通过", pending: "待审批", rejected: "已驳回" }[value] || value || "-"; }
function effectiveStatusLabel(value) { return value === "active" ? "启用" : "停用"; }
function exceptionLabel(level, count) { return level === "high" && count > 0 ? `high (${count})` : "正常"; }

async function loadSupplierOptions() {
  if (supplierOptions.value.length) {
    return supplierOptions.value;
  }
  const response = await listProcureSupplier({ pageNum: 1, pageSize: 1000, categoryName: "五金", status: "active" });
  supplierOptions.value = (response?.rows || response?.data || []).map((item) => normalizeSupplier(item));
  return supplierOptions.value;
}

function handleSupplierChange(value) {
  const supplier = dialogSupplierOptions.value.find((item) => String(item.id) === String(value));
  form.value.supplierCode = value ? supplier?.partnerCode : undefined;
  form.value.supplierName = value ? supplier?.partnerName : undefined;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listHardwarePrice(queryParams.value);
    rows.value = res?.rows || [];
    total.value = res?.total || 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() { queryParams.value.pageNum = 1; getList(); }
function resetQuery() { queryRef.value?.resetFields(); queryParams.value = newQuery(); handleQuery(); }
function handleSelectionChange(selection) { ids.value = selection.map(item => item.id); single.value = selection.length !== 1; multiple.value = selection.length === 0; }
function resetForm() { formRef.value?.resetFields(); form.value = newForm(); }
async function handleAdd() {
  resetForm();
  await loadSupplierOptions();
  title.value = "新增五金价格";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id || ids.value[0];
  if (!id) return ElMessage.warning("请选择一条价格数据");
  await loadSupplierOptions();
  form.value = { ...newForm(), ...dataOf(await getHardwarePrice(id)) };
  title.value = "修改五金价格";
  open.value = true;
}

function submitForm() {
  formRef.value?.validate(async valid => {
    if (!valid) return;
    if (form.value.supplierId && (!form.value.supplierCode || !form.value.supplierName)) {
      handleSupplierChange(form.value.supplierId);
    }
    await (form.value.id ? updateHardwarePrice : addHardwarePrice)(form.value);
    ElMessage.success(form.value.id ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id || ids.value.join(",");
  if (!value) return ElMessage.warning("请选择需要删除的数据");
  ElMessageBox.confirm("是否确认删除选中的五金价格？", "提示", { type: "warning" })
    .then(() => delHardwarePrice(value))
    .then(() => { ElMessage.success("删除成功"); getList(); })
    .catch(() => {});
}

function cancel() { open.value = false; resetForm(); }
onMounted(getList);
</script>

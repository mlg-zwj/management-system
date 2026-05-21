<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="材质" prop="materialMark">
        <el-input v-model="queryParams.materialMark" placeholder="请输入材质" clearable style="width: 160px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="supplierName">
        <el-input v-model="queryParams.supplierName" placeholder="请输入供应商" clearable style="width: 200px" @keyup.enter="handleQuery" />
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
      <el-col :span="1.5"><el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['master:steelLongFee:add']">新增</el-button></el-col>
      <el-col :span="1.5"><el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['master:steelLongFee:edit']">修改</el-button></el-col>
      <el-col :span="1.5"><el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['master:steelLongFee:remove']">删除</el-button></el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="rows" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="供应商" prop="supplierName" min-width="180" show-overflow-tooltip />
      <el-table-column label="材质" prop="materialMark" width="130" />
      <el-table-column label="开始区间" prop="lengthStart" width="120" align="right" />
      <el-table-column label="结束区间" prop="lengthEnd" width="120" align="right" />
      <el-table-column label="长条费" prop="feePrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.feePrice) }}</template>
      </el-table-column>
      <el-table-column label="单位" prop="unit" width="80" />
      <el-table-column label="有效状态" prop="effectiveStatus" width="100">
        <template #default="{ row }">{{ effectiveStatusLabel(row.effectiveStatus) }}</template>
      </el-table-column>
      <el-table-column label="审批状态" prop="approvalStatus" width="100">
        <template #default="{ row }">{{ approvalLabel(row.approvalStatus) }}</template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="140" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['master:steelLongFee:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['master:steelLongFee:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="720px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="材质" prop="materialMark">
              <el-select v-model="form.materialMark" placeholder="请选择材质" filterable allow-create default-first-option style="width: 100%">
                <el-option v-for="item in materialMarkOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="supplierId">
              <el-select v-model="form.supplierId" placeholder="请选择供应商" filterable style="width: 100%" @change="handleSupplierChange">
                <el-option v-for="item in dialogSupplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="供应商编码"><el-input :model-value="form.supplierCode" disabled /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="长条费" prop="feePrice"><el-input-number v-model="form.feePrice" :min="0" :precision="4" style="width: 100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="开始区间" prop="lengthStart"><el-input-number v-model="form.lengthStart" :min="0" :precision="3" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="结束区间" prop="lengthEnd"><el-input-number v-model="form.lengthEnd" :min="0" :precision="3" style="width: 100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="有效状态" prop="effectiveStatus">
              <el-select v-model="form.effectiveStatus" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="审批状态" prop="approvalStatus">
              <el-select v-model="form.approvalStatus" style="width: 100%">
                <el-option label="已通过" value="approved" />
                <el-option label="待审批" value="pending" />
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

<script setup name="MasterSteelLongFee">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { addSteelLongFee, delSteelLongFee, getSteelLongFee, listSteelLongFee, updateSteelLongFee } from "@/api/master/price/steelLongFee";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import { listDesignDensity } from "@/api/design/density";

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
const materialMarkOptions = ref([]);
const queryParams = ref(newQuery());
const form = ref(newForm());
const rules = {
  materialMark: [{ required: true, message: "材质不能为空", trigger: "change" }],
  supplierId: [{ required: true, message: "供应商不能为空", trigger: "change" }],
  lengthStart: [{ required: true, message: "开始区间不能为空", trigger: "blur" }],
  lengthEnd: [{ required: true, message: "结束区间不能为空", trigger: "blur" }],
  feePrice: [{ required: true, message: "长条费不能为空", trigger: "blur" }],
};

function newQuery() {
  return { pageNum: 1, pageSize: 10, materialMark: undefined, supplierName: undefined, effectiveStatus: undefined };
}

function newForm() {
  return {
    id: undefined,
    supplierId: undefined,
    supplierCode: undefined,
    supplierName: undefined,
    materialMark: undefined,
    lengthStart: undefined,
    lengthEnd: undefined,
    feePrice: undefined,
    unit: "piece",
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
function effectiveStatusLabel(value) { return value === "active" ? "启用" : "停用"; }
function approvalLabel(value) { return { approved: "已通过", pending: "待审批", rejected: "已驳回" }[value] || value || "-"; }

async function loadMaterialMarkOptions() {
  if (materialMarkOptions.value.length) {
    return materialMarkOptions.value;
  }
  const response = await listDesignDensity({ pageNum: 1, pageSize: 1000 });
  const rows = response?.rows || response?.data?.rows || response?.data || [];
  materialMarkOptions.value = [...new Set(rows.map((item) => item.materialMark ?? item.material_mark).filter(Boolean))];
  return materialMarkOptions.value;
}

async function loadSupplierOptions() {
  if (supplierOptions.value.length) {
    return supplierOptions.value;
  }
  const response = await listProcureSupplier({ pageNum: 1, pageSize: 1000, status: "active" });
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
    const res = await listSteelLongFee(queryParams.value);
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
  await Promise.all([loadSupplierOptions(), loadMaterialMarkOptions()]);
  title.value = "新增长条费规则";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id || ids.value[0];
  if (!id) return ElMessage.warning("请选择一条规则数据");
  await Promise.all([loadSupplierOptions(), loadMaterialMarkOptions()]);
  form.value = { ...newForm(), ...dataOf(await getSteelLongFee(id)) };
  title.value = "修改长条费规则";
  open.value = true;
}

function submitForm() {
  formRef.value?.validate(async valid => {
    if (!valid) return;
    if (form.value.supplierId && (!form.value.supplierCode || !form.value.supplierName)) {
      handleSupplierChange(form.value.supplierId);
    }
    await (form.value.id ? updateSteelLongFee : addSteelLongFee)(form.value);
    ElMessage.success(form.value.id ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id || ids.value.join(",");
  if (!value) return ElMessage.warning("请选择需要删除的数据");
  ElMessageBox.confirm("是否确认删除选中的长条费规则？", "提示", { type: "warning" })
    .then(() => delSteelLongFee(value))
    .then(() => { ElMessage.success("删除成功"); getList(); })
    .catch(() => {});
}

function cancel() { open.value = false; resetForm(); }
onMounted(() => {
  loadSupplierOptions();
  loadMaterialMarkOptions();
  getList();
});
</script>

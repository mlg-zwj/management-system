<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="材质" prop="materialMark">
        <el-select
          v-model="queryParams.materialMark"
          filterable
          clearable
          placeholder="请选择材质"
          style="width: 160px"
          @change="handleQuery"
        >
          <el-option
            v-for="item in materialMarkOptions"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="供应商" prop="supplierName">
        <el-input v-model="queryParams.supplierName" placeholder="请输入供应商" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="有效状态" prop="effectiveStatus">
        <el-select v-model="queryParams.effectiveStatus" placeholder="请选择" clearable style="width: 120px">
          <el-option label="有效" value="active" />
          <el-option label="停用" value="inactive" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['master:steelPrice:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['master:steelPrice:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['master:steelPrice:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="rows" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="材质" prop="materialMark" width="140" />
      <el-table-column label="规格" prop="specification" min-width="160" show-overflow-tooltip>
        <template #default="{ row }">{{ formatSpecification(row.specification) }}</template>
      </el-table-column>
      <el-table-column label="价格" prop="unitPrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.unitPrice) }}</template>
      </el-table-column>
      <el-table-column label="单位" prop="unit" width="80" />
      <el-table-column label="供应商" min-width="260" show-overflow-tooltip>
        <template #default="{ row }">
          <div class="supplier-tags">
            <template v-if="supplierDisplayList(row).length">
              <el-tag
                v-for="item in supplierDisplayList(row)"
                :key="supplierTagKey(item)"
                size="small"
                effect="plain"
                type="info"
              >
                {{ supplierTagLabel(item) }}
              </el-tag>
            </template>
            <span v-else>-</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="有效状态" prop="effectiveStatus" width="100">
        <template #default="{ row }"><el-tag :type="row.effectiveStatus === 'active' ? 'success' : 'info'">{{ row.effectiveStatus === 'active' ? '有效' : '停用' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="审批状态" prop="approvalStatus" width="100">
        <template #default="{ row }"><el-tag :type="row.approvalStatus === 'approved' ? 'success' : 'warning'">{{ approvalLabel(row.approvalStatus) }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="140" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['master:steelPrice:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['master:steelPrice:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="材质" prop="materialMark">
              <el-select
                v-model="form.materialMark"
                filterable
                clearable
                placeholder="请选择"
                style="width: 100%"
              >
                <el-option
                  v-for="item in materialMarkOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12"><el-form-item label="名称" prop="materialName"><el-input v-model="form.materialName" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="规格" prop="specification"><el-input v-model="form.specification" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="价格" prop="unitPrice"><el-input-number v-model="form.unitPrice" :min="0" :precision="4" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="单位" prop="unit"><el-input v-model="form.unit" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="供应商" prop="supplierIds">
          <el-select
            v-model="form.supplierIds"
            multiple
            filterable
            collapse-tags
            collapse-tags-tooltip
            clearable
            placeholder="请选择"
            style="width: 100%"
          >
            <el-option v-for="item in dialogSupplierOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="有效状态" prop="effectiveStatus">
              <el-select v-model="form.effectiveStatus" style="width: 100%">
                <el-option label="有效" value="active" />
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

<script setup name="MasterSteelPrice">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { listDesignDensity } from "@/api/design/density";
import { listProcureSupplier } from "@/api/master/procureSupplier";
import { addSteelPrice, delSteelPrice, getSteelPrice, listSteelPrice, updateSteelPrice } from "@/api/master/price/steel";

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
const materialMarkOptions = ref([]);
const supplierOptions = ref([]);
const queryParams = ref(newQuery());
const form = ref(newForm());
const rules = {
  materialMark: [{ required: true, message: "材质不能为空", trigger: "change" }],
  unitPrice: [{ required: true, message: "价格不能为空", trigger: "blur" }],
};

function newQuery() {
  return { pageNum: 1, pageSize: 10, materialMark: undefined, supplierName: undefined, effectiveStatus: undefined };
}

function newForm() {
  return {
    id: undefined,
    materialMark: undefined,
    materialName: undefined,
    specification: undefined,
    unitPrice: undefined,
    unit: "kg",
    supplierId: undefined,
    supplierIds: [],
    supplierCode: undefined,
    supplierName: undefined,
    supplierList: [],
    effectiveStatus: "active",
    approvalStatus: "approved",
    remark: undefined,
  };
}

function dataOf(res) { return res?.data ?? res ?? {}; }
function money(value) { return value === undefined || value === null || value === "" ? "-" : Number(value).toFixed(4); }
function approvalLabel(value) { return { approved: "已通过", pending: "待审批", rejected: "已驳回" }[value] || value || "-"; }
function isProcurecrabCategoryCode(value) {
  const parts = String(value || "").trim().split("-");
  return parts.length >= 2 && parts.every(part => /^\d+$/.test(part)) && parts.slice(0, -1).every(part => Number(part) === 0);
}
function formatSpecification(value) {
  const text = String(value || "").trim();
  if (!text || isProcurecrabCategoryCode(text)) return "-";
  return text;
}
function supplierDisplayList(row) {
  return Array.isArray(row?.supplierList) ? row.supplierList : Array.isArray(row?.supplier_list) ? row.supplier_list : [];
}
function supplierTagKey(item) {
  return item?.supplierId ?? item?.supplier_id ?? item?.supplierCode ?? item?.supplier_code ?? item?.id;
}
function supplierTagLabel(item) {
  return item?.supplierName ?? item?.supplier_name ?? item?.partnerName ?? item?.partner_name ?? "-";
}
function normalizeSupplier(item) {
  return {
    id: item?.id ?? item?.ID,
    partnerCode: item?.partnerCode ?? item?.partner_code,
    partnerName: item?.partnerName ?? item?.partner_name,
  };
}
function normalizeMaterialMark(item) {
  const value = String(item?.materialMark ?? item?.material_mark ?? "").trim();
  return value ? { label: value, value } : undefined;
}
function normalizeSupplierList(value) {
  return (Array.isArray(value) ? value : []).map((item) => ({
    supplierId: item?.supplierId ?? item?.supplier_id ?? item?.supplierID ?? item?.id,
    supplierCode: item?.supplierCode ?? item?.supplier_code ?? item?.partnerCode ?? item?.partner_code,
    supplierName: item?.supplierName ?? item?.supplier_name ?? item?.partnerName ?? item?.partner_name,
    isPrimary: item?.isPrimary ?? item?.is_primary ?? 0,
  }));
}
function normalizeSupplierIds(payload) {
  const ids = [];
  const seen = new Set();
  const explicitIds = Array.isArray(payload?.supplierIds) ? payload.supplierIds : [];
  const sourceIds = explicitIds.length
    ? [...explicitIds]
    : normalizeSupplierList(payload?.supplierList).map(item => item.supplierId).filter(value => value !== undefined && value !== null);
  if (!sourceIds.length && payload?.supplierId !== undefined && payload?.supplierId !== null) {
    sourceIds.push(payload.supplierId);
  }
  for (const value of sourceIds) {
    const id = Number(value);
    if (!Number.isFinite(id) || id === 0 || seen.has(id)) continue;
    seen.add(id);
    ids.push(id);
  }
  return ids;
}

const dialogSupplierOptions = computed(() => {
  const options = [...supplierOptions.value];
  const selectedSuppliers = normalizeSupplierList(form.value.supplierList);
  for (const item of selectedSuppliers) {
    const supplierId = item.supplierId;
    if (supplierId === undefined || supplierId === null) {
      continue;
    }
    if (!options.some(option => String(option.id) === String(supplierId))) {
      options.unshift({
        id: supplierId,
        partnerCode: item.supplierCode,
        partnerName: item.supplierName,
      });
    }
  }
  return options;
});

async function loadSupplierOptions() {
  if (supplierOptions.value.length) {
    return supplierOptions.value;
  }
  const response = await listProcureSupplier({ pageNum: 1, pageSize: 1000, categoryName: "钢料", status: "active" });
  supplierOptions.value = (response?.rows || response?.data?.rows || response?.data || []).map((item) => normalizeSupplier(item));
  return supplierOptions.value;
}

async function loadMaterialMarkOptions() {
  if (materialMarkOptions.value.length) {
    return materialMarkOptions.value;
  }
  const response = await listDesignDensity({ pageNum: 1, pageSize: 1000 });
  const rows = response?.rows || response?.data?.rows || response?.data || [];
  const seen = new Set();
  materialMarkOptions.value = rows
    .map((item) => normalizeMaterialMark(item))
    .filter((item) => {
      if (!item || seen.has(item.value)) {
        return false;
      }
      seen.add(item.value);
      return true;
    });
  return materialMarkOptions.value;
}

function applySupplierSelection() {
  const supplierIds = normalizeSupplierIds(form.value);
  form.value.supplierIds = supplierIds;
  form.value.supplierId = supplierIds[0];
  const primary =
    dialogSupplierOptions.value.find((item) => String(item.id) === String(form.value.supplierId)) ||
    normalizeSupplierList(form.value.supplierList).find((item) => String(item.supplierId) === String(form.value.supplierId));
  form.value.supplierCode = primary?.partnerCode ?? primary?.supplierCode ?? undefined;
  form.value.supplierName = primary?.partnerName ?? primary?.supplierName ?? undefined;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listSteelPrice(queryParams.value);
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
  await Promise.all([loadMaterialMarkOptions(), loadSupplierOptions()]);
  title.value = "新增钢料价格";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id || ids.value[0];
  if (!id) return ElMessage.warning("请选择一条价格数据");
  await Promise.all([loadMaterialMarkOptions(), loadSupplierOptions()]);
  const payload = { ...newForm(), ...dataOf(await getSteelPrice(id)) };
  payload.supplierList = normalizeSupplierList(payload.supplierList);
  payload.supplierIds = normalizeSupplierIds(payload);
  if (!payload.supplierIds.length && payload.supplierId !== undefined && payload.supplierId !== null) {
    payload.supplierIds = [Number(payload.supplierId)];
  }
  form.value = payload;
  applySupplierSelection();
  title.value = "修改钢料价格";
  open.value = true;
}

function submitForm() {
  formRef.value?.validate(async valid => {
    if (!valid) return;
    applySupplierSelection();
    await (form.value.id ? updateSteelPrice : addSteelPrice)(form.value);
    ElMessage.success(form.value.id ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id || ids.value.join(",");
  if (!value) return ElMessage.warning("请选择需要删除的数据");
  ElMessageBox.confirm("是否确认删除选中的钢料价格？", "提示", { type: "warning" })
    .then(() => delSteelPrice(value))
    .then(() => { ElMessage.success("删除成功"); getList(); })
    .catch(() => {});
}

function cancel() { open.value = false; resetForm(); }
onMounted(async () => {
  await Promise.all([loadMaterialMarkOptions(), loadSupplierOptions()]);
  getList();
});
</script>

<style scoped>
.supplier-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
</style>

<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="物料编号" prop="materialNo">
        <el-input
          v-model="queryParams.materialNo"
          placeholder="请输入物料编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料名称" prop="materialName">
        <el-input
          v-model="queryParams.materialName"
          placeholder="请输入物料名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="类别" prop="category">
        <el-select v-model="queryParams.category" placeholder="请选择类别" clearable style="width: 150px">
          <el-option label="钢材" value="钢材" />
          <el-option label="铜材" value="铜材" />
          <el-option label="标准件" value="标准件" />
          <el-option label="配件" value="配件" />
          <el-option label="耗材" value="耗材" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:material:add']">
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete()"
          v-hasPermi="['system:material:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="materialList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column
        label="物料编号"
        align="center"
        prop="materialNo"
        width="190"
        class-name="material-no-column"
      />
      <el-table-column
        label="物料名称"
        align="center"
        prop="materialName"
        min-width="140"
        :show-overflow-tooltip="true"
      />
      <el-table-column label="类别" align="center" prop="category" width="100" />
      <el-table-column label="规格型号" align="center" prop="specification" width="120" :show-overflow-tooltip="true" />
      <el-table-column label="单位" align="center" prop="unit" width="80" />
      <el-table-column label="单价" align="center" prop="unitPrice" width="100" />
      <el-table-column label="库存数量" align="center" prop="stockQuantity" width="100">
        <template #default="scope">
          <span :class="scope.row.stockQuantity <= scope.row.safetyStock ? 'text-danger' : ''">
            {{ scope.row.stockQuantity }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="安全库存" align="center" prop="safetyStock" width="100" />
      <el-table-column label="默认供应商" align="center" prop="supplierName" width="150" :show-overflow-tooltip="true" />
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          {{ formatDateTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="190">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button
              link
              type="primary"
              icon="Edit"
              @click.stop="handleUpdate(scope.row)"
              v-hasPermi="['system:material:edit']"
            />
          </el-tooltip>
          <el-tooltip content="供应商" placement="top">
            <el-button
              link
              type="success"
              icon="Connection"
              @click.stop="handleSupplierConfig(scope.row)"
              v-hasPermi="['system:material:edit']"
            />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="primary"
              icon="Delete"
              @click.stop="handleDelete(scope.row)"
              v-hasPermi="['system:material:remove']"
            />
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

    <el-dialog :title="title" v-model="open" width="700px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="物料编号" prop="materialNo">
              <el-input v-model="form.materialNo" placeholder="请输入物料编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物料名称" prop="materialName">
              <el-input v-model="form.materialName" placeholder="请输入物料名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="类别" prop="category">
              <el-select v-model="form.category" placeholder="请选择类别" style="width: 100%">
                <el-option label="钢材" value="钢材" />
                <el-option label="铜材" value="铜材" />
                <el-option label="标准件" value="标准件" />
                <el-option label="配件" value="配件" />
                <el-option label="耗材" value="耗材" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="规格型号" prop="specification">
              <el-input v-model="form.specification" placeholder="请输入规格型号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="基本单位" prop="unit">
              <el-select v-model="form.unit" placeholder="请选择单位" style="width: 100%">
                <el-option label="KG" value="KG" />
                <el-option label="PCS" value="PCS" />
                <el-option label="SET" value="SET" />
                <el-option label="M" value="M" />
                <el-option label="L" value="L" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单价" prop="unitPrice">
              <el-input-number v-model="form.unitPrice" :precision="2" :min="0" placeholder="请输入单价" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="库存数量" prop="stockQuantity">
              <el-input-number v-model="form.stockQuantity" :precision="3" :min="0" placeholder="请输入库存数量" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="安全库存" prop="safetyStock">
              <el-input-number v-model="form.safetyStock" :precision="3" :min="0" placeholder="请输入安全库存" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="默认供应商" prop="supplierId">
              <el-select
                v-model="form.supplierId"
                placeholder="请选择默认供应商"
                clearable
                filterable
                style="width: 100%"
                @change="handleDefaultSupplierChange"
              >
                <el-option
                  v-for="item in defaultSupplierOptions"
                  :key="item.id"
                  :label="item.partnerName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog
      title="物料供应商"
      v-model="supplierOpen"
      width="96vw"
      append-to-body
      class="material-supplier-dialog"
    >
      <el-alert
        v-if="supplierMaterial.id"
        :title="`${supplierMaterial.materialNo || ''} ${supplierMaterial.materialName || ''}`"
        type="info"
        :closable="false"
        class="mb10"
      />
      <el-form
        ref="supplierFormRef"
        :model="supplierForm"
        :rules="supplierRules"
        label-width="82px"
        class="mb10 supplier-config-form"
      >
        <el-row :gutter="16">
          <el-col :xs="24" :sm="12" :md="10">
            <el-form-item label="供应商" prop="supplierId">
              <el-select
                v-model="supplierForm.supplierId"
                placeholder="请选择供应商"
                filterable
                clearable
                style="width: 100%"
                @change="handleSupplierFormPartnerChange"
              >
                <el-option
                  v-for="item in supplierDialogPartnerOptions"
                  :key="item.id"
                  :label="item.partnerName"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="4">
            <el-form-item label="默认">
              <el-switch v-model="supplierForm.isDefault" :active-value="1" :inactive-value="0" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="优先级">
              <el-input-number v-model="supplierForm.priority" :min="1" :max="999" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="5">
            <el-form-item label="单价">
              <el-input-number v-model="supplierForm.unitPrice" :precision="4" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="交期天数">
              <el-input-number v-model="supplierForm.leadDays" :min="0" :max="999" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="12" :sm="6" :md="5">
            <el-form-item label="最小起订">
              <el-input-number v-model="supplierForm.minOrderQty" :precision="3" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="5">
            <el-form-item label="状态">
              <el-select v-model="supplierForm.status" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="9">
            <el-form-item label-width="0" class="supplier-form-actions">
              <el-button type="primary" @click="submitSupplierForm">
                {{ supplierForm.id ? '保存' : '添加' }}
              </el-button>
              <el-button @click="resetSupplierForm">重置</el-button>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="supplierForm.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <el-table
        v-loading="supplierLoading"
        :data="materialSupplierList"
        max-height="360px"
        border
        class="material-supplier-table"
      >
        <el-table-column label="供应商" prop="supplierName" min-width="240" show-overflow-tooltip />
        <el-table-column label="默认" align="center" width="70">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.isDefault || 0) === 1" type="success" size="small">默认</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="优先级" prop="priority" align="center" width="80" />
        <el-table-column label="单价" prop="unitPrice" align="center" width="110" />
        <el-table-column label="交期" prop="leadDays" align="center" width="90" />
        <el-table-column label="最小起订" prop="minOrderQty" align="center" width="110" />
        <el-table-column label="状态" align="center" width="80">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" size="small">
              {{ scope.row.status === 'active' ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="备注" prop="remark" min-width="220" show-overflow-tooltip />
        <el-table-column label="操作" align="center" width="130" fixed="right">
          <template #default="scope">
            <el-button link type="primary" @click="handleEditSupplier(scope.row)">编辑</el-button>
            <el-button link type="danger" @click="handleDeleteSupplier(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="Material">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addMaterial,
  addMaterialSupplier,
  delMaterial,
  delMaterialSupplier,
  getMaterial,
  listMaterial,
  listMaterialSupplier,
  listSupplierPartnerOptions,
  updateMaterial,
  updateMaterialSupplier
} from "@/api/master/material";

const queryRef = ref();
const formRef = ref();
const materialList = ref([]);
const open = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const supplierOpen = ref(false);
const supplierLoading = ref(false);
const supplierFormRef = ref();
const supplierPartnerOptions = ref([]);
const materialSupplierList = ref([]);
const supplierMaterial = ref({});

function toNumber(value, fallback = undefined) {
  if (value === undefined || value === null || value === "") {
    return fallback;
  }
  const numericValue = Number(value);
  return Number.isFinite(numericValue) ? numericValue : fallback;
}

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  materialNo: undefined,
  materialName: undefined,
  category: undefined,
});

function newForm() {
  return {
    id: undefined,
    materialNo: undefined,
    materialName: undefined,
    category: undefined,
    specification: undefined,
    unit: undefined,
    unitPrice: undefined,
    stockQuantity: 0,
    safetyStock: 0,
    supplierId: undefined,
    supplierName: undefined,
    remark: undefined,
  };
}

function newSupplierForm() {
  return {
    id: undefined,
    materialId: undefined,
    supplierId: undefined,
    supplierName: undefined,
    isDefault: 0,
    priority: 100,
    unitPrice: undefined,
    leadDays: undefined,
    minOrderQty: undefined,
    status: "active",
    remark: undefined,
  };
}

const form = ref(newForm());
const supplierForm = ref(newSupplierForm());

const rules = {
  materialNo: [{ required: true, message: "物料编号不能为空", trigger: "blur" }],
  materialName: [{ required: true, message: "物料名称不能为空", trigger: "blur" }],
  category: [{ required: true, message: "请选择类别", trigger: "change" }],
  unit: [{ required: true, message: "请选择单位", trigger: "change" }],
};

const supplierRules = {
  supplierId: [{ required: true, message: "请选择供应商", trigger: "change" }],
};

function normalizeMaterial(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    category: source.category,
    specification: source.specification,
    unit: source.unit,
    unitPrice: toNumber(source.unitPrice ?? source.unit_price),
    stockQuantity: toNumber(source.stockQuantity ?? source.stock_quantity, 0),
    safetyStock: toNumber(source.safetyStock ?? source.safety_stock, 0),
    supplierId: toNumber(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    remark: source.remark,
  };
}

function normalizeMaterialSupplier(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    materialId: toNumber(source.materialId ?? source.material_id),
    materialNo: source.materialNo ?? source.material_no,
    materialName: source.materialName ?? source.material_name,
    supplierId: toNumber(source.supplierId ?? source.supplier_id),
    supplierName: source.supplierName ?? source.supplier_name,
    isDefault: Number(source.isDefault ?? source.is_default ?? 0),
    priority: source.priority ?? 100,
    unitPrice: source.unitPrice ?? source.unit_price,
    leadDays: source.leadDays ?? source.lead_days,
    minOrderQty: source.minOrderQty ?? source.min_order_qty,
    status: source.status || "active",
    remark: source.remark,
  };
}

function normalizePartner(source = {}) {
  return {
    id: toNumber(source.id, source.id),
    partnerCode: source.partnerCode ?? source.partner_code ?? source.unitCode ?? source.unit_code,
    partnerName:
      source.partnerName ??
      source.partner_name ??
      source.unitName ??
      source.unit_name ??
      source.name ??
      source.label,
  };
}

function withSelectedSupplierFallback(options, supplierId, supplierName) {
  if (!supplierId || !supplierName) {
    return options;
  }
  const exists = options.some((item) => String(item.id) === String(supplierId));
  if (exists) {
    return options;
  }
  return [
    {
      id: toNumber(supplierId, supplierId),
      partnerName: supplierName,
    },
    ...options,
  ];
}

const defaultSupplierOptions = computed(() =>
  withSelectedSupplierFallback(supplierPartnerOptions.value, form.value.supplierId, form.value.supplierName)
);

const supplierDialogPartnerOptions = computed(() =>
  withSelectedSupplierFallback(
    supplierPartnerOptions.value,
    supplierForm.value.supplierId,
    supplierForm.value.supplierName
  )
);

function mergeDefined(base, patch) {
  const result = { ...base };
  Object.keys(patch || {}).forEach((key) => {
    if (patch[key] !== undefined) {
      result[key] = patch[key];
    }
  });
  return result;
}

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  if (Number.isNaN(d.getTime())) return "";
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listMaterial(queryParams.value);
    materialList.value = (res?.rows ?? []).map((item) => normalizeMaterial(item));
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryRef.value?.resetFields();
  handleQuery();
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = newForm();
}

function resetSupplierForm() {
  supplierFormRef.value?.resetFields();
  supplierForm.value = {
    ...newSupplierForm(),
    materialId: supplierMaterial.value.id,
  };
}

async function loadSupplierPartnerOptions() {
  if (supplierPartnerOptions.value.length) {
    return supplierPartnerOptions.value;
  }
  const res = await listSupplierPartnerOptions();
  supplierPartnerOptions.value = (res?.data || []).map((item) => normalizePartner(item));
  return supplierPartnerOptions.value;
}

function findSupplierPartner(supplierId) {
  return supplierPartnerOptions.value.find((item) => String(item.id) === String(supplierId));
}

function handleDefaultSupplierChange(value) {
  const partner = findSupplierPartner(value);
  form.value.supplierName = value ? partner?.partnerName : undefined;
}

function handleSupplierFormPartnerChange(value) {
  const partner = findSupplierPartner(value);
  supplierForm.value.supplierName = value ? partner?.partnerName : undefined;
}

function syncSupplierNameById(target) {
  if (!target?.supplierId) {
    target.supplierName = undefined;
    return;
  }
  const partner = findSupplierPartner(target.supplierId);
  if (partner?.partnerName) {
    target.supplierName = partner.partnerName;
  }
}

async function loadMaterialSupplierList(materialId) {
  supplierLoading.value = true;
  try {
    const res = await listMaterialSupplier({
      materialId,
      pageNum: 1,
      pageSize: 1000,
    });
    materialSupplierList.value = (res?.rows || []).map((item) => normalizeMaterialSupplier(item));
  } finally {
    supplierLoading.value = false;
  }
}

async function handleSupplierConfig(row) {
  await loadSupplierPartnerOptions();
  supplierMaterial.value = normalizeMaterial(row);
  resetSupplierForm();
  supplierOpen.value = true;
  await loadMaterialSupplierList(supplierMaterial.value.id);
}

function handleEditSupplier(row) {
  supplierForm.value = {
    ...newSupplierForm(),
    ...normalizeMaterialSupplier(row),
  };
}

async function submitSupplierForm() {
  const valid = await supplierFormRef.value?.validate().catch(() => false);
  if (!valid) {
    return;
  }
  const payload = {
    ...supplierForm.value,
    materialId: supplierMaterial.value.id,
  };
  if (payload.id) {
    await updateMaterialSupplier(payload);
    ElMessage.success("保存成功");
  } else {
    await addMaterialSupplier(payload);
    ElMessage.success("添加成功");
  }
  resetSupplierForm();
  await loadMaterialSupplierList(supplierMaterial.value.id);
  getList();
}

async function handleDeleteSupplier(row) {
  await ElMessageBox.confirm(`是否确认删除供应商“${row.supplierName}”？`, "提示", {
    type: "warning",
  });
  await delMaterialSupplier(row.id);
  ElMessage.success("删除成功");
  await loadMaterialSupplierList(supplierMaterial.value.id);
  getList();
}

function handleAdd() {
  resetForm();
  loadSupplierPartnerOptions();
  open.value = true;
  title.value = "新增物料";
}

async function handleUpdate(row) {
  resetForm();
  await loadSupplierPartnerOptions();
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的物料数据");
    return;
  }
  const pickedRow = row || materialList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalizeMaterial(pickedRow);
  const detailResponse = await getMaterial(id);
  const detailData = normalizeMaterial(detailResponse?.data || detailResponse);
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detailData);
  form.value.id = detailData.id ?? rowData.id ?? id;
  syncSupplierNameById(form.value);
  open.value = true;
  title.value = "修改物料";
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    syncSupplierNameById(form.value);
    if (form.value.id) {
      await updateMaterial(form.value);
      ElMessage.success("修改成功");
    } else {
      await addMaterial(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.materialNo || row?.materialName || ids.value.join("、") || value;
  if (!value) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除物料“${label}”？`, "提示", {
    type: "warning",
  })
    .then(() => delMaterial(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(() => {
  getList();
  loadSupplierPartnerOptions();
});
</script>

<style scoped>
.text-danger {
  color: #f56c6c;
}

.app-container :deep(.material-no-column .cell) {
  white-space: nowrap;
  word-break: keep-all;
}

:global(.material-supplier-dialog) {
  max-width: 1180px;
}

:global(.material-supplier-dialog .el-dialog__body) {
  overflow-x: auto;
}

.supplier-config-form,
.material-supplier-table {
  min-width: 920px;
}

.supplier-form-actions :deep(.el-form-item__content) {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  width: 100%;
}
</style>

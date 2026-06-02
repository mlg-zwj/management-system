<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="仓库编号" prop="warehouseNo">
        <el-input v-model="queryParams.warehouseNo" placeholder="请输入仓库编号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="仓库名称" prop="warehouseName">
        <el-input v-model="queryParams.warehouseName" placeholder="请输入仓库名称" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="库性质" prop="warehouseKind">
        <el-select v-model="queryParams.warehouseKind" placeholder="请选择" clearable style="width: 140px">
          <el-option label="实体库" value="physical" />
          <el-option label="虚拟库" value="virtual" />
        </el-select>
      </el-form-item>
      <el-form-item label="业务用途" prop="businessScope">
        <el-select v-model="queryParams.businessScope" placeholder="请选择" clearable style="width: 140px">
          <el-option label="物料" value="material" />
          <el-option label="零件" value="part" />
          <el-option label="通用" value="general" />
        </el-select>
      </el-form-item>
      <el-form-item label="默认库存" prop="defaultInventoryType">
        <el-select v-model="queryParams.defaultInventoryType" placeholder="请选择" clearable style="width: 150px">
          <el-option label="半成品" value="semi_finished" />
          <el-option label="成品" value="finished" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 110px">
          <el-option label="启用" :value="1" />
          <el-option label="禁用" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:warehouse:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['system:warehouse:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="warehouseList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="仓库编号" align="center" prop="warehouseNo" min-width="150" />
      <el-table-column label="仓库名称" align="center" prop="warehouseName" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="库性质" align="center" prop="warehouseKind" width="100">
        <template #default="scope">{{ getWarehouseKindText(scope.row.warehouseKind) }}</template>
      </el-table-column>
      <el-table-column label="业务用途" align="center" prop="businessScope" width="100">
        <template #default="scope">{{ getBusinessScopeText(scope.row.businessScope) }}</template>
      </el-table-column>
      <el-table-column label="默认库存" align="center" prop="defaultInventoryType" width="120">
        <template #default="scope">{{ getDefaultInventoryTypeText(scope.row.defaultInventoryType) }}</template>
      </el-table-column>
      <el-table-column label="启用库位" align="center" prop="locationEnabled" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.locationEnabled === 1 ? 'success' : 'info'">{{ scope.row.locationEnabled === 1 ? '是' : '否' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="位置" align="center" prop="location" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="负责人" align="center" prop="managerName" width="100" />
      <el-table-column label="状态" align="center" prop="status" width="90">
        <template #default="scope">
          <el-tag :type="scope.row.status === 1 ? 'success' : 'danger'">{{ scope.row.status === 1 ? '启用' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="140">
        <template #default="scope">
          <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:warehouse:edit']" />
          <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:warehouse:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="仓库编号" prop="warehouseNo">
              <el-input v-model="form.warehouseNo" placeholder="请输入仓库编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="仓库名称" prop="warehouseName">
              <el-input v-model="form.warehouseName" placeholder="请输入仓库名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="库性质" prop="warehouseKind">
              <el-select v-model="form.warehouseKind" style="width: 100%">
                <el-option label="实体库" value="physical" />
                <el-option label="虚拟库" value="virtual" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="业务用途" prop="businessScope">
              <el-select v-model="form.businessScope" style="width: 100%">
                <el-option label="物料" value="material" />
                <el-option label="零件" value="part" />
                <el-option label="通用" value="general" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="默认库存" prop="defaultInventoryType">
              <el-select v-model="form.defaultInventoryType" clearable placeholder="无默认库存类别" style="width: 100%">
                <el-option label="半成品" value="semi_finished" />
                <el-option label="成品" value="finished" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="启用库位" prop="locationEnabled">
              <el-radio-group v-model="form.locationEnabled">
                <el-radio :label="1">是</el-radio>
                <el-radio :label="0">否</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="位置" prop="location">
              <el-input v-model="form.location" placeholder="请输入仓库位置" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责人" prop="managerName">
              <el-input v-model="form.managerName" placeholder="请输入负责人" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系电话" prop="phone">
              <el-input v-model="form.phone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-radio-group v-model="form.status">
                <el-radio :label="1">启用</el-radio>
                <el-radio :label="0">禁用</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { listWarehouse, getWarehouse, addWarehouse, updateWarehouse, delWarehouse } from "@/api/master/warehouse";

const queryRef = ref();
const formRef = ref();
const warehouseList = ref([]);
const open = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  warehouseNo: undefined,
  warehouseName: undefined,
  warehouseKind: undefined,
  businessScope: undefined,
  defaultInventoryType: undefined,
  status: undefined
});

const form = ref(getDefaultForm());

const rules = {
  warehouseNo: [{ required: true, message: "仓库编号不能为空", trigger: "blur" }],
  warehouseName: [{ required: true, message: "仓库名称不能为空", trigger: "blur" }],
  warehouseKind: [{ required: true, message: "请选择库性质", trigger: "change" }],
  businessScope: [{ required: true, message: "请选择业务用途", trigger: "change" }]
};

function getDefaultForm() {
  return {
    id: undefined,
    warehouseNo: undefined,
    warehouseName: undefined,
    warehouseType: 1,
    warehouseKind: "physical",
    businessScope: "general",
    defaultInventoryType: undefined,
    locationEnabled: 1,
    isSystem: 0,
    location: undefined,
    managerId: undefined,
    managerName: undefined,
    phone: undefined,
    status: 1,
    remark: undefined
  };
}

function getWarehouseKindText(value) {
  return { physical: "实体库", virtual: "虚拟库" }[value] || value || "-";
}

function getBusinessScopeText(value) {
  return { material: "物料", part: "零件", general: "通用" }[value] || value || "-";
}

function getDefaultInventoryTypeText(value) {
  return { semi_finished: "半成品", finished: "成品" }[value] || "-";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listWarehouse(queryParams.value);
    warehouseList.value = res?.rows ?? [];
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
  ids.value = selection.map((item) => item.id);
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = getDefaultForm();
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增仓库";
}

async function handleUpdate(row) {
  resetForm();
  const res = await getWarehouse(row.id);
  const data = res?.data || res || {};
  form.value = {
    ...getDefaultForm(),
    ...data,
    warehouseNo: data.warehouseNo || data.warehouse_no,
    warehouseName: data.warehouseName || data.warehouse_name,
    warehouseKind: data.warehouseKind || data.warehouse_kind || "physical",
    businessScope: data.businessScope || data.business_scope || "general",
    defaultInventoryType: data.defaultInventoryType || data.default_inventory_type,
    locationEnabled: data.locationEnabled ?? data.location_enabled ?? 1,
    isSystem: data.isSystem ?? data.is_system ?? 0
  };
  open.value = true;
  title.value = "修改仓库";
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.value.warehouseKind === "virtual") {
      form.value.locationEnabled = 0;
    }
    if (form.value.id) {
      await updateWarehouse(form.value);
      ElMessage.success("修改成功");
    } else {
      await addWarehouse(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

async function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  if (!value) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  await ElMessageBox.confirm("是否确认删除选中的仓库？", "提示", { type: "warning" });
  await delWarehouse(value);
  ElMessage.success("删除成功");
  getList();
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(getList);
</script>

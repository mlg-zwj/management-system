<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="仓库编号" prop="warehouseNo">
        <el-input
          v-model="queryParams.warehouseNo"
          placeholder="请输入仓库编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="仓库名称" prop="warehouseName">
        <el-input
          v-model="queryParams.warehouseName"
          placeholder="请输入仓库名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="仓库类型" prop="warehouseType">
        <el-select v-model="queryParams.warehouseType" placeholder="请选择仓库类型" clearable style="width: 150px">
          <el-option label="原材料仓" :value="1" />
          <el-option label="标准件仓" :value="2" />
          <el-option label="模具配件仓" :value="3" />
          <el-option label="半成品仓" :value="4" />
          <el-option label="成品仓" :value="5" />
          <el-option label="工具仓" :value="6" />
          <el-option label="辅料仓" :value="7" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 120px">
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
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:warehouse:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="warehouseList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="仓库编号" align="center" prop="warehouseNo" min-width="150" class-name="warehouse-no-column" />
      <el-table-column label="仓库名称" align="center" prop="warehouseName" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="仓库类型" align="center" prop="warehouseType" width="120">
        <template #default="scope">
          <span>{{ getWarehouseTypeText(scope.row.warehouseType) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="仓库位置" align="center" prop="location" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="负责人" align="center" prop="managerName" width="100" />
      <el-table-column label="联系电话" align="center" prop="phone" width="130" />
      <el-table-column label="状态" align="center" prop="status" width="80">
        <template #default="scope">
          <el-tag :type="scope.row.status === 1 ? 'success' : 'danger'">
            {{ scope.row.status === 1 ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          {{ formatDateTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="150">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:warehouse:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:warehouse:remove']" />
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
            <el-form-item label="仓库类型" prop="warehouseType">
              <el-select v-model="form.warehouseType" placeholder="请选择仓库类型" style="width: 100%">
                <el-option label="原材料仓" :value="1" />
                <el-option label="标准件仓" :value="2" />
                <el-option label="模具配件仓" :value="3" />
                <el-option label="半成品仓" :value="4" />
                <el-option label="成品仓" :value="5" />
                <el-option label="工具仓" :value="6" />
                <el-option label="辅料仓" :value="7" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="仓库位置" prop="location">
              <el-input v-model="form.location" placeholder="请输入仓库位置" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="负责人姓名" prop="managerName">
              <el-input v-model="form.managerName" placeholder="请输入负责人姓名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="phone">
              <el-input v-model="form.phone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-radio-group v-model="form.status">
                <el-radio :label="1">启用</el-radio>
                <el-radio :label="0">禁用</el-radio>
              </el-radio-group>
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
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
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
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  warehouseNo: undefined,
  warehouseName: undefined,
  warehouseType: undefined,
  status: undefined,
});

const form = ref({
  id: undefined,
  warehouseNo: undefined,
  warehouseName: undefined,
  warehouseType: 1,
  location: undefined,
  managerId: undefined,
  managerName: undefined,
  phone: undefined,
  status: 1,
  remark: undefined,
});

const rules = {
  warehouseNo: [{ required: true, message: "仓库编号不能为空", trigger: "blur" }],
  warehouseName: [{ required: true, message: "仓库名称不能为空", trigger: "blur" }],
  warehouseType: [{ required: true, message: "请选择仓库类型", trigger: "change" }],
};

function getWarehouseTypeText(type) {
  const typeMap = {
    1: '原材料仓',
    2: '标准件仓',
    3: '模具配件仓',
    4: '半成品仓',
    5: '成品仓',
    6: '工具仓',
    7: '辅料仓'
  };
  return typeMap[type] || type;
}

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listWarehouse(queryParams.value);
    warehouseList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
  } catch (error) {
    ElMessage.error('获取仓库列表失败');
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  if (queryRef.value) {
    queryRef.value.resetFields();
  }
  handleQuery();
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  if (formRef.value) {
    formRef.value.resetFields();
  }
  form.value = {
    id: undefined,
    warehouseNo: undefined,
    warehouseName: undefined,
    warehouseType: 1,
    location: undefined,
    managerId: undefined,
    managerName: undefined,
    phone: undefined,
    status: 1,
    remark: undefined,
  };
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增仓库";
}

async function handleUpdate(row) {
  resetForm();
  try {
    const res = await getWarehouse(row.id);
    if (res) {
      const { code, msg, success, time, ...data } = res;
      form.value = {
        id: data.id,
        warehouseNo: data.warehouseNo || data.warehouse_no,
        warehouseName: data.warehouseName || data.warehouse_name,
        warehouseType: data.warehouseType ?? data.warehouse_type ?? 1,
        location: data.location,
        managerId: data.managerId || data.manager_id,
        managerName: data.managerName || data.manager_name,
        phone: data.phone,
        status: data.status ?? 1,
        remark: data.remark,
      };
    }
  } catch (error) {
    ElMessage.error('获取仓库详情失败');
  }
  open.value = true;
  title.value = "修改仓库";
}

async function submitForm() {
  if (!formRef.value) return;
  formRef.value.validate(async (valid) => {
    if (!valid) return;
    try {
      if (form.value.id) {
        await updateWarehouse(form.value);
        ElMessage.success("修改成功");
      } else {
        await addWarehouse(form.value);
        ElMessage.success("新增成功");
      }
      open.value = false;
      getList();
    } catch (error) {
      ElMessage.error('操作失败');
    }
  });
}

async function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.warehouseNo || row?.warehouseName || ids.value.join("、") || value;
  if (!value) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  try {
    await ElMessageBox.confirm(`是否确认删除仓库"${label}"？`, "提示", {
      type: "warning",
    });
    await delWarehouse(value);
    ElMessage.success("删除成功");
    getList();
  } catch (error) {
    // 取消删除操作
  }
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(getList);
</script>

<style scoped>
.warehouse-no-column :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
}
</style>

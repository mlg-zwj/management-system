<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="辅资源编号" prop="code">
        <el-input
          v-model="queryParams.code"
          placeholder="请输入辅资源编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="类型" prop="type">
        <el-input
          v-model="queryParams.type"
          placeholder="请输入类型"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:auxiliary:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:auxiliary:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:auxiliary:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="auxiliaryResourceList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="辅资源编号" align="center" prop="code" width="140" />
      <el-table-column label="类型" align="center" prop="type" width="180" />
      <el-table-column label="数量" align="center" prop="quantity" width="100" />
      <el-table-column label="安装时长" align="center" prop="installationDuration" width="120" />
      <el-table-column label="拆装时长" align="center" prop="disassemblyDuration" width="120" />
      <el-table-column label="描述" align="center" prop="description" min-width="160" :show-overflow-tooltip="true" />
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="140">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:auxiliary:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:auxiliary:remove']" />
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

    <el-dialog :title="title" v-model="open" width="720px" append-to-body>
      <el-form ref="auxiliaryResourceRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="辅资源编号" prop="code">
              <el-input v-model="form.code" placeholder="请输入辅资源编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="类型" prop="type">
              <el-input v-model="form.type" placeholder="请输入类型" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="安装时长" prop="installationDuration">
              <el-input v-model="form.installationDuration" placeholder="如: 1D" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="拆装时长" prop="disassemblyDuration">
          <el-input v-model="form.disassemblyDuration" placeholder="如: 2D" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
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

<script setup name="AuxiliaryResource">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addAuxiliaryResource,
  delAuxiliaryResource,
  getAuxiliaryResource,
  listAuxiliaryResource,
  updateAuxiliaryResource,
} from "@/api/system/auxiliaryResource";

const queryRef = ref();
const auxiliaryResourceRef = ref();
const auxiliaryResourceList = ref([]);
const open = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const queryParams = ref(newQuery());
const form = ref(newForm());

const rules = {
  code: [{ required: true, message: "辅资源编号不能为空", trigger: "blur" }],
  type: [{ required: true, message: "类型不能为空", trigger: "blur" }],
  quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    code: undefined,
    type: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    code: undefined,
    type: undefined,
    quantity: 1,
    installationDuration: undefined,
    disassemblyDuration: undefined,
    description: undefined,
    remark: undefined,
  };
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {};
}

function num(value) {
  if (value === undefined || value === null || value === "") return undefined;
  const next = Number(value);
  return Number.isNaN(next) ? undefined : next;
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    code: src.code,
    type: src.type,
    quantity: num(src.quantity) ?? 1,
    installationDuration: src.installationDuration ?? src.installation_duration,
    disassemblyDuration: src.disassemblyDuration ?? src.disassembly_duration,
    description: src.description,
    remark: src.remark,
  };
}

function mergeDefined(base, extra) {
  const next = { ...base };
  Object.keys(extra || {}).forEach((key) => {
    if (extra[key] !== undefined) {
      next[key] = extra[key];
    }
  });
  return next;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listAuxiliaryResource(queryParams.value);
    auxiliaryResourceList.value = res?.rows ?? [];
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
  queryParams.value = newQuery();
  handleQuery();
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  auxiliaryResourceRef.value?.resetFields();
  form.value = newForm();
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增辅资源";
}

async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的辅资源数据");
    return;
  }
  const pickedRow = row || auxiliaryResourceList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getAuxiliaryResource(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  open.value = true;
  title.value = "修改辅资源";
}

function submitForm() {
  auxiliaryResourceRef.value?.validate(async (valid) => {
    if (!valid) return;
    const requestFn = form.value.id !== undefined ? updateAuxiliaryResource : addAuxiliaryResource;
    await requestFn(form.value);
    ElMessage.success(form.value.id !== undefined ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const pickedRow =
    row ||
    auxiliaryResourceList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.code ||
    pickedRow?.code ||
    rows.value.map((item) => item.code || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的辅资源数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除辅资源编号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delAuxiliaryResource(value))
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

onMounted(getList);
</script>

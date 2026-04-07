<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="技能名称" prop="name">
        <el-input
          v-model="queryParams.name"
          placeholder="请输入技能名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="数据来源" prop="source">
        <el-input
          v-model="queryParams.source"
          placeholder="请输入来源"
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:skill:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:skill:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="skillList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="技能名称" align="center" prop="name" :show-overflow-tooltip="true" />
      <el-table-column label="数据来源" align="center" prop="source" :show-overflow-tooltip="true" />
      <el-table-column label="最后修改时间" align="center" prop="lastmodified" width="180">
        <template #default="scope">
          {{ formatDateTime(scope.row.lastmodified) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="150">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:skill:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:skill:remove']" />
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

    <el-dialog :title="title" v-model="open" width="500px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="技能名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入技能名称" :disabled="isUpdate" />
        </el-form-item>
        <el-form-item label="数据来源" prop="source">
          <el-input v-model="form.source" placeholder="请输入来源" />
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

<script setup name="MasterSkill">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { listSkill, getSkill, addSkill, updateSkill, delSkill } from "@/api/master/skill";

const queryRef = ref();
const formRef = ref();
const skillList = ref([]);
const open = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const isUpdate = ref(false);

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  name: undefined,
  source: undefined,
});

function newForm() {
  return {
    name: undefined,
    source: undefined,
  };
}

const form = ref(newForm());

const rules = {
  name: [{ required: true, message: "技能名称不能为空", trigger: "blur" }],
};

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listSkill(queryParams.value);
    skillList.value = res?.rows ?? [];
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
  ids.value = selection.map((item) => item.name);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = newForm();
  isUpdate.value = false;
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增技能";
}

async function handleUpdate(row) {
  resetForm();
  const name = row?.name ?? ids.value[0];
  if (!name) {
    ElMessage.warning("请选择一条需要修改的数据");
    return;
  }
  isUpdate.value = true;
  const res = await getSkill(name);
  const detailData = res || {};
  form.value = {
    name: detailData.name,
    source: detailData.source,
  };
  open.value = true;
  title.value = "修改技能";
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (isUpdate.value) {
      await updateSkill(form.value);
      ElMessage.success("修改成功");
    } else {
      await addSkill(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const values = row?.name ? [row.name] : ids.value;
  const valueStr = values.join(",");
  if (!valueStr) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除选中的的技能？`, "提示", {
    type: "warning",
  })
    .then(() => delSkill(valueStr))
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

<style scoped>
</style>

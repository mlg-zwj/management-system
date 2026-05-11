<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="关键词" prop="keywordText">
        <el-input v-model="queryParams.keywordText" placeholder="请输入关键词" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="分组/类别" prop="categoryName">
        <el-input v-model="queryParams.categoryName" placeholder="请输入分组/类别" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="supplierName">
        <el-input v-model="queryParams.supplierName" placeholder="请输入供应商" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 120px">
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
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['master:splitRule:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['master:splitRule:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['master:splitRule:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="rows" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="关键词" prop="keywordText" min-width="180" show-overflow-tooltip />
      <el-table-column label="分组/类别" prop="categoryName" width="140" />
      <el-table-column label="品类" prop="materialCategory" width="120">
        <template #default="{ row }">{{ materialCategoryLabel(row.materialCategory) }}</template>
      </el-table-column>
      <el-table-column label="供应商" prop="supplierName" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          <div>{{ row.supplierName || '-' }}</div>
          <div class="supplier-code">{{ row.supplierCode }}</div>
        </template>
      </el-table-column>
      <el-table-column label="匹配方式" prop="isExact" width="110" align="center">
        <template #default="{ row }">{{ matchModeLabel(row.isExact) }}</template>
      </el-table-column>
      <el-table-column label="强拆" prop="forceSplit" width="90" align="center">
        <template #default="{ row }">{{ forceSplitLabel(row.forceSplit) }}</template>
      </el-table-column>
      <el-table-column label="优先级" prop="priority" width="90" align="center" />
      <el-table-column label="状态" width="110" align="center">
        <template #default="{ row }">
          <el-switch
            v-model="row.status"
            active-value="active"
            inactive-value="inactive"
            active-text="启用"
            inactive-text="停用"
            inline-prompt
            @change="handleToggle(row)"
            v-hasPermi="['master:splitRule:toggle']"
          />
        </template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="140" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['master:splitRule:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['master:splitRule:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="460px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="关键词（逗号分隔）" prop="keywordText">
          <el-input v-model="form.keywordText" type="textarea" :rows="3" placeholder="请输入关键词，多个用逗号分隔" />
        </el-form-item>
        <el-form-item label="分组/类别名" prop="categoryName">
          <el-input v-model="form.categoryName" placeholder="请输入分组/类别名" />
        </el-form-item>
        <el-form-item label="供应商编码" prop="supplierCode">
          <el-input v-model="form.supplierCode" placeholder="请输入供应商编码" />
        </el-form-item>
        <el-form-item label="品类" prop="materialCategory">
          <el-select v-model="form.materialCategory" placeholder="请选择品类" clearable style="width: 100%">
            <el-option label="钢料" value="steel_plate" />
            <el-option label="五金" value="hardware_standard" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-input-number v-model="form.priority" :min="0" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item class="split-rule-checks">
          <el-checkbox v-model="form.isExact" :true-value="1" :false-value="0">精准匹配</el-checkbox>
          <el-checkbox v-model="form.forceSplit" :true-value="1" :false-value="0">强制拆分</el-checkbox>
          <el-checkbox v-model="form.status" true-value="active" false-value="inactive">启用规则</el-checkbox>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitForm">确定</el-button>
        <el-button @click="cancel">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MasterSplitRule">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { addSplitRule, delSplitRule, getSplitRule, listSplitRule, toggleSplitRule, updateSplitRule } from "@/api/master/splitRule";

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
const queryParams = ref(newQuery());
const form = ref(newForm());

const rules = {
  keywordText: [{ required: true, message: "关键词不能为空", trigger: "blur" }],
  materialCategory: [{ required: true, message: "品类不能为空", trigger: "change" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

function newQuery() {
  return { pageNum: 1, pageSize: 10, keywordText: undefined, categoryName: undefined, supplierName: undefined, status: undefined };
}

function newForm() {
  return {
    id: undefined,
    keywordText: undefined,
    categoryName: undefined,
    materialCategory: undefined,
    supplierCode: undefined,
    supplierName: undefined,
    matchScope: "material_name",
    priority: 100,
    isExact: 0,
    forceSplit: 0,
    status: "active",
    remark: undefined,
  };
}

function dataOf(res) {
  return res?.data ?? res ?? {};
}

function materialCategoryLabel(value) {
  return { steel_plate: "钢料", hardware_standard: "五金" }[value] || value || "-";
}

function matchModeLabel(value) {
  return Number(value) === 1 ? "精准" : "模糊";
}

function forceSplitLabel(value) {
  return Number(value) === 1 ? "是" : "否";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listSplitRule(queryParams.value);
    rows.value = res?.rows || [];
    total.value = res?.total || 0;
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
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = newForm();
}

function handleAdd() {
  resetForm();
  title.value = "新增拆单规则";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id || ids.value[0];
  if (!id) return ElMessage.warning("请选择一条规则数据");
  form.value = { ...newForm(), ...dataOf(await getSplitRule(id)) };
  title.value = "修改拆单规则";
  open.value = true;
}

function submitForm() {
  formRef.value?.validate(async valid => {
    if (!valid) return;
    await (form.value.id ? updateSplitRule : addSplitRule)(form.value);
    ElMessage.success(form.value.id ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id || ids.value.join(",");
  if (!value) return ElMessage.warning("请选择需要删除的数据");
  ElMessageBox.confirm("是否确认删除选中的拆单规则？", "提示", { type: "warning" })
    .then(() => delSplitRule(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

async function handleToggle(row) {
  await toggleSplitRule(row.id, row.status);
  ElMessage.success("状态已更新");
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(getList);
</script>

<style scoped>
.supplier-code {
  color: #909399;
  font-size: 12px;
  line-height: 18px;
}

.split-rule-checks :deep(.el-form-item__content) {
  display: flex;
  gap: 16px;
}
</style>

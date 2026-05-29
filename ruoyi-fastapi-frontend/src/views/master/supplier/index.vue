<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="关键字" prop="keyword">
        <el-input v-model="queryParams.keyword" placeholder="搜索编码/名称/区域/联系人/电话" clearable style="width: 280px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商编码" prop="partnerCode">
        <el-input v-model="queryParams.partnerCode" placeholder="请输入供应商编码" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商名称" prop="partnerName">
        <el-input v-model="queryParams.partnerName" placeholder="请输入供应商名称" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="单位类型" prop="partnerType">
        <el-select v-model="queryParams.partnerType" placeholder="请选择类型" clearable style="width: 130px">
          <el-option label="全部" :value="0" />
          <el-option label="客户" :value="1" />
          <el-option label="供应商" :value="2" />
          <el-option label="外协" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item label="品类" prop="categoryName">
        <el-input v-model="queryParams.categoryName" placeholder="请输入品类" clearable style="width: 160px" @keyup.enter="handleQuery" />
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['master:supplier:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['master:supplier:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['master:supplier:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="rows" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="单位类型" prop="partnerType" width="110" align="center">
        <template #default="{ row }">
          <el-tag :type="partnerTypeTag(row.partnerType)">{{ partnerTypeLabel(row.partnerType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="供应商编码" prop="partnerCode" width="140" />
      <el-table-column label="供应商名称" prop="partnerName" min-width="200" show-overflow-tooltip />
      <el-table-column label="品类" prop="categoryName" width="140" show-overflow-tooltip />
      <el-table-column label="区域" prop="regionName" width="140" show-overflow-tooltip />
      <el-table-column label="联系人" prop="contactName" width="110" />
      <el-table-column label="电话" prop="contactPhone" width="140" />
      <el-table-column label="状态" prop="status" width="110" align="center">
        <template #default="{ row }">
          <el-switch
            v-model="row.status"
            active-value="active"
            inactive-value="inactive"
            active-text="启用"
            inactive-text="停用"
            inline-prompt
            @change="handleToggle(row)"
            v-hasPermi="['master:supplier:toggle']"
          />
        </template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="140" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(row)" v-hasPermi="['master:supplier:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(row)" v-hasPermi="['master:supplier:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="供应商编码" prop="partnerCode">
              <el-input v-model="form.partnerCode" placeholder="请输入供应商编码" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商名称" prop="partnerName">
              <el-input v-model="form.partnerName" placeholder="请输入供应商名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="单位类型" prop="partnerType">
              <el-select v-model="form.partnerType" style="width: 100%">
                <el-option label="客户" :value="1" />
                <el-option label="供应商" :value="2" />
                <el-option label="外协" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="品类" prop="categoryName">
              <el-input v-model="form.categoryName" placeholder="请输入品类" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="区域" prop="regionName">
              <el-input v-model="form.regionName" placeholder="请输入区域" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contactName">
              <el-input v-model="form.contactName" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="电话" prop="contactPhone">
              <el-input v-model="form.contactPhone" placeholder="请输入电话" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="付款条件" prop="paymentTerms">
          <el-input v-model="form.paymentTerms" placeholder="请输入付款条件" />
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

<script setup name="MasterSupplier">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addProcureSupplier,
  delProcureSupplier,
  getProcureSupplier,
  listProcureSupplier,
  toggleProcureSupplier,
  updateProcureSupplier,
} from "@/api/master/procureSupplier";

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
  partnerCode: [{ required: true, message: "供应商编码不能为空", trigger: "blur" }],
  partnerName: [{ required: true, message: "供应商名称不能为空", trigger: "blur" }],
  partnerType: [{ required: true, message: "单位类型不能为空", trigger: "change" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    keyword: undefined,
    partnerCode: undefined,
    partnerName: undefined,
    partnerType: 2,
    categoryName: undefined,
    status: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    partnerCode: undefined,
    partnerName: undefined,
    partnerType: 2,
    categoryName: undefined,
    regionName: undefined,
    contactName: undefined,
    contactPhone: undefined,
    priority: 100,
    paymentTerms: undefined,
    status: "active",
    remark: undefined,
  };
}

function pickData(res) {
  return res?.data ?? res ?? {};
}

function partnerTypeLabel(value) {
  const type = Number(value);
  if (type === 1) return "客户";
  if (type === 2) return "供应商";
  if (type === 3) return "外协";
  return value ?? "-";
}

function partnerTypeTag(value) {
  const type = Number(value);
  if (type === 2) return "success";
  if (type === 3) return "warning";
  return "";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listProcureSupplier(queryParams.value);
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
  title.value = "新增供应商";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id || ids.value[0];
  if (!id) return ElMessage.warning("请选择一条供应商数据");
  form.value = { ...newForm(), ...pickData(await getProcureSupplier(id)) };
  title.value = "修改供应商";
  open.value = true;
}

function submitForm() {
  formRef.value?.validate(async valid => {
    if (!valid) return;
    await (form.value.id ? updateProcureSupplier : addProcureSupplier)(form.value);
    ElMessage.success(form.value.id ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id || ids.value.join(",");
  if (!value) return ElMessage.warning("请选择需要删除的数据");
  ElMessageBox.confirm("是否确认删除选中的供应商？", "提示", { type: "warning" })
    .then(() => delProcureSupplier(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

async function handleToggle(row) {
  await toggleProcureSupplier(row.id, row.status);
  ElMessage.success("状态已更新");
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(getList);
</script>

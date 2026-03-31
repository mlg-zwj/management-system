<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="单位编码" prop="partnerCode">
        <el-input
          v-model="queryParams.partnerCode"
          placeholder="请输入单位编码"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="单位名称" prop="partnerName">
        <el-input
          v-model="queryParams.partnerName"
          placeholder="请输入单位名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="单位类型" prop="partnerType">
        <el-select v-model="queryParams.partnerType" placeholder="请选择类型" clearable style="width: 150px">
          <el-option label="客户" :value="1" />
          <el-option label="供应商" :value="2" />
          <el-option label="外协" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:partner:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:partner:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:partner:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="partnerList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="单位编码" align="center" prop="partnerCode" width="140" />
      <el-table-column label="单位名称" align="center" prop="partnerName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="单位类型" align="center" prop="partnerType" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.partnerType === 1">客户</el-tag>
          <el-tag v-else-if="scope.row.partnerType === 2" type="success">供应商</el-tag>
          <el-tag v-else-if="scope.row.partnerType === 3" type="warning">外协</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="联系人" align="center" prop="contactName" width="120" />
      <el-table-column label="联系电话" align="center" prop="contactPhone" width="140" />
      <el-table-column label="付款条件" align="center" prop="paymentTerms" width="140" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'">
            {{ scope.row.status === "active" ? "启用" : "停用" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="140">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:partner:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:partner:remove']" />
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
      <el-form ref="partnerRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="单位编码" prop="partnerCode">
              <el-input v-model="form.partnerCode" placeholder="请输入单位编码" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位名称" prop="partnerName">
              <el-input v-model="form.partnerName" placeholder="请输入单位名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="单位类型" prop="partnerType">
              <el-select v-model="form.partnerType" placeholder="请选择单位类型" style="width: 100%">
                <el-option label="客户" :value="1" />
                <el-option label="供应商" :value="2" />
                <el-option label="外协" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contactName">
              <el-input v-model="form.contactName" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="contactPhone">
              <el-input v-model="form.contactPhone" placeholder="请输入联系电话" />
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
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Partner">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { addPartner, delPartner, getPartner, listPartner, updatePartner } from "@/api/system/partner";

const queryRef = ref();
const partnerRef = ref();
const partnerList = ref([]);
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
  partnerCode: [{ required: true, message: "单位编码不能为空", trigger: "blur" }],
  partnerName: [{ required: true, message: "单位名称不能为空", trigger: "blur" }],
  partnerType: [{ required: true, message: "单位类型不能为空", trigger: "change" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    partnerCode: undefined,
    partnerName: undefined,
    partnerType: undefined,
    status: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    partnerCode: undefined,
    partnerName: undefined,
    partnerType: undefined,
    contactName: undefined,
    contactPhone: undefined,
    paymentTerms: undefined,
    status: "active",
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
    partnerCode: src.partnerCode ?? src.partner_code,
    partnerName: src.partnerName ?? src.partner_name,
    partnerType: num(src.partnerType ?? src.partner_type),
    contactName: src.contactName ?? src.contact_name,
    contactPhone: src.contactPhone ?? src.contact_phone,
    paymentTerms: src.paymentTerms ?? src.payment_terms,
    status: src.status ?? "active",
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
    const res = await listPartner(queryParams.value);
    partnerList.value = res?.rows ?? [];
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
  partnerRef.value?.resetFields();
  form.value = newForm();
}

function handleAdd() {
  resetForm();
  title.value = "新增往来单位";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的往来单位数据");
    return;
  }
  const pickedRow = row || partnerList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getPartner(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  title.value = "修改往来单位";
  open.value = true;
}

function submitForm() {
  partnerRef.value?.validate(async (valid) => {
    if (!valid) return;
    const requestFn = form.value.id !== undefined ? updatePartner : addPartner;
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
    partnerList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.partnerCode ||
    pickedRow?.partnerCode ||
    rows.value.map((item) => item.partnerCode || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的往来单位数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除往来单位编号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delPartner(value))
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

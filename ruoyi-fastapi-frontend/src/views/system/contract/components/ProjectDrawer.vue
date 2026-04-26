<template>
  <el-drawer :title="`项目管理 - ${contractNo || ''}`" v-model="visible" direction="rtl" size="55%" @open="handleOpen" @closed="handleClosed">
    <div class="app-container" style="padding-top: 0">
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5"><el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:project:add']">新增</el-button></el-col>
        <el-col :span="1.5"><el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:project:edit']">修改</el-button></el-col>
        <el-col :span="1.5"><el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:project:remove']">删除</el-button></el-col>
      </el-row>

      <el-table v-loading="loading" :data="projectList" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="项目编号" align="center" prop="projectNo" width="140" />
        <el-table-column label="项目名称" align="center" prop="projectName" min-width="220" :show-overflow-tooltip="true" />
        <el-table-column label="项目类型" align="center" prop="projectType" width="110">
          <template #default="scope"><el-tag :type="typeTag(scope.row.projectType)">{{ typeLabel(scope.row.projectType) }}</el-tag></template>
        </el-table-column>
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope"><el-tag :type="statusTag(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag></template>
        </el-table-column>
        <el-table-column label="开始日期" align="center" prop="startDate" width="120"><template #default="scope">{{ dateText(scope.row.startDate) }}</template></el-table-column>
        <el-table-column label="预计完成" align="center" prop="endDate" width="120"><template #default="scope">{{ dateText(scope.row.endDate) }}</template></el-table-column>
        <el-table-column label="操作" align="center" width="120" class-name="small-padding fixed-width">
          <template #default="scope">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:project:edit']" />
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:project:remove']" />
          </template>
        </el-table-column>
      </el-table>

      <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />
    </div>

    <el-dialog :title="title" v-model="open" width="760px" append-to-body>
      <el-form ref="projectRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12"><el-form-item label="项目编号" prop="projectNo"><el-input v-model="form.projectNo" placeholder="请输入项目编号" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="合同编号" prop="contractNo"><el-input v-model="form.contractNo" disabled /></el-form-item></el-col>
        </el-row>
        <el-form-item label="项目名称" prop="projectName"><el-input v-model="form.projectName" placeholder="请输入项目名称" /></el-form-item>
        <el-row :gutter="20">
          <el-col :span="12"><el-form-item label="项目类型" prop="projectType"><el-select v-model="form.projectType" placeholder="请选择项目类型" style="width: 100%"><el-option v-for="item in projectTypeOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="是否外协" prop="isOutsourcing"><el-select v-model="form.isOutsourcing" placeholder="请选择" style="width: 100%"><el-option label="否" :value="0" /><el-option label="是" :value="1" /></el-select></el-form-item></el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12"><el-form-item label="项目状态" prop="status"><el-select v-model="form.status" placeholder="请选择项目状态" style="width: 100%"><el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="开始日期" prop="startDate"><el-date-picker v-model="form.startDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" clearable /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12"><el-form-item label="预计完成日期" prop="endDate"><el-date-picker v-model="form.endDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" clearable /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="排产完成日期" prop="productionEndDate"><el-date-picker v-model="form.productionEndDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" clearable /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12"><el-form-item label="实际完成日期" prop="actualEndDate"><el-date-picker v-model="form.actualEndDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" clearable /></el-form-item></el-col>
        </el-row>
        <el-form-item label="备注" prop="remark"><el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" /></el-form-item>
      </el-form>
      <template #footer><div class="dialog-footer"><el-button type="primary" @click="submitForm">确 定</el-button><el-button @click="cancel">取 消</el-button></div></template>
    </el-dialog>
  </el-drawer>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { addProject, delProject, getProject, listProject, updateProject } from "@/api/system/project";
import { parseTime } from "@/utils/ruoyi";

const props = defineProps({ modelValue: { type: Boolean, default: false }, contractNo: { type: String, default: "" } });
const emit = defineEmits(["update:modelValue"]);
const visible = computed({ get: () => props.modelValue, set: (value) => emit("update:modelValue", value) });

const projectTypeOptions = [
  { label: "新模开发", value: 1 },
  { label: "备模制作", value: 2 },
  { label: "模具改模", value: 3 },
  { label: "其他", value: 4 },
];
const statusOptions = [
  { label: "未开始", value: 1 },
  { label: "进行中", value: 2 },
  { label: "暂停", value: 3 },
  { label: "终止", value: 4 },
  { label: "完成", value: 5 },
];

const projectRef = ref();
const loading = ref(false);
const open = ref(false);
const title = ref("");
const total = ref(0);
const projectList = ref([]);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const queryParams = ref({ pageNum: 1, pageSize: 10, contractNo: undefined });
const form = ref(newForm());

const rules = {
  projectNo: [{ required: true, message: "项目编号不能为空", trigger: "blur" }],
  projectName: [{ required: true, message: "项目名称不能为空", trigger: "blur" }],
  projectType: [{ required: true, message: "项目类型不能为空", trigger: "change" }],
  status: [{ required: true, message: "项目状态不能为空", trigger: "change" }],
};

function newForm() {
  return { id: undefined, projectNo: undefined, projectName: undefined, projectType: 1, contractNo: props.contractNo || undefined, isOutsourcing: 0, status: 1, startDate: undefined, endDate: undefined, productionEndDate: undefined, actualEndDate: undefined, remark: undefined };
}
function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {};
}
function num(v) {
  if (v === undefined || v === null || v === "") return undefined;
  const n = Number(v);
  return Number.isNaN(n) ? undefined : n;
}
function dateOf(v) {
  if (!v) return undefined;
  return typeof v === "string" ? v.slice(0, 10) : parseTime(v, "{y}-{m}-{d}");
}
function normalize(src = {}) {
  return {
    id: num(src.id),
    projectNo: src.projectNo ?? src.project_no,
    projectName: src.projectName ?? src.project_name,
    projectType: num(src.projectType ?? src.project_type) ?? 1,
    contractNo: src.contractNo ?? src.contract_no ?? props.contractNo,
    isOutsourcing: num(src.isOutsourcing ?? src.is_outsourcing) ?? 0,
    status: num(src.status) ?? 1,
    startDate: dateOf(src.startDate ?? src.start_date),
    endDate: dateOf(src.endDate ?? src.end_date),
    productionEndDate: dateOf(src.productionEndDate ?? src.production_end_date),
    actualEndDate: dateOf(src.actualEndDate ?? src.actual_end_date),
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
function typeLabel(v) {
  return projectTypeOptions.find((item) => item.value === Number(v))?.label || "-";
}
function typeTag(v) {
  return ({ 1: "primary", 2: "warning", 3: "danger", 4: "info" })[Number(v)] ?? "info";
}
function statusLabel(v) {
  return statusOptions.find((item) => item.value === Number(v))?.label || "-";
}
function statusTag(v) {
  return ({ 1: "info", 2: "primary", 3: "warning", 4: "danger", 5: "success" })[Number(v)] ?? "info";
}
function dateText(v) {
  return v ? parseTime(v, "{y}-{m}-{d}") : "";
}

async function getList() {
  if (!props.contractNo) {
    projectList.value = [];
    total.value = 0;
    return;
  }
  loading.value = true;
  try {
    queryParams.value.contractNo = props.contractNo;
    const res = await listProject(queryParams.value);
    projectList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}
function handleOpen() {
  queryParams.value.pageNum = 1;
  queryParams.value.contractNo = props.contractNo || undefined;
  getList();
}
function handleClosed() {
  cancel();
  projectList.value = [];
  ids.value = [];
  rows.value = [];
  single.value = true;
  multiple.value = true;
}
function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}
function resetForm() {
  projectRef.value?.resetFields();
  form.value = newForm();
}
function handleAdd() {
  resetForm();
  title.value = "新增项目";
  open.value = true;
}
async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const pickedRow = row || rows.value[0];
  const id = row?.id || ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条项目数据");
    return;
  }
  const rowData = normalize(pickedRow);
  const res = await getProject(id);
  const detail = normalize(dataOf(res));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  title.value = "修改项目";
  open.value = true;
}
function cancel() {
  open.value = false;
  resetForm();
}
function submitForm() {
  projectRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.value.id !== undefined) {
      await updateProject(form.value);
      ElMessage.success("修改成功");
    } else {
      await addProject(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}
function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  if (!value) {
    ElMessage.warning("请选择要删除的项目");
    return;
  }
  ElMessageBox.confirm("是否确认删除选中的项目数据？", "系统提示", { type: "warning" }).then(() => delProject(value)).then(() => {
    ElMessage.success("删除成功");
    getList();
  }).catch(() => {});
}

watch(() => props.contractNo, (value) => {
  if (visible.value && value) getList();
});
</script>

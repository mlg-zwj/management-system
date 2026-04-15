<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="工序编号" prop="operationNo">
        <el-input v-model="queryParams.operationNo" placeholder="请输入工序编号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="工序名称" prop="operationName">
        <el-input v-model="queryParams.operationName" placeholder="请输入工序名称" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="主资源编号" prop="equipmentCode">
        <el-input v-model="queryParams.equipmentCode" placeholder="请输入主资源编号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:operation:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:operation:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['system:operation:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="operationList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" fixed="left" />
      <el-table-column label="工序编号" align="center" prop="operationNo" min-width="140" :show-overflow-tooltip="true" />
      <el-table-column label="工序名称" align="center" prop="operationName" min-width="140" :show-overflow-tooltip="true" />
      <el-table-column label="工位/工作站" align="center" prop="workstation" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="主资源编号" align="center" prop="equipmentCode" min-width="140" :show-overflow-tooltip="true" />
      <el-table-column label="可外协" align="center" prop="isOutsourceable" width="90">
        <template #default="scope">
          <el-tag :type="scope.row.isOutsourceable === 1 ? 'warning' : 'info'">
            {{ scope.row.isOutsourceable === 1 ? '是' : '否' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="要求程序单" align="center" prop="requiresProgramSheet" width="110">
        <template #default="scope">
          <el-tag :type="scope.row.requiresProgramSheet === 1 ? 'danger' : 'success'">
            {{ scope.row.requiresProgramSheet === 1 ? '需要' : '不需要' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="按面模式" align="center" min-width="110">
        <template #default="scope">
          <el-tag :type="formatFaceDetailModeType(scope.row.faceDetailMode)">
            {{ formatFaceDetailMode(scope.row.faceDetailMode) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="程序单类型" align="center" prop="programSheetType" min-width="130">
        <template #default="scope">
          <span>{{ formatProgramSheetType(scope.row.programSheetType) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="校验模式" align="center" prop="programCheckMode" min-width="140">
        <template #default="scope">
          <span>{{ formatProgramCheckMode(scope.row.programCheckMode) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="工序描述" align="center" prop="description" min-width="200" :show-overflow-tooltip="true" />
      <el-table-column label="更新时间" align="center" min-width="160">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.updatedAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="100" fixed="right">
        <template #default="scope">
          <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['system:operation:edit']" />
          <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['system:operation:remove']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="handlePagination"
    />

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="operationRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工序编号" prop="operationNo">
              <el-input v-model="form.operationNo" placeholder="请输入工序编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="工序名称" prop="operationName">
              <el-input v-model="form.operationName" placeholder="请输入工序名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否可外协" prop="isOutsourceable">
              <el-select v-model="form.isOutsourceable" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="工位/工作站" prop="workstation">
              <el-input v-model="form.workstation" placeholder="请输入工位或工作站" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="主资源编号" prop="equipmentCode">
              <el-select v-model="form.equipmentCode" clearable placeholder="请选择主资源编号" style="width: 100%">
                <el-option
                  v-for="equipment in equipmentList"
                  :key="equipment.equipmentCode"
                  :label="equipment.equipmentCode"
                  :value="equipment.equipmentCode"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="要求程序单" prop="requiresProgramSheet">
              <el-select v-model="form.requiresProgramSheet" style="width: 100%" @change="handleProgramSheetRequiredChange">
                <el-option label="不需要" :value="0" />
                <el-option label="需要" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="程序单类型" prop="programSheetType">
              <el-select v-model="form.programSheetType" clearable :disabled="form.requiresProgramSheet !== 1" style="width: 100%">
                <el-option label="NC 程序单" value="nc_program" />
                <el-option label="放电程序单" value="edm_program" />
                <el-option label="线割程序单" value="wire_program" />
                <el-option label="工序单" value="operation_sheet" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="校验模式" prop="programCheckMode">
              <el-select v-model="form.programCheckMode" clearable :disabled="form.requiresProgramSheet !== 1" style="width: 100%">
                <el-option label="按需求编码校验" value="by_requirement" />
                <el-option label="按工序类型校验" value="by_operation_type" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="按面模式" prop="faceDetailMode">
              <el-select v-model="form.faceDetailMode" style="width: 100%">
                <el-option label="不拆面" value="none" />
                <el-option label="可拆面" value="optional" />
                <el-option label="必须拆面" value="required" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="质量标准" prop="qualityStd">
          <el-input v-model="form.qualityStd" type="textarea" :rows="2" placeholder="请输入质量标准" />
        </el-form-item>
        <el-form-item label="工序描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入工序描述" />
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

<script setup name="Operation">
import { onMounted, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addOperation,
  delOperation,
  getOperation,
  listOperation,
  updateOperation,
} from "@/api/system/operation";
import { listEquipment } from "@/api/system/equipment";

const queryRef = ref();
const operationRef = ref();
const PAGE_SIZE_STORAGE_KEY = "device.operation.pageSize";

const operationList = ref([]);
const equipmentList = ref([]);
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

function validateProgramSheetType(rule, value, callback) {
  if (Number(form.value.requiresProgramSheet) !== 1) {
    callback();
    return;
  }
  if (!value) {
    callback(new Error("请选择程序单类型"));
    return;
  }
  callback();
}

function validateProgramCheckMode(rule, value, callback) {
  if (Number(form.value.requiresProgramSheet) !== 1) {
    callback();
    return;
  }
  if (!value) {
    callback(new Error("请选择校验模式"));
    return;
  }
  callback();
}

const rules = {
  operationNo: [{ required: true, message: "工序编号不能为空", trigger: "blur" }],
  operationName: [{ required: true, message: "工序名称不能为空", trigger: "blur" }],
  programSheetType: [{ validator: validateProgramSheetType, trigger: "change" }],
  programCheckMode: [{ validator: validateProgramCheckMode, trigger: "change" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: getSavedPageSize(),
    operationNo: undefined,
    operationName: undefined,
    equipmentCode: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    operationNo: undefined,
    operationName: undefined,
    isOutsourceable: 0,
    workstation: undefined,
    equipmentCode: undefined,
    requiresProgramSheet: 0,
    programSheetType: undefined,
    programCheckMode: undefined,
    faceDetailMode: "none",
    supportsFaceDetail: 0,
    requiresFaceDetail: 0,
    qualityStd: undefined,
    description: undefined,
  };
}

function dataOf(res) {
  return res?.data ?? res?.result ?? res ?? {};
}

function getSavedPageSize() {
  const saved = Number(localStorage.getItem(PAGE_SIZE_STORAGE_KEY));
  return [10, 20, 30, 50].includes(saved) ? saved : 10;
}

function savePageSize(value) {
  const normalized = Number(value);
  if (![10, 20, 30, 50].includes(normalized)) {
    return;
  }
  localStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(normalized));
}

function num(value) {
  if (value === undefined || value === null || value === "") return undefined;
  const next = Number(value);
  return Number.isNaN(next) ? undefined : next;
}

function normalizeEquipment(src = {}) {
  return {
    id: src.id ?? src.name ?? src.equipmentCode ?? src.equipment_code,
    equipmentCode: src.equipmentCode ?? src.equipment_code,
    equipmentName: src.equipmentName ?? src.equipment_name,
  };
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    operationNo: src.operationNo ?? src.operation_no,
    operationName: src.operationName ?? src.operation_name,
    isOutsourceable: num(src.isOutsourceable ?? src.is_outsourceable) ?? 0,
    workstation: src.workstation,
    equipmentCode: src.equipmentCode ?? src.equipment_code,
    requiresProgramSheet: num(src.requiresProgramSheet ?? src.requires_program_sheet) ?? 0,
    supportsFaceDetail: num(src.supportsFaceDetail ?? src.supports_face_detail) ?? 0,
    requiresFaceDetail: num(src.requiresFaceDetail ?? src.requires_face_detail) ?? 0,
    programSheetType: src.programSheetType ?? src.program_sheet_type,
    programCheckMode: src.programCheckMode ?? src.program_check_mode,
    faceDetailMode: resolveFaceDetailMode(src),
    qualityStd: src.qualityStd ?? src.quality_std,
    description: src.description,
    createdAt: src.createdAt ?? src.created_at,
    updatedAt: src.updatedAt ?? src.updated_at,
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

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  if (Number.isNaN(d.getTime())) return "";
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function formatProgramSheetType(value) {
  const mapping = {
    nc_program: "NC 程序单",
    edm_program: "放电程序单",
    wire_program: "线割程序单",
    operation_sheet: "工序单",
  };
  return mapping[value] || "--";
}

function formatProgramCheckMode(value) {
  const mapping = {
    by_requirement: "按需求编码校验",
    by_operation_type: "按工序类型校验",
  };
  return mapping[value] || "--";
}

function resolveFaceDetailMode(src = {}) {
  const supportsFaceDetail = num(src.supportsFaceDetail ?? src.supports_face_detail) ?? 0;
  const requiresFaceDetail = num(src.requiresFaceDetail ?? src.requires_face_detail) ?? 0;
  if (requiresFaceDetail === 1) {
    return "required";
  }
  if (supportsFaceDetail === 1) {
    return "optional";
  }
  return "none";
}

function applyFaceDetailMode(target) {
  const mode = target.faceDetailMode || "none";
  if (mode === "required") {
    target.supportsFaceDetail = 1;
    target.requiresFaceDetail = 1;
    return;
  }
  if (mode === "optional") {
    target.supportsFaceDetail = 1;
    target.requiresFaceDetail = 0;
    return;
  }
  target.supportsFaceDetail = 0;
  target.requiresFaceDetail = 0;
}

function formatFaceDetailMode(value) {
  const mapping = {
    none: "不拆面",
    optional: "可拆面",
    required: "必须拆面",
  };
  return mapping[value] || "不拆面";
}

function formatFaceDetailModeType(value) {
  const mapping = {
    none: "info",
    optional: "warning",
    required: "danger",
  };
  return mapping[value] || "info";
}

async function getEquipmentList() {
  try {
    const res = await listEquipment({ pageNum: 1, pageSize: 1000 });
    equipmentList.value = (res?.rows ?? []).map((item) => normalizeEquipment(item));
  } catch (error) {
    console.error("获取设备列表失败:", error);
  }
}

async function getList() {
  loading.value = true;
  try {
    const res = await listOperation(queryParams.value);
    operationList.value = (res?.rows ?? []).map((item) => normalize(item));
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

function handlePagination() {
  savePageSize(queryParams.value.pageSize);
  getList();
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  operationRef.value?.resetFields();
  form.value = newForm();
}

function handleAdd() {
  resetForm();
  title.value = "新增工序";
  open.value = true;
}

async function handleUpdate(row) {
  resetForm();
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的工序数据");
    return;
  }
  const rowData = normalize(row || rows.value[0] || {});
  const detailData = normalize(dataOf(await getOperation(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detailData);
  form.value.id = detailData.id ?? rowData.id ?? id;
  title.value = "修改工序";
  open.value = true;
}

function handleProgramSheetRequiredChange(value) {
  if (Number(value) === 1) {
    form.value.programSheetType = form.value.programSheetType || "nc_program";
    form.value.programCheckMode = form.value.programCheckMode || "by_requirement";
    return;
  }
  form.value.programSheetType = undefined;
  form.value.programCheckMode = undefined;
}

function submitForm() {
  if (Number(form.value.requiresProgramSheet) !== 1) {
    form.value.programSheetType = undefined;
    form.value.programCheckMode = undefined;
  }
  applyFaceDetailMode(form.value);
  operationRef.value?.validate(async (valid) => {
    if (!valid) return;
    const requestFn = form.value.id !== undefined ? updateOperation : addOperation;
    await requestFn(form.value);
    ElMessage.success(form.value.id !== undefined ? "修改成功" : "新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label =
    row?.operationNo ||
    rows.value.map((item) => item.operationNo || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的工序数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除工序 "${label}"？`, "提示", { type: "warning" })
    .then(() => delOperation(value))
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
  getEquipmentList();
});

watch(
  () => queryParams.value.pageSize,
  (value) => {
    savePageSize(value);
  }
);
</script>

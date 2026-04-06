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
        <el-button type="warning" plain icon="Upload" @click="openImportDialog" v-hasPermi="['system:operation:add']">导入价格基准</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:operation:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="operationList" @selection-change="handleSelectionChange" style="margin-bottom: 20px; width: 100%;">
      <template #empty>
        <div style="padding: 40px 0;">
          <el-empty description="暂无数据" />
        </div>
      </template>
      <el-table-column type="selection" width="55" align="center" fixed="left" />
      <el-table-column label="工序编号" align="center" prop="operationNo" min-width="160" :show-overflow-tooltip="true" />
      <el-table-column label="工序名称" align="center" prop="operationName" min-width="120" :show-overflow-tooltip="true" />
      <el-table-column label="价格/小时" align="center" prop="pricePerHour" min-width="100" />
      <el-table-column label="工位/工作站" align="center" prop="workstation" min-width="120" />
      <el-table-column label="主资源编号" align="center" prop="equipmentCode" min-width="140" :show-overflow-tooltip="true" />
      <el-table-column label="可否外协" align="center" prop="isOutsourceable" min-width="90">
        <template #default="scope">
          <el-tag :type="scope.row.isOutsourceable === 1 ? 'warning' : 'info'">
            {{ scope.row.isOutsourceable === 1 ? "是" : "否" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="工序描述" align="center" prop="description" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="创建时间" align="center" min-width="150">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" min-width="150">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.updatedAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="100" fixed="right">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:operation:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:operation:remove']" />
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

    <el-dialog :title="title" v-model="open" width="860px" append-to-body>
      <el-form ref="operationRef" :model="form" :rules="rules" label-width="110px">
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
            <el-form-item label="价格/小时" prop="pricePerHour">
              <el-input-number v-model="form.pricePerHour" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否可外协" prop="isOutsourceable">
              <el-select v-model="form.isOutsourceable" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工位/工作站" prop="workstation">
              <el-input v-model="form.workstation" placeholder="请输入工位或工作站" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="主资源编号" prop="equipmentCode">
              <el-select v-model="form.equipmentCode" placeholder="请选择主资源编号" style="width: 100%">
                <el-option v-for="equipment in equipmentList" :key="equipment.equipmentCode" :label="equipment.equipmentCode" :value="equipment.equipmentCode" />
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
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="导入工序价格基准" v-model="importOpen" width="560px" append-to-body>
      <el-form label-width="100px">
        <el-form-item label="Excel文件">
          <el-upload
            ref="uploadRef"
            drag
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".xlsx,.xls"
            :on-change="handleFileChange"
            :on-exceed="handleFileExceed"
            :file-list="importFileList"
          >
            <div class="el-upload__text">将 Excel 文件拖到这里，或 <em>点击选择文件</em></div>
            <template #tip>
              <div class="el-upload__tip">建议按模板维护“工序编号、工序名称、价格/h”，也兼容核价基准历史表。</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleDownloadTemplate">下载模板</el-button>
          <el-button type="primary" :disabled="!importFile" :loading="importLoading" @click="submitImport">导 入</el-button>
          <el-button @click="closeImportDialog">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Operation">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addOperation,
  delOperation,
  downloadOperationImportTemplate,
  getOperation,
  importOperation,
  listOperation,
  updateOperation,
} from "@/api/system/operation";
import { listEquipment } from "@/api/system/equipment";

const queryRef = ref();
const operationRef = ref();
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
const importOpen = ref(false);
const uploadRef = ref();
const importFile = ref(null);
const importFileList = ref([]);
const importLoading = ref(false);

const queryParams = ref(newQuery());
const form = ref(newForm());

const rules = {
  operationNo: [{ required: true, message: "工序编号不能为空", trigger: "blur" }],
  operationName: [{ required: true, message: "工序名称不能为空", trigger: "blur" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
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
    pricePerHour: undefined,
    isOutsourceable: 0,
    workstation: undefined,
    equipmentCode: undefined,
    qualityStd: undefined,
    description: undefined,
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
    operationNo: src.operationNo ?? src.operation_no,
    operationName: src.operationName ?? src.operation_name,
    pricePerHour: num(src.pricePerHour ?? src.price_per_hour),
    isOutsourceable: num(src.isOutsourceable ?? src.is_outsourceable) ?? 0,
    workstation: src.workstation,
    equipmentCode: src.equipmentCode ?? src.equipment_code,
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
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function formatDate(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function formatTime(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

async function getEquipmentList() {
  try {
    const res = await listEquipment({ pageNum: 1, pageSize: 1000 });
    equipmentList.value = res?.rows ?? [];
  } catch (error) {
    console.error('获取设备列表失败:', error);
  }
}

async function getList() {
  loading.value = true;
  try {
    const res = await listOperation(queryParams.value);
    operationList.value = res?.rows ?? [];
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
  operationRef.value?.resetFields();
  form.value = newForm();
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增工序";
}

async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的工序数据");
    return;
  }
  const pickedRow = row || operationList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getOperation(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  open.value = true;
  title.value = "修改工序";
}

function submitForm() {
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
  const pickedRow =
    row ||
    operationList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.operationNo ||
    pickedRow?.operationNo ||
    rows.value.map((item) => item.operationNo || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的工序数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除工序编号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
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

function openImportDialog() {
  importOpen.value = true;
}

function closeImportDialog() {
  importOpen.value = false;
  importFile.value = null;
  importFileList.value = [];
  uploadRef.value?.clearFiles();
}

function handleFileChange(file, fileList) {
  importFile.value = file.raw || file;
  importFileList.value = fileList.slice(-1);
}

function handleFileExceed(files) {
  uploadRef.value?.clearFiles();
  const file = files[0];
  importFile.value = file;
  importFileList.value = [{ name: file.name, raw: file }];
}

function handleDownloadTemplate() {
  downloadOperationImportTemplate();
}

async function submitImport() {
  if (!importFile.value) {
    ElMessage.warning("请先选择 Excel 文件");
    return;
  }
  importLoading.value = true;
  try {
    const res = await importOperation(importFile.value);
    const result = res?.data || {};
    ElMessage.success(`导入成功：共 ${result.totalCount || 0} 条，新增 ${result.createCount || 0} 条，更新 ${result.updateCount || 0} 条`);
    closeImportDialog();
    getList();
  } catch (error) {
    ElMessage.error(error.message || "导入失败");
  } finally {
    importLoading.value = false;
  }
}

onMounted(() => {
  getList();
  getEquipmentList();
});
</script>

<style scoped>
.el-table {
  --el-table-row-height: 48px;
  border-collapse: collapse;
}

.el-table__row:hover {
  background-color: #f5f7fa !important;
}

.el-table__cell {
  padding: 10px 12px;
}
</style>

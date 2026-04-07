<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="设备编号" prop="equipmentCode">
        <el-input
          v-model="queryParams.equipmentCode"
          placeholder="请输入设备编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="设备名称" prop="equipmentName">
        <el-input
          v-model="queryParams.equipmentName"
          placeholder="请输入设备名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="类别" prop="category">
        <el-input
          v-model="queryParams.category"
          placeholder="请输入类别"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
          <el-option label="正常" :value="1" />
          <el-option label="维护中" :value="2" />
          <el-option label="停用" :value="3" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar-row mb8">
      <div class="toolbar-left">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:equipment:add']">新增</el-button>
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:equipment:edit']">修改</el-button>
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:equipment:remove']">删除</el-button>
      </div>
      <div class="toolbar-right">
        <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
        <el-button
          v-if="!resourceBacked"
          type="success"
          icon="Upload"
          @click="openImportDialog"
          v-hasPermi="['system:equipment:add']"
        >
          导入
        </el-button>
        <el-dropdown @command="handleExportCommand" v-hasPermi="['system:equipment:list']">
          <el-button type="warning" icon="Download">
            导出
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="page">导出当前页</el-dropdown-item>
              <el-dropdown-item command="selected" :disabled="multiple">导出选中</el-dropdown-item>
              <el-dropdown-item command="all">导出全部</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <el-table v-loading="loading" :data="equipmentList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="序号" align="center" type="index" width="60" />
      <el-table-column label="设备编号" align="center" prop="equipmentCode" width="140" />
      <el-table-column label="类别" align="center" prop="category" width="120" />
      <el-table-column label="设备名称" align="center" prop="equipmentName" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="产能" align="center" prop="productionCapacity" width="100" />
      <el-table-column label="品牌" align="center" prop="brand" width="100" />
      <el-table-column label="系统软件" align="center" prop="systemSoftware" width="120" />
      <el-table-column label="机台行程" align="center" prop="travelRange" width="120" />
      <el-table-column label="设备型号" align="center" prop="model" width="120" />
      <el-table-column label="使用部门" align="center" prop="department" width="120" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 1" type="success">正常</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">维护中</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="danger">停用</el-tag>
          <el-tag v-else>-</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="启用年月" align="center" prop="commissionYearMonth" width="120" />
      <el-table-column label="加工精度" align="center" prop="machiningAccuracy" width="120" />
      <el-table-column label="可加工范围" align="center" prop="machiningRange" width="150" />
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="200">
        <template #default="scope">
          <el-tooltip content="工序管理" placement="top">
            <el-button
              v-if="!resourceBacked"
              link
              type="primary"
              icon="Operation"
              @click.stop="handleManageOperations(scope.row)"
              v-hasPermi="['system:equipment:edit']"
            />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:equipment:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:equipment:remove']" />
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

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="equipmentRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="设备编号" prop="equipmentCode">
              <el-input v-model="form.equipmentCode" placeholder="请输入设备编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="类别" prop="category">
              <el-input v-model="form.category" placeholder="请输入类别" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="设备名称" prop="equipmentName">
              <el-input v-model="form.equipmentName" placeholder="请输入设备名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="产能" prop="productionCapacity">
              <el-input v-model="form.productionCapacity" placeholder="请输入产能" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="品牌" prop="brand">
              <el-input v-model="form.brand" placeholder="请输入品牌" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="系统软件" prop="systemSoftware">
              <el-input v-model="form.systemSoftware" placeholder="请输入系统软件" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="机台行程" prop="travelRange">
              <el-input v-model="form.travelRange" placeholder="请输入机台行程" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设备型号" prop="model">
              <el-input v-model="form.model" placeholder="请输入设备型号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="使用部门" prop="department">
              <el-input v-model="form.department" placeholder="请输入使用部门" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="正常" :value="1" />
                <el-option label="维护中" :value="2" />
                <el-option label="停用" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="启用年月" prop="commissionYearMonth">
              <el-input v-model="form.commissionYearMonth" placeholder="如：2024-01" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="加工精度" prop="machiningAccuracy">
              <el-input v-model="form.machiningAccuracy" placeholder="请输入加工精度" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="可加工范围" prop="machiningRange">
          <el-input v-model="form.machiningRange" type="textarea" :rows="2" placeholder="请输入可加工范围" />
        </el-form-item>
        <el-form-item label="可加工工序" prop="supportedProcessTypes">
          <div class="process-selector">
            <div v-if="form.supportedProcessTypes.length" class="process-tag-list">
              <el-tag
                v-for="processType in form.supportedProcessTypes"
                :key="processType"
                closable
                class="process-tag"
                @close="handleRemoveSupportedProcess(processType)"
              >
                {{ getProcessLabel(processType) }}
              </el-tag>
            </div>
            <div v-else class="process-empty">暂未关联工序</div>
            <el-select
              v-model="selectedProcessToAdd"
              filterable
              clearable
              placeholder="请选择可加工工序"
              style="width: 100%"
              no-data-text="无可添加的工序"
              @change="handleAddSupportedProcess"
            >
              <el-option
                v-for="item in availableProcessOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </el-select>
          </div>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="导入主资源" v-model="importOpen" width="500px" append-to-body>
      <el-form label-width="100px">
        <el-form-item label="选择文件">
          <el-upload
            ref="uploadRef"
            :limit="1"
            :auto-upload="false"
            accept=".xlsx,.xls"
            :on-change="handleFileChange"
            :on-exceed="handleFileExceed"
          >
            <el-button type="primary">选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">只能上传 .xlsx/.xls 文件</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="info" @click="handleDownloadTemplate">下载模板</el-button>
          <el-button type="primary" :disabled="!importFile" @click="submitImport">确 定</el-button>
          <el-button @click="importOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="工序管理" v-model="opOpen" width="900px" append-to-body>
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" @click="handleAddOperation">添加工序</el-button>
        </el-col>
      </el-row>
      <el-table :data="equipmentOpList">
        <el-table-column label="工序名称" prop="operationName" width="150" />
        <el-table-column label="加工时间(分)" prop="processingTime" width="140">
          <template #default="scope">
            <el-input-number v-model="scope.row.processingTime" :min="0" controls-position="right" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="调机时间(分)" prop="setupTime" width="140">
          <template #default="scope">
            <el-input-number v-model="scope.row.setupTime" :min="0" controls-position="right" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="效率" prop="efficiency" width="120">
          <template #default="scope">
            <el-input-number v-model="scope.row.efficiency" :precision="2" :step="0.1" :min="0" controls-position="right" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="备注" prop="notes">
          <template #default="scope">
            <el-input v-model="scope.row.notes" placeholder="请输入备注" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="80">
          <template #default="scope">
            <el-button link type="danger" icon="Delete" @click="handleRemoveOperation(scope.$index)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="saveEquipmentOperations">保 存</el-button>
          <el-button @click="opOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="选择工序" v-model="selectOpOpen" width="600px" append-to-body>
      <el-table :data="allOperations" @row-click="confirmSelectOperation" highlight-current-row>
        <el-table-column label="工序编号" prop="operationNo" />
        <el-table-column label="工序名称" prop="operationName" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="Equipment">
import { computed, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { ArrowDown } from "@element-plus/icons-vue";
import {
  addEquipment,
  delEquipment,
  getEquipment,
  listEquipment,
  updateEquipment,
  getEquipmentOperations,
  updateEquipmentOperations,
  importEquipment,
  exportEquipment,
} from "@/api/system/equipment";
import { listOperation } from "@/api/system/operation";
import { listSkill } from "@/api/master/skill";

const resourceBacked = true;
const queryRef = ref();
const equipmentRef = ref();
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

const opOpen = ref(false);
const selectOpOpen = ref(false);
const equipmentOpList = ref([]);
const allOperations = ref([]);
const currentEquipmentId = ref(null);

const importOpen = ref(false);
const uploadRef = ref();
const importFile = ref(null);
const processOptions = ref([]);
const selectedProcessToAdd = ref(undefined);

const queryParams = ref(newQuery());
const form = ref(newForm());

const availableProcessOptions = computed(() => {
  const selected = new Set(form.value.supportedProcessTypes || []);
  return processOptions.value.filter((item) => !selected.has(item.value));
});

const rules = {
  equipmentCode: [{ required: true, message: "设备编号不能为空", trigger: "blur" }],
  equipmentName: [{ required: true, message: "设备名称不能为空", trigger: "blur" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    equipmentCode: undefined,
    equipmentName: undefined,
    category: undefined,
    status: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    equipmentCode: undefined,
    category: undefined,
    equipmentName: undefined,
    productionCapacity: undefined,
    brand: undefined,
    systemSoftware: undefined,
    travelRange: undefined,
    model: undefined,
    department: undefined,
    status: 1,
    commissionYearMonth: undefined,
    machiningAccuracy: undefined,
    machiningRange: undefined,
    supportedProcessTypes: [],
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

function normalizeId(value) {
  if (value === undefined || value === null || value === "") return undefined;
  return String(value);
}

function normalize(src = {}) {
  return {
    id: normalizeId(src.id ?? src.name ?? src.equipmentCode ?? src.equipment_code),
    equipmentCode: src.equipmentCode ?? src.equipment_code,
    category: src.category,
    equipmentName: src.equipmentName ?? src.equipment_name,
    productionCapacity: src.productionCapacity ?? src.production_capacity,
    brand: src.brand,
    systemSoftware: src.systemSoftware ?? src.system_software,
    travelRange: src.travelRange ?? src.travel_range,
    model: src.model,
    department: src.department,
    status: num(src.status) ?? 1,
    commissionYearMonth: src.commissionYearMonth ?? src.commission_year_month,
    machiningAccuracy: src.machiningAccuracy ?? src.machining_accuracy,
    machiningRange: src.machiningRange ?? src.machining_range,
    supportedProcessTypes: normalizeProcessTypes(src.supportedProcessTypes ?? src.supported_process_types),
    remark: src.remark,
  };
}

function normalizeProcessTypes(value) {
  if (Array.isArray(value)) {
    return [...new Set(
      value
        .map((item) => {
          if (item && typeof item === "object") {
            return item.value ?? item.operationNo ?? item.operation_no ?? item.name ?? item.label;
          }
          return item;
        })
        .map((item) => String(item ?? "").trim())
        .filter(Boolean)
    )];
  }
  if (typeof value === "string") {
    return [...new Set(
      value
        .split(/[,\uff0c\u3001]/)
        .map((item) => item.trim())
        .filter(Boolean)
    )];
  }
  return [];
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
    const res = await listEquipment(queryParams.value);
    equipmentList.value = (res?.rows ?? []).map((item) => normalize(item));
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

async function loadProcessOptions() {
  const res = await listSkill({ pageNum: 1, pageSize: 1000 });
  const seen = new Set();
  processOptions.value = (res?.rows ?? [])
    .map((item) => {
      const value = item.name ?? item.skillName ?? item.skill_name;
      const label = item.name ?? item.skillName ?? item.skill_name ?? value;
      return {
        value: String(value ?? "").trim(),
        label: String(label ?? "").trim(),
      };
    })
    .filter((item) => {
      if (!item.value || seen.has(item.value)) {
        return false;
      }
      seen.add(item.value);
      return true;
    });
}

function getProcessLabel(processType) {
  return processOptions.value.find((item) => item.value === processType)?.label || processType;
}

function handleAddSupportedProcess(value) {
  if (!value) return;
  if (!Array.isArray(form.value.supportedProcessTypes)) {
    form.value.supportedProcessTypes = [];
  }
  if (form.value.supportedProcessTypes.includes(value)) {
    selectedProcessToAdd.value = undefined;
    ElMessage.warning("该工序已关联");
    return;
  }
  form.value.supportedProcessTypes = [...form.value.supportedProcessTypes, value];
  selectedProcessToAdd.value = undefined;
}

function handleRemoveSupportedProcess(value) {
  form.value.supportedProcessTypes = (form.value.supportedProcessTypes || []).filter((item) => item !== value);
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
  equipmentRef.value?.resetFields();
  form.value = newForm();
  selectedProcessToAdd.value = undefined;
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增主资源";
}

async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的主资源数据");
    return;
  }
  const pickedRow = row || equipmentList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getEquipment(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  open.value = true;
  title.value = "修改主资源";
}

function submitForm() {
  equipmentRef.value?.validate(async (valid) => {
    if (!valid) return;
    const requestFn = form.value.id !== undefined ? updateEquipment : addEquipment;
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
    equipmentList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.equipmentCode ||
    pickedRow?.equipmentCode ||
    rows.value.map((item) => item.equipmentCode || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的主资源数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除设备编号为“${label}”的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delEquipment(value))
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

async function handleManageOperations(row) {
  if (resourceBacked) {
    ElMessage.warning("resource 表模式下暂未接入旧版工序关联");
    return;
  }
  currentEquipmentId.value = row.id;
  const res = await getEquipmentOperations(row.id);
  equipmentOpList.value = res?.data ?? [];
  opOpen.value = true;
}

async function handleAddOperation() {
  const res = await listOperation({ pageNum: 1, pageSize: 100 });
  allOperations.value = res?.rows ?? [];
  selectOpOpen.value = true;
}

function confirmSelectOperation(row) {
  const exists = equipmentOpList.value.some((item) => item.operationId === row.id);
  if (exists) {
    ElMessage.warning("该工序已存在");
    return;
  }
  equipmentOpList.value.push({
    equipmentId: currentEquipmentId.value,
    operationId: row.id,
    operationName: row.operationName,
    processingTime: 0,
    setupTime: 0,
    efficiency: 1.0,
    isSupported: 1,
    notes: "",
  });
  selectOpOpen.value = false;
}

function handleRemoveOperation(index) {
  equipmentOpList.value.splice(index, 1);
}

async function saveEquipmentOperations() {
  await updateEquipmentOperations(currentEquipmentId.value, equipmentOpList.value);
  ElMessage.success("保存成功");
  opOpen.value = false;
}

function openImportDialog() {
  importOpen.value = true;
}

function handleFileChange(file) {
  importFile.value = file.raw;
}

function handleFileExceed() {
  ElMessage.warning("只能上传一个文件");
}

async function submitImport() {
  try {
    await importEquipment(importFile.value);
    ElMessage.success("导入成功");
    importOpen.value = false;
    importFile.value = null;
    uploadRef.value?.clearFiles();
    getList();
  } catch (error) {
    ElMessage.error(error.message || "导入失败");
  }
}

function handleDownloadTemplate() {
  const headers = [
    "设备编号",
    "类别",
    "设备名称",
    "产能",
    "品牌",
    "系统软件",
    "机台行程",
    "设备型号",
    "使用部门",
    "状态",
    "启用年月",
    "加工精度",
    "可加工范围",
    "备注",
  ];
  const sampleData = [
    ["E001", "数控车床", "CNC-01", "100件/天", "Fanuc", "G代码", "X:1000 Y:500", "Series 16i", "生产部", "正常", "2020-01", "±0.01mm", "φ200×500mm", "测试数据"],
  ];
  const blob = new Blob(
    [headers.join(",") + "\n" + sampleData.map((row) => row.join(",")).join("\n")],
    { type: "text/csv;charset=utf-8;" }
  );
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.setAttribute("href", url);
  link.setAttribute("download", "设备导入模板.csv");
  link.style.visibility = "hidden";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

async function handleExportCommand(command) {
  if (command === "selected" && !ids.value.length) {
    ElMessage.warning("请先勾选需要导出的主资源数据");
    return;
  }
  const params = { ...queryParams.value, exportScope: command };
  if (command === "selected") {
    params.ids = ids.value.join(",");
  }
  await exportEquipment(params, exportFilename(command));
}

function exportFilename(command) {
  const prefix = "主资源数据";
  const suffix = new Date().toLocaleDateString("zh-CN").replace(/\//g, "-");
  const scopeMap = { page: "当前页", selected: "选中", all: "全部" };
  const scope = scopeMap[command] || "全部";
  return `${prefix}_${scope}_${suffix}.xlsx`;
}

onMounted(async () => {
  await Promise.all([getList(), loadProcessOptions()]);
});
</script>

<style scoped>
.toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.process-selector {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.process-tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-height: 32px;
}

.process-tag {
  max-width: 100%;
}

.process-empty {
  min-height: 32px;
  line-height: 32px;
  color: var(--el-text-color-placeholder);
}
</style>

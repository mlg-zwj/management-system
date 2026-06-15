<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" label-width="80px">
      <el-form-item label="模具编号" prop="moldNo">
        <el-input
          v-model="queryParams.moldNo"
          placeholder="请输入模具编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="零件编号" prop="partNo">
        <el-input
          v-model="queryParams.partNo"
          placeholder="请输入零件编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="零件名称" prop="partName">
        <el-input
          v-model="queryParams.partName"
          placeholder="请输入零件名称"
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:part:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:part:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Upload" @click="handleOpenImport" v-hasPermi="['system:part:add']">JSON导入</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:part:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Promotion" @click="handleLaunchRepair()" v-hasPermi="['system:repair:add']">发起整修</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Position" @click="handleLaunchDesignChange()" v-hasPermi="['system:designChange:add']">发起设变</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Position" :disabled="multiple" @click="handleBatchLaunchPartOutsource" v-hasPermi="['system:part:edit']">发送委外</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Download" @click="handleOpenExport" v-hasPermi="['system:part:list']">按模具导出</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table class="part-table" v-loading="loading" :data="partList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="120" class-name="mold-no-column" />
      <el-table-column label="零件编号" align="center" prop="partNo" min-width="120" class-name="part-no-column" />
      <el-table-column label="零件名称" align="center" prop="partName" min-width="120" class-name="part-name-column" :show-overflow-tooltip="true" />
      <el-table-column label="材质" align="center" prop="material" width="100" class-name="material-column" />
      <el-table-column label="长宽高" align="center" prop="dimension" min-width="220" :show-overflow-tooltip="true" />
      <el-table-column label="重量" align="center" prop="weight" width="100" />
      <el-table-column label="数量" align="center" prop="quantity" width="80" />
      <el-table-column label="硬度" align="center" prop="hardness" width="150" />
      <el-table-column label="状态" align="center" width="100">
        <template #default="scope">
          <el-tag :type="getPartStatusTagType(scope.row)">{{ getPartStatusLabel(scope.row) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['system:part:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:part:edit']" />
          </el-tooltip>
          <el-tooltip content="零件委外" placement="top">
            <el-button link type="success" icon="Position" @click.stop="handleLaunchPartOutsource(scope.row)" v-hasPermi="['system:part:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:part:remove']" />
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

    <el-dialog :title="title" v-model="open" width="820px" append-to-body>
      <el-form ref="partRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-select
                v-model="form.moldId"
                placeholder="请选择模具"
                style="width: 100%"
                filterable
                clearable
                @change="handleMoldChange"
              >
                <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具编号">
              <el-input :model-value="selectedMoldNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="form.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="form.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺路线" prop="processId">
              <el-select
                v-model="form.processId"
                placeholder="请选择工艺路线"
                style="width: 100%"
                filterable
                clearable
                @change="handleProcessChange"
              >
                <el-option
                  v-for="item in processOptions"
                  :key="item.id"
                  :label="item.processName"
                  :value="String(item.id)"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择零件状态" style="width: 100%">
                <el-option label="待加工" value="pending" />
                <el-option label="加工中" value="machining" />
                <el-option label="缺NC程序" value="missing_program" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="材质" prop="material">
              <el-input v-model="form.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="form.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="尺寸规格" prop="dimension">
              <el-input v-model="form.dimension" placeholder="请输入尺寸规格" />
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
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="form.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="form.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="硬度要求" prop="hardness">
              <el-input v-model="form.hardness" placeholder="请输入硬度要求" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="表面处理" prop="surfaceTreatment">
              <el-input v-model="form.surfaceTreatment" placeholder="请输入表面处理" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="长(mm)" prop="length">
              <el-input-number v-model="form.length" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="宽(mm)" prop="width">
              <el-input-number v-model="form.width" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="高(mm)" prop="height">
              <el-input-number v-model="form.height" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="导入零件 JSON" v-model="importOpen" width="620px" append-to-body>
      <el-form ref="importRef" :model="importForm" :rules="importRules" label-width="100px">
        <el-form-item label="JSON文件" prop="file">
          <el-upload
            ref="partUploadRef"
            drag
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".json,application/json"
            :on-change="handleImportFileChange"
            :on-exceed="handleImportFileExceed"
            :file-list="importFileList"
          >
            <div class="el-upload__text">将 JSON 文件拖到这里，或 <em>点击选择文件</em></div>
            <template #tip>
              <div class="el-upload__tip">仅支持 `.json` 文件。文件名需满足“零件编号-模具编号.json”，并且 JSON 中必须包含 `meta_data.processing`。</div>
            </template>
          </el-upload>
          <div v-if="importFileName" class="import-tip">当前文件：{{ importFileName }}</div>
        </el-form-item>
        <el-alert
          title="导入时会自动解析文件名中的零件编号和模具编号，并根据 processing 自动创建或复用工艺路线及工序。"
          type="info"
          :closable="false"
          show-icon
        />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="importLoading" @click="submitImport">上传并导入</el-button>
          <el-button @click="cancelImport">取 消</el-button>
        </div>
      </template>
    </el-dialog>
    <el-dialog title="按模具导出零件" v-model="exportOpen" width="520px" append-to-body>
      <el-form ref="exportRef" :model="exportForm" :rules="exportRules" label-width="100px">
        <el-form-item label="模具编号" prop="moldId">
          <el-select v-model="exportForm.moldId" placeholder="请选择模具" style="width: 100%" filterable clearable>
            <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="exportLoading" @click="submitExport">导出</el-button>
          <el-button @click="cancelExport">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Part">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { addPart, batchLaunchPartOutsource, delPart, exportPartByMold, getPart, importPartJson, launchPartOutsource, listPart, updatePart } from "@/api/system/part";
import { getMold, listMold } from "@/api/system/mold";
import { listProcess } from "@/api/system/process";
import { loadViewState, saveViewState } from "@/utils/viewStateCache";

const VIEW_CACHE_KEY = "system:part:index";
const VIEW_CACHE_TTL = 2 * 60 * 1000;

const queryRef = ref();
const partRef = ref();
const importRef = ref();
const exportRef = ref();
const partUploadRef = ref();
const partList = ref([]);
const moldOptions = ref([]);
const processOptions = ref([]);
const open = ref(false);
const importOpen = ref(false);
const exportOpen = ref(false);
const loading = ref(false);
const importLoading = ref(false);
const exportLoading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const route = useRoute();
const router = useRouter();

const queryParams = ref(newQuery());
const form = ref(newForm());
const importForm = ref(newImportForm());
const exportForm = ref(newExportForm());
const importRawFile = ref(null);
const importFileName = ref("");
const importFileList = ref([]);
const PART_STATUS_META = {
  pending: { label: "待加工", tagType: "info" },
  machining: { label: "加工中", tagType: "warning" },
  outsourcing: { label: "委外中", tagType: "success" },
  missing_program: { label: "缺NC程序", tagType: "danger" },
  completed: { label: "已完成", tagType: "success" },
};

const rules = {
  moldId: [{ required: true, message: "请选择关联模具", trigger: "change" }],
  partNo: [{ required: true, message: "零件编号不能为空", trigger: "blur" }],
  partName: [{ required: true, message: "零件名称不能为空", trigger: "blur" }],
};

const importRules = {};
const exportRules = {
  moldId: [{ required: true, message: "请选择模具编号", trigger: "change" }],
};

const selectedMoldNo = computed(() => {
  const selectedMold = moldOptions.value.find((item) => String(item.id) === String(form.value.moldId));
  return selectedMold?.moldNo ?? selectedMold?.mold_no ?? form.value.moldNo ?? "";
});

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    category: undefined,
  };
}

function newForm() {
  return {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    processId: undefined,
    processName: undefined,
    category: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    hardness: undefined,
    surfaceTreatment: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: 1,
    status: 'pending',
  };
}

function newImportForm() {
  return {};
}

function newExportForm() {
  return {
    moldId: undefined,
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
    moldId: num(src.moldId ?? src.mold_id),
    moldNo: src.moldNo ?? src.mold_no,
    partNo: src.partNo ?? src.part_no,
    partName: src.partName ?? src.part_name,
    processId: src.processId ?? src.process_id,
    processName: src.processName ?? src.process_name,
    category: src.category,
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    hardness: src.hardness,
    surfaceTreatment: src.surfaceTreatment ?? src.surface_treatment,
    length: num(src.length),
    width: num(src.width),
    height: num(src.height),
    quantity: num(src.quantity) ?? 1,
    status: src.status ?? 'pending',
  };
}

function getPartDisplayStatus(row = {}) {
  return row.status || "pending";
}

function getPartStatusLabel(row = {}) {
  const status = getPartDisplayStatus(row);
  return PART_STATUS_META[status]?.label || status || "-";
}

function getPartStatusTagType(row = {}) {
  const status = getPartDisplayStatus(row);
  return PART_STATUS_META[status]?.tagType || "info";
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

function moldOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no;
  const moldNo = item?.moldNo ?? item?.mold_no;
  const moldName = item?.moldName ?? item?.mold_name;
  return [projectNo, moldNo, moldName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

async function loadMoldOptions() {
  const res = await listMold({ pageNum: 1, pageSize: 1000 });
  moldOptions.value = res?.rows ?? [];
}

async function loadProcessOptions() {
  const res = await listProcess({ pageNum: 1, pageSize: 1000 });
  processOptions.value = res?.rows ?? [];
}

function handleProcessChange(value) {
  const selectedProcess = processOptions.value.find(item => String(item.id) === String(value));
  if (selectedProcess) {
    form.value.processId = String(selectedProcess.id);
    form.value.processName = selectedProcess.processName;
  } else {
    form.value.processId = undefined;
    form.value.processName = undefined;
  }
}

function restoreViewState() {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL });
  if (!cached) {
    return false;
  }
  queryParams.value = {
    ...newQuery(),
    ...(cached.queryParams || {}),
  };
  partList.value = Array.isArray(cached.partList) ? cached.partList : [];
  total.value = Number(cached.total ?? 0);
  return true;
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    queryParams: { ...queryParams.value },
    partList: partList.value,
    total: total.value,
  });
}

async function getList() {
  loading.value = true;
  try {
    const res = await listPart(queryParams.value);
    partList.value = (res?.rows ?? []).map((item) => normalize(item));
    total.value = res?.total ?? 0;
    persistViewState();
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

function getSelectedPart(row) {
  return row || rows.value[0] || partList.value.find((item) => String(item.id) === String(ids.value[0]));
}

function resetForm() {
  partRef.value?.resetFields();
  form.value = newForm();
}

function resetImportForm() {
  importRef.value?.resetFields();
  importForm.value = newImportForm();
  importRawFile.value = null;
  importFileName.value = "";
  importFileList.value = [];
  partUploadRef.value?.clearFiles();
}

function resetExportForm() {
  exportRef.value?.resetFields();
  exportForm.value = newExportForm();
}

async function handleAdd() {
  resetForm();
  await loadMoldOptions();
  await loadProcessOptions();
  title.value = "新增零件";
  open.value = true;
}

async function handleOpenImport() {
  resetImportForm();
  importOpen.value = true;
}

async function handleOpenExport() {
  resetExportForm();
  await loadMoldOptions();
  exportOpen.value = true;
}

function handleMoldChange(value) {
  form.value.moldId = num(value);
}

async function handleLaunchRepair(row) {
  const selectedPart = getSelectedPart(row);
  if (!selectedPart?.id) {
    ElMessage.warning("请选择一条零件数据");
    return;
  }
  if (!selectedPart?.moldId && !selectedPart?.mold_id) {
    ElMessage.warning("当前零件未关联模具，无法发起整修");
    return;
  }
  const moldId = num(selectedPart.moldId ?? selectedPart.mold_id);
  const moldDetail = dataOf(await getMold(moldId));
  const projectId = num(moldDetail.projectId ?? moldDetail.project_id);
  if (!projectId) {
    ElMessage.warning("当前零件关联的模具未绑定项目，无法发起整修");
    return;
  }
  await router.push({
    path: "/abnormal/repair",
    query: {
      create: "1",
      t: Date.now(),
      targetLevel: "3",
      projectId: String(projectId),
      moldId: String(moldId),
      partId: String(selectedPart.id),
      abnormalStage: "1",
      abnormalDesc: "由零件管理页面发起的整修单",
      priority: "1",
      repairLevel: "1",
    },
  });
}

function handleLaunchDesignChange(row) {
  const selectedPart = getSelectedPart(row);
  if (!selectedPart?.id) {
    ElMessage.warning("请选择一条零件数据");
    return;
  }
  router.push({
    path: "/designChange/apply",
    query: {
      partId: selectedPart.id,
      partNo: selectedPart.partNo,
      partName: selectedPart.partName,
      moldId: selectedPart.moldId,
      changeType: 1,
    },
  });
}

async function handleLaunchPartOutsource(row) {
  const selectedPart = getSelectedPart(row);
  if (!selectedPart?.id) {
    ElMessage.warning("请选择一条零件数据");
    return;
  }
  const moldNo = selectedPart.moldNo || selectedPart.mold_no || "";
  const partNo = selectedPart.partNo || selectedPart.part_no || selectedPart.id;
  await ElMessageBox.confirm(
    `确认按零件「${partNo}」发起零件委外？`,
    "发起零件委外",
    {
      confirmButtonText: "确认",
      cancelButtonText: "取消",
      type: "warning",
    }
  );
  const res = await launchPartOutsource(selectedPart.id);
  const data = dataOf(res);
  ElMessage.success(data.created === false ? "已存在零件委外项目" : "已发起零件委外");
  await router.push({
    path: "/entrust/project",
    query: {
      outsource_type: "part",
      mold_no: moldNo,
      t: Date.now(),
    },
  });
}

async function handleBatchLaunchPartOutsource() {
  const selectedRows = rows.value || [];
  const selectedIds = selectedRows.map((item) => item.id).filter(Boolean);
  if (!selectedIds.length) {
    ElMessage.warning("请先勾选需要发送委外的零件");
    return;
  }
  const previewParts = selectedRows
    .slice(0, 5)
    .map((item) => item.partNo || item.part_no || item.id)
    .join("、");
  const moreText = selectedRows.length > 5 ? `等 ${selectedRows.length} 个零件` : `${selectedRows.length} 个零件`;
  await ElMessageBox.confirm(
    `确认将已勾选的 ${moreText} 发送委外？${previewParts ? `\n${previewParts}` : ""}`,
    "发送委外",
    {
      confirmButtonText: "确认",
      cancelButtonText: "取消",
      type: "warning",
    }
  );
  const res = await batchLaunchPartOutsource({ partIds: selectedIds });
  const data = dataOf(res);
  const successCount = Number(data.successCount || 0);
  const createdCount = Number(data.createdCount || 0);
  const existingCount = Number(data.existingCount || 0);
  const failedCount = Number(data.failedCount || 0);
  if (failedCount > 0) {
    ElMessage.warning(`发送委外完成：成功 ${successCount} 条（新建 ${createdCount}，已存在 ${existingCount}），失败 ${failedCount} 条`);
  } else {
    ElMessage.success(`发送委外成功：新建 ${createdCount} 条，已存在 ${existingCount} 条`);
  }
  if (successCount > 0) {
    await router.push({
      path: "/entrust/project",
      query: {
        outsource_type: "part",
        t: Date.now(),
      },
    });
  } else {
    getList();
  }
}

async function handleUpdate(row) {
  resetForm();
  await loadMoldOptions();
  await loadProcessOptions();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的零件数据");
    return;
  }
  const pickedRow = row || partList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getPart(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  title.value = "修改零件";
  open.value = true;
}

function submitForm() {
  partRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.value.id !== undefined) {
      await updatePart(form.value);
      ElMessage.success("修改成功");
    } else {
      await addPart(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const pickedRow =
    row ||
    partList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.partNo ||
    pickedRow?.partNo ||
    rows.value.map((item) => item.partNo || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的零件数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除零件编号为“${label}”的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delPart(value))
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

function cancelImport() {
  importOpen.value = false;
  resetImportForm();
}

function cancelExport() {
  exportOpen.value = false;
  resetExportForm();
}

function handleDetail(row) {
  router.push({ path: '/system/part-detail/index/' + row.id });
}

function exportFilename(mold) {
  const moldNo = mold?.moldNo ?? mold?.mold_no ?? "mold";
  return `零件清单_${moldNo}_${Date.now()}.xlsx`;
}

function submitExport() {
  exportRef.value?.validate(async (valid) => {
    if (!valid) return;
    const selectedMold = moldOptions.value.find((item) => String(item.id) === String(exportForm.value.moldId));
    if (!selectedMold) {
      ElMessage.warning("请选择模具编号");
      return;
    }
    exportLoading.value = true;
    try {
      await exportPartByMold({ moldId: exportForm.value.moldId }, exportFilename(selectedMold));
      exportOpen.value = false;
      resetExportForm();
    } finally {
      exportLoading.value = false;
    }
  });
}

function handleImportFileChange(uploadFile, uploadFiles) {
  if (!isJsonFile(uploadFile)) {
    ElMessage.warning("仅支持 JSON 文件");
    importRawFile.value = null;
    importFileName.value = "";
    importFileList.value = [];
    partUploadRef.value?.clearFiles();
    return;
  }
  importRawFile.value = uploadFile.raw || uploadFile;
  importFileName.value = uploadFile.name;
  importFileList.value = uploadFiles.slice(-1);
}

function handleImportFileExceed(files) {
  partUploadRef.value?.clearFiles();
  const file = files[0];
  if (!isJsonFile(file)) {
    ElMessage.warning("仅支持 JSON 文件");
    importRawFile.value = null;
    importFileName.value = "";
    importFileList.value = [];
    return;
  }
  importRawFile.value = file;
  importFileName.value = file.name;
  importFileList.value = [{ name: file.name, raw: file }];
}

function isJsonFile(file) {
  const fileName = file?.name || "";
  return fileName.toLowerCase().endsWith(".json");
}

function submitImport() {
  importRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (!importRawFile.value) {
      ElMessage.warning("请先选择 JSON 文件");
      return;
    }
    importLoading.value = true;
    try {
      const res = await importPartJson(importRawFile.value);
      const result = res?.data || {};
      const actionLabel = result.action === "updated" ? "更新" : "新增";
      const operationText =
        Array.isArray(result.createdOperations) && result.createdOperations.length
          ? `；新增工序：${result.createdOperations.join("、")}`
          : "";
      ElMessage.success(`导入成功：已${actionLabel}零件 ${result.partNo || "-"}，模具 ${result.moldNo || "-"}${operationText}`);
      importOpen.value = false;
      resetImportForm();
      getList();
    } catch (error) {
      ElMessage.error(`导入失败：${error.message || "未知错误"}`);
    } finally {
      importLoading.value = false;
    }
  });
}

onMounted(async () => {
  restoreViewState();
  await getList();
  const editId = route.query.editId ? String(route.query.editId) : undefined;
  if (editId) {
    await handleUpdate({ id: editId });
  }
});
</script>

<style scoped>
.part-table :deep(.cell) {
  padding-left: 8px;
  padding-right: 8px;
}

.part-no-column :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
}

.mold-no-column :deep(.cell),
.part-no-column :deep(.cell),
.part-name-column :deep(.cell) {
  padding-left: 6px;
  padding-right: 6px;
}

.material-column :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
  overflow: hidden;
  text-overflow: ellipsis;
}

.status-tag-group {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  flex-wrap: wrap;
  justify-content: center;
}
</style>

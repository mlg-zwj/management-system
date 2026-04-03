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
      <el-form-item label="类别" prop="category">
        <el-input
          v-model="queryParams.category"
          placeholder="请输入类别"
          clearable
          style="width: 160px"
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
        <el-button type="warning" plain icon="Upload" @click="handleOpenImport" v-hasPermi="['system:part:add']">Excel导入</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:part:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Promotion" @click="handleLaunchRepair()" v-hasPermi="['system:repair:add']">发起整修</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="partList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="150" />
      <el-table-column label="零件编号" align="center" prop="partNo" width="150" />
      <el-table-column label="零件名称" align="center" prop="partName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="类别" align="center" prop="category" width="110" />
      <el-table-column label="材质" align="center" prop="material" width="110" />
      <el-table-column label="图号" align="center" prop="drawingNo" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="数量" align="center" prop="quantity" width="70" />
      <el-table-column label="硬度" align="center" prop="hardness" width="90" />
      <el-table-column label="状态" align="center" width="100">
        <template #default="scope">
          <el-tag v-if="!scope.row.status" type="info">待加工</el-tag>
          <el-tag v-else-if="scope.row.status === 'pending'" type="info">待加工</el-tag>
          <el-tag v-else-if="scope.row.status === 'machining'" type="warning">加工中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
          <el-tag v-else type="info">{{ scope.row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="当前异常状态" align="center" min-width="130">
        <template #default="scope">
          <el-tag
            :type="partAbnormalStatusTag(scope.row)"
            effect="plain"
            class="clickable-tag"
            @click.stop="handleOpenPartRepairSummary(scope.row, 'active')"
          >
            {{ partAbnormalStatusText(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="当前整修状态" align="center" min-width="150">
        <template #default="scope">
          <el-tag
            :type="partRepairStatusTag(scope.row)"
            effect="plain"
            class="clickable-tag"
            @click.stop="handleOpenPartRepairSummary(scope.row, 'pending')"
          >
            {{ partRepairStatusText(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="300" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['system:part:query']"></el-button>
          </el-tooltip>
          <el-button link type="success" @click.stop="handleViewBom(scope.row)">BOM</el-button>
          <el-button link type="warning" @click.stop="handleViewRepairList(scope.row)">整修单</el-button>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:part:edit']" />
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
            <el-form-item label="类别" prop="category">
              <el-input v-model="form.category" placeholder="例如 模仁" />
            </el-form-item>
          </el-col>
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

    <el-dialog title="导入零件报价单" v-model="importOpen" width="620px" append-to-body>
      <el-form ref="importRef" :model="importForm" :rules="importRules" label-width="100px">
        <el-form-item label="关联模具" prop="moldId">
          <el-select v-model="importForm.moldId" placeholder="请选择模具" style="width: 100%" filterable clearable>
            <el-option v-for="item in moldOptions" :key="item.id" :label="moldOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="Excel文件" prop="file">
          <el-upload
            ref="partUploadRef"
            drag
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".xlsx,.xls"
            :on-change="handleImportFileChange"
            :on-exceed="handleImportFileExceed"
            :file-list="importFileList"
          >
            <div class="el-upload__text">将 Excel 文件拖到这里，或 <em>点击选择文件</em></div>
            <template #tip>
              <div class="el-upload__tip">仅支持报价单 Excel（.xlsx / .xls），导入字段为：零件名称、编号、材质、长宽厚、数量、重量。</div>
            </template>
          </el-upload>
          <div v-if="importFileName" class="import-tip">当前文件：{{ importFileName }}</div>
        </el-form-item>
        <el-alert title="本次导入仅生成零件基础资料，不会在导入时自动绑定物料库；材质会先作为零件属性保存。" type="info" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="importLoading" @click="submitImport">上传并导入</el-button>
          <el-button @click="cancelImport">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="发起整修单" v-model="launchRepairOpen" width="520px" append-to-body>
      <el-form ref="launchRepairRef" :model="launchRepairForm" :rules="launchRepairRules" label-width="100px">
        <el-form-item label="零件" prop="partId">
          <el-select v-model="launchRepairForm.partId" placeholder="请选择零件" style="width: 100%" clearable filterable>
            <el-option v-for="item in partOptions" :key="item.id" :label="partOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-alert title="确定后会新增一条整修单，并可直接跳转到整修单列表查看刚创建的数据。" type="info" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitLaunchRepair">确定</el-button>
          <el-button @click="cancelLaunchRepair">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Part">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { addPart, delPart, getPart, importPart, listPart, updatePart } from "@/api/system/part";
import { getMold, listMold } from "@/api/system/mold";
import { addRepair as createRepairOrder, getRepairSummary } from "@/api/system/repair";
import { listProcess } from "@/api/system/process";

const queryRef = ref();
const partRef = ref();
const importRef = ref();
const partUploadRef = ref();
const launchRepairRef = ref();
const partList = ref([]);
const partOptions = ref([]);
const moldOptions = ref([]);
const processOptions = ref([]);
const open = ref(false);
const launchRepairOpen = ref(false);
const importOpen = ref(false);
const loading = ref(false);
const importLoading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const repairSummaryMap = ref({});
const router = useRouter();

const queryParams = ref(newQuery());
const form = ref(newForm());
const importForm = ref(newImportForm());
const launchRepairForm = ref(newLaunchRepairForm());
const importRawFile = ref(null);
const importFileName = ref("");
const importFileList = ref([]);

const rules = {
  moldId: [{ required: true, message: "请选择关联模具", trigger: "change" }],
  partNo: [{ required: true, message: "零件编号不能为空", trigger: "blur" }],
  partName: [{ required: true, message: "零件名称不能为空", trigger: "blur" }],
};

const launchRepairRules = {
  partId: [{ required: true, message: "请选择零件", trigger: "change" }],
};

const importRules = {
  moldId: [{ required: true, message: "请选择关联模具", trigger: "change" }],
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

function newLaunchRepairForm() {
  return {
    partId: undefined,
  };
}

function newImportForm() {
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

function summaryOfPart(row) {
  return repairSummaryMap.value[String(row?.id)] || {
    activeCount: 0,
    draftCount: 0,
    pendingApprovalCount: 0,
    processingCount: 0,
    pendingAcceptanceCount: 0,
    completedCount: 0,
    closedCount: 0,
  };
}

function partAbnormalStatusText(row) {
  const summary = summaryOfPart(row);
  const activeCount = Number(summary.activeCount || 0);
  return activeCount > 0 ? `异常 ${activeCount} 条` : "正常";
}

function partAbnormalStatusTag(row) {
  return Number(summaryOfPart(row).activeCount || 0) > 0 ? "danger" : "success";
}

function partRepairStatusText(row) {
  const summary = summaryOfPart(row);
  if (Number(summary.pendingAcceptanceCount || 0) > 0) {
    return `待验收 ${summary.pendingAcceptanceCount} 条`;
  }
  if (Number(summary.pendingApprovalCount || 0) > 0) {
    return `待审批 ${summary.pendingApprovalCount} 条`;
  }
  if (Number(summary.processingCount || 0) > 0) {
    return `整改中 ${summary.processingCount} 条`;
  }
  if (Number(summary.draftCount || 0) > 0) {
    return `草稿 ${summary.draftCount} 条`;
  }
  if (Number(summary.completedCount || 0) > 0) {
    return "已完成";
  }
  if (Number(summary.closedCount || 0) > 0) {
    return "已关闭";
  }
  return "-";
}

function partRepairStatusTag(row) {
  const summary = summaryOfPart(row);
  if (Number(summary.pendingAcceptanceCount || 0) > 0) {
    return "success";
  }
  if (Number(summary.pendingApprovalCount || 0) > 0) {
    return "warning";
  }
  if (Number(summary.processingCount || 0) > 0) {
    return "primary";
  }
  if (Number(summary.draftCount || 0) > 0) {
    return "info";
  }
  if (Number(summary.completedCount || 0) > 0) {
    return "success";
  }
  if (Number(summary.closedCount || 0) > 0) {
    return "info";
  }
  return "info";
}

function partPendingStatus(summary) {
  if (Number(summary.pendingAcceptanceCount || 0) > 0) {
    return 4;
  }
  if (Number(summary.pendingApprovalCount || 0) > 0) {
    return 2;
  }
  if (Number(summary.processingCount || 0) > 0) {
    return 3;
  }
  if (Number(summary.draftCount || 0) > 0) {
    return 1;
  }
  return undefined;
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

function partOptionLabel(item) {
  const moldNo = item?.moldNo ?? item?.mold_no;
  const partNo = item?.partNo ?? item?.part_no;
  const partName = item?.partName ?? item?.part_name;
  return [moldNo, partNo, partName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function generateRepairNo() {
  const now = new Date();
  const pad = (value, length = 2) => String(value).padStart(length, "0");
  return `RJ${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}${pad(now.getMilliseconds(), 3)}`;
}

async function promptToOpenRepairList(repairNo) {
  try {
    await ElMessageBox.confirm("整修单创建成功，是否立即跳转到整修单列表查看？", "提示", {
      confirmButtonText: "去查看",
      cancelButtonText: "留在当前页",
      type: "success",
    });
    await router.push({
      path: "/abnormal/repair",
      query: {
        from: "partList",
        repairNo,
        openDetail: "1",
        t: String(Date.now()),
      },
    });
  } catch {
    ElMessage.success("整修单创建成功");
  }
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

async function loadPartOptions() {
  const res = await listPart({ pageNum: 1, pageSize: 1000 });
  partOptions.value = res?.rows ?? [];
}

async function getList() {
  loading.value = true;
  try {
    const res = await listPart(queryParams.value);
    partList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
    await loadRepairSummary(partList.value);
  } finally {
    loading.value = false;
  }
}

async function loadRepairSummary(rows = []) {
  const partIds = rows.map((item) => Number(item.id)).filter((item) => !Number.isNaN(item) && item > 0);
  if (!partIds.length) {
    repairSummaryMap.value = {};
    return;
  }

  const res = await getRepairSummary({
    dimension: "part",
    ids: partIds.join(","),
  });
  const summaryRows = res?.data ?? [];
  repairSummaryMap.value = summaryRows.reduce((acc, item) => {
    acc[String(item.entityId)] = item;
    return acc;
  }, {});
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
  partRef.value?.resetFields();
  form.value = newForm();
}

function resetLaunchRepairForm() {
  launchRepairRef.value?.resetFields();
  launchRepairForm.value = newLaunchRepairForm();
}

function resetImportForm() {
  importRef.value?.resetFields();
  importForm.value = newImportForm();
  importRawFile.value = null;
  importFileName.value = "";
  importFileList.value = [];
  partUploadRef.value?.clearFiles();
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
  await loadMoldOptions();
  importOpen.value = true;
}

function handleMoldChange(value) {
  form.value.moldId = num(value);
}

async function handleLaunchRepair(row) {
  resetLaunchRepairForm();
  await loadPartOptions();
  const selectedPartId = num(row?.id ?? ids.value[0]);
  if (selectedPartId) {
    launchRepairForm.value.partId = selectedPartId;
  }
  launchRepairOpen.value = true;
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

function handleDetail(row) {
  router.push({ path: '/system/part-detail/index/' + row.id });
}

function handleViewBom(row) {
  if (!row?.moldId) {
    ElMessage.warning("当前零件未关联模具，无法查看 BOM");
    return;
  }
  router.push({
    path: "/system/bom",
    query: {
      moldId: String(row.moldId),
      partId: String(row.id),
      activeTab: "detail",
      t: String(Date.now()),
    },
  });
}

function handleViewRepairList(row) {
  router.push({
    path: "/abnormal/repair",
    query: {
      from: "partList",
      partId: String(row.id),
      t: String(Date.now()),
    },
  });
}

function handleOpenPartRepairSummary(row, viewType = "active") {
  if (!row?.id) {
    return;
  }
  const query = {
    from: "partList",
    partId: String(row.id),
    t: String(Date.now()),
  };
  if (viewType === "pending") {
    const pendingStatus = partPendingStatus(summaryOfPart(row));
    if (pendingStatus !== undefined) {
      query.status = String(pendingStatus);
    }
  }
  router.push({
    path: "/abnormal/repair",
    query,
  });
}

function cancelLaunchRepair() {
  launchRepairOpen.value = false;
  resetLaunchRepairForm();
}

function handleImportFileChange(uploadFile, uploadFiles) {
  importRawFile.value = uploadFile.raw || uploadFile;
  importFileName.value = uploadFile.name;
  importFileList.value = uploadFiles.slice(-1);
}

function handleImportFileExceed(files) {
  partUploadRef.value?.clearFiles();
  const file = files[0];
  importRawFile.value = file;
  importFileName.value = file.name;
  importFileList.value = [{ name: file.name, raw: file }];
}

function submitImport() {
  importRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (!importRawFile.value) {
      ElMessage.warning("请先选择 Excel 文件");
      return;
    }
    importLoading.value = true;
    try {
      const res = await importPart(importRawFile.value, importForm.value.moldId);
      const result = res?.data || {};
      ElMessage.success(`导入成功：共 ${result.totalCount || 0} 条，新增 ${result.createCount || 0} 条，更新 ${result.updateCount || 0} 条`);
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

function submitLaunchRepair() {
  launchRepairRef.value?.validate(async (valid) => {
    if (!valid) return;
    const selectedPart = partOptions.value.find((item) => String(item.id) === String(launchRepairForm.value.partId));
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
    const repairNo = generateRepairNo();
    await createRepairOrder({
      repairNo,
      targetLevel: 3,
      projectId,
      moldId,
      partId: launchRepairForm.value.partId,
      abnormalStage: 1,
      abnormalDesc: "由零件管理页面发起的整修单",
      priority: 1,
      repairLevel: 1,
      status: 1,
      isScheduleLocked: 0,
    });
    cancelLaunchRepair();
    await promptToOpenRepairList(repairNo);
  });
}

onMounted(getList);
</script>

<style scoped>
.clickable-tag {
  cursor: pointer;
}
</style>

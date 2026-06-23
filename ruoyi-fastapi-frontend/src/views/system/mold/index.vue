<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" label-width="80px">
      <el-form-item label="项目编号" prop="projectNo">
        <el-input
          v-model="queryParams.projectNo"
          placeholder="请输入项目编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="模具编号" prop="moldNo">
        <el-input
          v-model="queryParams.moldNo"
          placeholder="请输入模具编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="模具名称" prop="moldName">
        <el-input
          v-model="queryParams.moldName"
          placeholder="请输入模具名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="设计中" value="designing" />
          <el-option label="加工中" value="machining" />
          <el-option label="组装中" value="assembling" />
          <el-option label="已完成" value="completed" />
        </el-select>
      </el-form-item>
      <el-form-item label="项目" prop="projectId">
        <el-select v-model="queryParams.projectId" placeholder="选择项目" clearable style="width: 150px" @change="handleQuery">
          <el-option
            v-for="item in projectOptions"
            :key="item.id"
            :label="item.projectName"
            :value="item.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:mold:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
          <el-button type="warning" plain icon="Upload" @click="handleOpenImport" v-hasPermi="['system:mold:add']">ZIP导入</el-button>
      </el-col>
      <el-col v-if="hasActiveImportTask" :span="2">
        <el-button type="warning" plain icon="Clock" @click="reopenImportProgress">查看导入进度</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:mold:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:mold:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Promotion" @click="handleLaunchRepair()" v-hasPermi="['system:repair:add']">发起整修</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Position" @click="handleLaunchDesignChange()" v-hasPermi="['system:designChange:add']">发起设变</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Position" :disabled="single" @click="handleLaunchMoldOutsource()" v-hasPermi="['system:mold:edit']">模具委外</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table class="mold-table" v-loading="loading" :data="moldList" table-layout="fixed" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="48" align="center" />
      <el-table-column class-name="mold-project-no-column" label="项目编号" align="center" prop="projectNo" min-width="116" show-overflow-tooltip />
      <el-table-column class-name="mold-no-column" label="模具编号" align="center" prop="moldNo" min-width="132" show-overflow-tooltip />
      <el-table-column class-name="mold-name-column" label="模具名称" align="center" prop="moldName" min-width="132" show-overflow-tooltip />
      <el-table-column label="模具类型" align="center" prop="moldType" min-width="100">
        <template #default="scope">
          <el-tag :type="moldTypeTag(scope.row.moldType)">{{ moldTypeLabel(scope.row.moldType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="穴数" align="center" prop="cavityNum" min-width="58" />
      <el-table-column label="材质" align="center" prop="material" min-width="74" show-overflow-tooltip />
      <el-table-column label="数量" align="center" prop="quantity" min-width="58" />
      <el-table-column class-name="mold-status-column" label="状态" align="center" prop="status" min-width="84">
        <template #default="scope">
          <el-tag v-if="scope.row.importStatus && scope.row.importStatus !== 'completed'" :type="importStatusTag(scope.row.importStatus)">{{ importStatusLabel(scope.row.importStatus) }}</el-tag>
          <el-tag v-else-if="scope.row.status == null || scope.row.status === '' || scope.row.status === 'designing' || scope.row.status === '0' || scope.row.status === 0 || scope.row.status === '设计中'" type="primary">设计中</el-tag>
          <el-tag v-else-if="scope.row.status === 'machining' || scope.row.status === '1' || scope.row.status === 1 || scope.row.status === '加工中'" type="warning">加工中</el-tag>
          <el-tag v-else-if="scope.row.status === 'assembling' || scope.row.status === '2' || scope.row.status === 2 || scope.row.status === '组装中'" type="info">组装中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed' || scope.row.status === '3' || scope.row.status === 3 || scope.row.status === '已完成'" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 'missing_program'" type="danger">缺程序单</el-tag>
          <el-tag v-else type="info">{{ scope.row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" min-width="66" />
      <el-table-column class-name="mold-date-column" label="计划开始" align="center" prop="plannedStartTime" min-width="96">
        <template #default="scope">
          <el-tooltip :content="parseTime(scope.row.plannedStartTime) || '-'" placement="top">
            <span>{{ dateText(scope.row.plannedStartTime) }}</span>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column class-name="mold-date-column" label="计划完成" align="center" prop="plannedEndTime" min-width="96">
        <template #default="scope">
          <el-tooltip :content="parseTime(scope.row.plannedEndTime) || '-'" placement="top">
            <span>{{ dateText(scope.row.plannedEndTime) }}</span>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" min-width="124" class-name="mold-action-column small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleDetail(scope.row)" v-hasPermi="['system:mold:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:mold:edit']" />
          </el-tooltip>
          <el-tooltip content="模具委外" placement="top">
            <el-button link type="success" icon="Position" @click.stop="handleLaunchMoldOutsource(scope.row)" v-hasPermi="['system:mold:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:mold:remove']" />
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
      <el-form ref="moldRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="关联项目" prop="projectId">
              <el-select
                v-model="form.projectId"
                placeholder="请选择项目"
                style="width: 100%"
                filterable
                clearable
                @change="handleProjectChange"
              >
                <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号">
              <el-input :model-value="selectedProjectNo" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldNo">
              <el-input v-model="form.moldNo" placeholder="请输入模具编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具名称" prop="moldName">
              <el-input v-model="form.moldName" placeholder="请输入模具名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具类型" prop="moldType">
              <el-select v-model="form.moldType" placeholder="请选择模具类型" clearable style="width: 100%">
                <el-option v-for="item in moldTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="穴数" prop="cavityNum">
              <el-input-number v-model="form.cavityNum" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="材质" prop="material">
              <el-input v-model="form.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="重量(KG)" prop="weight">
              <el-input-number v-model="form.weight" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="外形尺寸" prop="dimension">
              <el-input v-model="form.dimension" placeholder="例如 500x400x300" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="图号" prop="drawingNo">
              <el-input v-model="form.drawingNo" placeholder="请输入图号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="图纸版本" prop="drawingVersion">
              <el-input v-model="form.drawingVersion" placeholder="请输入图纸版本" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%" @change="handleStatusChange">
                <el-option label="设计中" value="designing" />
                <el-option label="加工中" value="machining" />
                <el-option label="组装中" value="assembling" />
                <el-option label="已完成" value="completed" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-input-number v-model="form.priority" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="是否外协" prop="isOutsourced">
              <el-select v-model="form.isOutsourced" placeholder="请选择" style="width: 100%">
                <el-option label="否" :value="0" />
                <el-option label="是" :value="1" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="装配状态" prop="assemblyStatus">
              <el-select v-model="form.assemblyStatus" placeholder="请选择" style="width: 100%" :disabled="form.status !== 'assembling'" @change="handleAssemblyStatusChange">
                <el-option label="未装配" :value="0" />
                <el-option label="装配中" :value="1" />
                <el-option label="装配完成" :value="2" />
                <el-option label="装配异常" :value="3" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始" prop="plannedStartTime">
              <el-date-picker v-model="form.plannedStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划完成" prop="plannedEndTime">
              <el-date-picker v-model="form.plannedEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="实际开始" prop="actualStartTime">
              <el-date-picker v-model="form.actualStartTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实际完成" prop="actualEndTime">
              <el-date-picker v-model="form.actualEndTime" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%" clearable />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="模具ZIP导入" v-model="importOpen" width="620px" append-to-body>
      <el-form ref="importRef" :model="importForm" label-width="100px">
        <el-form-item label="关联项目">
          <el-select
            v-model="importForm.projectId"
            placeholder="可选，不选则不绑定项目"
            clearable
            filterable
            style="width: 100%"
          >
            <el-option v-for="item in projectOptions" :key="item.id" :label="projectOptionLabel(item)" :value="item.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="ZIP文件">
          <el-upload
            ref="importUploadRef"
            drag
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".zip,application/zip,application/x-zip-compressed"
            :on-change="handleImportFileChange"
            :on-exceed="handleImportFileExceed"
            :file-list="importFileList"
          >
            <div class="el-upload__text">将 ZIP 文件拖到这里，或 <em>点击选择文件</em></div>
            <template #tip>
              <div class="el-upload__tip">ZIP 内需包含 `06_CAM/Engineering_Order_Data/JSON数据_Enriched`、`07_Output/Engineering_Sheets` 和 `07_Output/NC_Code`。</div>
            </template>
          </el-upload>
          <div v-if="importFileName" class="import-tip">当前文件：{{ importFileName }}</div>
        </el-form-item>
        <el-alert
          title="导入时会自动识别模具目录、创建或更新模具、批量导入零件 JSON，并在当前 ZIP 路径下执行工程表与 NC 校验。"
          type="info"
          :closable="false"
          show-icon
        />
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="importLoading" @click="submitImport">上传并导入</el-button>
          <el-button @click="cancelImport">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="导入进度" v-model="importProgressOpen" width="520px" append-to-body @close="handleImportProgressClose">
      <div class="import-progress-panel">
        <div class="import-progress-panel__header">
          <div class="import-progress-panel__title">{{ importProgressData.moldNo || '-' }}</div>
          <el-tag :type="importProgressTagType(importProgressData.status)">{{ importProgressStatusLabel(importProgressData.status) }}</el-tag>
        </div>
        <el-progress :percentage="importProgressPercent" :format="formatImportProgressPercent" :status="importProgressBarStatus" :stroke-width="16" />
        <div class="import-progress-panel__meta">
          <div class="import-progress-panel__item">
            <span class="import-progress-panel__label">当前阶段</span>
            <span class="import-progress-panel__value">{{ importProgressStageLabel(importProgressData.currentStage || importProgressData.status) }}</span>
          </div>
          <div class="import-progress-panel__item">
            <span class="import-progress-panel__label">当前零件</span>
            <span class="import-progress-panel__value">{{ importProgressData.currentPartNo || '-' }}</span>
          </div>
          <div class="import-progress-panel__item">
            <span class="import-progress-panel__label">骨架落库</span>
            <span class="import-progress-panel__value">{{ importProgressData.skeletonCreatedCount || 0 }}/{{ importProgressData.totalJsonFiles || 0 }}</span>
          </div>
          <div class="import-progress-panel__item">
            <span class="import-progress-panel__label">已补齐</span>
            <span class="import-progress-panel__value">{{ importProgressData.successPartCount || 0 }}/{{ importProgressData.totalJsonFiles || 0 }}</span>
          </div>
          <div class="import-progress-panel__item">
            <span class="import-progress-panel__label">失败数</span>
            <span class="import-progress-panel__value import-progress-panel__value--danger">{{ importProgressData.failedPartCount || 0 }}</span>
          </div>
        </div>
        <el-alert
          v-if="importProgressData.errorSummary"
          :title="importProgressData.errorSummary"
          type="warning"
          :closable="false"
          show-icon
        />
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="handleImportProgressClose">关闭</el-button>
        </div>
      </template>
    </el-dialog>

  </div>
</template>

<script setup name="Mold">
import { computed, getCurrentInstance, onBeforeUnmount, onMounted, reactive, ref, toRefs, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { addMold, delMold, getMold, getMoldImportTask, importMoldZip, launchMoldOutsource, listMold, updateMold } from "@/api/system/mold";
import { listProject } from "@/api/system/project";
import { parseTime } from "@/utils/ruoyi";
import { loadViewState, saveViewState } from "@/utils/viewStateCache";
import {
  getImportProgressPercent as resolveImportProgressPercent,
  getImportProgressPollInterval,
  getImportProgressStageLabel,
  normalizeImportProgressTask,
} from "./importProgress";

const VIEW_CACHE_KEY = "system:mold:index";
const VIEW_CACHE_TTL = 2 * 60 * 1000;

const { proxy } = getCurrentInstance();

const moldList = ref([]);
const projectOptions = ref([]);
const open = ref(false);
const importOpen = ref(false);
const importProgressOpen = ref(false);
const loading = ref(false);
const importLoading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const router = useRouter();

const queryRef = ref();
const moldRef = ref();
const importRef = ref();
const importUploadRef = ref();

const queryParams = ref(newQuery());
const form = ref(newForm());
const importForm = ref(newImportForm());
const importRawFile = ref(null);
const importFileName = ref("");
const importFileList = ref([]);
const importProgressTimer = ref(null);
const importProgressAnimationTimer = ref(null);
const importProgressData = ref(newImportProgress());
const importProgressDisplayPercent = ref(0);
const activeImportTaskId = ref("");
const IMPORT_TASK_STORAGE_KEY = "system:mold:active-import-task";

const statusOptions = [
  { label: "设计中", value: "designing" },
  { label: "加工中", value: "machining" },
  { label: "组装中", value: "assembling" },
  { label: "已完成", value: "completed" },
];

const moldTypeOptions = [
  { label: "新模开发", value: "新模开发" },
  { label: "备模制作", value: "备模制作" },
  { label: "模具改模", value: "模具改模" },
  { label: "其他", value: "其他" },
];

const rules = {
  projectId: [{ required: true, message: "请选择关联项目", trigger: "change" }],
  moldNo: [{ required: true, message: "模具编号不能为空", trigger: "blur" }],
  moldName: [{ required: true, message: "模具名称不能为空", trigger: "blur" }],
  status: [{ required: true, message: "状态不能为空", trigger: "change" }],
};

const selectedProjectNo = computed(() => {
  const selectedProject = projectOptions.value.find((item) => String(item.id) === String(form.value.projectId));
  return selectedProject?.projectNo ?? selectedProject?.project_no ?? form.value.projectNo ?? "";
});

function newQuery() {
  return {
    pageNum: 1,
    pageSize: 10,
    projectNo: undefined,
    moldNo: undefined,
    moldName: undefined,
    status: undefined
  }
}
function newForm() {
  return {
    id: undefined,
    projectId: undefined,
    projectNo: undefined,
    moldNo: undefined,
    moldName: undefined,
    moldType: undefined,
    cavityNum: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    quantity: undefined,
    status: "designing",
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualStartTime: undefined,
    actualEndTime: undefined,
    priority: undefined,
    assemblyStatus: undefined,
    isComplete: undefined,
    isOutsourced: 0,
    outsourceStatus: undefined,
    outsourceSupplierId: undefined,
    outsourceSupplierName: undefined,
    outsourceId: undefined,
    description: undefined,
  };
}

function newImportForm() {
  return {
    projectId: undefined,
  };
}
function newImportProgress() {
  return {
    taskId: "",
    moldId: undefined,
    moldNo: "",
    status: "",
    currentStage: "pending",
    currentPartNo: "",
    totalJsonFiles: 0,
    skeletonCreatedCount: 0,
    processedPartCount: 0,
    successPartCount: 0,
    failedPartCount: 0,
    errorSummary: "",
  };
}
function persistActiveImportTask(task) {
  try {
    const normalizedTask = normalizeImportProgressTask(task);
    if (!normalizedTask.taskId) {
      localStorage.removeItem(IMPORT_TASK_STORAGE_KEY);
      return;
    }
    localStorage.setItem(IMPORT_TASK_STORAGE_KEY, JSON.stringify(normalizedTask));
  } catch (_) {}
}

function loadActiveImportTask() {
  try {
    const raw = localStorage.getItem(IMPORT_TASK_STORAGE_KEY);
    if (!raw) return null;
    return normalizeImportProgressTask(JSON.parse(raw));
  } catch (_) {
    return null;
  }
}

function clearActiveImportTask() {
  try {
    localStorage.removeItem(IMPORT_TASK_STORAGE_KEY);
  } catch (_) {}
}
/** 查询模具列表 */
// function getList() {
//   loading.value = true;
//   listMold(queryParams.value).then(response => {
//     moldList.value = response.rows;
//     total.value = response.total;
//     loading.value = false;
//   }).catch(() => {
//     loading.value = false;
//   });
// }
function restoreViewState() {
  const cached = loadViewState(VIEW_CACHE_KEY, { maxAge: VIEW_CACHE_TTL });
  if (!cached) {
    return false;
  }
  queryParams.value = {
    ...newQuery(),
    ...(cached.queryParams || {}),
  };
  moldList.value = Array.isArray(cached.moldList) ? cached.moldList : [];
  total.value = Number(cached.total ?? 0);
  projectOptions.value = Array.isArray(cached.projectOptions) ? cached.projectOptions : [];
  return true;
}

function persistViewState() {
  saveViewState(VIEW_CACHE_KEY, {
    queryParams: { ...queryParams.value },
    moldList: moldList.value,
    total: total.value,
    projectOptions: projectOptions.value,
  });
}

async function getList(options = {}) {
  const { silent = false } = options;
  if (!silent) {
    loading.value = true;
  }
  try {
    const res = await listMold(queryParams.value);
    moldList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
    persistViewState();
  } finally {
    if (!silent) {
      loading.value = false;
    }
  }
}

/** 搜索按钮操作 */
function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}
/** 重置按钮操作 */
// function resetQuery() {
//   proxy.resetForm("queryRef");
//   handleQuery();
// }
function resetQuery() {
  queryRef.value?.resetFields();
  queryParams.value = newQuery();
  handleQuery();
}
/** 多选框选中数据 */
// function handleSelectionChange(selection) {
//   ids.value = selection.map(item => item.id);
//   single.value = selection.length !== 1;
//   multiple.value = !selection.length;
// }
function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function getSelectedMold(row) {
  return row || rows.value[0] || moldList.value.find((item) => String(item.id) === String(ids.value[0]));
}

/** 修改按钮操作 */
// function handleUpdate(row) {
//   reset();
//   const moldId = row.id || ids.value;
//   getMold(moldId).then(response => {
//     form.value = response;
//     if (form.value.plannedStartTime) form.value.plannedStartTime = parseTime(form.value.plannedStartTime, '{y}-{m}-{d}');
//     if (form.value.plannedEndTime) form.value.plannedEndTime = parseTime(form.value.plannedEndTime, '{y}-{m}-{d}');
//     if (form.value.actualEndTime) form.value.actualEndTime = parseTime(form.value.actualEndTime, '{y}-{m}-{d}');
//     if (form.value.productionEndTime) form.value.productionEndTime = parseTime(form.value.productionEndTime, '{y}-{m}-{d}');
//     open.value = true;
//     title.value = "修改模具";
//   });
// }
async function handleUpdate(row) {
  resetForm();
  await loadProjectOptions(true);
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择一条需要修改的模具数据");
    return;
  }
  const pickedRow = row || moldList.value.find((item) => String(item.id) === String(id)) || rows.value[0];
  const rowData = normalize(pickedRow);
  const detail = normalize(dataOf(await getMold(id)));
  form.value = mergeDefined(mergeDefined(newForm(), rowData), detail);
  form.value.id = detail.id ?? rowData.id ?? id;
  title.value = "修改模具";
  open.value = true;
}

/** 提交按钮 */
// function submitForm() {
//   proxy.$refs["moldRef"].validate(valid => {
//     if (valid) {
//       if (form.value.id != undefined) {
//         updateMold(form.value).then(response => {
//           ElMessage.success("修改成功");
//           open.value = false;
//           getList();
//         });
//       } else {
//         addMold(form.value).then(response => {
//           ElMessage.success("新增成功");
//           open.value = false;
//           getList();
//         });
//       }
//     }
//   });
// }
function handleStatusChange() {
  if (form.value.status !== 'assembling') {
    form.value.assemblyStatus = undefined
  }
}

function handleAssemblyStatusChange(value) {
  if (value === 2) {
    form.value.status = 'completed'
  }
}

function submitForm() {
  moldRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (form.value.id !== undefined) {
      await updateMold(form.value);
      ElMessage.success("修改成功");
    } else {
      await addMold(form.value);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}
/** 表单重置 */
function reset() {
  form.value = {
    id: undefined,
    projectId: undefined,
    projectNo: undefined,
    moldNo: undefined,
    moldName: undefined,
    moldType: undefined,
    cavityNum: undefined,
    material: undefined,
    weight: undefined,
    dimension: undefined,
    drawingNo: undefined,
    drawingVersion: undefined,
    quantity: undefined,
    status: 0,
    priority: undefined,
    assemblyStatus: undefined,
    isOutsourced: 0,
    plannedStartTime: undefined,
    plannedEndTime: undefined,
    actualStartTime: undefined,
    actualEndTime: undefined,
    priority: undefined,
    assemblyStatus: undefined,
    isComplete: undefined,
    isOutsourced: 0,
    outsourceStatus: undefined,
    outsourceSupplierId: undefined,
    outsourceSupplierName: undefined,
    outsourceId: undefined,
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

function dateOf(value) {
  if (!value) return undefined;
  return typeof value === "string" ? value.slice(0, 10) : parseTime(value, "{y}-{m}-{d}");
}

function normalize(src = {}) {
  return {
    id: num(src.id),
    projectId: num(src.projectId ?? src.project_id),
    projectNo: src.projectNo ?? src.project_no,
    moldNo: src.moldNo ?? src.mold_no,
    moldName: src.moldName ?? src.mold_name,
    moldType: src.moldType ?? src.mold_type,
    cavityNum: num(src.cavityNum ?? src.cavity_num),
    material: src.material,
    weight: num(src.weight),
    dimension: src.dimension,
    drawingNo: src.drawingNo ?? src.drawing_no,
    drawingVersion: src.drawingVersion ?? src.drawing_version,
    quantity: num(src.quantity),
    status: src.status ?? "designing",
    plannedStartTime: dateOf(src.plannedStartTime ?? src.planned_start_time),
    plannedEndTime: dateOf(src.plannedEndTime ?? src.planned_end_time),
    actualStartTime: dateOf(src.actualStartTime ?? src.actual_start_time ?? src.productionEndTime ?? src.production_end_time),
    actualEndTime: dateOf(src.actualEndTime ?? src.actual_end_time),
    priority: num(src.priority),
    assemblyStatus: num(src.assemblyStatus ?? src.assembly_status),
    isComplete: num(src.isComplete ?? src.is_complete),
    isOutsourced: num(src.isOutsourced ?? src.is_outsourced) ?? 0,
    outsourceStatus: src.outsourceStatus ?? src.outsource_status,
    outsourceSupplierId: src.outsourceSupplierId ?? src.outsource_supplier_id,
    outsourceSupplierName: src.outsourceSupplierName ?? src.outsource_supplier_name,
    outsourceId: src.outsourceId ?? src.outsource_id,
    description: src.description,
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

function dateText(value) {
  return value ? parseTime(value, "{y}-{m}-{d}") : "";
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || "-";
}

function statusTag(value) {
  return (
    {
      designing: "primary",
      machining: "warning",
      assembling: "info",
      completed: "success",
    }[value] ?? "info"
  );
}

function moldTypeLabel(value) {
  return moldTypeOptions.find((item) => item.value === value)?.label || value || "-";
}

function moldTypeTag(value) {
  return (
    {
      新模开发: "primary",
      备模制作: "warning",
      模具改模: "danger",
      其他: "info",
    }[value] || "info"
  );
}

function projectOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no;
  const projectName = item?.projectName ?? item?.project_name;
  return [projectNo, projectName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function moldOptionLabel(item) {
  const projectNo = item?.projectNo ?? item?.project_no;
  const moldNo = item?.moldNo ?? item?.mold_no;
  const moldName = item?.moldName ?? item?.mold_name;
  return [projectNo, moldNo, moldName].filter(Boolean).join(" / ") || `ID:${item?.id}`;
}

function handleLaunchDesignChange() {
  const pickedRow = getSelectedMold();
  if (!pickedRow?.id) {
    ElMessage.warning("请选择一条模具数据");
    return;
  }
  router.push({
    path: "/designChange/apply",
    query: {
      moldId: pickedRow.id,
      moldNo: pickedRow.moldNo,
      moldName: pickedRow.moldName,
      changeType: 2,
    },
  });
}

async function loadProjectOptions(force = false) {
  if (!force && projectOptions.value.length > 0) {
    return projectOptions.value;
  }
  const res = await listProject({ pageNum: 1, pageSize: 1000, _t: Date.now() });
  projectOptions.value = res?.rows ?? [];
  persistViewState();
  return projectOptions.value;
}

function resetForm() {
  moldRef.value?.resetFields();
  form.value = newForm();
}

function resetImportForm() {
  importRef.value?.resetFields();
  importForm.value = newImportForm();
  importRawFile.value = null;
  importFileName.value = "";
  importFileList.value = [];
  importUploadRef.value?.clearFiles();
}

// function handleAdd() {
//   reset();
//   open.value = true;
//   title.value = "添加模具";
// }
async function handleAdd() {
  resetForm();
  await loadProjectOptions(true);
  title.value = "新增模具";
  open.value = true;
}

async function handleOpenImport() {
  resetImportForm();
  await loadProjectOptions(true);
  importOpen.value = true;
}

async function handleDetail(row) {
  const moldId = row?.id ?? ids.value[0];
  if (!moldId) {
    ElMessage.warning("请选择一条需要查看的模具数据");
    return;
  }
  const moldIdText = String(moldId);
  try {
    if (router.hasRoute("MoldDetail")) {
      await router.push({ name: "MoldDetail", params: { moldId: moldIdText } });
      return;
    }
    await router.push(`/system/mold-detail/index/${moldIdText}`);
  } catch (error) {
    try {
      await router.push(`/system/mold-detail/index/${moldIdText}`);
    } catch {
      ElMessage.error("打开模具详情失败，请刷新页面后重试");
    }
  }
}

function handleProjectChange(value) {
  form.value.projectId = num(value);
}

async function handleLaunchRepair(row) {
  const pickedRow = getSelectedMold(row);
  if (!pickedRow?.id) {
    ElMessage.warning("请选择一条模具数据");
    return;
  }
  const projectId = num(pickedRow.projectId ?? pickedRow.project_id);
  if (!projectId) {
    ElMessage.warning("当前模具未关联项目，无法发起整修");
    return;
  }
  await router.push({
    path: "/abnormal/repair",
    query: {
      create: "1",
      t: Date.now(),
      targetLevel: "2",
      projectId: String(projectId),
      moldId: String(pickedRow.id),
      abnormalStage: "1",
      abnormalDesc: "由模具管理页面发起的整修单",
      priority: "1",
      repairLevel: "1",
    },
  });
}

async function handleLaunchMoldOutsource(row) {
  const pickedRow = getSelectedMold(row);
  if (!pickedRow?.id) {
    ElMessage.warning("请选择一条模具数据");
    return;
  }
  const moldNo = pickedRow.moldNo || pickedRow.mold_no || pickedRow.id;
  await ElMessageBox.confirm(
    `确认按模具号「${moldNo}」汇总零件并发起整套模具委外？`,
    "发起模具委外",
    {
      confirmButtonText: "确认",
      cancelButtonText: "取消",
      type: "warning",
    }
  );
  const res = await launchMoldOutsource(pickedRow.id);
  const data = dataOf(res);
  ElMessage.success(data.created === false ? "已存在模具委外项目" : "已发起模具委外");
  await router.push({
    path: "/entrust/project",
    query: {
      outsource_type: "mold",
      mold_no: moldNo,
      t: Date.now(),
    },
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const pickedRow =
    row ||
    moldList.value.find((item) => String(item.id) === String(row?.id ?? ids.value[0])) ||
    rows.value[0];
  const label =
    row?.moldNo ||
    pickedRow?.moldNo ||
    rows.value.map((item) => item.moldNo || item.id).join("、") ||
    value;
  if (!value) {
    ElMessage.warning("请选择需要删除的模具数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除模具编号为“${label}”的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delMold(value))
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

function clearImportProgressTimer() {
  if (importProgressTimer.value) {
    clearTimeout(importProgressTimer.value);
    importProgressTimer.value = null;
  }
}

function clearImportProgressAnimationTimer() {
  if (importProgressAnimationTimer.value) {
    clearInterval(importProgressAnimationTimer.value);
    importProgressAnimationTimer.value = null;
  }
}

function handleImportProgressClose() {
  clearImportProgressTimer();
  clearImportProgressAnimationTimer();
  clearActiveImportTask();
  activeImportTaskId.value = "";
  importProgressData.value = newImportProgress();
  importProgressOpen.value = false;
}

function isImportTaskFinished(status) {
  return ["completed", "partial_failed", "failed"].includes(String(status || ""));
}

function importProgressStatusLabel(status) {
  return {
    part_enriching: "零件补齐中",
    requirement_syncing: "钢料同步中",
    completed: "导入完成",
    partial_failed: "部分失败",
    failed: "导入失败",
    pending: "等待执行",
  }[String(status || "")] || "处理中";
}

function importProgressStageLabel(stage) {
  return getImportProgressStageLabel(stage);
}

function importProgressTagType(status) {
  return {
    completed: "success",
    partial_failed: "warning",
    failed: "danger",
    requirement_syncing: "warning",
    part_enriching: "primary",
    pending: "info",
  }[String(status || "")] || "info";
}

const targetImportProgressPercent = computed(() => {
  return resolveImportProgressPercent(importProgressData.value);
});

const importProgressPercent = computed(() => importProgressDisplayPercent.value);

function syncImportProgressPercent(target, options = {}) {
  const { immediate = false } = options;
  const normalizedTarget = Math.min(100, Math.max(0, Number(target) || 0));
  clearImportProgressAnimationTimer();

  if (immediate || normalizedTarget <= importProgressDisplayPercent.value) {
    importProgressDisplayPercent.value = normalizedTarget;
    return;
  }

  importProgressAnimationTimer.value = setInterval(() => {
    const current = importProgressDisplayPercent.value;
    const delta = normalizedTarget - current;
    if (delta <= 0.05) {
      importProgressDisplayPercent.value = normalizedTarget;
      clearImportProgressAnimationTimer();
      return;
    }

    const step = Math.max(0.2, Math.min(1.2, delta / 8));
    importProgressDisplayPercent.value = Math.min(
      normalizedTarget,
      Math.round((current + step) * 10) / 10,
    );
  }, 32);
}

function formatImportProgressPercent(percentage) {
  if (percentage >= 100 || Number.isInteger(percentage)) {
    return `${Math.round(percentage)}%`;
  }
  return `${percentage.toFixed(1)}%`;
}

const importProgressBarStatus = computed(() => {
  const status = String(importProgressData.value.status || "");
  if (status === "failed") return "exception";
  if (status === "partial_failed") return "warning";
  if (status === "completed") return "success";
  return "";
});

function importStatusLabel(status) {
  return {
    part_enriching: "导入中",
    requirement_syncing: "共料同步",
    completed: "导入完成",
    partial_failed: "部分失败",
    failed: "导入失败",
  }[String(status || "")] || status || "";
}

function importStatusTag(status) {
  return {
    part_enriching: "warning",
    requirement_syncing: "warning",
    completed: "success",
    partial_failed: "danger",
    failed: "danger",
  }[String(status || "")] || "info";
}

async function pollImportProgress(taskId) {
  try {
    const response = await getMoldImportTask(taskId);
    if (String(taskId || "") !== activeImportTaskId.value) {
      return;
    }
    importProgressData.value = normalizeImportProgressTask(response?.data || newImportProgress());
    persistActiveImportTask(importProgressData.value);
    await getList({ silent: true });
    if (isImportTaskFinished(importProgressData.value.status)) {
      clearImportProgressTimer();
      clearActiveImportTask();
      return;
    }
    const pollInterval = getImportProgressPollInterval(importProgressData.value);
    importProgressTimer.value = setTimeout(() => {
      if (String(taskId || "") !== activeImportTaskId.value) {
        return;
      }
      pollImportProgress(taskId);
    }, pollInterval);
  } catch (error) {
    if (String(taskId || "") !== activeImportTaskId.value) {
      return;
    }
    clearImportProgressTimer();
    clearActiveImportTask();
    activeImportTaskId.value = "";
    importProgressOpen.value = false;
    importProgressData.value = newImportProgress();
    const message = error.message || "未知错误";
    if (!String(message).includes("导入任务不存在")) {
      ElMessage.error(`获取导入进度失败：${message}`);
    }
  }
}

function startImportProgressPolling(taskId) {
  clearImportProgressTimer();
  activeImportTaskId.value = String(taskId || "");
  importProgressOpen.value = true;
  pollImportProgress(taskId);
}

const hasActiveImportTask = computed(() => {
  const taskId = importProgressData.value.taskId || loadActiveImportTask()?.taskId;
  const status = importProgressData.value.status || loadActiveImportTask()?.status;
  return Boolean(taskId) && !isImportTaskFinished(status);
});

function reopenImportProgress() {
  importProgressOpen.value = true;
  const taskId = importProgressData.value.taskId || loadActiveImportTask()?.taskId;
  if (taskId) {
    startImportProgressPolling(taskId);
  }
}

function isZipFile(file) {
  const fileName = file?.name || "";
  return fileName.toLowerCase().endsWith(".zip");
}

function handleImportFileChange(uploadFile, uploadFiles) {
  if (!isZipFile(uploadFile)) {
    ElMessage.warning("仅支持 ZIP 文件");
    resetImportForm();
    return;
  }
  importRawFile.value = uploadFile.raw || uploadFile;
  importFileName.value = uploadFile.name;
  importFileList.value = uploadFiles.slice(-1);
}

function handleImportFileExceed(files) {
  importUploadRef.value?.clearFiles();
  const file = files[0];
  if (!isZipFile(file)) {
    ElMessage.warning("仅支持 ZIP 文件");
    resetImportForm();
    return;
  }
  importRawFile.value = file;
  importFileName.value = file.name;
  importFileList.value = [{ name: file.name, raw: file }];
}

async function submitImport() {
  if (!importRawFile.value) {
    ElMessage.warning("请先选择 ZIP 文件");
    return;
  }
  importLoading.value = true;
  try {
    const response = await importMoldZip(importRawFile.value, importForm.value.projectId);
    const result = response?.data || {};
    ElMessage.success(`导入任务已创建：${result.moldNo || "-"}，共 ${result.totalJsonFiles || 0} 个零件JSON`);
    importOpen.value = false;
    resetImportForm();
    importProgressData.value = normalizeImportProgressTask({
      ...newImportProgress(),
      ...result,
      currentStage: "pending",
    });
    persistActiveImportTask(importProgressData.value);
    await getList();
    if (result.taskId) {
      startImportProgressPolling(result.taskId);
    }
  } catch (error) {
    ElMessage.error(`导入失败：${error.message || "未知错误"}`);
  } finally {
    importLoading.value = false;
  }
}

/** 查询项目选项 */
const hasInitialCache = restoreViewState();

onMounted(() => {
  if (!hasInitialCache) {
    getList();
  }
  if (!projectOptions.value.length) {
    loadProjectOptions();
  }
  const activeTask = loadActiveImportTask();
  if (activeTask?.taskId && !isImportTaskFinished(activeTask.status)) {
    importProgressData.value = normalizeImportProgressTask({ ...newImportProgress(), ...activeTask });
    startImportProgressPolling(activeTask.taskId);
  }
});

watch(
  targetImportProgressPercent,
  (target, previous) => {
    syncImportProgressPercent(target, {
      immediate: previous === undefined || target < importProgressDisplayPercent.value,
    });
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  clearImportProgressTimer();
  clearImportProgressAnimationTimer();
});
</script>

<style scoped>
.mold-table {
  --mold-cell-padding-x: 8px;
}

.mold-table :deep(.el-table__cell) {
  padding-top: 8px;
  padding-bottom: 8px;
}

.mold-table :deep(th.el-table__cell) {
  padding-top: 10px;
  padding-bottom: 10px;
}

.mold-table :deep(.cell) {
  padding-left: var(--mold-cell-padding-x);
  padding-right: var(--mold-cell-padding-x);
}

.mold-table :deep(.mold-project-no-column .cell) {
  white-space: nowrap;
  word-break: normal;
}

.mold-table :deep(.mold-no-column .cell) {
  white-space: nowrap;
  word-break: normal;
}

.mold-table :deep(.mold-name-column .cell) {
  padding-left: 6px;
  padding-right: 6px;
}

.mold-table :deep(.mold-date-column .cell),
.mold-table :deep(.mold-status-column .cell),
.mold-table :deep(.mold-action-column .cell) {
  white-space: nowrap;
}

.mold-table :deep(.mold-status-column .el-tag) {
  min-width: 58px;
  justify-content: center;
}

.mold-table :deep(.mold-action-column .cell) {
  padding-left: 4px;
  padding-right: 4px;
}

.import-progress-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.import-progress-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.import-progress-panel__title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.import-progress-panel__meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.import-progress-panel__item {
  padding: 12px;
  border-radius: 10px;
  background: #f7f9fc;
  border: 1px solid #e7edf5;
}

.import-progress-panel__label {
  display: block;
  margin-bottom: 6px;
  font-size: 12px;
  color: #909399;
}

.import-progress-panel__value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.import-progress-panel__value--danger {
  color: #f56c6c;
}
</style>

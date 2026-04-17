<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="工艺编号" prop="processNo">
        <el-input
          v-model="queryParams.processNo"
          placeholder="请输入工艺编号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="工艺名称" prop="processName">
        <el-input
          v-model="queryParams.processName"
          placeholder="请输入工艺名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="工艺类型" prop="isStandard">
        <el-select v-model="queryParams.isStandard" placeholder="请选择" clearable style="width: 150px">
          <el-option label="标准工艺" :value="1" />
          <el-option label="非标准工艺" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:process:add']">
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate()"
          v-hasPermi="['system:process:edit']"
        >
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['system:process:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table
      v-loading="loading"
      :data="processList"
      @selection-change="handleSelectionChange"
      style="margin-bottom: 20px; width: 100%;"
    >
      <el-table-column type="selection" width="55" align="center" fixed="left" />
      <el-table-column label="工艺编号" align="center" prop="processNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="工艺名称" align="center" prop="processName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="工艺路线" align="center" min-width="330">
        <template #default="scope">
          <span class="process-route-text" :title="formatProcessRoute(scope.row.operations)">
            {{ formatProcessRoute(scope.row.operations) || "-" }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="版本" align="center" prop="version" min-width="50" :show-overflow-tooltip="true" />
      <el-table-column label="总工时(小时)" align="center" prop="totalHours" min-width="80" />
      <el-table-column label="工艺类型" align="center" prop="isStandard" min-width="90">
        <template #default="scope">
          <el-tag :type="scope.row.isStandard === 1 ? 'success' : 'info'">
            {{ scope.row.isStandard === 1 ? "标准工艺" : "非标准工艺" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" min-width="115">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" prop="updatedAt" min-width="115">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.updatedAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="120" fixed="right">
        <template #default="scope">
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleUpdate(scope.row)" v-hasPermi="['system:process:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:process:remove']" />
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

    <el-dialog :title="title" v-model="open" width="980px" append-to-body>
      <el-form ref="processRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺编号" prop="processNo">
              <el-input v-model="form.processNo" placeholder="请输入工艺编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="工艺名称" prop="processName">
              <el-input v-model="form.processName" placeholder="请输入工艺名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="版本" prop="version">
              <el-input v-model="form.version" placeholder="请输入版本" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="总工时(小时)" prop="totalHours">
              <el-input-number v-model="form.totalHours" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺类型" prop="isStandard">
              <el-select v-model="form.isStandard" placeholder="请选择" style="width: 100%">
                <el-option label="标准工艺" :value="1" />
                <el-option label="非标准工艺" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="工艺说明" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入工艺说明" />
        </el-form-item>

        <el-divider content-position="left">
          <span style="font-weight: bold;">工艺工序</span>
        </el-divider>
        <el-row :gutter="10" class="mb8">
          <el-col :span="1.5">
            <el-button type="primary" plain icon="Plus" @click="handleAddOperation">添加工序</el-button>
          </el-col>
        </el-row>
        <el-table ref="opTableRef" :data="processOpList" border max-height="360" row-key="operationId" style="width: 100%;">
          <el-table-column label="排序" width="60" align="center">
            <template #default>
              <el-icon class="drag-handle" style="cursor: move; font-size: 16px;"><Rank /></el-icon>
            </template>
          </el-table-column>
          <el-table-column label="工序名称" prop="operationName" min-width="150" />
          <el-table-column label="工时(小时)" prop="hours" width="140" align="center">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.hours"
                :precision="2"
                :min="0"
                :step="0.5"
                size="small"
                style="width: 100%"
                @change="handleOperationHoursChange(scope.row)"
              />
            </template>
          </el-table-column>
          <el-table-column label="预留时间(小时)" prop="reserveHours" width="160" align="center">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.reserveHours"
                :precision="2"
                :min="0"
                :step="0.5"
                size="small"
                style="width: 100%"
                @change="handleOperationReserveHoursChange(scope.row)"
              />
            </template>
          </el-table-column>
          <el-table-column label="面明细" min-width="220" align="center">
            <template #default="scope">
              <div class="face-summary-cell">
                <span>{{ formatFaceSummary(scope.row) }}</span>
                <el-button
                  link
                  type="primary"
                  :disabled="!supportsFaceDetail(scope.row)"
                  @click="handleEditFaces(scope.$index)"
                >
                  {{ getFaceActionLabel(scope.row) }}
                </el-button>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="可委外" prop="isOutsourceable" width="80" align="center">
            <template #default="scope">
              <el-checkbox v-model="scope.row.isOutsourceable" :true-label="1" :false-label="0" />
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="110">
            <template #default="scope">
              <el-button link type="primary" icon="Refresh" @click="handleReplaceOperation(scope.$index)" />
              <el-button link type="danger" icon="Delete" @click="handleRemoveOperation(scope.$index)" />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="选择工序" v-model="selectOpOpen" width="600px" append-to-body>
        <el-table :data="allOperations" highlight-current-row @current-change="handleSelectOperation" style="cursor: pointer;">
        <el-table-column label="工序编号" prop="operationNo" width="120" />
        <el-table-column label="工序名称" prop="operationName" />
        <el-table-column label="按面模式" width="110">
          <template #default="scope">
            <el-tag :type="faceDetailModeTagType(resolveFaceDetailMode(scope.row))" effect="light">
              {{ formatFaceDetailMode(resolveFaceDetailMode(scope.row)) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="说明" prop="description" :show-overflow-tooltip="true" />
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="selectOpOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="faceDialogVisible" :title="faceDialogTitle" width="1180px" append-to-body>
      <div class="face-dialog-tip">
        配置面明细后，工序主行的工时和预留时间会自动按面汇总。
      </div>
      <el-row :gutter="10" class="mb8">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" @click="handleAddFaceRow">添加面</el-button>
        </el-col>
      </el-row>
      <el-table :data="faceFormList" border max-height="360" style="width: 100%;">
        <el-table-column label="顺序" width="70" align="center">
          <template #default="scope">
            {{ scope.$index + 1 }}
          </template>
        </el-table-column>
        <el-table-column label="面别" width="120" align="center">
          <template #default="scope">
            <el-select
              v-model="scope.row.faceCode"
              placeholder="面别"
              style="width: 100%"
              @change="handleFaceCodeChange(scope.row)"
            >
              <el-option v-for="item in faceCodeOptions" :key="item" :label="item" :value="item" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="面名称" min-width="120">
          <template #default="scope">
            <el-input v-model="scope.row.faceName" placeholder="例如 A面" />
          </template>
        </el-table-column>
        <el-table-column label="工时(小时)" width="150" align="center">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.planHours"
              :precision="2"
              :min="0"
              :step="0.5"
              size="small"
              style="width: 100%"
            />
          </template>
        </el-table-column>
        <el-table-column label="预留时间(小时)" width="170" align="center">
          <template #default="scope">
            <el-input-number
              v-model="scope.row.reserveHours"
              :precision="2"
              :min="0"
              :step="0.5"
              size="small"
              style="width: 100%"
            />
          </template>
        </el-table-column>
        <el-table-column label="程序单" width="90" align="center">
          <template #default="scope">
            <el-checkbox v-model="scope.row.requiresProgramSheet" :true-label="1" :false-label="0" />
          </template>
        </el-table-column>
        <el-table-column label="程序单编码" width="140" align="center">
          <template #default="scope">
            <el-input v-model="scope.row.programRequirementCode" placeholder="A / B / C" />
          </template>
        </el-table-column>
        <el-table-column label="备注" min-width="140">
          <template #default="scope">
            <el-input v-model="scope.row.remark" placeholder="备注" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="center">
          <template #default="scope">
            <el-button link type="danger" icon="Delete" @click="handleRemoveFaceRow(scope.$index)" />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitFaceDialog">确定</el-button>
          <el-button @click="faceDialogVisible = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Process">
import { nextTick, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Rank } from "@element-plus/icons-vue";
import Sortable from "sortablejs";
import {
  addProcess,
  delProcess,
  getAllProcessNumbers,
  getProcess,
  getProcessOperations,
  listProcess,
  updateProcess,
  updateProcessOperations,
} from "@/api/system/process";
import { listOperation } from "@/api/system/operation";

const route = useRoute();
const queryRef = ref();
const processRef = ref();
const processList = ref([]);
const open = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const processOpList = ref([]);
const allOperations = ref([]);
const selectOpOpen = ref(false);
const replaceOpIndex = ref(null);
const opTableRef = ref(null);
const faceDialogVisible = ref(false);
const faceDialogTitle = ref("");
const faceDialogOperationIndex = ref(-1);
const faceFormList = ref([]);
const faceCodeOptions = ["A", "B", "C", "D", "E", "F"];
let sortableInstance = null;

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  processNo: undefined,
  processName: undefined,
  isStandard: undefined,
});

const form = ref({
  id: undefined,
  processNo: undefined,
  processName: undefined,
  isStandard: 0,
  version: undefined,
  totalHours: undefined,
  description: undefined,
});

const rules = {
  processNo: [{ required: true, message: "工艺编号不能为空", trigger: "blur" }],
  processName: [{ required: true, message: "工艺名称不能为空", trigger: "blur" }],
};

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function formatProcessRoute(operations = []) {
  if (!Array.isArray(operations) || operations.length === 0) return "";
  return operations.map((op) => `${op.operationName || "-"}${op.isOutsourceable === 1 ? "(委)" : ""}`).join(" -> ");
}

function newFaceForm(faceCode = "") {
  return {
    id: undefined,
    processOperationId: undefined,
    faceCode,
    faceName: faceCode ? `${faceCode}面` : undefined,
    sequence: 0,
    planHours: 0,
    reserveHours: 0,
    requiresProgramSheet: 0,
    programRequirementCode: faceCode || undefined,
    remark: undefined,
  };
}

function normalizeFace(face = {}, index = 0) {
  const faceCode = (face.faceCode ?? face.face_code ?? "").toString().trim().toUpperCase();
  return {
    id: face.id,
    processOperationId: face.processOperationId ?? face.process_operation_id,
    faceCode,
    faceName: face.faceName ?? face.face_name ?? (faceCode ? `${faceCode}面` : undefined),
    sequence: face.sequence ?? index + 1,
    planHours: Number(face.planHours ?? face.plan_hours ?? 0),
    reserveHours: Number(face.reserveHours ?? face.reserve_hours ?? 0),
    requiresProgramSheet: Number(face.requiresProgramSheet ?? face.requires_program_sheet ?? 0),
    programRequirementCode: face.programRequirementCode ?? face.program_requirement_code ?? (faceCode || undefined),
    remark: face.remark,
  };
}

function normalizeOperation(op = {}, index = 0) {
  return {
    ...op,
    processId: op.processId ?? op.process_id,
    operationId: op.operationId ?? op.operation_id,
    operationName: op.operationName ?? op.operation_name,
    sequence: op.sequence ?? index + 1,
    hours: Number(op.hours ?? 0),
    reserveHours: Number(op.reserveHours ?? op.reserve_hours ?? 0),
    isOutsourceable: Number(op.isOutsourceable ?? op.is_outsourceable ?? 0),
    supportsFaceDetail: Number(op.supportsFaceDetail ?? op.supports_face_detail ?? 0),
    requiresFaceDetail: Number(op.requiresFaceDetail ?? op.requires_face_detail ?? 0),
    faces: Array.isArray(op.faces) ? op.faces.map((item, faceIndex) => normalizeFace(item, faceIndex)) : [],
  };
}

function resolveFaceDetailMode(row = {}) {
  if (Number(row.requiresFaceDetail ?? row.requires_face_detail ?? 0) === 1) {
    return "required";
  }
  if (Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0) === 1) {
    return "optional";
  }
  return "none";
}

function supportsFaceDetail(row = {}) {
  return resolveFaceDetailMode(row) !== "none";
}

function formatFaceDetailMode(mode) {
  const mapping = {
    none: "不拆面",
    optional: "可拆面",
    required: "必须拆面",
  };
  return mapping[mode] || "不拆面";
}

function faceDetailModeTagType(mode) {
  const mapping = {
    none: "info",
    optional: "warning",
    required: "danger",
  };
  return mapping[mode] || "info";
}

function formatFaceSummary(row = {}) {
  const faces = Array.isArray(row.faces) ? row.faces : [];
  if (faces.length) {
    return faces.map((item) => item.faceName || item.faceCode || "-").join(" / ");
  }
  const mode = resolveFaceDetailMode(row);
  if (mode === "required") {
    return "待配置";
  }
  if (mode === "optional") {
    return "可拆面";
  }
  return "不拆面";
}

function getFaceActionLabel(row = {}) {
  if (!supportsFaceDetail(row)) {
    return "不拆面";
  }
  const faces = Array.isArray(row.faces) ? row.faces : [];
  if (faces.length) {
    return "编辑面";
  }
  return resolveFaceDetailMode(row) === "required" ? "去配置" : "配置面";
}

function syncOperationFaceTotals(operation) {
  const faces = Array.isArray(operation?.faces) ? operation.faces : [];
  if (!faces.length) return;
  operation.hours = Number(faces.reduce((sum, item) => sum + Number(item.planHours || 0), 0).toFixed(2));
  operation.reserveHours = Number(faces.reduce((sum, item) => sum + Number(item.reserveHours || 0), 0).toFixed(2));
}

function calculateProcessTotalHours(operations = processOpList.value) {
  return Number(
    (Array.isArray(operations) ? operations : []).reduce(
      (sum, item) => sum + Number(item?.hours || 0),
      0
    ).toFixed(2)
  );
}

function syncProcessTotalHours(operations = processOpList.value) {
  form.value.totalHours = calculateProcessTotalHours(operations);
}

function syncSingleFaceFromOperation(operation) {
  const faces = Array.isArray(operation?.faces) ? operation.faces : [];
  if (faces.length !== 1) return;
  faces[0].planHours = Number(operation?.hours ?? 0);
  faces[0].reserveHours = Number(operation?.reserveHours ?? 0);
}

function handleOperationHoursChange(operation) {
  syncSingleFaceFromOperation(operation);
  syncProcessTotalHours();
}

function handleOperationReserveHoursChange(operation) {
  syncSingleFaceFromOperation(operation);
}

function normalizeFaceBackedOperationForSave(operation) {
  const faces = Array.isArray(operation?.faces) ? operation.faces : [];
  if (faces.length === 1) {
    syncSingleFaceFromOperation(operation);
    return;
  }
  if (faces.length > 1) {
    syncOperationFaceTotals(operation);
  }
}

function queryValue(value) {
  if (Array.isArray(value)) {
    return value[0];
  }
  return value;
}

function parsePositiveInt(value) {
  const raw = queryValue(value);
  if (raw === undefined || raw === null || raw === "") return undefined;
  const parsed = Number(raw);
  if (!Number.isFinite(parsed)) return undefined;
  const result = Math.trunc(parsed);
  return result > 0 ? result : undefined;
}

function parseQueryFlag(value) {
  const raw = String(queryValue(value) ?? "").trim().toLowerCase();
  return raw === "1" || raw === "true" || raw === "yes";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listProcess(queryParams.value);
    processList.value = res?.rows ?? [];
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
  handleQuery();
}

function handleSelectionChange(selection) {
  rows.value = selection;
  ids.value = selection.map((item) => item.id);
  single.value = selection.length !== 1;
  multiple.value = selection.length === 0;
}

function resetForm() {
  processRef.value?.resetFields();
  form.value = {
    id: undefined,
    processNo: undefined,
    processName: undefined,
    isStandard: 0,
    version: undefined,
    totalHours: undefined,
    description: undefined,
  };
  processOpList.value = [];
  faceDialogVisible.value = false;
  faceDialogOperationIndex.value = -1;
  faceFormList.value = [];
}

async function handleAdd() {
  resetForm();
  try {
    const res = await getAllProcessNumbers();
    const processes = Array.isArray(res?.data) ? res.data : [];
    let maxNum = 0;
    for (const processNo of processes) {
      if (processNo && processNo.startsWith("GY")) {
        const num = parseInt(processNo.substring(2));
        if (!Number.isNaN(num) && num > maxNum) {
          maxNum = num;
        }
      }
    }
    form.value.processNo = `GY${String(maxNum + 1).padStart(4, "0")}`;
  } catch (error) {
    console.error("生成工艺编号失败:", error);
    form.value.processNo = "GY0001";
  }
  open.value = true;
  title.value = "新增工艺";
  nextTick(() => {
    initSortable();
  });
}

async function handleUpdate(row) {
  resetForm();
  if (row && typeof row === "object" && row.constructor?.name === "MouseEvent") {
    row = undefined;
  }
  const id = row?.id ?? ids.value[0];
  if (!id) {
    ElMessage.warning("请选择要修改的工艺");
    return;
  }
  const res = await getProcess(id);
  form.value = res?.data ?? res ?? {};
  const opRes = await getProcessOperations(id);
  processOpList.value = (opRes?.data ?? []).map((item, index) => normalizeOperation(item, index));
  syncProcessTotalHours();
  open.value = true;
  title.value = "修改工艺";
  nextTick(() => {
    initSortable();
  });
}

function initSortable() {
  if (sortableInstance) {
    sortableInstance.destroy();
  }
  const tableEl = opTableRef.value?.$el;
  if (!tableEl) return;
  const el = tableEl.querySelector(".el-table__body-wrapper tbody");
  if (!el) return;
  sortableInstance = Sortable.create(el, {
    handle: ".drag-handle",
    animation: 150,
    onEnd: (evt) => {
      const { oldIndex, newIndex } = evt;
      if (oldIndex === newIndex) return;
      const movedItem = processOpList.value.splice(oldIndex, 1)[0];
      processOpList.value.splice(newIndex, 0, movedItem);
    },
  });
}

async function handleAddOperation() {
  replaceOpIndex.value = null;
  const res = await listOperation({ pageNum: 1, pageSize: 1000 });
  allOperations.value = res?.rows ?? [];
  selectOpOpen.value = true;
}

async function handleReplaceOperation(index) {
  replaceOpIndex.value = index;
  const res = await listOperation({ pageNum: 1, pageSize: 1000 });
  allOperations.value = res?.rows ?? [];
  selectOpOpen.value = true;
}

function handleSelectOperation(row) {
  if (!row) return;
  if (replaceOpIndex.value !== null) {
    const exists = processOpList.value.some((item, idx) => item.operationId === row.id && idx !== replaceOpIndex.value);
    if (exists) {
      ElMessage.warning("该工序已存在");
      return;
    }
    processOpList.value[replaceOpIndex.value] = {
      processId: form.value.id,
      operationId: row.id,
      operationName: row.operationName,
      sequence: processOpList.value[replaceOpIndex.value].sequence,
      hours: processOpList.value[replaceOpIndex.value].hours,
      reserveHours: processOpList.value[replaceOpIndex.value].reserveHours,
      isOutsourceable: processOpList.value[replaceOpIndex.value].isOutsourceable,
      supportsFaceDetail: Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0),
      requiresFaceDetail: Number(row.requiresFaceDetail ?? row.requires_face_detail ?? 0),
      faces: Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0) === 1
        ? (processOpList.value[replaceOpIndex.value].faces ?? [])
        : [],
    };
    replaceOpIndex.value = null;
  } else {
    const exists = processOpList.value.some((item) => item.operationId === row.id);
    if (exists) {
      ElMessage.warning("该工序已存在");
      return;
    }
    processOpList.value.push({
      processId: form.value.id,
      operationId: row.id,
      operationName: row.operationName,
      sequence: processOpList.value.length + 1,
      hours: 0,
      reserveHours: 0,
      isOutsourceable: 0,
      supportsFaceDetail: Number(row.supportsFaceDetail ?? row.supports_face_detail ?? 0),
      requiresFaceDetail: Number(row.requiresFaceDetail ?? row.requires_face_detail ?? 0),
      faces: [],
    });
  }
  selectOpOpen.value = false;
}

function handleRemoveOperation(index) {
  processOpList.value.splice(index, 1);
}

function handleEditFaces(index) {
  const operation = processOpList.value[index];
  if (!operation) return;
  if (!supportsFaceDetail(operation)) {
    ElMessage.info("当前工序不按面执行，无需配置面明细");
    return;
  }
  faceDialogOperationIndex.value = index;
  faceDialogTitle.value = `${operation.operationName || "工序"}面明细`;
  faceFormList.value = (operation.faces || []).map((item, faceIndex) => normalizeFace(item, faceIndex));
  faceDialogVisible.value = true;
}

function handleAddFaceRow() {
  faceFormList.value.push(newFaceForm());
}

function handleRemoveFaceRow(index) {
  faceFormList.value.splice(index, 1);
}

function handleFaceCodeChange(row) {
  const faceCode = (row.faceCode || "").toString().trim().toUpperCase();
  row.faceCode = faceCode;
  if (!row.faceName) {
    row.faceName = faceCode ? `${faceCode}面` : undefined;
  }
  if (!row.programRequirementCode) {
    row.programRequirementCode = faceCode || undefined;
  }
}

function submitFaceDialog() {
  const normalizedRows = faceFormList.value.map((item, index) => {
    const row = normalizeFace(item, index);
    row.sequence = index + 1;
    row.faceCode = row.faceCode?.toUpperCase?.() || "";
    row.programRequirementCode = row.programRequirementCode
      ? String(row.programRequirementCode).trim().toUpperCase()
      : row.faceCode || undefined;
    return row;
  });
  const faceCodes = normalizedRows.map((item) => item.faceCode).filter(Boolean);
  if (faceCodes.length !== normalizedRows.length) {
    ElMessage.warning("请先完整选择每一行的面别");
    return;
  }
  if (new Set(faceCodes).size !== faceCodes.length) {
    ElMessage.warning("面别不能重复");
    return;
  }
  const operation = processOpList.value[faceDialogOperationIndex.value];
  if (!operation) {
    faceDialogVisible.value = false;
    return;
  }
  operation.faces = normalizedRows;
  syncOperationFaceTotals(operation);
  faceDialogVisible.value = false;
}

async function submitForm() {
  const valid = await processRef.value?.validate().catch(() => false);
  if (!valid) return;

  processOpList.value.forEach((item) => normalizeFaceBackedOperationForSave(item));
  syncProcessTotalHours();

  const requiredFaceOperation = processOpList.value.find(
    (item) => resolveFaceDetailMode(item) === "required" && (!Array.isArray(item.faces) || item.faces.length === 0)
  );
  if (requiredFaceOperation) {
    ElMessage.warning(`工序“${requiredFaceOperation.operationName || "-"}”必须按面配置，请先补齐面明细`);
    return;
  }

  const isEdit = form.value.id !== undefined;
  const requestFn = isEdit ? updateProcess : addProcess;
  const res = await requestFn(form.value);
  const processId = isEdit ? form.value.id : res?.data?.id;

  if (processId) {
    const opList = processOpList.value.map((op, index) => ({
      ...op,
      processId,
      sequence: index + 1,
      faces: (op.faces || []).map((face, faceIndex) => ({
        ...face,
        processOperationId: undefined,
        sequence: faceIndex + 1,
      })),
    }));
    await updateProcessOperations(processId, opList);
  }

  ElMessage.success(isEdit ? "修改成功" : "新增成功");
  open.value = false;
  getList();
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.processNo || row?.processName || value;
  if (!value) {
    ElMessage.warning("请选择要删除的工艺");
    return;
  }
  ElMessageBox.confirm(`是否确认删除工艺“${label}”？`, "提示", {
    type: "warning",
  })
    .then(() => delProcess(value))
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

async function focusFromQuery() {
  const processId = parsePositiveInt(route.query.focusProcessId ?? route.query.processId);
  if (!processId) {
    return;
  }

  await handleUpdate({ id: processId });

  const shouldOpenFace = parseQueryFlag(route.query.openFaceDetail ?? route.query.openFace);
  if (!shouldOpenFace) {
    return;
  }

  const operationId = parsePositiveInt(route.query.focusOperationId ?? route.query.operationId);
  if (!operationId) {
    return;
  }

  const operationIndex = processOpList.value.findIndex(
    (item) => Number(item.operationId ?? item.operation_id) === operationId
  );
  if (operationIndex < 0) {
    ElMessage.warning("未找到要定位的工序");
    return;
  }

  const operation = processOpList.value[operationIndex];
  if (!supportsFaceDetail(operation)) {
    ElMessage.info("目标工序不支持面明细配置");
    return;
  }

  handleEditFaces(operationIndex);
}

watch(
  processOpList,
  (value) => {
    syncProcessTotalHours(value);
  },
  { deep: true }
);

watch(
  () => [
    route.query.focusProcessId,
    route.query.processId,
    route.query.focusOperationId,
    route.query.operationId,
    route.query.openFaceDetail,
    route.query.openFace,
  ],
  () => {
    void focusFromQuery();
  }
);

onMounted(async () => {
  await getList();
  await focusFromQuery();
});
</script>

<style scoped>
.el-table {
  --el-table-row-height: 44px;
  border-collapse: collapse;
}

.el-table__row:hover {
  background-color: #f5f7fa !important;
}

.el-table__cell {
  padding: 8px 12px;
}

.process-route-text {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.face-summary-cell {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.face-dialog-tip {
  margin-bottom: 12px;
  color: #606266;
  font-size: 13px;
}
</style>

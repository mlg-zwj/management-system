<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="工艺编号" prop="processNo">
        <el-input v-model="queryParams.processNo" placeholder="请输入工艺编号" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="工艺名称" prop="processName">
        <el-input v-model="queryParams.processName" placeholder="请输入工艺名称" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="标准工艺" prop="isStandard">
        <el-select v-model="queryParams.isStandard" placeholder="请选择" clearable style="width: 150px">
          <el-option label="标准" :value="1" />
          <el-option label="自定义" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:process:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['system:process:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:process:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="processList" @selection-change="handleSelectionChange" style="margin-bottom: 20px; width: 100%;">
      <el-table-column type="selection" width="55" align="center" fixed="left" />
      <el-table-column label="工艺编号" align="center" prop="processNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="工艺名称" align="center" prop="processName" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="工艺路线" align="center" min-width="220">
        <template #default="scope">
          <span
            class="process-route-text"
            :title="formatProcessRoute(scope.row.operations)"
          >
            {{ formatProcessRoute(scope.row.operations) || "-" }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="版本" align="center" prop="version" min-width="90" :show-overflow-tooltip="true" />
      <el-table-column label="总工时(小时)" align="center" prop="totalHours" min-width="110" />
      <el-table-column label="工艺类型" align="center" prop="isStandard" min-width="90">
        <template #default="scope">
          <el-tag :type="scope.row.isStandard === 1 ? 'success' : 'info'">
            {{ scope.row.isStandard === 1 ? "标准" : "自定义" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" min-width="135">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" prop="updatedAt" min-width="135">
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

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-form ref="processRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工艺编号" prop="processNo">
              <el-input v-model="form.processNo" placeholder="自动生成" :readonly="false" />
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
                <el-option label="自定义工艺" :value="0" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="工艺描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入工艺描述" />
        </el-form-item>

        <el-divider content-position="left">
          <span style="font-weight: bold;">工序列表</span>
        </el-divider>
        <el-row :gutter="10" class="mb8">
          <el-col :span="1.5">
            <el-button type="primary" plain icon="Plus" @click="handleAddOperation">添加工序</el-button>
          </el-col>
        </el-row>
        <el-table ref="opTableRef" :data="processOpList" border max-height="300" row-key="operationId" style="width: 100%;">
          <el-table-column label="排序" width="60" align="center">
            <template #default>
              <el-icon class="drag-handle" style="cursor: move; font-size: 16px;"><Rank /></el-icon>
            </template>
          </el-table-column>
          <el-table-column label="工序名称" prop="operationName" min-width="150" />
          <el-table-column label="工时(小时)" prop="hours" width="140" align="center">
            <template #default="scope">
              <el-input-number v-model="scope.row.hours" :precision="2" :min="0" :step="0.5" size="small" style="width: 100%" />
            </template>
          </el-table-column>
          <el-table-column label="预留时间(小时)" prop="reserveHours" width="160" align="center">
            <template #default="scope">
              <el-input-number v-model="scope.row.reserveHours" :precision="2" :min="0" :step="0.5" size="small" style="width: 100%" />
            </template>
          </el-table-column>
          <el-table-column label="可委外" prop="isOutsourceable" width="80" align="center">
            <template #default="scope">
              <el-checkbox v-model="scope.row.isOutsourceable" :true-label="1" :false-label="0" />
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="100">
            <template #default="scope">
              <el-button link type="primary" icon="Refresh" @click="handleReplaceOperation(scope.$index)" />
              <el-button link type="danger" icon="Delete" @click="handleRemoveOperation(scope.$index)" />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="选择工序" v-model="selectOpOpen" width="600px" append-to-body>
      <el-table :data="allOperations" highlight-current-row @current-change="handleSelectOperation" style="cursor: pointer;">
        <el-table-column label="工序编号" prop="operationNo" width="120" />
        <el-table-column label="工序名称" prop="operationName" />
        <el-table-column label="描述" prop="description" :show-overflow-tooltip="true" />
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="selectOpOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="Process">
import { onMounted, ref, nextTick } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Rank } from "@element-plus/icons-vue";
import Sortable from "sortablejs";
import { addProcess, delProcess, getProcess, listProcess, updateProcess, getProcessOperations, updateProcessOperations } from "@/api/system/process";
import { listOperation } from "@/api/system/operation";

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
  return operations
    .map((op) => `${op.operationName || "-"}${op.isOutsourceable === 1 ? "(委)" : ""}`)
    .join(" -> ");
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
}

async function handleAdd() {
  resetForm();
  // 自动生成工艺编号
  try {
    const res = await listProcess({ pageNum: 1, pageSize: 1000 });
    const processes = res?.rows ?? [];
    let maxNum = 0;
    for (const process of processes) {
      const processNo = process.processNo;
      if (processNo && processNo.startsWith('GY')) {
        const num = parseInt(processNo.substring(2));
        if (!isNaN(num) && num > maxNum) {
          maxNum = num;
        }
      }
    }
    const newNum = maxNum + 1;
    form.value.processNo = `GY${String(newNum).padStart(4, '0')}`;
  } catch (error) {
    console.error('生成工艺编号失败:', error);
    form.value.processNo = 'GY0001';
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
    ElMessage.warning("请选择一条需要修改的工艺数据");
    return;
  }
  const res = await getProcess(id);
  form.value = res?.data ?? res ?? {};
  const opRes = await getProcessOperations(id);
  processOpList.value = opRes?.data ?? [];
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
  if (tableEl) {
    const el = tableEl.querySelector('.el-table__body-wrapper tbody');
    if (el) {
      sortableInstance = Sortable.create(el, {
        handle: '.drag-handle',
        animation: 150,
        onEnd: (evt) => {
          const { oldIndex, newIndex } = evt;
          if (oldIndex !== newIndex) {
            const movedItem = processOpList.value.splice(oldIndex, 1)[0];
            processOpList.value.splice(newIndex, 0, movedItem);
          }
        }
      });
    }
  }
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
      ElMessage.warning("该工序已添加");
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
    };
    replaceOpIndex.value = null;
  } else {
    const exists = processOpList.value.some(item => item.operationId === row.id);
    if (exists) {
      ElMessage.warning("该工序已添加");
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
    });
  }
  selectOpOpen.value = false;
}

function handleRemoveOperation(index) {
  processOpList.value.splice(index, 1);
}

async function submitForm() {
  const valid = await processRef.value?.validate().catch(() => false);
  if (!valid) return;

  const isEdit = form.value.id !== undefined;
  const requestFn = isEdit ? updateProcess : addProcess;

  const res = await requestFn(form.value);
  const processId = isEdit ? form.value.id : res?.data?.id;

  if (processOpList.value.length > 0 && processId) {
    const opList = processOpList.value.map((op, index) => ({
      ...op,
      processId: processId,
      sequence: index + 1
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
    ElMessage.warning("请选择需要删除的工艺数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除工艺"${label}"？`, "提示", {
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

onMounted(getList);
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
</style>

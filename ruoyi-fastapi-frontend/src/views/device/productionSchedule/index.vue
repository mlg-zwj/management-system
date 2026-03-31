<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="排产单号" prop="scheduleNo">
        <el-input
          v-model="queryParams.scheduleNo"
          placeholder="请输入排产单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
          <el-option label="草稿" value="draft" />
          <el-option label="已确认" value="confirmed" />
          <el-option label="执行中" value="executing" />
          <el-option label="已完成" value="completed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:productionSchedule:add']">新增排产</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:productionSchedule:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="scheduleList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="排产单号" align="center" prop="scheduleNo" width="160" />
      <el-table-column label="排产日期" align="center" prop="scheduleDate" width="120">
        <template #default="scope">
          {{ formatDate(scope.row.scheduleDate) }}
        </template>
      </el-table-column>
      <el-table-column label="模具总数" align="center" prop="totalMolds" width="100" />
      <el-table-column label="总工时" align="center" prop="totalHours" width="100" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'draft'" type="info">草稿</el-tag>
          <el-tag v-else-if="scope.row.status === 'confirmed'" type="success">已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 'executing'" type="warning">执行中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
          <el-tag v-else-if="scope.row.status === 'cancelled'" type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="备注" align="center" prop="remark" min-width="150" :show-overflow-tooltip="true" />
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          {{ formatDateTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="200">
        <template #default="scope">
          <el-tooltip content="查看明细" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleViewDetails(scope.row)" v-hasPermi="['system:productionSchedule:query']" />
          </el-tooltip>
          <el-tooltip content="确认" placement="top" v-if="scope.row.status === 'draft'">
            <el-button link type="primary" icon="Check" @click.stop="handleConfirm(scope.row)" v-hasPermi="['system:productionSchedule:edit']" />
          </el-tooltip>
          <el-tooltip content="取消" placement="top" v-if="scope.row.status === 'draft' || scope.row.status === 'confirmed'">
            <el-button link type="primary" icon="Close" @click.stop="handleCancel(scope.row)" v-hasPermi="['system:productionSchedule:edit']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 'draft' || scope.row.status === 'cancelled'">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:productionSchedule:remove']" />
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
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="排产日期" prop="scheduleDate">
              <el-date-picker
                v-model="form.scheduleDate"
                type="date"
                placeholder="选择排产日期"
                style="width: 100%"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="备注" prop="remark">
              <el-input v-model="form.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-divider content-position="left">待排产模具列表（物料已齐套）</el-divider>
        
        <el-table :data="availableMolds" @selection-change="handleMoldSelectionChange" max-height="300">
          <el-table-column type="selection" width="55" align="center" />
          <el-table-column label="模具编号" align="center" prop="moldNo" width="140" />
          <el-table-column label="模具名称" align="center" prop="moldName" min-width="180" />
          <el-table-column label="物料齐套日期" align="center" prop="materialCompleteDate" width="160">
            <template #default="scope">
              {{ formatDateTime(scope.row.materialCompleteDate) }}
            </template>
          </el-table-column>
          <el-table-column label="优先级" align="center" prop="priority" width="100">
            <template #default="scope">
              <el-input-number v-model="scope.row.priority" :min="1" :max="99" size="small" style="width: 80px" />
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

    <el-dialog title="排产明细" v-model="detailOpen" width="1100px" append-to-body>
      <el-table :data="detailList" v-loading="detailLoading">
        <el-table-column label="序号" align="center" type="index" width="60" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="模具名称" align="center" prop="moldName" min-width="150" />
        <el-table-column label="工序名称" align="center" prop="operationName" width="120" />
        <el-table-column label="分配设备" align="center" prop="equipmentName" width="120" />
        <el-table-column label="优先级" align="center" prop="priority" width="80" />
        <el-table-column label="计划开始" align="center" prop="plannedStartTime" width="160">
          <template #default="scope">
            {{ formatDateTime(scope.row.plannedStartTime) }}
          </template>
        </el-table-column>
        <el-table-column label="计划结束" align="center" prop="plannedEndTime" width="160">
          <template #default="scope">
            {{ formatDateTime(scope.row.plannedEndTime) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 'pending'" type="info">待生产</el-tag>
            <el-tag v-else-if="scope.row.status === 'started'" type="warning">生产中</el-tag>
            <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
            <el-tag v-else-if="scope.row.status === 'cancelled'" type="danger">已取消</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="150">
          <template #default="scope">
            <el-tooltip content="开始生产" placement="top" v-if="scope.row.status === 'pending'">
              <el-button link type="primary" icon="VideoPlay" @click.stop="handleStartProduction(scope.row)" />
            </el-tooltip>
            <el-tooltip content="完成生产" placement="top" v-if="scope.row.status === 'started'">
              <el-button link type="primary" icon="CircleCheck" @click.stop="handleCompleteProduction(scope.row)" />
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="ProductionSchedule">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  listProductionSchedule,
  getProductionSchedule,
  addProductionSchedule,
  delProductionSchedule,
  confirmProductionSchedule,
  cancelProductionSchedule,
  getAvailableMolds,
  getScheduleDetails,
  startProduction,
  completeProduction,
} from "@/api/system/productionSchedule";

const queryRef = ref();
const formRef = ref();
const scheduleList = ref([]);
const availableMolds = ref([]);
const detailList = ref([]);
const open = ref(false);
const detailOpen = ref(false);
const loading = ref(false);
const detailLoading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const selectedMolds = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  scheduleNo: undefined,
  status: undefined,
});

const form = ref({
  id: undefined,
  scheduleDate: undefined,
  remark: undefined,
});

const rules = {
  scheduleDate: [{ required: true, message: "排产日期不能为空", trigger: "change" }],
};

function formatDate(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function formatDateTime(date) {
  if (!date) return "";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listProductionSchedule(queryParams.value);
    scheduleList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

async function loadAvailableMolds() {
  try {
    const res = await getAvailableMolds();
    availableMolds.value = res?.data ?? [];
  } catch (e) {
    availableMolds.value = [];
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

function handleMoldSelectionChange(selection) {
  selectedMolds.value = selection;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = {
    id: undefined,
    scheduleDate: undefined,
    remark: undefined,
  };
  selectedMolds.value = [];
}

async function handleAdd() {
  resetForm();
  await loadAvailableMolds();
  open.value = true;
  title.value = "新增排产计划";
}

async function handleViewDetails(row) {
  detailLoading.value = true;
  detailOpen.value = true;
  try {
    const res = await getScheduleDetails(row.id);
    detailList.value = res?.data ?? [];
  } finally {
    detailLoading.value = false;
  }
}

async function handleConfirm(row) {
  ElMessageBox.confirm(`是否确认排产单"${row.scheduleNo}"？确认后将开始执行排产计划。`, "提示", {
    type: "warning",
  })
    .then(() => confirmProductionSchedule(row.id))
    .then(() => {
      ElMessage.success("确认成功");
      getList();
    })
    .catch(() => {});
}

async function handleCancel(row) {
  ElMessageBox.confirm(`是否取消排产单"${row.scheduleNo}"？`, "提示", {
    type: "warning",
  })
    .then(() => cancelProductionSchedule(row.id))
    .then(() => {
      ElMessage.success("取消成功");
      getList();
    })
    .catch(() => {});
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    if (selectedMolds.value.length === 0) {
      ElMessage.warning("请选择至少一个模具进行排产");
      return;
    }
    await addProductionSchedule({
      scheduleDate: form.value.scheduleDate,
      remark: form.value.remark,
      molds: selectedMolds.value.map((m, index) => ({
        moldId: m.id,
        moldNo: m.moldNo,
        moldName: m.moldName,
        priority: m.priority || index + 1,
      })),
    });
    ElMessage.success("新增成功");
    open.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.scheduleNo || ids.value.join("、") || value;
  if (!value) {
    ElMessage.warning("请选择需要删除的排产计划数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除排产单号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delProductionSchedule(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

async function handleStartProduction(row) {
  await startProduction(row.id);
  ElMessage.success("开始生产成功");
  const res = await getScheduleDetails(row.scheduleId);
  detailList.value = res?.data ?? [];
}

async function handleCompleteProduction(row) {
  await completeProduction(row.id);
  ElMessage.success("完成生产成功");
  const res = await getScheduleDetails(row.scheduleId);
  detailList.value = res?.data ?? [];
}

function cancel() {
  open.value = false;
  resetForm();
}

onMounted(getList);
</script>

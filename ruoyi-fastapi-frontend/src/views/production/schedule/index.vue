<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="排产单号" prop="scheduleNo">
        <el-input
          v-model="queryParams.scheduleNo"
          placeholder="请输入排产单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="排产日期" prop="scheduleDate">
        <el-date-picker
          v-model="queryParams.scheduleDate"
          type="date"
          placeholder="选择日期"
          value-format="YYYY-MM-DD"
          style="width: 200px"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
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

    <el-row :gutter="10" class="mb8" style="margin-bottom: 15px;">
      <el-col :span="1.5">
        <el-button
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['production:schedule:add']"
        >新增排产</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['production:schedule:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <div class="trigger-panel">
      <div class="trigger-panel-header">
        <div>
          <div class="trigger-panel-title">排产触发事件</div>
          <div class="trigger-panel-desc">采购入库后物料齐套的模具会出现在这里，先人工确认再排产。</div>
        </div>
        <el-button link type="primary" icon="Refresh" @click="getTriggerEventList">刷新</el-button>
      </div>
      <el-table v-loading="triggerLoading" :data="triggerEventList" border size="small" empty-text="暂无待处理事件">
        <el-table-column label="事件" align="center" prop="eventType" width="130">
          <template #default="scope">
            <el-tag type="success" v-if="scope.row.eventType === 'material.complete'">物料齐套</el-tag>
            <el-tag type="info" v-else>{{ scope.row.eventType || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="模具号" align="center" prop="moldNo" width="140" />
        <el-table-column label="模具名称" align="center" prop="moldName" min-width="160" show-overflow-tooltip />
        <el-table-column label="来源单据" align="center" prop="sourceNo" width="150" />
        <el-table-column label="说明" align="left" prop="remark" min-width="260" show-overflow-tooltip />
        <el-table-column label="触发时间" align="center" prop="createdAt" width="160">
          <template #default="scope">
            <span>{{ parseTime(scope.row.createdAt) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="150">
          <template #default="scope">
            <el-button link type="primary" @click="handleTriggerEvent(scope.row)">已处理</el-button>
            <el-button link type="danger" @click="ignoreTriggerEvent(scope.row)">忽略</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-table v-loading="loading" :data="scheduleList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="排产单号" align="center" prop="scheduleNo" width="180" />
      <el-table-column label="排产日期" align="center" prop="scheduleDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.scheduleDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="模具数量" align="center" prop="totalMolds" width="100" />
      <el-table-column label="总工时" align="center" prop="totalHours" width="100">
        <template #default="scope">
          <span>{{ scope.row.totalHours }} 小时</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'draft'" type="info">草稿</el-tag>
          <el-tag v-else-if="scope.row.status === 'confirmed'" type="primary">已确认</el-tag>
          <el-tag v-else-if="scope.row.status === 'executing'" type="warning">执行中</el-tag>
          <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="备注" align="center" prop="remark" :show-overflow-tooltip="true" />
      <el-table-column label="操作" align="center" width="250" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="查看明细" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['production:schedule:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="编辑" placement="top" v-if="scope.row.status === 'draft'">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['production:schedule:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="确认" placement="top" v-if="scope.row.status === 'draft'">
            <el-button link type="primary" icon="Check" @click="handleConfirm(scope.row)" v-hasPermi="['production:schedule:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="取消" placement="top" v-if="scope.row.status === 'confirmed'">
            <el-button link type="primary" icon="Close" @click="handleCancel(scope.row)" v-hasPermi="['production:schedule:execute']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 'draft' || scope.row.status === 'cancelled'">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['production:schedule:remove']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="500px" append-to-body>
      <el-form ref="scheduleFormRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="排产日期" prop="scheduleDate">
          <el-date-picker
            v-model="form.scheduleDate"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="排产明细" v-model="detailOpen" width="1200px" append-to-body>
      <el-row :gutter="10" class="mb8" style="margin-bottom: 15px;">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" @click="handleAddDetail" v-if="scheduleDetail.status === 'draft'">添加明细</el-button>
        </el-col>
        <el-col :span="1.5">
          <el-button type="success" plain icon="Check" @click="handleAutoSchedule" v-if="scheduleDetail.status === 'draft'">自动排产</el-button>
        </el-col>
        <el-col :span="1.5">
          <el-button type="info" plain icon="Calendar" @click="handleShowGantt">查看甘特图</el-button>
        </el-col>
      </el-row>
      <el-table v-loading="detailLoading" :data="detailList">
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
        <el-table-column label="零件" align="center" prop="partName" width="120" />
        <el-table-column label="工序" align="center" prop="operationName" width="120" />
        <el-table-column label="分配设备" align="center" prop="equipmentName" width="120" />
        <el-table-column label="分配人员" align="center" prop="workerName" width="100" />
        <el-table-column label="优先级" align="center" prop="priority" width="80" />
        <el-table-column label="工时" align="center" prop="hours" width="80">
          <template #default="scope">
            <span>{{ scope.row.hours }}h</span>
          </template>
        </el-table-column>
        <el-table-column label="计划开始" align="center" prop="plannedStartTime" width="160">
          <template #default="scope">
            <span>{{ parseTime(scope.row.plannedStartTime) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="计划结束" align="center" prop="plannedEndTime" width="160">
          <template #default="scope">
            <span>{{ parseTime(scope.row.plannedEndTime) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" align="center" prop="status" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 'pending'" type="info">待开工</el-tag>
            <el-tag v-else-if="scope.row.status === 'running'" type="warning">进行中</el-tag>
            <el-tag v-else-if="scope.row.status === 'paused'" type="danger">暂停</el-tag>
            <el-tag v-else-if="scope.row.status === 'completed'" type="success">已完成</el-tag>
            <el-tag v-else type="info">已取消</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="设变影响" align="center" width="120">
          <template #default="scope">
            <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger">待复核</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="150" v-if="scheduleDetail.status === 'draft'">
          <template #default="scope">
            <el-button link type="primary" icon="Edit" @click="handleEditDetail(scope.row)">编辑</el-button>
            <el-button link type="primary" icon="Delete" @click="handleDelDetail(scope.row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog title="添加排产明细" v-model="detailFormOpen" width="600px" append-to-body>
      <el-form ref="detailFormRef" :model="detailForm" :rules="detailRules" label-width="100px">
        <el-form-item label="选择模具" prop="moldId">
          <el-select v-model="detailForm.moldId" placeholder="请选择模具" style="width: 100%" filterable @change="handleMoldChange">
            <el-option
              v-for="item in availableMolds"
              :key="item.id"
              :label="item.moldNo + ' - ' + item.moldName + '（可排产零件' + (item.selectablePartCount || 0) + '）'"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="选择零件" prop="partId">
          <el-select v-model="detailForm.partId" placeholder="请选择零件" style="width: 100%" filterable @change="handlePartChange">
            <el-option
              v-for="item in partOptions"
              :key="item.id"
              :label="item.partNo + ' - ' + item.partName"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="选择工序" prop="operationId">
          <el-select v-model="detailForm.operationId" placeholder="请选择工序" style="width: 100%" filterable @change="handleOperationChange">
            <el-option
              v-for="item in operationOptions"
              :key="item.operationId"
              :label="(item.operationNo ? item.operationNo + ' - ' : '') + item.operationName"
              :value="item.operationId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="分配设备" prop="equipmentId">
          <el-select v-model="detailForm.equipmentId" placeholder="请选择设备" style="width: 100%" filterable>
            <el-option
              v-for="item in equipmentOptions"
              :key="item.id"
              :label="item.equipmentName"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-input-number v-model="detailForm.priority" :min="0" :max="100" />
        </el-form-item>
        <el-form-item label="工时(小时)" prop="hours">
          <el-input-number v-model="detailForm.hours" :min="0" :precision="1" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitDetailForm">确 定</el-button>
          <el-button @click="detailFormOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="甘特图" v-model="ganttOpen" width="1400px" append-to-body>
      <div class="gantt-container">
        <div class="gantt-header">
          <span>排产时间范围: {{ ganttData.startTime }} ~ {{ ganttData.endTime }}</span>
          <span style="margin-left: 20px;">总任务数: {{ ganttData.totalTasks }}</span>
        </div>
        <div class="gantt-chart">
          <div class="gantt-row gantt-header-row">
            <div class="gantt-cell gantt-equipment-header">设备</div>
            <div class="gantt-cell gantt-timeline-header">
              <div class="timeline-labels">
                <span v-for="(label, index) in timelineLabels" :key="index" class="timeline-label">{{ label }}</span>
              </div>
            </div>
          </div>
          <div v-for="(equipment, eqIndex) in ganttData.equipment" :key="eqIndex" class="gantt-row">
            <div class="gantt-cell gantt-equipment-name">{{ equipment.name }}</div>
            <div class="gantt-cell gantt-tasks">
              <div
                v-for="(task, taskIndex) in equipment.tasks"
                :key="taskIndex"
                class="gantt-task"
                :style="getTaskStyle(task)"
                :title="getTaskTooltip(task)"
              >
                <span class="task-text">{{ task.partNo }}-{{ task.operationName }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="ganttOpen = false">关 闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProductionSchedule">
import { listProductionSchedule, getProductionSchedule, addProductionSchedule, updateProductionSchedule, delProductionSchedule, confirmProductionSchedule, cancelProductionSchedule, getAvailableMolds, getScheduleDetails, addScheduleDetail, updateScheduleDetail, delScheduleDetail, autoSchedule, generateGantt } from "@/api/production/schedule";
import { handleScheduleTriggerEvent, ignoreScheduleTriggerEvent, listScheduleTriggerEvent } from "@/api/schedule/triggerEvent";
import { getProcessOperations } from "@/api/system/process";
import { listEquipment } from "@/api/system/equipment";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();

const scheduleList = ref([]);
const detailList = ref([]);
const triggerEventList = ref([]);
const availableMolds = ref([]);
const partOptions = ref([]);
const operationOptions = ref([]);
const equipmentOptions = ref([]);
const open = ref(false);
const detailOpen = ref(false);
const detailFormOpen = ref(false);
const ganttOpen = ref(false);
const loading = ref(true);
const detailLoading = ref(false);
const triggerLoading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const ids = ref([]);
const multiple = ref(true);
const scheduleDetail = ref({});
const ganttData = ref({ equipment: [], totalTasks: 0, startTime: '', endTime: '' });
const timelineLabels = ref([]);

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    scheduleNo: undefined,
    scheduleDate: undefined,
    status: undefined
  },
  form: {},
  detailForm: {}
});

const { queryParams, form, detailForm } = toRefs(data);

const rules = {
  scheduleDate: [
    { required: true, message: "排产日期不能为空", trigger: "change" }
  ]
};

const detailRules = {
  moldId: [
    { required: true, message: "模具不能为空", trigger: "change" }
  ],
  partId: [
    { required: true, message: "零件不能为空", trigger: "change" }
  ],
  operationId: [
    { required: true, message: "工序不能为空", trigger: "change" }
  ]
};

function getList() {
  loading.value = true;
  listProductionSchedule(queryParams.value).then(response => {
    scheduleList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function getTriggerEventList() {
  triggerLoading.value = true;
  listScheduleTriggerEvent({ pageNum: 1, pageSize: 20, status: "pending" }).then(response => {
    triggerEventList.value = response.rows || [];
    triggerLoading.value = false;
  }).catch(() => {
    triggerLoading.value = false;
  });
}

function getEquipmentList() {
  listEquipment({ pageNum: 1, pageSize: 1000 }).then(response => {
    equipmentOptions.value = response.rows || [];
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  multiple.value = !selection.length;
}

function resetForm() {
  form.value = {
    id: undefined,
    scheduleDate: undefined,
    remark: undefined
  };
  proxy.resetForm("scheduleFormRef");
}

function handleAdd() {
  resetForm();
  open.value = true;
  title.value = "新增排产计划";
}

function handleUpdate(row) {
  resetForm();
  getProductionSchedule(row.id).then(response => {
    form.value = response;
    open.value = true;
    title.value = "修改排产计划";
  });
}

function submitForm() {
  proxy.$refs["scheduleFormRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateProductionSchedule(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addProductionSchedule(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function handleDelete(row) {
  const scheduleIds = row.id || ids.value.join(',');
  ElMessageBox.confirm('是否确认删除选中的排产计划?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delProductionSchedule(scheduleIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function handleConfirm(row) {
  ElMessageBox.confirm('确认后将开始执行排产计划，是否确认?', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return confirmProductionSchedule(row.id);
  }).then(() => {
    getList();
    ElMessage.success("确认成功");
  }).catch(() => {});
}

function handleCancel(row) {
  ElMessageBox.confirm('是否取消该排产计划?', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return cancelProductionSchedule(row.id);
  }).then(() => {
    getList();
    ElMessage.success("取消成功");
  }).catch(() => {});
}

function handleTriggerEvent(row) {
  ElMessageBox.confirm(`确认已处理"${row.moldNo || row.moldName || row.id}"的排产触发事件？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'success'
  }).then(() => {
    return handleScheduleTriggerEvent(row.id, { handledRemark: '已在排产页面处理' });
  }).then(() => {
    ElMessage.success('事件已处理');
    getTriggerEventList();
  }).catch(() => {});
}

function ignoreTriggerEvent(row) {
  ElMessageBox.confirm(`是否忽略"${row.moldNo || row.moldName || row.id}"的排产触发事件？`, '提示', {
    confirmButtonText: '忽略',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    return ignoreScheduleTriggerEvent(row.id, { handledRemark: '排产页面忽略' });
  }).then(() => {
    ElMessage.success('事件已忽略');
    getTriggerEventList();
  }).catch(() => {});
}

function handleDetail(row) {
  scheduleDetail.value = row;
  detailLoading.value = true;
  detailOpen.value = true;
  getScheduleDetails(row.id).then(response => {
    detailList.value = response.data || [];
    detailLoading.value = false;
  }).catch(() => {
    detailLoading.value = false;
  });
}

function resetDetailForm() {
  detailForm.value = {
    scheduleId: undefined,
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    partId: undefined,
    partNo: undefined,
    partName: undefined,
    processId: undefined,
    processName: undefined,
    operationId: undefined,
    operationName: undefined,
    equipmentId: undefined,
    equipmentName: undefined,
    priority: 0,
    hours: 0
  };
  proxy.resetForm("detailFormRef");
}

function handleAddDetail() {
  resetDetailForm();
  detailForm.value.scheduleId = scheduleDetail.value.id;
  getAvailableMolds().then(response => {
    availableMolds.value = response.data || [];
  });
  getEquipmentList();
  detailFormOpen.value = true;
}

function handleMoldChange(moldId) {
  const mold = availableMolds.value.find(m => m.id === moldId);
  if (mold) {
    detailForm.value.moldNo = mold.moldNo;
    detailForm.value.moldName = mold.moldName;
    partOptions.value = mold.parts || [];
  } else {
    detailForm.value.moldNo = undefined;
    detailForm.value.moldName = undefined;
    partOptions.value = [];
  }
  detailForm.value.partId = undefined;
  detailForm.value.partNo = undefined;
  detailForm.value.partName = undefined;
  detailForm.value.processId = undefined;
  detailForm.value.processName = undefined;
  detailForm.value.operationId = undefined;
  detailForm.value.operationName = undefined;
  operationOptions.value = [];
  detailForm.value.hours = 0;
}

function handleEditDetail(row) {
  resetDetailForm();
  detailForm.value = { ...row };
  getAvailableMolds().then(async (response) => {
    availableMolds.value = response.data || [];
    const mold = availableMolds.value.find(item => item.id === detailForm.value.moldId);
    partOptions.value = mold?.parts || [];
    await handlePartChange(detailForm.value.partId, { keepOperationSelection: true });
  });
  getEquipmentList();
  detailFormOpen.value = true;
}

function handlePartChange(partId, options = {}) {
  const selectedPart = partOptions.value.find(item => item.id === partId);
  detailForm.value.partNo = selectedPart?.partNo;
  detailForm.value.partName = selectedPart?.partName;
  detailForm.value.processId = selectedPart?.processId;
  detailForm.value.processName = selectedPart?.processName;

  if (!selectedPart?.processId) {
    operationOptions.value = [];
    detailForm.value.operationId = undefined;
    detailForm.value.operationName = undefined;
    if (!options.keepOperationSelection) {
      detailForm.value.hours = 0;
    }
    return Promise.resolve();
  }

  return getProcessOperations(selectedPart.processId).then((response) => {
    operationOptions.value = (response.data || []).map((item) => ({
      operationId: item.operationId ?? item.id,
      operationNo: item.operationNo,
      operationName: item.operationName,
      hours: item.hours,
      sequence: item.sequence
    }));

    if (options.keepOperationSelection) {
      handleOperationChange(detailForm.value.operationId, { keepHours: true });
      return;
    }

    detailForm.value.operationId = undefined;
    detailForm.value.operationName = undefined;
    detailForm.value.hours = 0;
  });
}

function handleOperationChange(operationId, options = {}) {
  const selectedOperation = operationOptions.value.find(item => item.operationId === operationId);
  detailForm.value.operationName = selectedOperation?.operationName;
  if (selectedOperation && !options.keepHours) {
    detailForm.value.hours = Number(selectedOperation.hours || 0);
  }
}

function submitDetailForm() {
  proxy.$refs["detailFormRef"].validate(valid => {
    if (valid) {
      const mold = availableMolds.value.find(m => m.id === detailForm.value.moldId);
      if (mold) {
        detailForm.value.moldNo = mold.moldNo;
        detailForm.value.moldName = mold.moldName;
      }
      const equipment = equipmentOptions.value.find(e => e.id === detailForm.value.equipmentId);
      if (equipment) {
        detailForm.value.equipmentName = equipment.equipmentName;
      }
      const operation = operationOptions.value.find(o => o.operationId === detailForm.value.operationId);
      if (operation && !detailForm.value.operationName) {
        detailForm.value.operationName = operation.operationName;
      }
      const request = detailForm.value.id ? updateScheduleDetail(detailForm.value) : addScheduleDetail(detailForm.value);
      request.then(() => {
        ElMessage.success(detailForm.value.id ? "修改成功" : "添加成功");
        detailFormOpen.value = false;
        getScheduleDetails(scheduleDetail.value.id).then(res => {
          detailList.value = res.data || [];
        });
      });
    }
  });
}

function handleDelDetail(row) {
  ElMessageBox.confirm('是否确认删除该明细?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delScheduleDetail(row.id);
  }).then(() => {
    getScheduleDetails(scheduleDetail.value.id).then(res => {
      detailList.value = res.data || [];
    });
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function handleAutoSchedule() {
  ElMessageBox.confirm('是否执行自动排产？这将根据算法自动分配设备和时间。', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'info'
  }).then(() => {
    const moldIds = [...new Set(detailList.value.map(d => d.moldId))];
    autoSchedule({ moldIds: moldIds }).then(response => {
      if (response.data.success) {
        ElMessage.success(response.data.message);
        getScheduleDetails(scheduleDetail.value.id).then(res => {
          detailList.value = res.data || [];
        });
      } else {
        ElMessage.warning(response.data.message);
        if (response.data.conflicts && response.data.conflicts.length > 0) {
          const conflictMsg = response.data.conflicts.map(c => `${c.partNo} - ${c.operationName}: ${c.reason}`).join('\n');
          ElMessageBox.alert(conflictMsg, '排产冲突', { type: 'warning' });
        }
      }
    });
  }).catch(() => {});
}

function handleShowGantt() {
  const moldIds = [...new Set(detailList.value.map(d => d.moldId))];
  generateGantt({ moldIds: moldIds }).then(response => {
    ganttData.value = response.data;
    generateTimelineLabels();
    ganttOpen.value = true;
  });
}

function generateTimelineLabels() {
  if (!ganttData.value.startTime || !ganttData.value.endTime) {
    timelineLabels.value = [];
    return;
  }
  const start = new Date(ganttData.value.startTime);
  const end = new Date(ganttData.value.endTime);
  const labels = [];
  const current = new Date(start);
  while (current <= end) {
    labels.push(`${current.getMonth() + 1}/${current.getDate()}`);
    current.setDate(current.getDate() + 1);
  }
  timelineLabels.value = labels;
}

function getTaskStyle(task) {
  if (!task.start || !task.end || !ganttData.value.startTime || !ganttData.value.endTime) {
    return {};
  }
  const totalStart = new Date(ganttData.value.startTime).getTime();
  const totalEnd = new Date(ganttData.value.endTime).getTime();
  const taskStart = new Date(task.start).getTime();
  const taskEnd = new Date(task.end).getTime();
  const totalDuration = totalEnd - totalStart;
  const left = ((taskStart - totalStart) / totalDuration) * 100;
  const width = ((taskEnd - taskStart) / totalDuration) * 100;
  const colors = ['#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399'];
  const colorIndex = task.priority % colors.length;
  return {
    left: `${Math.max(0, left)}%`,
    width: `${Math.min(100 - left, width)}%`,
    backgroundColor: colors[colorIndex]
  };
}

function getTaskTooltip(task) {
  return `${task.moldNo} - ${task.partName}\n工序: ${task.operationName}\n开始: ${task.start}\n结束: ${task.end}`;
}

getList();
getTriggerEventList();
</script>

<style scoped>
.trigger-panel {
  margin-bottom: 16px;
}

.trigger-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 8px;
}

.trigger-panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.trigger-panel-desc {
  margin-top: 4px;
  font-size: 13px;
  color: #606266;
}

.gantt-container {
  padding: 10px;
}

.gantt-header {
  margin-bottom: 15px;
  font-size: 14px;
  color: #606266;
}

.gantt-chart {
  border: 1px solid #EBEEF5;
  border-radius: 4px;
  overflow: hidden;
}

.gantt-row {
  display: flex;
  border-bottom: 1px solid #EBEEF5;
}

.gantt-row:last-child {
  border-bottom: none;
}

.gantt-header-row {
  background-color: #F5F7FA;
  font-weight: bold;
}

.gantt-cell {
  padding: 10px;
}

.gantt-equipment-header {
  width: 150px;
  border-right: 1px solid #EBEEF5;
}

.gantt-equipment-name {
  width: 150px;
  border-right: 1px solid #EBEEF5;
  background-color: #FAFAFA;
  font-weight: 500;
}

.gantt-timeline-header {
  flex: 1;
}

.timeline-labels {
  display: flex;
  justify-content: space-between;
}

.timeline-label {
  font-size: 12px;
  color: #909399;
}

.gantt-tasks {
  flex: 1;
  position: relative;
  min-height: 40px;
  background: linear-gradient(90deg, transparent 99%, #EBEEF5 99%);
  background-size: 14.28% 100%;
}

.gantt-task {
  position: absolute;
  top: 5px;
  height: 30px;
  border-radius: 4px;
  color: #fff;
  font-size: 12px;
  display: flex;
  align-items: center;
  padding: 0 8px;
  cursor: pointer;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.gantt-task:hover {
  opacity: 0.8;
}

.task-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>

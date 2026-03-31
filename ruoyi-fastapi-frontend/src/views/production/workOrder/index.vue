<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="工单号" prop="orderNo">
        <el-input
          v-model="queryParams.orderNo"
          placeholder="请输入工单号"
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
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待开工" :value="0" />
          <el-option label="进行中" :value="1" />
          <el-option label="暂停" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['production:workOrder:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['production:workOrder:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['production:workOrder:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="workOrderList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="工单号" align="center" prop="orderNo" width="150" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="零件名称" align="center" prop="partName" width="120" />
      <el-table-column label="工序名称" align="center" prop="operationName" :show-overflow-tooltip="true" />
      <el-table-column label="设备名称" align="center" prop="equipmentName" width="120" />
      <el-table-column label="分配人员" align="center" prop="workerName" width="100" />
      <el-table-column label="计划数量" align="center" prop="planQuantity" width="100" />
      <el-table-column label="完成数量" align="center" prop="completedQuantity" width="100" />
      <el-table-column label="合格数量" align="center" prop="qualifiedQuantity" width="100" />
      <el-table-column label="进度" align="center" prop="progress" width="80">
        <template #default="scope">
          <el-progress :percentage="scope.row.progress" :stroke-width="10" />
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待开工</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">进行中</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="warning">暂停</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" align="center" prop="priority" width="80">
        <template #default="scope">
          <el-tag :type="scope.row.priority >= 5 ? 'danger' : scope.row.priority >= 3 ? 'warning' : 'info'" size="small">
            {{ scope.row.priority }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="计划开始" align="center" prop="planStartTime" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.planStartTime, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="计划结束" align="center" prop="planEndTime" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.planEndTime, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="220" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="报工" placement="top" v-if="scope.row.status !== 3 && scope.row.status !== 4">
            <el-button link type="primary" icon="EditPen" @click="handleReport(scope.row)" v-hasPermi="['production:workReport:add']"></el-button>
          </el-tooltip>
          <el-tooltip content="发起设变" placement="top">
            <el-button link type="primary" icon="Warning" @click="handleDesignChange(scope.row)" v-hasPermi="['designChange:apply:add']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['production:workOrder:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['production:workOrder:remove']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="800px" append-to-body>
      <el-form ref="workOrderRef" :model="form" :rules="rules" label-width="120px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具" prop="moldId">
              <el-input v-model="form.moldName" placeholder="选择模具" disabled>
                <template #append>
                  <el-button icon="Search" @click="selectMold"></el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件" prop="partId">
              <el-input v-model="form.partName" placeholder="选择零件" disabled>
                <template #append>
                  <el-button icon="Search" @click="selectPart"></el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="工序" prop="operationId">
              <el-input v-model="form.operationName" placeholder="选择工序" disabled>
                <template #append>
                  <el-button icon="Search" @click="selectOperation"></el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="分配设备" prop="equipmentId">
              <el-input v-model="form.equipmentName" placeholder="选择设备" disabled>
                <template #append>
                  <el-button icon="Search" @click="selectEquipment"></el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="分配人员" prop="workerId">
              <el-input v-model="form.workerName" placeholder="选择人员" disabled>
                <template #append>
                  <el-button icon="Search" @click="selectWorker"></el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划数量" prop="planQuantity">
              <el-input-number v-model="form.planQuantity" :min="0" :precision="0" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始时间" prop="planStartTime">
              <el-date-picker clearable v-model="form.planStartTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划结束时间" prop="planEndTime">
              <el-date-picker clearable v-model="form.planEndTime" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" placeholder="请选择" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划工时(小时)" prop="planHours">
              <el-input-number v-model="form.planHours" :min="0" :precision="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-rate v-model="form.priority" :max="10" show-score />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="reportTitle" v-model="reportOpen" width="600px" append-to-body>
      <el-form ref="reportRef" :model="reportForm" :rules="reportRules" label-width="120px">
        <el-form-item label="工单号">
          <el-input v-model="reportForm.orderNo" disabled />
        </el-form-item>
        <el-form-item label="报工类型" prop="reportType">
          <el-radio-group v-model="reportForm.reportType">
            <el-radio :label="1">开工</el-radio>
            <el-radio :label="2">报工</el-radio>
            <el-radio :label="3">完工</el-radio>
            <el-radio :label="4">暂停</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="报工数量" prop="reportQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.reportQuantity" :min="0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="合格数量" prop="qualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.qualifiedQuantity" :min="0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="不合格数量" prop="unqualifiedQuantity" v-if="reportForm.reportType === 2 || reportForm.reportType === 3">
          <el-input-number v-model="reportForm.unqualifiedQuantity" :min="0" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="工时(小时)" prop="workHours" v-if="reportForm.reportType !== 1">
          <el-input-number v-model="reportForm.workHours" :min="0" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="reportForm.remark" type="textarea" :rows="2" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitReport">确 定</el-button>
          <el-button @click="reportOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="WorkOrder">
import { listWorkOrder, getWorkOrder, delWorkOrder, addWorkOrder, updateWorkOrder } from "@/api/production/workOrder";
import { addWorkReport } from "@/api/production/workReport";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const router = useRouter();

const { proxy } = getCurrentInstance();

const workOrderList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const reportOpen = ref(false);
const reportTitle = ref("");
const reportForm = ref({});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    orderNo: undefined,
    moldNo: undefined,
    status: undefined
  },
  rules: {
    planQuantity: [{ required: true, message: "计划数量不能为空", trigger: "blur" }]
  },
  reportRules: {
    reportType: [{ required: true, message: "报工类型不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules, reportRules } = toRefs(data);

function getList() {
  loading.value = true;
  listWorkOrder(queryParams.value).then(response => {
    workOrderList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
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
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "添加工单";
}

function handleUpdate(row) {
  reset();
  const workOrderId = row.id || ids.value;
  getWorkOrder(workOrderId).then(response => {
    form.value = response;
    open.value = true;
    title.value = "修改工单";
  });
}

function handleReport(row) {
  reportForm.value = {
    orderId: row.id,
    orderNo: row.orderNo,
    reportType: 2,
    reportQuantity: undefined,
    qualifiedQuantity: undefined,
    unqualifiedQuantity: 0,
    workHours: undefined,
    remark: undefined
  };
  reportOpen.value = true;
  reportTitle.value = "工单报工";
}

function submitReport() {
  proxy.$refs["reportRef"].validate(valid => {
    if (valid) {
      addWorkReport(reportForm.value).then(response => {
        ElMessage.success("报工成功");
        reportOpen.value = false;
        getList();
      });
    }
  });
}

function submitForm() {
  proxy.$refs["workOrderRef"].validate(valid => {
    if (valid) {
      if (form.value.id != undefined) {
        updateWorkOrder(form.value).then(response => {
          ElMessage.success("修改成功");
          open.value = false;
          getList();
        });
      } else {
        addWorkOrder(form.value).then(response => {
          ElMessage.success("新增成功");
          open.value = false;
          getList();
        });
      }
    }
  });
}

function reset() {
  form.value = {
    id: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    partId: undefined,
    partNo: undefined,
    partName: undefined,
    operationId: undefined,
    operationNo: undefined,
    operationName: undefined,
    equipmentId: undefined,
    equipmentNo: undefined,
    equipmentName: undefined,
    workerId: undefined,
    workerName: undefined,
    planQuantity: 1,
    planStartTime: undefined,
    planEndTime: undefined,
    planHours: undefined,
    priority: 3,
    remark: undefined
  };
  proxy.resetForm("workOrderRef");
}

function handleDelete(row) {
  const workOrderIds = row.id || ids.value;
  ElMessageBox.confirm('是否确认删除工单编号为"' + workOrderIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delWorkOrder(workOrderIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function cancel() {
  open.value = false;
  reset();
}

/** 发起设变操作 */
function handleDesignChange(row) {
  router.push({
    path: '/designChange/apply',
    query: {
      workOrderId: row.id,
      workOrderNo: row.orderNo,
      moldId: row.moldId,
      moldNo: row.moldNo,
      moldName: row.moldName,
      partId: row.partId,
      partName: row.partName,
      processId: row.processId,
      processName: row.processName,
      changeType: 2
    }
  });
}

getList();
</script>

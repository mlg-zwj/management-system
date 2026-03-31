<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="变更单号" prop="changeNo">
        <el-input
          v-model="queryParams.changeNo"
          placeholder="请输入变更单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 150px">
          <el-option label="待审批" value="pending" />
          <el-option label="已通过" value="approved" />
          <el-option label="已拒绝" value="rejected" />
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
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:deliveryChange:add']">新增变更</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:deliveryChange:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="dataList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="变更单号" align="center" prop="changeNo" width="150" />
      <el-table-column label="变更类型" align="center" prop="changeType" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.changeType === 'advance'" type="success">提前</el-tag>
          <el-tag v-else-if="scope.row.changeType === 'delay'" type="warning">延期</el-tag>
          <el-tag v-else-if="scope.row.changeType === 'customer_request'" type="info">客户要求</el-tag>
          <el-tag v-else-if="scope.row.changeType === 'internal'" type="danger">内部原因</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="关联模具" align="center" prop="moldNo" width="140" />
      <el-table-column label="原交期" align="center" prop="originalDate" width="120">
        <template #default="scope">
          {{ formatDate(scope.row.originalDate) }}
        </template>
      </el-table-column>
      <el-table-column label="新交期" align="center" prop="newDate" width="120">
        <template #default="scope">
          {{ formatDate(scope.row.newDate) }}
        </template>
      </el-table-column>
      <el-table-column label="变更天数" align="center" prop="changeDays" width="100">
        <template #default="scope">
          <span :class="scope.row.changeDays > 0 ? 'text-danger' : 'text-success'">
            {{ scope.row.changeDays > 0 ? '+' : '' }}{{ scope.row.changeDays }}天
          </span>
        </template>
      </el-table-column>
      <el-table-column label="变更原因" align="center" prop="reason" min-width="180" :show-overflow-tooltip="true" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'pending'" type="warning">待审批</el-tag>
          <el-tag v-else-if="scope.row.status === 'approved'" type="success">已通过</el-tag>
          <el-tag v-else-if="scope.row.status === 'rejected'" type="danger">已拒绝</el-tag>
          <el-tag v-else-if="scope.row.status === 'cancelled'" type="info">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          {{ formatDateTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="180">
        <template #default="scope">
          <el-tooltip content="查看" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleView(scope.row)" v-hasPermi="['system:deliveryChange:query']" />
          </el-tooltip>
          <el-tooltip content="审批" placement="top" v-if="scope.row.status === 'pending'">
            <el-button link type="primary" icon="Check" @click.stop="handleApprove(scope.row)" v-hasPermi="['system:deliveryChange:approve']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 'pending' || scope.row.status === 'cancelled'">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:deliveryChange:remove']" />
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

    <el-dialog :title="title" v-model="open" width="700px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="变更类型" prop="changeType">
              <el-select v-model="form.changeType" placeholder="请选择变更类型" style="width: 100%">
                <el-option label="提前" value="advance" />
                <el-option label="延期" value="delay" />
                <el-option label="客户要求" value="customer_request" />
                <el-option label="内部原因" value="internal" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联模具" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" filterable style="width: 100%">
                <el-option v-for="mold in moldList" :key="mold.id" :label="`${mold.moldNo} - ${mold.moldName}`" :value="mold.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="原交期" prop="originalDate">
              <el-date-picker
                v-model="form.originalDate"
                type="date"
                placeholder="选择原交期"
                style="width: 100%"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新交期" prop="newDate">
              <el-date-picker
                v-model="form.newDate"
                type="date"
                placeholder="选择新交期"
                style="width: 100%"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="变更原因" prop="reason">
              <el-input v-model="form.reason" type="textarea" :rows="3" placeholder="请输入变更原因" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="24">
            <el-form-item label="影响评估" prop="impactAssessment">
              <el-input v-model="form.impactAssessment" type="textarea" :rows="2" placeholder="请输入影响评估" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="审批交期变更" v-model="approveOpen" width="500px" append-to-body>
      <el-form ref="approveFormRef" :model="approveForm" :rules="approveRules" label-width="100px">
        <el-form-item label="变更单号">
          <span>{{ currentChange.changeNo }}</span>
        </el-form-item>
        <el-form-item label="变更天数">
          <span :class="currentChange.changeDays > 0 ? 'text-danger' : 'text-success'">
            {{ currentChange.changeDays > 0 ? '+' : '' }}{{ currentChange.changeDays }}天
          </span>
        </el-form-item>
        <el-form-item label="审批结果" prop="status">
          <el-radio-group v-model="approveForm.status">
            <el-radio value="approved">通过</el-radio>
            <el-radio value="rejected">拒绝</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审批备注" prop="approvalRemark">
          <el-input v-model="approveForm.approvalRemark" type="textarea" :rows="3" placeholder="请输入审批备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitApprove">确 定</el-button>
          <el-button @click="approveOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="交期变更详情" v-model="viewOpen" width="600px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="变更单号">{{ currentChange.changeNo }}</el-descriptions-item>
        <el-descriptions-item label="变更类型">
          <el-tag v-if="currentChange.changeType === 'advance'" type="success">提前</el-tag>
          <el-tag v-else-if="currentChange.changeType === 'delay'" type="warning">延期</el-tag>
          <el-tag v-else-if="currentChange.changeType === 'customer_request'" type="info">客户要求</el-tag>
          <el-tag v-else-if="currentChange.changeType === 'internal'" type="danger">内部原因</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="关联模具">{{ currentChange.moldNo }}</el-descriptions-item>
        <el-descriptions-item label="变更天数">
          <span :class="currentChange.changeDays > 0 ? 'text-danger' : 'text-success'">
            {{ currentChange.changeDays > 0 ? '+' : '' }}{{ currentChange.changeDays }}天
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="原交期">{{ formatDate(currentChange.originalDate) }}</el-descriptions-item>
        <el-descriptions-item label="新交期">{{ formatDate(currentChange.newDate) }}</el-descriptions-item>
        <el-descriptions-item label="变更原因" :span="2">{{ currentChange.reason }}</el-descriptions-item>
        <el-descriptions-item label="影响评估" :span="2">{{ currentChange.impactAssessment }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag v-if="currentChange.status === 'pending'" type="warning">待审批</el-tag>
          <el-tag v-else-if="currentChange.status === 'approved'" type="success">已通过</el-tag>
          <el-tag v-else-if="currentChange.status === 'rejected'" type="danger">已拒绝</el-tag>
          <el-tag v-else-if="currentChange.status === 'cancelled'" type="info">已取消</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDateTime(currentChange.createdAt) }}</el-descriptions-item>
        <el-descriptions-item label="审批备注" :span="2" v-if="currentChange.approvalRemark">{{ currentChange.approvalRemark }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup name="DeliveryChange">
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  listDeliveryChange,
  addDeliveryChange,
  delDeliveryChange,
  approveDeliveryChange,
} from "@/api/system/deliveryChange";
import { listMold } from "@/api/system/mold";

const queryRef = ref();
const formRef = ref();
const approveFormRef = ref();
const dataList = ref([]);
const moldList = ref([]);
const open = ref(false);
const approveOpen = ref(false);
const viewOpen = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const rows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const currentChange = ref({});

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  changeNo: undefined,
  status: undefined,
});

const form = ref({
  id: undefined,
  changeType: undefined,
  moldId: undefined,
  originalDate: undefined,
  newDate: undefined,
  reason: undefined,
  impactAssessment: undefined,
});

const approveForm = ref({
  id: undefined,
  status: 'approved',
  approvalRemark: undefined,
});

const rules = {
  changeType: [{ required: true, message: "请选择变更类型", trigger: "change" }],
  moldId: [{ required: true, message: "请选择关联模具", trigger: "change" }],
  originalDate: [{ required: true, message: "请选择原交期", trigger: "change" }],
  newDate: [{ required: true, message: "请选择新交期", trigger: "change" }],
  reason: [{ required: true, message: "请输入变更原因", trigger: "blur" }],
};

const approveRules = {
  status: [{ required: true, message: "请选择审批结果", trigger: "change" }],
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
    const res = await listDeliveryChange(queryParams.value);
    dataList.value = res?.rows ?? [];
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

async function getMoldList() {
  try {
    const res = await listMold({ pageNum: 1, pageSize: 1000 });
    moldList.value = res?.rows ?? [];
  } catch (e) {
    moldList.value = [];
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
  formRef.value?.resetFields();
  form.value = {
    id: undefined,
    changeType: undefined,
    moldId: undefined,
    originalDate: undefined,
    newDate: undefined,
    reason: undefined,
    impactAssessment: undefined,
  };
}

async function handleAdd() {
  resetForm();
  await getMoldList();
  open.value = true;
  title.value = "新增交期变更";
}

function handleView(row) {
  currentChange.value = row;
  viewOpen.value = true;
}

function handleApprove(row) {
  currentChange.value = row;
  approveForm.value = {
    id: row.id,
    status: 'approved',
    approvalRemark: undefined,
  };
  approveOpen.value = true;
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    await addDeliveryChange(form.value);
    ElMessage.success("新增成功");
    open.value = false;
    getList();
  });
}

async function submitApprove() {
  approveFormRef.value?.validate(async (valid) => {
    if (!valid) return;
    await approveDeliveryChange(approveForm.value);
    ElMessage.success("审批成功");
    approveOpen.value = false;
    getList();
  });
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.changeNo || ids.value.join("、") || value;
  if (!value) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除变更单号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delDeliveryChange(value))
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
.text-danger {
  color: #f56c6c;
}
.text-success {
  color: #67c23a;
}
</style>

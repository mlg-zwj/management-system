<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryFormRef" :inline="true" v-show="showSearch">
      <el-form-item label="业务类型" prop="businessType">
        <el-select v-model="queryParams.businessType" placeholder="请选择业务类型" clearable style="width: 200px">
          <el-option label="采购申请" value="purchase_request" />
          <el-option label="交期变更" value="delivery_change" />
          <el-option label="设变申请" value="design_change" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="todoList">
      <el-table-column label="任务标题" prop="title" min-width="280" show-overflow-tooltip />
      <el-table-column label="业务类型" prop="businessType" min-width="130">
        <template #default="scope">
          <dict-tag :options="business_type_options" :value="scope.row.businessType" />
        </template>
      </el-table-column>
      <el-table-column label="业务单号" prop="businessNo" min-width="170" />
      <el-table-column label="当前节点" prop="nodeName" min-width="160" />
      <el-table-column label="创建时间" prop="createdAt" min-width="170">
        <template #default="scope">
          {{ formatCreatedAt(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" min-width="190">
        <template #default="scope">
          <el-button link type="primary" icon="Check" @click="handleApprove(scope.row, 'approve')">通过</el-button>
          <el-button link type="danger" icon="Close" @click="handleApprove(scope.row, 'reject')">驳回</el-button>
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="审批" v-model="approveOpen" width="500px" append-to-body>
      <el-form ref="approveFormRef" :model="approveForm" label-width="80px">
        <el-form-item label="审批意见">
          <el-input v-model="approveForm.comment" type="textarea" :rows="3" placeholder="请输入审批意见" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitApprove">确 定</el-button>
          <el-button @click="approveOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="审批详情" v-model="detailOpen" width="800px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="流程名称">{{ instanceDetail.instance?.processName }}</el-descriptions-item>
        <el-descriptions-item label="业务类型">{{ instanceDetail.instance?.businessType }}</el-descriptions-item>
        <el-descriptions-item label="业务单号">{{ instanceDetail.instance?.businessNo }}</el-descriptions-item>
        <el-descriptions-item label="当前状态">
          <el-tag :type="instanceDetail.instance?.status === 'pending' ? 'warning' : instanceDetail.instance?.status === 'approved' ? 'success' : 'danger'">
            {{ instanceDetail.instance?.status === 'pending' ? '审批中' : instanceDetail.instance?.status === 'approved' ? '已通过' : '已驳回' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="发起人">{{ instanceDetail.instance?.initiatorName }}</el-descriptions-item>
        <el-descriptions-item label="发起时间">{{ instanceDetail.instance?.startTime }}</el-descriptions-item>
      </el-descriptions>
      <el-divider content-position="left">审批记录</el-divider>
      <el-timeline>
        <el-timeline-item
          v-for="record in instanceDetail.records"
          :key="record.id"
          :timestamp="record.actionTime"
          placement="top"
        >
          <el-card>
            <h4>{{ record.nodeName }}</h4>
            <p>操作人：{{ record.approverName }}</p>
            <p>操作：{{ getActionLabel(record.action) }}</p>
            <p v-if="record.comment">意见：{{ record.comment }}</p>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </el-dialog>
  </div>
</template>

<script setup>
import { getMyTodoList, approve, getProcessInstanceDetail } from '@/api/workflow';
import useMessageStore from '@/store/modules/message';
import { parseTime } from '@/utils/ruoyi';

const { proxy } = getCurrentInstance();
const messageStore = useMessageStore();
const todoList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const approveOpen = ref(false);
const detailOpen = ref(false);
const instanceDetail = ref({ instance: null, records: [] });

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    businessType: null
  },
  approveForm: {
    taskId: null,
    action: null,
    comment: null
  }
});

const { queryParams, approveForm } = toRefs(data);
const business_type_options = [
  { label: '采购申请', value: 'purchase_request' },
  { label: '交期变更', value: 'delivery_change' },
  { label: '设变申请', value: 'design_change' }
];

async function getList() {
  loading.value = true;
  try {
    const response = await getMyTodoList(queryParams.value);
    todoList.value = response.rows;
    total.value = response.total;
    messageStore.setTodoPending(response.total);
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm('queryFormRef');
  handleQuery();
}

function handleApprove(row, action) {
  approveForm.value.taskId = row.id;
  approveForm.value.action = action;
  approveForm.value.comment = null;
  approveOpen.value = true;
}

function submitApprove() {
  approve(approveForm.value).then(async response => {
    proxy.$modal.msgSuccess('处理成功');
    approveOpen.value = false;
    await getList();
    await messageStore.fetchManagementCounts();
  }).catch(async error => {
    if (isStaleWorkflowTodoError(error)) {
      approveOpen.value = false;
      await getList();
      await messageStore.fetchManagementCounts();
    }
  });
}

function formatCreatedAt(value) {
  return parseTime(value) || '-';
}

function isStaleWorkflowTodoError(error) {
  const message = String(error?.message || error || '');
  return message.includes('采购申请不存在') || message.includes('已失效');
}

function handleView(row) {
  getProcessInstanceDetail(row.instanceId).then(response => {
    instanceDetail.value = response.data;
    detailOpen.value = true;
  });
}

function getActionLabel(action) {
  const labels = {
    submit: '提交',
    approve: '通过',
    reject: '驳回',
    cancel: '撤销',
    transfer: '转交'
  };
  return labels[action] || action;
}

getList();
</script>

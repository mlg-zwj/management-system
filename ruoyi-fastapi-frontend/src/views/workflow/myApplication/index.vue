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
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 200px">
          <el-option label="审批中" value="pending" />
          <el-option label="已通过" value="approved" />
          <el-option label="已驳回" value="rejected" />
          <el-option label="已撤销" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table class="workflow-application-table" v-loading="loading" :data="applicationList" style="width: 100%">
      <el-table-column label="标题" prop="displayTitle" min-width="240" show-overflow-tooltip />
      <el-table-column label="流程名称" prop="processName" min-width="150" />
      <el-table-column label="业务类型" prop="businessType" min-width="130">
        <template #default="scope">
          <dict-tag :options="business_type_options" :value="scope.row.businessType" />
        </template>
      </el-table-column>
      <el-table-column label="业务单号" prop="businessNo" min-width="170" />
      <el-table-column label="当前节点" prop="currentNodeName" min-width="140" />
      <el-table-column label="状态" prop="status" min-width="110">
        <template #default="scope">
          <el-tag :type="getStatusType(scope.row.status)">
            {{ getStatusLabel(scope.row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发起时间" prop="startTimeText" min-width="170" />
      <el-table-column label="结束时间" prop="endTimeText" min-width="170" />
      <el-table-column label="操作" align="center" min-width="150">
        <template #default="scope">
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看</el-button>
          <el-button link type="danger" icon="Close" @click="handleCancel(scope.row)" v-if="scope.row.status === 'pending'">撤销</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="审批详情" v-model="detailOpen" width="800px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="流程名称">{{ instanceDetail.instance?.processName }}</el-descriptions-item>
        <el-descriptions-item label="业务类型">{{ instanceDetail.instance?.businessType }}</el-descriptions-item>
        <el-descriptions-item label="业务单号">{{ instanceDetail.instance?.businessNo }}</el-descriptions-item>
        <el-descriptions-item label="当前状态">
          <el-tag :type="getStatusType(instanceDetail.instance?.status)">
            {{ getStatusLabel(instanceDetail.instance?.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="发起人">{{ instanceDetail.instance?.initiatorName }}</el-descriptions-item>
        <el-descriptions-item label="发起时间">{{ formatDateTimeMinute(instanceDetail.instance?.startTime) }}</el-descriptions-item>
        <el-descriptions-item label="结束时间" v-if="instanceDetail.instance?.endTime">{{ formatDateTimeMinute(instanceDetail.instance?.endTime) }}</el-descriptions-item>
      </el-descriptions>
      <el-divider content-position="left">审批记录</el-divider>
      <el-timeline>
        <el-timeline-item
          v-for="record in instanceDetail.records"
          :key="record.id"
          :timestamp="formatDateTimeMinute(record.actionTime)"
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
import { getMyApplicationList, cancelProcess, getProcessInstanceDetail } from '@/api/workflow';
import useMessageStore from '@/store/modules/message';
import { parseTime } from '@/utils/ruoyi';

const { proxy } = getCurrentInstance();
const messageStore = useMessageStore();
const applicationList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const detailOpen = ref(false);
const instanceDetail = ref({ instance: null, records: [] });

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    businessType: null,
    status: null
  }
});

const { queryParams } = toRefs(data);
const business_type_options = [
  { label: '采购申请', value: 'purchase_request' },
  { label: '交期变更', value: 'delivery_change' },
  { label: '设变申请', value: 'design_change' }
];

async function getList() {
  loading.value = true;
  try {
    const response = await getMyApplicationList(queryParams.value);
    applicationList.value = (response.rows || []).map(formatApplicationRow);
    total.value = response.total;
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

function handleView(row) {
  getProcessInstanceDetail(row.id).then(response => {
    instanceDetail.value = response.data;
    detailOpen.value = true;
  });
}

function handleCancel(row) {
  proxy.$modal.confirm('是否确认撤销该审批申请?').then(() => {
    return cancelProcess(row.id);
  }).then(async () => {
    await getList();
    await messageStore.fetchManagementCounts();
    proxy.$modal.msgSuccess('撤销成功');
  }).catch(() => {});
}

function formatApplicationRow(row) {
  return {
    ...row,
    displayTitle: formatApplicationTitle(row.title),
    startTimeText: formatDateTimeMinute(row.startTime),
    endTimeText: formatDateTimeMinute(row.endTime)
  };
}

function formatApplicationTitle(title) {
  const text = String(title || '').trim();
  if (!text) return '-';

  const titleMappings = [
    { pattern: /^(.+?)\s+design upload purchase request$/i, suffix: '设计上传采购申请' },
    { pattern: /^(.+?)\s+design change purchase request$/i, suffix: '设变采购申请' }
  ];
  for (const item of titleMappings) {
    const match = text.match(item.pattern);
    if (match) {
      return `${match[1]} ${item.suffix}`;
    }
  }
  return text;
}

function formatDateTimeMinute(value) {
  return parseTime(value, '{y}-{m}-{d} {h}:{i}') || '-';
}

function getStatusType(status) {
  const types = {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info'
  };
  return types[status] || 'info';
}

function getStatusLabel(status) {
  const labels = {
    pending: '审批中',
    approved: '已通过',
    rejected: '已驳回',
    cancelled: '已撤销'
  };
  return labels[status] || status;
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

<style scoped>
.workflow-application-table :deep(.el-table__cell) {
  white-space: nowrap;
}
</style>

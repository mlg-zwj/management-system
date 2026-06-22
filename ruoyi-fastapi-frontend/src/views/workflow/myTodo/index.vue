<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryFormRef" :inline="true" v-show="showSearch">
      <el-form-item label="业务类型" prop="businessType">
        <el-select v-model="queryParams.businessType" placeholder="请选择业务类型" clearable style="width: 200px">
          <el-option v-for="item in business_type_options" :key="item.value" :label="item.label" :value="item.value" />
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
          {{ formatDateTimeMinute(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" min-width="160">
        <template #default="scope">
          <el-button link type="primary" icon="Operation" @click="handleProcess(scope.row)">处理</el-button>
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-drawer
      v-model="detailOpen"
      class="approval-detail-drawer"
      size="min(560px, 92vw)"
      direction="rtl"
      append-to-body
      :title="detailDialogTitle"
    >
      <div class="approval-page">
        <section class="approval-hero">
          <div>
            <div class="approval-hero__eyebrow">{{ getBusinessTypeLabel(instanceDetail.instance?.businessType) }}</div>
            <h2>{{ instanceDetail.instance?.title || instanceDetail.instance?.processName || '-' }}</h2>
            <p>{{ instanceDetail.instance?.businessNo || '-' }}</p>
          </div>
          <el-tag size="large" :type="getStatusType(instanceDetail.instance?.status)">
            {{ getStatusLabel(instanceDetail.instance?.status) }}
          </el-tag>
        </section>

        <section class="approval-summary">
          <div class="approval-summary__item">
            <span>流程名称</span>
            <strong>{{ instanceDetail.instance?.processName || '-' }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>当前节点</span>
            <strong>{{ instanceDetail.instance?.currentNodeName || '-' }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>发起人</span>
            <strong>{{ instanceDetail.instance?.initiatorName || '-' }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>发起时间</span>
            <strong>{{ formatDateTimeMinute(instanceDetail.instance?.startTime) }}</strong>
          </div>
        </section>

        <section class="approval-section">
          <div class="approval-section__title">审批流程</div>
          <div class="approval-flow">
            <div
              v-for="node in approvalTimelineNodes"
              :key="node.key"
              :class="['approval-flow__item', approvalNodeClassName(node.status), { 'is-end': node.nodeType === 'end' }]"
            >
              <div class="approval-flow__rail">
                <span class="approval-flow__dot"></span>
              </div>
              <div class="approval-flow__content">
                <div class="approval-flow__head">
                  <div>
                    <h3>{{ node.nodeName }}</h3>
                    <p>{{ approvalNodeStatusLabel(node.status) }}</p>
                  </div>
                  <span class="approval-flow__time">{{ node.timeText }}</span>
                </div>
                <div class="approval-flow__people" v-if="node.people.length">
                  <div class="approval-flow__person" v-for="person in node.people" :key="`${node.key}-${person}`">
                    <span class="approval-flow__avatar">{{ personInitial(person) }}</span>
                    <span class="approval-flow__person-main">
                      <strong>{{ person }}</strong>
                      <em>{{ nodePersonStatusLabel(node) }}</em>
                    </span>
                  </div>
                </div>
                <div class="approval-flow__comment" v-if="node.comment">
                  <span>意见</span>{{ node.comment }}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="approval-section" v-if="ccUserNames.length">
          <div class="approval-section__title">抄送人</div>
          <div class="approval-cc-list">
            <span v-for="name in ccUserNames" :key="name">{{ name }}</span>
          </div>
        </section>

        <section class="approval-section" v-if="recordsForDisplay.length">
          <div class="approval-section__title">审批记录</div>
          <div class="approval-records">
            <div class="approval-records__item" v-for="record in recordsForDisplay" :key="record.id">
              <strong>{{ record.nodeName }}</strong>
              <span>{{ record.approverName }} · {{ getActionLabel(record.action) }} · {{ formatDateTimeMinute(record.actionTime) }}</span>
              <p v-if="record.comment">{{ record.comment }}</p>
            </div>
          </div>
        </section>

        <section class="approval-action-panel" v-if="canApproveInDetail">
          <div class="approval-section__title">审批处理</div>
          <el-input
            v-model="approveForm.comment"
            type="textarea"
            :rows="3"
            placeholder="请输入审批意见"
          />
          <div class="approval-action-panel__buttons">
            <el-button type="danger" plain icon="Close" @click="submitApprove('reject')">驳回</el-button>
            <el-button type="primary" icon="Check" @click="submitApprove('approve')">通过</el-button>
          </div>
        </section>
      </div>
    </el-drawer>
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
const detailOpen = ref(false);
const detailMode = ref('view');
const instanceDetail = ref({ instance: null, nodes: [], records: [], pendingTasks: [], ccTasks: [] });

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
  { label: '设计订单', value: 'design_order' },
  { label: '采购申请', value: 'purchase_request' },
  { label: '交期变更', value: 'delivery_change' },
  { label: '设变申请', value: 'design_change' }
];

const detailDialogTitle = computed(() => (detailMode.value === 'approve' ? '审批处理' : '审批详情'));
const canApproveInDetail = computed(() => detailMode.value === 'approve' && Boolean(approveForm.value.taskId));

const approvalTimelineNodes = computed(() => {
  const records = instanceDetail.value.records || [];
  const submitRecord = records.find(record => record.action === 'submit');
  const submitNode = {
    key: 'submit',
    nodeName: '提交',
    nodeType: 'start',
    status: 'approved',
    people: [submitRecord?.approverName || instanceDetail.value.instance?.initiatorName].filter(Boolean),
    timeText: formatDateTimeMinute(submitRecord?.actionTime || instanceDetail.value.instance?.startTime),
    comment: submitRecord?.comment || ''
  };
  const flowNodes = (instanceDetail.value.nodes || []).map((node, index) => {
    const nodeCode = node.nodeCode ?? node.node_code ?? `node-${index}`;
    const actionUserName = node.actionUserName ?? node.action_user_name ?? '';
    const completedAt = node.completedAt ?? node.completed_at ?? '';
    const nodeStatus = node.status ?? '';
    const nodeType = node.nodeType ?? node.node_type ?? '';
    const people = resolveTimelinePeople(node);
    if (nodeType === 'end' && !people.length && (nodeStatus === 'approved' || nodeStatus === 'completed')) {
      people.push('系统');
    }
    return {
      key: nodeCode,
      nodeName: node.nodeName ?? node.node_name ?? '-',
      nodeType,
      status: nodeStatus,
      people,
      timeText: formatDateTimeMinute(completedAt || node.startedAt || node.started_at),
      comment: node.actionComment ?? node.action_comment ?? ''
    };
  });
  return [submitNode, ...flowNodes];
});

const recordsForDisplay = computed(() => {
  return (instanceDetail.value.records || []).filter(record => record.action !== 'submit');
});

const ccUserNames = computed(() => {
  return (instanceDetail.value.ccTasks || [])
    .map(task => task.ccUserName || task.cc_user_name)
    .filter(Boolean);
});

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

async function handleProcess(row) {
  approveForm.value.taskId = row.id;
  approveForm.value.action = null;
  approveForm.value.comment = null;
  detailMode.value = 'approve';
  await openDetail(row.instanceId);
}

async function handleView(row) {
  approveForm.value.taskId = null;
  approveForm.value.action = null;
  approveForm.value.comment = null;
  detailMode.value = 'view';
  await openDetail(row.instanceId);
}

async function openDetail(instanceId) {
  const response = await getProcessInstanceDetail(instanceId);
  instanceDetail.value = response.data || { instance: null, nodes: [], records: [], pendingTasks: [], ccTasks: [] };
  detailOpen.value = true;
}

function submitApprove(action) {
  approveForm.value.action = action;
  approve(approveForm.value).then(async () => {
    proxy.$modal.msgSuccess('处理成功');
    detailOpen.value = false;
    await getList();
    await messageStore.fetchManagementCounts();
  }).catch(async error => {
    if (isStaleWorkflowTodoError(error)) {
      detailOpen.value = false;
      await getList();
      await messageStore.fetchManagementCounts();
    }
  });
}

function resolveNodePeople(node = {}) {
  const pendingUsers = node.pendingUsers || node.pending_users || [];
  const approverUsers = node.approverUsers || node.approver_users || [];
  const sourceUsers = approverUsers.length ? approverUsers : pendingUsers;
  return sourceUsers.map(formatUserName).filter(Boolean);
}

function resolveTimelinePeople(node = {}) {
  const status = node.status ?? '';
  const actionUserName = node.actionUserName ?? node.action_user_name ?? '';
  if (['approved', 'completed', 'rejected'].includes(status) && actionUserName) {
    return [actionUserName];
  }
  return resolveNodePeople(node);
}

function formatUserName(user = {}) {
  if (typeof user === 'string') return user;
  return user.nickName || user.nick_name || user.userName || user.user_name || user.assigneeName || user.assignee_name || '';
}

function personInitial(name = '') {
  const text = String(name || '').trim();
  if (!text) return '-';
  if (/^[A-Za-z0-9_ -]+$/.test(text)) return text.replace(/[^A-Za-z0-9]/g, '').slice(0, 2).toUpperCase();
  return text.slice(-2);
}

function formatDateTimeMinute(value) {
  return parseTime(value, '{y}-{m}-{d} {h}:{i}') || '-';
}

function getBusinessTypeLabel(value) {
  return business_type_options.find(item => item.value === value)?.label || value || '-';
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
  return labels[status] || status || '-';
}

function approvalNodeStatusLabel(status = '') {
  const labels = {
    waiting: '待流转',
    pending: '待审批',
    approved: '已通过',
    rejected: '已驳回',
    completed: '已完成'
  };
  return labels[status] || status || '-';
}

function nodePersonStatusLabel(node = {}) {
  if (node.nodeType === 'start') return '已提交';
  if (node.nodeType === 'end') {
    return node.status === 'approved' || node.status === 'completed' ? '已结束' : '待流转';
  }
  if (node.status === 'approved' || node.status === 'completed') return '已处理';
  if (node.status === 'rejected') return '已驳回';
  if (node.status === 'pending') return '待审批';
  return '待流转';
}

function approvalNodeClassName(status = '') {
  if (status === 'approved' || status === 'completed') return 'is-approved';
  if (status === 'pending') return 'is-current';
  if (status === 'rejected') return 'is-rejected';
  return 'is-waiting';
}

function isStaleWorkflowTodoError(error) {
  const message = String(error?.message || error || '');
  return message.includes('采购申请不存在') || message.includes('已失效');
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
.approval-detail-drawer :deep(.el-drawer__header) {
  margin-bottom: 0;
  padding: 18px 24px;
  border-bottom: 1px solid #edf0f5;
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.approval-detail-drawer :deep(.el-drawer__body) {
  padding: 18px 24px 24px;
  overflow-y: auto;
}

.approval-page {
  display: grid;
  gap: 18px;
  color: #1f2937;
}

.approval-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #fbfcff;
}

.approval-hero__eyebrow {
  margin-bottom: 8px;
  color: #16a34a;
  font-size: 13px;
  font-weight: 700;
}

.approval-hero h2 {
  margin: 0;
  color: #111827;
  font-size: 22px;
  font-weight: 700;
  line-height: 1.3;
}

.approval-hero p {
  margin: 8px 0 0;
  color: #6b7280;
}

.approval-summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
}

.approval-summary__item {
  display: grid;
  gap: 6px;
  min-width: 0;
  padding: 12px 14px;
  border-right: 1px solid #e5e7eb;
  background: #ffffff;
}

.approval-summary__item:last-child {
  border-right: 0;
}

.approval-summary__item:nth-child(2n) {
  border-right: 0;
}

.approval-summary__item span {
  color: #8a95a8;
  font-size: 12px;
}

.approval-summary__item strong {
  overflow: hidden;
  color: #1f2937;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.approval-section {
  display: grid;
  gap: 14px;
}

.approval-section__title {
  color: #111827;
  font-size: 18px;
  font-weight: 700;
}

.approval-flow {
  display: grid;
  gap: 0;
  padding-top: 2px;
}

.approval-flow__item {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr);
  min-height: 94px;
}

.approval-flow__rail {
  position: relative;
  display: flex;
  justify-content: center;
}

.approval-flow__rail::after {
  position: absolute;
  top: 20px;
  bottom: -22px;
  width: 2px;
  background: #dfe4ec;
  content: "";
}

.approval-flow__item:last-child .approval-flow__rail::after {
  display: none;
}

.approval-flow__dot {
  position: relative;
  z-index: 1;
  width: 12px;
  height: 12px;
  margin-top: 8px;
  border: 2px solid #bfc7d5;
  border-radius: 50%;
  background: #ffffff;
}

.approval-flow__content {
  min-width: 0;
  margin-bottom: 18px;
  padding: 0 0 18px 0;
  border-bottom: 1px solid #f1f3f6;
  background: #ffffff;
}

.approval-flow__head {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  min-height: 32px;
}

.approval-flow__head h3 {
  margin: 0;
  color: #111827;
  font-size: 17px;
  font-weight: 700;
}

.approval-flow__head p {
  margin: 4px 0 0;
  color: #7c8599;
  font-size: 12px;
}

.approval-flow__time {
  flex: 0 0 auto;
  color: #9aa3b2;
  font-size: 13px;
}

.approval-flow__people {
  display: grid;
  gap: 12px;
  margin-top: 8px;
}

.approval-flow__person {
  display: flex;
  align-items: center;
  gap: 10px;
}

.approval-flow__avatar {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #eef3ff;
  color: #2563eb;
  font-size: 13px;
  font-weight: 700;
}

.approval-flow__item.is-approved .approval-flow__avatar::after,
.approval-flow__item.is-current .approval-flow__avatar::after {
  position: absolute;
  right: -1px;
  bottom: -1px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  border: 2px solid #ffffff;
  border-radius: 50%;
  background: #22c55e;
  color: #ffffff;
  font-size: 10px;
  line-height: 1;
  content: "✓";
}

.approval-flow__item.is-current .approval-flow__avatar::after {
  background: #f97316;
  content: "";
}

.approval-flow__person-main {
  display: grid;
  gap: 2px;
}

.approval-flow__person-main strong {
  color: #111827;
  font-size: 15px;
  font-weight: 600;
}

.approval-flow__person-main em {
  color: #22a354;
  font-size: 13px;
  font-style: normal;
}

.approval-flow__item.is-current .approval-flow__person-main em {
  color: #f97316;
}

.approval-flow__item.is-waiting .approval-flow__person-main em {
  color: #9aa3b2;
}

.approval-flow__comment {
  display: inline-flex;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 10px;
  border-radius: 6px;
  background: #f7f8fa;
  color: #4b5563;
  font-size: 13px;
}

.approval-flow__comment span {
  color: #8a95a8;
}

.approval-flow__item.is-approved .approval-flow__dot {
  border-color: #22c55e;
  background: #ffffff;
}

.approval-flow__item.is-current .approval-flow__dot {
  border-color: #f97316;
  background: #f97316;
  box-shadow: 0 0 0 4px rgba(249, 115, 22, 0.14);
}

.approval-flow__item.is-rejected .approval-flow__dot {
  border-color: #ef4444;
  background: #ef4444;
}

.approval-cc-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding-left: 48px;
}

.approval-cc-list span {
  display: inline-flex;
  align-items: center;
  height: 28px;
  padding: 0 11px;
  border-radius: 999px;
  background: #f6f7f9;
  color: #4b5563;
  font-size: 13px;
}

.approval-records {
  display: grid;
  gap: 8px;
}

.approval-records__item {
  display: grid;
  gap: 4px;
  padding: 10px 12px;
  border: 1px solid #edf0f5;
  border-radius: 8px;
  background: #ffffff;
}

.approval-records__item span,
.approval-records__item p {
  margin: 0;
  color: #6b7280;
  font-size: 13px;
}

.approval-action-panel {
  position: sticky;
  bottom: -1px;
  display: grid;
  gap: 12px;
  padding: 14px 0 0;
  border-top: 1px solid #e5e7eb;
  background: #ffffff;
}

.approval-action-panel__buttons {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

@media (max-width: 900px) {
  .approval-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>

<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryFormRef" :inline="true" v-show="showSearch">
      <el-form-item label="流程编码" prop="processCode">
        <el-input v-model="queryParams.processCode" placeholder="请输入流程编码" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="流程名称" prop="processName">
        <el-input v-model="queryParams.processName" placeholder="请输入流程名称" clearable style="width: 200px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="流程类型" prop="processType">
        <el-select v-model="queryParams.processType" placeholder="请选择流程类型" clearable style="width: 200px">
          <el-option
            v-for="item in process_type_options"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 200px">
          <el-option label="启用" value="active" />
          <el-option label="停用" value="inactive" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" @click="handleDelete">删除</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="processList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="流程编码" prop="processCode" min-width="210" show-overflow-tooltip />
      <el-table-column label="流程名称" prop="processName" width="200" />
      <el-table-column label="流程类型" prop="processType" width="150">
        <template #default="scope">
          <dict-tag :options="process_type_options" :value="scope.row.processType" />
        </template>
      </el-table-column>
      <el-table-column label="描述" prop="description" min-width="260" show-overflow-tooltip />
      <el-table-column label="状态" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.status === 'active' ? 'success' : 'danger'">
            {{ scope.row.status === 'active' ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="版本" prop="version" width="80" />
      <el-table-column label="创建时间" prop="createdAt" width="150">
        <template #default="scope">
          {{ formatMinuteTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200">
        <template #default="scope">
          <el-button link type="primary" icon="Edit" @click="handleEdit(scope.row)">修改</el-button>
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看节点</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="min(1500px, 98vw)" append-to-body class="workflow-definition-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="流程编码" prop="processCode">
              <el-input v-model="form.processCode" placeholder="请输入流程编码" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="流程名称" prop="processName">
              <el-input v-model="form.processName" placeholder="请输入流程名称" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="流程类型" prop="processType">
              <el-select v-model="form.processType" placeholder="请选择流程类型" style="width: 100%">
                <el-option
                  v-for="item in process_type_options"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="停用" value="inactive" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" placeholder="请输入描述" />
        </el-form-item>

        <el-divider content-position="left">审批节点配置</el-divider>
        <el-table :data="form.nodes" border max-height="460" class="workflow-node-edit-table">
          <el-table-column label="节点编码" min-width="185">
            <template #default="scope">
              <el-input v-model="scope.row.nodeCode" placeholder="节点编码" />
            </template>
          </el-table-column>
          <el-table-column label="节点名称" min-width="160">
            <template #default="scope">
              <el-input v-model="scope.row.nodeName" placeholder="节点名称" />
            </template>
          </el-table-column>
          <el-table-column label="节点类型" min-width="110">
            <template #default="scope">
              <el-select v-model="scope.row.nodeType" placeholder="类型">
                <el-option label="开始" value="start" />
                <el-option label="审批" value="approval" />
                <el-option label="结束" value="end" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="审批来源" min-width="145">
            <template #default="scope">
              <el-select v-model="scope.row.approverType" placeholder="审批来源" :disabled="scope.row.nodeType !== 'approval'">
                <el-option label="固定人员" value="user" />
                <el-option label="按角色" value="role" />
                <el-option label="发起人部门主管" value="dept_head" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="人员选择" min-width="135">
            <template #default="scope">
              <el-select v-model="scope.row.selectionMode" placeholder="人员选择" :disabled="scope.row.nodeType !== 'approval' || scope.row.approverType !== 'role'">
                <el-option label="自动分配" value="role_auto" />
                <el-option label="手动选择" value="role_user_select" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="可审批角色" min-width="220">
            <template #default="scope">
              <el-select
                v-model="scope.row.roleIdList"
                multiple
                filterable
                collapse-tags
                collapse-tags-tooltip
                placeholder="选择可审批角色"
                :disabled="scope.row.nodeType !== 'approval' || scope.row.approverType !== 'role'"
              >
                <el-option v-for="role in roleOptions" :key="role.roleId" :label="role.roleName" :value="role.roleId" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="固定人员" min-width="220">
            <template #default="scope">
              <el-select
                v-model="scope.row.approverIdList"
                multiple
                filterable
                collapse-tags
                collapse-tags-tooltip
                placeholder="选择固定审批人"
                :disabled="scope.row.nodeType !== 'approval' || scope.row.approverType !== 'user'"
              >
                <el-option v-for="user in userOptions" :key="user.userId" :label="formatUserOption(user)" :value="user.userId" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="90" align="center" fixed="right">
            <template #default="scope">
              <el-button link type="danger" @click="removeNode(scope.$index)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" plain @click="addNode">添加节点</el-button>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="查看节点" v-model="nodeOpen" width="720px" append-to-body class="workflow-node-dialog">
      <div class="node-view-header">
        <div>
          <div class="node-view-title">{{ viewProcess.processName || '审批流程' }}</div>
          <div class="node-view-subtitle">
            {{ processTypeLabel(viewProcess.processType) }} · 共 {{ sortedViewNodes.length }} 个节点
          </div>
        </div>
        <el-tag :type="viewProcess.status === 'active' ? 'success' : 'info'">
          {{ viewProcess.status === 'active' ? '启用' : '停用' }}
        </el-tag>
      </div>

      <div v-if="sortedViewNodes.length" class="node-timeline">
        <div v-for="(node, index) in sortedViewNodes" :key="node.id || node.nodeId || index" class="node-timeline-item">
          <div class="node-timeline-rail">
            <span class="node-timeline-dot" :class="`is-${nodeTypeValue(node)}`">{{ index + 1 }}</span>
            <span v-if="index < sortedViewNodes.length - 1" class="node-timeline-line"></span>
          </div>
          <div class="node-card">
            <div class="node-card-head">
              <div>
                <div class="node-step">第 {{ index + 1 }} 步</div>
                <div class="node-name">{{ node.nodeName || node.node_name || nodeTypeLabel(node) }}</div>
              </div>
              <el-tag :type="nodeTypeTag(node)" effect="plain">{{ nodeTypeLabel(node) }}</el-tag>
            </div>

            <div class="node-summary">
              <template v-if="nodeTypeValue(node) === 'approval'">
                <div class="node-field">
                  <span class="node-field-label">审批来源</span>
                  <span class="node-field-value">{{ approverTypeLabel(node) }}</span>
                </div>
                <div class="node-field">
                  <span class="node-field-label">{{ approverMemberLabel(node) }}</span>
                  <span class="node-field-value">{{ approverNames(node) }}</span>
                </div>
                <div class="node-field">
                  <span class="node-field-label">人员选择</span>
                  <span class="node-field-value">{{ selectionModeLabel(node) }}</span>
                </div>
              </template>
              <template v-else-if="nodeTypeValue(node) === 'start'">
                <div class="node-field is-wide">
                  <span class="node-field-label">说明</span>
                  <span class="node-field-value">提交业务单据后自动进入审批流程</span>
                </div>
              </template>
              <template v-else>
                <div class="node-field is-wide">
                  <span class="node-field-label">说明</span>
                  <span class="node-field-value">上一层审批完成后流程结束</span>
                </div>
              </template>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无节点配置" />
    </el-dialog>
  </div>
</template>

<script setup>
import { listProcessDefinition, getProcessDefinition, addProcessDefinition, updateProcessDefinition, delProcessDefinition } from '@/api/workflow';
import { listRole } from '@/api/system/role';
import { listUser } from '@/api/system/user';

const { proxy } = getCurrentInstance();
const processList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref('');
const open = ref(false);
const nodeOpen = ref(false);
const nodeList = ref([]);
const viewProcess = ref({});
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const roleOptions = ref([]);
const userOptions = ref([]);

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    processCode: null,
    processName: null,
    processType: null,
    status: null
  },
  rules: {
    processCode: [{ required: true, message: '流程编码不能为空', trigger: 'blur' }],
    processName: [{ required: true, message: '流程名称不能为空', trigger: 'blur' }],
    processType: [{ required: true, message: '流程类型不能为空', trigger: 'change' }]
  }
});

const { queryParams, form, rules } = toRefs(data);
const process_type_options = [
  { label: '设计新模审批', value: 'design_new_model' },
  { label: '设计修改模审批', value: 'design_modify_model' }
];
const processCodeTypeMap = {
  design_new_model_approval: 'design_new_model',
  design_modify_model_approval: 'design_modify_model'
};

const sortedViewNodes = computed(() => {
  return [...nodeList.value].sort((a, b) => {
    const aOrder = Number(a.nodeOrder ?? a.node_order ?? 0);
    const bOrder = Number(b.nodeOrder ?? b.node_order ?? 0);
    return aOrder - bOrder;
  });
});

const roleNameMap = computed(() => {
  return roleOptions.value.reduce((map, role) => {
    map[String(role.roleId ?? role.role_id)] = role.roleName ?? role.role_name;
    return map;
  }, {});
});

const userNameMap = computed(() => {
  return userOptions.value.reduce((map, user) => {
    map[String(user.userId ?? user.user_id)] = formatUserOption(user);
    return map;
  }, {});
});

function getList() {
  loading.value = true;
  listProcessDefinition(queryParams.value).then(response => {
    processList.value = (response.rows || []).map(normalizeProcessForDisplay);
    total.value = response.total;
    loading.value = false;
  });
}

function getOptionData() {
  Promise.all([
    listRole({ pageNum: 1, pageSize: 999, status: '0' }),
    listUser({ pageNum: 1, pageSize: 999, status: '0' })
  ]).then(([roleRes, userRes]) => {
    roleOptions.value = roleRes.rows || [];
    userOptions.value = userRes.rows || [];
  }).catch(() => {
    roleOptions.value = [];
    userOptions.value = [];
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm('queryFormRef');
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function reset() {
  form.value = {
    id: null,
    processCode: null,
    processName: null,
    processType: null,
    description: null,
    status: 'active',
    nodes: []
  };
  proxy.resetForm('formRef');
}

function handleAdd() {
  reset();
  form.value.nodes = [
    createNode({ nodeCode: 'START', nodeName: '开始', nodeType: 'start' }),
    createNode({ nodeCode: 'APPROVE_1', nodeName: '审批节点1', nodeType: 'approval', approverType: 'role' }),
    createNode({ nodeCode: 'END', nodeName: '结束', nodeType: 'end' })
  ].map(normalizeNodeForForm);
  open.value = true;
  title.value = '添加流程定义';
}

function handleEdit(row) {
  reset();
  getProcessDefinition(row.id).then(response => {
    form.value = normalizeProcessForDisplay(response.data.process || {});
    form.value.nodes = (response.data.nodes || []).map(normalizeNodeForForm);
    open.value = true;
    title.value = '修改流程定义';
  });
}

function handleView(row) {
  getProcessDefinition(row.id).then(response => {
    viewProcess.value = normalizeProcessForDisplay(response.data.process || row || {});
    nodeList.value = response.data.nodes || [];
    nodeOpen.value = true;
  });
}

function handleDelete() {
  if (ids.value.length === 0) {
    proxy.$modal.msgWarning('请选择要删除的流程定义');
    return;
  }
  proxy.$modal.confirm('是否确认删除选中的流程定义?').then(() => {
    return delProcessDefinition(ids.value.join(','));
  }).then(() => {
    getList();
    proxy.$modal.msgSuccess('删除成功');
  }).catch(() => {});
}

function addNode() {
  form.value.nodes.push(createNode({
    nodeCode: 'NODE_' + (form.value.nodes.length + 1),
    nodeName: '节点' + (form.value.nodes.length + 1),
    nodeType: 'approval',
    approverType: 'role'
  }));
}

function removeNode(index) {
  form.value.nodes.splice(index, 1);
}

function submitForm() {
  proxy.$refs.formRef.validate(valid => {
    if (valid) {
      const submitData = {
        process: {
          id: form.value.id,
          processCode: form.value.processCode,
          processName: form.value.processName,
          processType: normalizeProcessTypeValue(form.value.processType, form.value.processCode),
          description: form.value.description,
          status: form.value.status
        },
        nodes: form.value.nodes.map(normalizeNodeForSubmit)
      };
      if (form.value.id) {
        updateProcessDefinition(submitData).then(response => {
          proxy.$modal.msgSuccess('修改成功');
          open.value = false;
          getList();
        });
      } else {
        addProcessDefinition(submitData).then(response => {
          proxy.$modal.msgSuccess('新增成功');
          open.value = false;
          getList();
        });
      }
    }
  });
}

function createNode(payload = {}) {
  return {
    nodeCode: null,
    nodeName: null,
    nodeType: 'approval',
    approverType: 'role',
    approverIds: '',
    roleIds: '',
    approverIdList: [],
    roleIdList: [],
    selectionMode: 'role_auto',
    allowSubmitterOverride: 0,
    commentRequired: 0,
    ...payload
  };
}

function normalizeNodeForForm(node = {}) {
  return {
    ...createNode(node),
    approverIdList: splitIdList(node.approverIds ?? node.approver_ids),
    roleIdList: splitIdList(node.roleIds ?? node.role_ids),
    selectionMode: node.selectionMode ?? node.selection_mode ?? 'role_auto',
    allowSubmitterOverride: 0,
    commentRequired: Number(node.commentRequired ?? node.comment_required ?? 0)
  };
}

function normalizeNodeForSubmit(node = {}) {
  const isApproval = node.nodeType === 'approval';
  const approverType = isApproval ? node.approverType : 'user';
  return {
    ...node,
    approverType,
    approverIds: isApproval && approverType === 'user' ? joinIdList(node.approverIdList) : '',
    roleIds: isApproval && approverType === 'role' ? joinIdList(node.roleIdList) : '',
    selectionMode: isApproval && approverType === 'role' ? node.selectionMode || 'role_auto' : null,
    allowSubmitterOverride: 0,
    commentRequired: isApproval ? Number(node.commentRequired || 0) : 0
  };
}

function splitIdList(value) {
  if (Array.isArray(value)) return value.map(item => Number(item)).filter(Boolean);
  return String(value || '')
    .split(',')
    .map(item => Number(String(item).trim()))
    .filter(Boolean);
}

function joinIdList(value) {
  return (value || []).filter(Boolean).join(',');
}

function formatUserOption(user = {}) {
  const name = user.nickName || user.userName || user.user_name || user.nick_name || user.userId;
  const account = user.userName || user.user_name;
  return account && account !== name ? `${name} (${account})` : String(name || '');
}

function normalizeProcessForDisplay(process = {}) {
  return {
    ...process,
    processType: normalizeProcessTypeValue(process.processType ?? process.process_type, process.processCode ?? process.process_code)
  };
}

function normalizeProcessTypeValue(value, processCode) {
  const normalized = String(value ?? '').trim();
  if (process_type_options.some(item => item.value === normalized)) {
    return normalized;
  }
  return processCodeTypeMap[String(processCode || '').trim()] || normalized;
}

function processTypeLabel(value) {
  const normalized = normalizeProcessTypeValue(value, viewProcess.value?.processCode ?? viewProcess.value?.process_code);
  return process_type_options.find(item => item.value === normalized)?.label || '通用审批';
}

function nodeTypeValue(node = {}) {
  return node.nodeType || node.node_type || 'approval';
}

function nodeTypeLabel(node = {}) {
  const value = nodeTypeValue(node);
  if (value === 'start') return '开始';
  if (value === 'end') return '结束';
  return '审批';
}

function nodeTypeTag(node = {}) {
  const value = nodeTypeValue(node);
  if (value === 'start') return 'success';
  if (value === 'end') return 'info';
  return 'primary';
}

function approverTypeLabel(node = {}) {
  const value = approverTypeValue(node);
  if (value === 'user') return '固定人员';
  if (value === 'role') return '按角色';
  if (value === 'dept_head') return '发起人部门主管';
  return '系统自动处理';
}

function approverTypeValue(node = {}) {
  return node.approverType || node.approver_type;
}

function approverMemberLabel(node = {}) {
  const approverType = approverTypeValue(node);
  if (approverType === 'user') return '固定人员';
  if (approverType === 'role') return '可审批角色';
  return '匹配规则';
}

function approverNames(node = {}) {
  const approverType = approverTypeValue(node);
  if (approverType === 'user') {
    return namesByIds(node.approverIds ?? node.approver_ids, userNameMap.value, '未选择固定人员');
  }
  if (approverType === 'role') {
    return namesByIds(node.roleIds ?? node.role_ids, roleNameMap.value, '未选择可审批角色');
  }
  if (approverType === 'dept_head') return '按发起人所在部门自动匹配主管';
  return '-';
}

function namesByIds(value, nameMap, emptyText) {
  const ids = splitIdList(value);
  if (!ids.length) return emptyText;
  return ids.map(id => nameMap[String(id)] || `编号 ${id}`).join('、');
}

function selectionModeLabel(node = {}) {
  const mode = node.selectionMode || node.selection_mode;
  if (mode === 'role_user_select') return '手动选择';
  if (mode === 'role_auto') return '自动分配';
  return '不需要选择';
}

function formatMinuteTime(value) {
  if (!value) return '-';
  return String(value).replace('T', ' ').slice(0, 16);
}

getList();
getOptionData();
</script>

<style scoped>
.workflow-definition-dialog :deep(.el-dialog__body) {
  max-height: calc(100vh - 170px);
  overflow: auto;
}

.workflow-node-edit-table {
  width: 100%;
  margin-bottom: 15px;
}

.workflow-node-edit-table :deep(.el-scrollbar__bar.is-horizontal) {
  display: none;
}

.workflow-node-dialog :deep(.el-dialog__body) {
  padding-top: 8px;
}

.node-view-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 16px;
  margin-bottom: 18px;
  border: 1px solid #e5eaf3;
  border-radius: 8px;
  background: #f8fbff;
}

.node-view-title {
  color: #17233d;
  font-size: 16px;
  font-weight: 700;
  line-height: 24px;
}

.node-view-subtitle {
  margin-top: 4px;
  color: #6b778c;
  font-size: 13px;
}

.node-timeline {
  max-height: 62vh;
  padding-right: 4px;
  overflow-y: auto;
}

.node-timeline-item {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr);
  column-gap: 10px;
}

.node-timeline-rail {
  position: relative;
  display: flex;
  justify-content: center;
}

.node-timeline-dot {
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid #d7dfe9;
  background: #fff;
  color: #8b97aa;
  font-size: 12px;
  font-weight: 700;
}

.node-timeline-dot.is-start {
  border-color: #24b36b;
  background: #eaf8f0;
  color: #15995a;
}

.node-timeline-dot.is-approval {
  border-color: #409eff;
  background: #ecf5ff;
  color: #1d74d8;
}

.node-timeline-dot.is-end {
  border-color: #c7d0dd;
  background: #f5f7fa;
  color: #7a869a;
}

.node-timeline-line {
  position: absolute;
  top: 26px;
  bottom: -14px;
  left: 50%;
  width: 1px;
  background: #dce3ed;
  transform: translateX(-50%);
}

.node-card {
  min-width: 0;
  margin-bottom: 14px;
  padding: 14px 16px;
  border: 1px solid #e5eaf3;
  border-radius: 8px;
  background: #fff;
}

.node-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.node-step {
  color: #8b97aa;
  font-size: 12px;
  line-height: 18px;
}

.node-name {
  color: #17233d;
  font-size: 15px;
  font-weight: 700;
  line-height: 22px;
}

.node-summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 16px;
}

.node-field {
  min-width: 0;
}

.node-field.is-wide {
  grid-column: 1 / -1;
}

.node-field-label {
  display: block;
  margin-bottom: 3px;
  color: #8b97aa;
  font-size: 12px;
  line-height: 18px;
}

.node-field-value {
  display: block;
  min-height: 20px;
  color: #303a4d;
  font-size: 13px;
  line-height: 20px;
  word-break: break-word;
}
</style>

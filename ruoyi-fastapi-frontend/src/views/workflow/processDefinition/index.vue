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
          <el-option label="设计订单审批" value="design_order" />
          <el-option label="采购申请审批" value="purchase_request" />
          <el-option label="交期变更审批" value="delivery_change" />
          <el-option label="设变申请审批" value="design_change" />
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
      <el-table-column label="流程编码" prop="processCode" width="150" />
      <el-table-column label="流程名称" prop="processName" width="200" />
      <el-table-column label="流程类型" prop="processType" width="150">
        <template #default="scope">
          <dict-tag :options="process_type_options" :value="scope.row.processType" />
        </template>
      </el-table-column>
      <el-table-column label="描述" prop="description" show-overflow-tooltip />
      <el-table-column label="状态" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.status === 'active' ? 'success' : 'danger'">
            {{ scope.row.status === 'active' ? '启用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="版本" prop="version" width="80" />
      <el-table-column label="创建时间" prop="createdAt" width="180" />
      <el-table-column label="操作" align="center" width="200">
        <template #default="scope">
          <el-button link type="primary" icon="Edit" @click="handleEdit(scope.row)">修改</el-button>
          <el-button link type="primary" icon="View" @click="handleView(scope.row)">查看节点</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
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
                <el-option label="设计订单审批" value="design_order" />
                <el-option label="采购申请审批" value="purchase_request" />
                <el-option label="交期变更审批" value="delivery_change" />
                <el-option label="设变申请审批" value="design_change" />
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
        <el-table :data="form.nodes" border style="margin-bottom: 15px">
          <el-table-column label="节点编码" width="120">
            <template #default="scope">
              <el-input v-model="scope.row.nodeCode" placeholder="节点编码" />
            </template>
          </el-table-column>
          <el-table-column label="节点名称" width="120">
            <template #default="scope">
              <el-input v-model="scope.row.nodeName" placeholder="节点名称" />
            </template>
          </el-table-column>
          <el-table-column label="节点类型" width="120">
            <template #default="scope">
              <el-select v-model="scope.row.nodeType" placeholder="类型">
                <el-option label="开始" value="start" />
                <el-option label="审批" value="approval" />
                <el-option label="结束" value="end" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="审批人类型" width="120">
            <template #default="scope">
              <el-select v-model="scope.row.approverType" placeholder="类型" :disabled="scope.row.nodeType !== 'approval'">
                <el-option label="指定用户" value="user" />
                <el-option label="指定角色" value="role" />
                <el-option label="部门主管" value="dept_head" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="审批人ID" width="150">
            <template #default="scope">
              <el-input v-model="scope.row.approverIds" placeholder="用户ID,逗号分隔" :disabled="scope.row.nodeType !== 'approval' || scope.row.approverType !== 'user'" />
            </template>
          </el-table-column>
          <el-table-column label="角色ID" width="150">
            <template #default="scope">
              <el-input v-model="scope.row.roleIds" placeholder="角色ID,逗号分隔" :disabled="scope.row.nodeType !== 'approval' || scope.row.approverType !== 'role'" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="80">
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

    <el-dialog title="查看节点" v-model="nodeOpen" width="800px" append-to-body>
      <el-table :data="nodeList" border>
        <el-table-column label="节点编码" prop="nodeCode" width="120" />
        <el-table-column label="节点名称" prop="nodeName" width="150" />
        <el-table-column label="节点类型" prop="nodeType" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.nodeType === 'start' ? 'success' : scope.row.nodeType === 'end' ? 'info' : 'primary'">
              {{ scope.row.nodeType === 'start' ? '开始' : scope.row.nodeType === 'end' ? '结束' : '审批' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="节点顺序" prop="nodeOrder" width="100" />
        <el-table-column label="审批人类型" prop="approverType" width="120">
          <template #default="scope">
            {{ scope.row.approverType === 'user' ? '指定用户' : scope.row.approverType === 'role' ? '指定角色' : '部门主管' }}
          </template>
        </el-table-column>
        <el-table-column label="审批人ID" prop="approverIds" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { listProcessDefinition, getProcessDefinition, addProcessDefinition, updateProcessDefinition, delProcessDefinition } from '@/api/workflow';

const { proxy } = getCurrentInstance();
const processList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref('');
const open = ref(false);
const nodeOpen = ref(false);
const nodeList = ref([]);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);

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
  { label: '设计订单审批', value: 'design_order' },
  { label: '采购申请审批', value: 'purchase_request' },
  { label: '交期变更审批', value: 'delivery_change' },
  { label: '设变申请审批', value: 'design_change' }
];

function getList() {
  loading.value = true;
  listProcessDefinition(queryParams.value).then(response => {
    processList.value = response.rows;
    total.value = response.total;
    loading.value = false;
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
    { nodeCode: 'START', nodeName: '开始', nodeType: 'start', approverType: 'user', approverIds: '', roleIds: '' },
    { nodeCode: 'APPROVE_1', nodeName: '审批节点1', nodeType: 'approval', approverType: 'user', approverIds: '', roleIds: '' },
    { nodeCode: 'END', nodeName: '结束', nodeType: 'end', approverType: 'user', approverIds: '', roleIds: '' }
  ];
  open.value = true;
  title.value = '添加流程定义';
}

function handleEdit(row) {
  reset();
  getProcessDefinition(row.id).then(response => {
    form.value = response.data.process;
    form.value.nodes = response.data.nodes || [];
    open.value = true;
    title.value = '修改流程定义';
  });
}

function handleView(row) {
  getProcessDefinition(row.id).then(response => {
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
  form.value.nodes.push({
    nodeCode: 'NODE_' + (form.value.nodes.length + 1),
    nodeName: '节点' + (form.value.nodes.length + 1),
    nodeType: 'approval',
    approverType: 'user',
    approverIds: '',
    roleIds: ''
  });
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
          processType: form.value.processType,
          description: form.value.description,
          status: form.value.status
        },
        nodes: form.value.nodes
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

getList();
</script>

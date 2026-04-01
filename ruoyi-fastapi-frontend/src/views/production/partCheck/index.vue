<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="检查单号" prop="checkNo">
        <el-input
          v-model="queryParams.checkNo"
          placeholder="请输入检查单号"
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
      <el-form-item label="检查结果" prop="checkResult">
        <el-select v-model="queryParams.checkResult" placeholder="请选择" clearable style="width: 150px">
          <el-option label="齐套" :value="1" />
          <el-option label="不齐套" :value="0" />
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
          icon="Check"
          @click="handleCheck"
          v-hasPermi="['part:check:add']"
        >执行齐套检查</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['part:check:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="recordList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="检查单号" align="center" prop="checkNo" width="180" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="150" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="检查结果" align="center" prop="checkResult" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.checkResult === 1" type="success">齐套</el-tag>
          <el-tag v-else type="danger">不齐套</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="完成零件" align="center" prop="completeParts" width="120">
        <template #default="scope">
          <span>{{ scope.row.completeParts }} / {{ scope.row.totalParts }}</span>
        </template>
      </el-table-column>
      <el-table-column label="完成率" align="center" prop="completeRate" width="120">
        <template #default="scope">
          <el-progress 
            :percentage="scope.row.completeRate || 0" 
            :stroke-width="12" 
            :text-inside="true"
            :color="getProgressColor(scope.row.completeRate || 0)"
            :status="scope.row.completeRate === 100 ? 'success' : ''"
            :show-text="true"
          />
        </template>
      </el-table-column>
      <el-table-column label="检查时间" align="center" prop="checkTime" width="160">
        <template #default="scope">
          <span>{{ formatCheckTime(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="检查人" align="center" prop="checkerName" width="100" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="info">待检查</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="success">已完成</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="150" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="查看明细" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['part:check:list']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['part:check:remove']"></el-button>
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
      <el-form ref="checkFormRef" :model="checkForm" :rules="rules" label-width="100px">
        <el-form-item label="选择模具" prop="moldId">
          <el-select v-model="checkForm.moldId" placeholder="请选择模具" style="width: 100%" filterable>
            <el-option
              v-for="item in moldOptions"
              :key="item.id"
              :label="item.moldNo + ' - ' + item.moldName"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitCheck">确 定</el-button>
          <el-button @click="open = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="零件齐套明细" v-model="detailOpen" width="1000px" append-to-body>
      <el-table v-loading="detailLoading" :data="detailList">
        <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" :show-overflow-tooltip="true" />
        <el-table-column label="工艺" align="center" prop="processName" width="150" />
        <el-table-column label="工序总数" align="center" prop="totalOperations" width="100" />
        <el-table-column label="已完成" align="center" prop="completedOperations" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.completedOperations >= scope.row.totalOperations ? 'success' : 'warning'" size="small">
              {{ scope.row.completedOperations }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="进度" align="center" prop="progress" width="150">
          <template #default="scope">
            <el-progress :percentage="scope.row.progress || 0" :stroke-width="10" :text-inside="true" />
          </template>
        </el-table-column>
        <el-table-column label="是否完成" align="center" prop="isComplete" width="100">
          <template #default="scope">
            <el-tag v-if="scope.row.isComplete === 1" type="success">已完成</el-tag>
            <el-tag v-else type="danger">未完成</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="PartCheck">
import { listPartCheckRecord, listPartCheckDetail, executePartCheck, delPartCheckRecord } from "@/api/production/partCheck";
import { listMold } from "@/api/system/mold";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();

const recordList = ref([]);
const detailList = ref([]);
const moldOptions = ref([]);
const open = ref(false);
const detailOpen = ref(false);
const loading = ref(true);
const detailLoading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const ids = ref([]);
const multiple = ref(true);

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    checkNo: undefined,
    moldNo: undefined,
    checkResult: undefined
  },
  checkForm: {
    moldId: undefined
  }
});

const { queryParams, checkForm } = toRefs(data);

const rules = {
  moldId: [
    { required: true, message: "模具不能为空", trigger: "change" }
  ]
};

function formatCheckTime(row = {}) {
  const value = row.checkTime ?? row.check_time ?? row.createdAt ?? row.created_at;
  if (!value) {
    return "-";
  }
  const formatted = parseTime(value);
  if (!formatted || formatted.includes("0-0-0")) {
    return "-";
  }
  return formatted;
}

function getProgressColor(rate) {
  if (rate >= 100) return '#67c23a'; // 绿色 - 完全齐套
  if (rate >= 80) return '#e6a23c'; // 橙色 - 基本齐套
  return '#f56c6c'; // 红色 - 不齐套
}

function getList() {
  loading.value = true;
  listPartCheckRecord(queryParams.value).then(response => {
    recordList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function getMoldList() {
  listMold({ pageNum: 1, pageSize: 1000 }).then(response => {
    moldOptions.value = response.rows || [];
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

function handleCheck() {
  checkForm.value = { moldId: undefined };
  getMoldList();
  open.value = true;
  title.value = "执行零件齐套检查";
}

function submitCheck() {
  proxy.$refs["checkFormRef"].validate(valid => {
    if (valid) {
      executePartCheck(checkForm.value.moldId).then(response => {
        ElMessage.success("齐套检查执行成功");
        open.value = false;
        getList();
      });
    }
  });
}

function handleDetail(row) {
  detailLoading.value = true;
  detailOpen.value = true;
  listPartCheckDetail({ recordId: row.id }).then(response => {
    detailList.value = response.rows;
    detailLoading.value = false;
  }).catch(() => {
    detailLoading.value = false;
  });
}

function handleDelete(row) {
  const recordIds = row.id || ids.value.join(',');
  ElMessageBox.confirm('是否确认删除选中的检查记录?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delPartCheckRecord(recordIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

getList();
</script>

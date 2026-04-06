<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="入库单号" prop="inboundNo">
        <el-input
          v-model="queryParams.inboundNo"
          placeholder="请输入入库单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料编号" prop="materialNo">
        <el-input
          v-model="queryParams.materialNo"
          placeholder="请输入物料编号"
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
          <el-option label="已分配" :value="0" />
          <el-option label="已领料" :value="1" />
          <el-option label="已消耗" :value="2" />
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
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['inbound:allocation:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="allocationList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
      <el-table-column label="物料编号" align="center" prop="materialNo" width="120" />
      <el-table-column label="物料名称" align="center" prop="materialName" :show-overflow-tooltip="true" />
      <el-table-column label="规格型号" align="center" prop="specification" width="120" />
      <el-table-column label="分配数量" align="center" prop="allocatedQuantity" width="100" />
      <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="BOM编号" align="center" prop="bomNo" width="120" />
      <el-table-column label="批次号" align="center" prop="batchNo" width="200" />
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="success">已分配</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="warning">已领料</el-tag>
          <el-tag v-else type="info">已消耗</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="100" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['inbound:allocation:remove']"></el-button>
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

    <el-dialog title="分配入库物料到模具" v-model="allocateOpen" width="800px" append-to-body>
      <el-descriptions :column="2" border class="mb20">
        <el-descriptions-item label="物料编号">{{ currentDetail.materialNo }}</el-descriptions-item>
        <el-descriptions-item label="物料名称">{{ currentDetail.materialName }}</el-descriptions-item>
        <el-descriptions-item label="规格型号">{{ currentDetail.specification }}</el-descriptions-item>
        <el-descriptions-item label="入库数量">{{ currentDetail.inboundQuantity }}</el-descriptions-item>
      </el-descriptions>

      <el-divider content-position="left">需要该物料的模具列表</el-divider>

      <el-table :data="moldRequirements" @selection-change="handleMoldSelectionChange">
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
        <el-table-column label="BOM编号" align="center" prop="bomNo" width="120" />
        <el-table-column label="需求数量" align="center" prop="requiredQuantity" width="100" />
        <el-table-column label="已采购" align="center" prop="purchasedQuantity" width="80" />
        <el-table-column label="已分配" align="center" prop="allocatedQuantity" width="80" />
        <el-table-column label="缺口" align="center" prop="shortageQuantity" width="80">
          <template #default="scope">
            <span :class="scope.row.shortageQuantity > 0 ? 'text-danger' : 'text-success'">
              {{ scope.row.shortageQuantity }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="分配数量" align="center" width="120">
          <template #default="scope">
            <el-input-number v-model="scope.row.allocateQuantity" :min="0" :max="scope.row.shortageQuantity" size="small" style="width: 100px" />
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitAllocate">确 定</el-button>
          <el-button @click="allocateOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="InboundAllocation">
import { listInboundAllocation, getMaterialRequirements, allocateToMold, delInboundAllocation } from "@/api/warehouse/inboundAllocation";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance } from 'vue';
import { useRoute } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();

const allocationList = ref([]);
const moldRequirements = ref([]);
const selectedMolds = ref([]);
const allocateOpen = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const ids = ref([]);
const multiple = ref(true);
const currentDetail = ref({});

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inboundNo: undefined,
    materialNo: undefined,
    moldNo: undefined,
    status: undefined
  }
});

const { queryParams } = toRefs(data);

function getList() {
  loading.value = true;
  listInboundAllocation(queryParams.value).then(response => {
    allocationList.value = response.rows;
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
  multiple.value = !selection.length;
}

function handleMoldSelectionChange(selection) {
  selectedMolds.value = selection;
}

function openAllocateDialog(detail) {
  currentDetail.value = detail;
  getMaterialRequirements(detail.materialId).then(response => {
    moldRequirements.value = (response.data || []).map(item => ({
      ...item,
      allocateQuantity: 0
    }));
    allocateOpen.value = true;
  });
}

function submitAllocate() {
  const allocations = selectedMolds.value
    .filter(m => m.allocateQuantity > 0)
    .map(m => ({
      mold_id: m.moldId,
      mold_no: m.moldNo,
      mold_name: m.moldName,
      bom_id: m.bomId,
      bom_no: m.bomNo,
      quantity: m.allocateQuantity
    }));

  if (allocations.length === 0) {
    ElMessage.warning("请选择要分配的模具并填写分配数量");
    return;
  }

  const data = {
    inboundDetailId: currentDetail.value.id,
    allocations: allocations
  };

  allocateToMold(data).then(() => {
    ElMessage.success("分配成功");
    allocateOpen.value = false;
    getList();
  });
}

function handleDelete(row) {
  const allocationIds = row.id || ids.value.join(',');
  ElMessageBox.confirm('是否确认删除选中的分配记录?', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function() {
    return delInboundAllocation(allocationIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

if (typeof route.query?.moldNo === 'string' && route.query.moldNo) {
  queryParams.value.moldNo = route.query.moldNo;
}

getList();
</script>

<style scoped>
.text-danger {
  color: #f56c6c;
}
.text-success {
  color: #67c23a;
}
.mb20 {
  margin-bottom: 20px;
}
</style>

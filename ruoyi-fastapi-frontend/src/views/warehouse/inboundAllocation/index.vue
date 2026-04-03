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

    <el-card shadow="never" class="guide-card">
      <div class="guide-card__content">
        <div>
          <div class="guide-card__title">入库分配闭环区</div>
          <div class="guide-card__desc">
            这里处理物料入库后分配到模具/BOM 的动作，先确认来源上下文，再继续追踪领料和消耗。
          </div>
        </div>
        <div class="guide-card__actions">
          <el-button :type="queryParams.status === undefined ? 'primary' : 'default'" @click="applyQuickFilter({ status: undefined })">全部记录</el-button>
          <el-button :type="Number(queryParams.status) === 0 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 0 })">已分配</el-button>
          <el-button :type="Number(queryParams.status) === 1 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 1 })">已领料</el-button>
          <el-button :type="Number(queryParams.status) === 2 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 2 })">已消耗</el-button>
        </div>
      </div>
      <div class="guide-card__focus">{{ allocationFocusText }}</div>
    </el-card>

    <el-row :gutter="12" class="summary-row">
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.status === undefined }" @click="applyQuickFilter({ status: undefined })">
          <div class="summary-label">当前结果数</div>
          <div class="summary-value">{{ total }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.status) === 0 }" @click="applyQuickFilter({ status: 0 })">
          <div class="summary-label">已分配</div>
          <div class="summary-value primary">{{ allocatedCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.status) === 1 }" @click="applyQuickFilter({ status: 1 })">
          <div class="summary-label">已领料</div>
          <div class="summary-value warning">{{ pickedCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.status) === 2 }" @click="applyQuickFilter({ status: 2 })">
          <div class="summary-label">已消耗</div>
          <div class="summary-value success">{{ consumedCount }}</div>
        </el-card>
      </el-col>
    </el-row>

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
      <el-table-column label="来源说明" align="center" min-width="220" show-overflow-tooltip>
        <template #default="scope">
          {{ allocationSourceSummary(scope.row) }}
        </template>
      </el-table-column>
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
      <el-table-column label="操作" align="center" width="300" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-button link type="primary" @click="handleViewInbound(scope.row)">入库单</el-button>
          <el-button link type="warning" @click="handleViewMold(scope.row)">模具</el-button>
          <el-button link type="success" @click="handleViewBom(scope.row)">BOM</el-button>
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
import { computed, ref, reactive, toRefs, getCurrentInstance, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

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
const allocatedCount = computed(() => allocationList.value.filter(item => Number(item?.status) === 0).length);
const pickedCount = computed(() => allocationList.value.filter(item => Number(item?.status) === 1).length);
const consumedCount = computed(() => allocationList.value.filter(item => Number(item?.status) === 2).length);
const allocationFocusText = computed(() => {
  const sourceParts = [queryParams.value.inboundNo, queryParams.value.moldNo, queryParams.value.materialNo].filter(Boolean).join(' / ');
  if (sourceParts) {
    return `当前查看的是 ${sourceParts} 的分配记录，可直接回看入库单、模具详情或 BOM 明细。`;
  }
  if (Number(queryParams.value.status) === 0) {
    return `当前聚焦已分配记录，共 ${allocatedCount.value} 条，适合继续跟踪是否已经领料。`;
  }
  if (Number(queryParams.value.status) === 1) {
    return `当前聚焦已领料记录，共 ${pickedCount.value} 条，建议继续核对产线消耗和实际投料。`;
  }
  if (Number(queryParams.value.status) === 2) {
    return `当前聚焦已消耗记录，共 ${consumedCount.value} 条，可用于回看完整物料闭环。`;
  }
  return `当前页承接入库分配、领料和消耗跟踪，共 ${total.value} 条分配记录。`;
});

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

function applyQuickFilter(patch = {}) {
  queryParams.value = {
    ...queryParams.value,
    ...patch,
    pageNum: 1
  };
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  queryParams.value.inboundNo = undefined;
  queryParams.value.materialNo = undefined;
  queryParams.value.moldNo = undefined;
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

function allocationSourceSummary(row = {}) {
  const inboundNo = row.inboundNo ?? row.inbound_no;
  const moldNo = row.moldNo ?? row.mold_no;
  const bomNo = row.bomNo ?? row.bom_no;
  const materialNo = row.materialNo ?? row.material_no;
  return [inboundNo ? `入库 ${inboundNo}` : "", moldNo ? `模具 ${moldNo}` : "", bomNo ? `BOM ${bomNo}` : "", materialNo ? `物料 ${materialNo}` : ""]
    .filter(Boolean)
    .join(" / ") || "-";
}

function handleViewInbound(row) {
  if (!row?.inboundId && !row?.inbound_id && !row?.inboundNo) {
    ElMessage.warning("当前分配记录缺少入库单信息");
    return;
  }
  const inboundId = row.inboundId ?? row.inbound_id;
  router.push({
    path: "/warehouse/inbound",
    query: {
      inboundId: inboundId ? String(inboundId) : undefined,
      inboundNo: row.inboundNo || row.inbound_no || undefined,
      autoOpen: inboundId ? "1" : undefined,
      t: String(Date.now())
    }
  });
}

function handleViewMold(row) {
  if (!row?.moldId) {
    ElMessage.warning("当前分配记录缺少模具信息");
    return;
  }
  router.push(`/system/mold-detail/index/${row.moldId}`);
}

function handleViewBom(row) {
  if (!row?.moldId) {
    ElMessage.warning("当前分配记录缺少 BOM 上下文");
    return;
  }
  router.push({
    path: "/system/bom",
    query: {
      moldId: String(row.moldId),
      bomId: row.bomId ? String(row.bomId) : undefined,
      materialNo: row.materialNo || undefined,
      activeTab: "detail",
      t: String(Date.now())
    }
  });
}

function applyRouteQuery() {
  const nextQuery = { ...queryParams.value };
  if (typeof route.query?.inboundNo === 'string' && route.query.inboundNo) {
    nextQuery.inboundNo = route.query.inboundNo;
  }
  if (typeof route.query?.moldNo === 'string' && route.query.moldNo) {
    nextQuery.moldNo = route.query.moldNo;
  }
  if (typeof route.query?.materialNo === 'string' && route.query.materialNo) {
    nextQuery.materialNo = route.query.materialNo;
  }
  if (route.query.status !== undefined && route.query.status !== null && route.query.status !== '') {
    nextQuery.status = Number(route.query.status);
  }
  queryParams.value = nextQuery;
}

onMounted(() => {
  applyRouteQuery();
  getList();
});
</script>

<style scoped>
.guide-card {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
}
.guide-card__content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.guide-card__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.guide-card__desc {
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.6;
}
.guide-card__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.guide-card__focus {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary-dark-2);
  font-size: 13px;
  line-height: 1.6;
}
.summary-row {
  margin-bottom: 16px;
}
.summary-card {
  border-radius: 12px;
}
.summary-card.clickable {
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
.summary-card.clickable:hover {
  transform: translateY(-2px);
}
.summary-card.active {
  border-color: var(--el-color-primary);
  box-shadow: 0 10px 24px rgba(64, 158, 255, 0.12);
}
.summary-label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.summary-value {
  margin-top: 8px;
  font-size: 26px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.summary-value.primary {
  color: var(--el-color-primary);
}
.summary-value.warning {
  color: var(--el-color-warning);
}
.summary-value.success {
  color: var(--el-color-success);
}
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

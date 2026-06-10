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
          :disabled="deleteDisabled"
          @click="handleDelete"
          v-hasPermi="['inbound:allocation:remove']"
        >删除</el-button>
      </el-col>
    </el-row>

    <el-card shadow="never" class="pending-card">
      <template #header>
        <div class="pending-card__header">
          <span>入库分配明细</span>
          <span class="pending-card__tip">展示分配可用型入库明细，未分配行可继续分配，已分配行保留分配记录</span>
        </div>
      </template>

      <el-table v-loading="pendingLoading" :data="pendingDetailList" row-key="id">
        <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
        <el-table-column label="物料编号" align="center" prop="materialNo" width="120" />
        <el-table-column label="物料名称" align="center" prop="materialName" min-width="220" class-name="material-name-column" />
        <el-table-column label="归属方式" align="center" prop="ownershipModeLabel" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.ownershipModeSnapshot === 'direct_assign' ? 'success' : 'info'">
              {{ scope.row.ownershipModeLabel || "-" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="模具/零件" align="center" min-width="160" :show-overflow-tooltip="true">
          <template #default="scope">
            <span>{{ formatDetailTarget(scope.row) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="批次号" align="center" prop="batchNo" width="170" />
        <el-table-column label="分配状态" align="center" prop="assignmentStatusLabel" width="100">
          <template #default="scope">
            <el-tag :type="getAssignmentStatusTagType(scope.row.assignmentStatus)">
              {{ scope.row.assignmentStatusLabel || "-" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="入库数量" align="center" prop="inboundQuantity" width="100" />
        <el-table-column label="已分配" align="center" prop="assignedQuantity" width="90" />
        <el-table-column label="未分配" align="center" prop="unassignedQuantity" width="90" />
        <el-table-column label="操作" align="center" width="170">
          <template #default="scope">
            <el-button
              link
              type="primary"
              @click="openAllocateDialog(scope.row)"
              v-hasPermi="['inbound:allocation:add']"
              :disabled="!canAllocateDetail(scope.row)"
            >
              入库分配
            </el-button>
            <el-button
              link
              type="warning"
              @click="openFreeStockDialog(scope.row)"
              v-hasPermi="['inbound:allocation:add']"
              :disabled="!canReleaseToFreeStock(scope.row)"
            >
              转空闲料
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-table v-loading="loading" :data="allocationList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="150" />
      <el-table-column label="物料编号" align="center" prop="materialNo" width="120" />
      <el-table-column label="物料名称" align="center" prop="materialName" min-width="220" class-name="material-name-column" />
      <el-table-column label="规格型号" align="center" prop="specification" min-width="170" class-name="specification-column" :show-overflow-tooltip="true" />
      <el-table-column label="分配数量" align="center" prop="allocatedQuantity" width="100" />
      <el-table-column label="来源" align="center" prop="sourceTypeLabel" width="100">
        <template #default="scope">
          <el-tag :type="isAutoAllocation(scope.row) ? 'success' : 'info'">
            {{ scope.row.sourceTypeLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="目标类型" align="center" prop="targetRequirementTypeLabel" width="100" />
      <el-table-column label="目标ID" align="center" prop="targetRequirementId" width="100" />
      <el-table-column label="归属方式" align="center" prop="ownershipModeLabel" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.ownershipModeSnapshot === 'direct_assign' ? 'success' : 'info'">
            {{ scope.row.ownershipModeLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
      <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
      <el-table-column label="零件名称" align="center" prop="partName" width="140" :show-overflow-tooltip="true" />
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
            <el-button
              link
              type="primary"
              icon="Delete"
              :disabled="isAutoAllocation(scope.row)"
              @click="handleDelete(scope.row)"
              v-hasPermi="['inbound:allocation:remove']"
            ></el-button>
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

    <el-dialog title="分配入库物料到目标需求" v-model="allocateOpen" width="1180px" class="allocation-dialog" append-to-body>
      <el-descriptions :column="2" border class="mb20">
        <el-descriptions-item label="物料编号">{{ currentDetail.materialNo }}</el-descriptions-item>
        <el-descriptions-item label="物料名称">{{ currentDetail.materialName }}</el-descriptions-item>
        <el-descriptions-item label="归属方式">{{ currentDetail.ownershipModeLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="分配状态">{{ currentDetail.assignmentStatusLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="规格型号">{{ currentDetail.specification }}</el-descriptions-item>
        <el-descriptions-item label="入库数量">{{ currentDetail.inboundQuantity }}</el-descriptions-item>
      </el-descriptions>

      <div class="allocation-toolbar">
        <span class="allocation-toolbar__hint">可分配数量：{{ getCurrentAvailableQuantity() }}</span>
        <div class="allocation-toolbar__actions">
          <el-button size="small" type="primary" plain @click="handleAutoAllocateByShortage">一键按缺口分配</el-button>
          <el-button size="small" @click="clearAllocateQuantity">清空分配数量</el-button>
        </div>
      </div>

      <el-divider content-position="left">目标需求列表</el-divider>

      <el-table :data="moldRequirements" @selection-change="handleMoldSelectionChange">
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="目标类型" align="center" prop="targetRequirementTypeLabel" width="100" />
        <el-table-column label="目标ID" align="center" prop="targetRequirementId" width="100" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="模具名称" align="center" prop="moldName" :show-overflow-tooltip="true" />
        <el-table-column label="零件编号" align="center" prop="partNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" width="140" :show-overflow-tooltip="true" />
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

      <el-divider content-position="left">当前入库明细分配追溯</el-divider>

      <el-table v-loading="traceLoading" :data="allocationTraceList" empty-text="当前入库明细暂无分配记录">
        <el-table-column label="来源" align="center" prop="sourceTypeLabel" width="100" />
        <el-table-column label="目标类型" align="center" prop="targetRequirementTypeLabel" width="100" />
        <el-table-column label="目标ID" align="center" prop="targetRequirementId" width="100" />
        <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
        <el-table-column label="零件名称" align="center" prop="partName" width="140" :show-overflow-tooltip="true" />
        <el-table-column label="BOM编号" align="center" prop="bomNo" width="120" />
        <el-table-column label="分配数量" align="center" prop="allocatedQuantity" width="100" />
        <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
          <template #default="scope">
            <span>{{ parseTime(scope.row.createdAt) }}</span>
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

    <el-dialog title="转空闲料" v-model="freeStockOpen" width="520px" append-to-body>
      <el-form :model="freeStockForm" label-width="100px">
        <el-form-item label="入库单号">
          <span>{{ freeStockDetail.inboundNo || "-" }}</span>
        </el-form-item>
        <el-form-item label="模具/零件">
          <span>{{ formatDetailTarget(freeStockDetail) }}</span>
        </el-form-item>
        <el-form-item label="可转数量">
          <span>{{ freeStockDetail.unassignedQuantity || 0 }}</span>
        </el-form-item>
        <el-form-item label="转空闲数量">
          <el-input-number v-model="freeStockForm.freeStockQuantity" :min="0" :max="toNumber(freeStockDetail.unassignedQuantity)" :precision="3" style="width: 180px" />
        </el-form-item>
        <el-form-item label="原因类型">
          <el-select v-model="freeStockForm.freeStockReasonType" placeholder="请选择原因" style="width: 220px">
            <el-option label="余料" value="remainder" />
            <el-option label="设计变更" value="design_change" />
            <el-option label="订单取消" value="order_cancelled" />
            <el-option label="质量异常" value="quality_abnormal" />
            <el-option label="手工调整" value="manual_adjustment" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常空闲料">
          <el-switch v-model="freeStockForm.abnormalFlag" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="freeStockForm.remark" type="textarea" :rows="3" maxlength="200" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitFreeStock">确 定</el-button>
          <el-button @click="freeStockOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="InboundAllocation">
import { listInboundAllocation, getMaterialRequirements, allocateToMold, delInboundAllocation, releaseInboundAllocationToFreeStock } from "@/api/warehouse/inboundAllocation";
import { listMaterialInboundDetail } from "@/api/material/inboundDetail";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, computed } from 'vue';
import { useRoute } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();

const allocationList = ref([]);
const pendingDetailList = ref([]);
const moldRequirements = ref([]);
const selectedMolds = ref([]);
const allocationTraceList = ref([]);
const allocateOpen = ref(false);
const freeStockOpen = ref(false);
const loading = ref(true);
const pendingLoading = ref(false);
const traceLoading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const ids = ref([]);
const currentDetail = ref({});
const freeStockDetail = ref({});
const selectedAllocations = ref([]);
const freeStockForm = ref({
  freeStockQuantity: 0,
  freeStockReasonType: "remainder",
  abnormalFlag: false,
  remark: ""
});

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

const deleteDisabled = computed(() =>
  selectedAllocations.value.length === 0 || selectedAllocations.value.some(item => isAutoAllocation(item))
);

function toNumber(value) {
  const numeric = Number(value ?? 0);
  return Number.isFinite(numeric) ? numeric : 0;
}

function isAutoAllocation(row = {}) {
  return String(row.sourceType ?? row.source_type ?? "") === "auto_direct_assign";
}

function getAssignmentStatusTagType(status) {
  if (status === "auto_assigned" || status === "fully_allocated") {
    return "success";
  }
  if (status === "partially_allocated" || status === "mixed_assignment") {
    return "warning";
  }
  return "info";
}

function formatDetailTarget(detail = {}) {
  return [detail.moldNo, detail.partName ?? detail.boardPartName].filter(Boolean).join(" / ") || "-";
}

function canAllocateDetail(detail = {}) {
  return String(detail.ownershipModeSnapshot ?? "") === "allocate_after_inbound" && toNumber(detail.unassignedQuantity) > 0;
}

function canShowAllocationDetail(detail = {}) {
  return String(detail.ownershipModeSnapshot ?? "") === "allocate_after_inbound";
}

function canReleaseToFreeStock(detail = {}) {
  return toNumber(detail.unassignedQuantity) > 0 && !["locked", "scrapped", "depleted"].includes(String(detail.assignmentStatus || ""));
}

async function getPendingDetailList() {
  pendingLoading.value = true;
  try {
    const detailResponse = await listMaterialInboundDetail({
      pageNum: 1,
      pageSize: 500,
      inboundNo: queryParams.value.inboundNo,
      materialNo: queryParams.value.materialNo,
      excludeProcessorPartInventory: true,
      requireActiveMaterial: true
    });

    const moldKeyword = String(queryParams.value.moldNo || "").trim().toLowerCase();
    pendingDetailList.value = (detailResponse?.rows || [])
      .map((item) => {
        const inboundQuantity = toNumber(item?.qualifiedQuantity ?? item?.inboundQuantity);
        const assignedQuantity = toNumber(item?.assignedQuantity);
        const rawUnassignedQuantity = item?.unassignedQuantity;
        const unassignedQuantity = rawUnassignedQuantity === undefined || rawUnassignedQuantity === null
          ? Math.max(inboundQuantity - assignedQuantity, 0)
          : toNumber(rawUnassignedQuantity);
        return {
          ...item,
          inboundQuantity: Number(inboundQuantity.toFixed(3)),
          assignedQuantity: Number(assignedQuantity.toFixed(3)),
          unassignedQuantity: Number(unassignedQuantity.toFixed(3))
        };
      })
      .filter((item) => {
        if (!item.materialId) {
          return false;
        }
        if (Number(item.materialIsDeleted ?? item.material_is_deleted ?? 0) === 1) {
          return false;
        }
        if (item.processorInboundTarget === "finished" || item.processorInboundTarget === "semi_finished") {
          return false;
        }
        if (item.processorDeliveryId || item.processorDeliveryDetailId || item.outsourceOrderId) {
          return false;
        }
        if (!canShowAllocationDetail(item)) {
          return false;
        }
        if (!moldKeyword) {
          return true;
        }
        return formatDetailTarget(item).toLowerCase().includes(moldKeyword);
      });
  } finally {
    pendingLoading.value = false;
  }
}

async function getList() {
  loading.value = true;
  try {
    const response = await listInboundAllocation(queryParams.value);
    allocationList.value = response.rows;
    total.value = response.total;
  } finally {
    loading.value = false;
  }
  await getPendingDetailList();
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
  selectedAllocations.value = selection;
  ids.value = selection.map(item => item.id);
}

function handleMoldSelectionChange(selection) {
  selectedMolds.value = selection;
}

function getCurrentAvailableQuantity() {
  const availableByUnallocated = toNumber(currentDetail.value?.unassignedQuantity);
  if (availableByUnallocated > 0) {
    return Number(availableByUnallocated.toFixed(3));
  }
  return Number(toNumber(currentDetail.value?.inboundQuantity).toFixed(3));
}

function clearAllocateQuantity() {
  moldRequirements.value = moldRequirements.value.map((item) => ({
    ...item,
    allocateQuantity: 0
  }));
  selectedMolds.value = [];
}

async function loadAllocationTrace(inboundDetailId) {
  if (!inboundDetailId) {
    allocationTraceList.value = [];
    return;
  }
  traceLoading.value = true;
  try {
    const response = await listInboundAllocation({
      inboundDetailId,
      pageNum: 1,
      pageSize: 200
    });
    allocationTraceList.value = response?.rows || [];
  } finally {
    traceLoading.value = false;
  }
}

function handleAutoAllocateByShortage() {
  let remaining = getCurrentAvailableQuantity();
  if (remaining <= 0) {
    ElMessage.warning("当前可分配数量为0，无法自动分配");
    return;
  }

  let allocatedTotal = 0;
  const nextRows = moldRequirements.value.map((item) => {
    if (remaining <= 0) {
      return {
        ...item,
        allocateQuantity: 0
      };
    }
    const shortage = Math.max(toNumber(item.shortageQuantity), 0);
    const allocateQuantity = Math.min(shortage, remaining);
    remaining = Number((remaining - allocateQuantity).toFixed(3));
    allocatedTotal += allocateQuantity;
    return {
      ...item,
      allocateQuantity: Number(allocateQuantity.toFixed(3))
    };
  });

  moldRequirements.value = nextRows;
  selectedMolds.value = nextRows.filter((item) => toNumber(item.allocateQuantity) > 0);
  ElMessage.success(`已按缺口自动分配 ${Number(allocatedTotal.toFixed(3))}`);
}

function openAllocateDialog(detail) {
  if (!canAllocateDetail(detail)) {
    ElMessage.warning("当前入库明细不是可分配物料，或已无可分配数量");
    return;
  }
  selectedMolds.value = [];
  currentDetail.value = detail;
  allocationTraceList.value = [];
  Promise.all([
    getMaterialRequirements(detail.materialId ?? detail.material_id, {
      inboundDetailId: detail.id,
      materialId: detail.materialId ?? detail.material_id
    }),
    loadAllocationTrace(detail.id)
  ]).then(([response]) => {
    moldRequirements.value = (response.data || []).map(item => ({
      ...item,
      allocateQuantity: 0
    }));
    allocateOpen.value = true;
  });
}

function submitAllocate() {
  const allocations = moldRequirements.value
    .filter(m => toNumber(m.allocateQuantity) > 0)
    .map(m => ({
      target_requirement_type: m.targetRequirementType,
      target_requirement_id: m.targetRequirementId,
      mold_id: m.moldId,
      mold_no: m.moldNo,
      mold_name: m.moldName,
      part_id: m.partId,
      part_no: m.partNo,
      part_name: m.partName,
      bom_id: m.bomId,
      bom_no: m.bomNo,
      quantity: toNumber(m.allocateQuantity)
    }));

  if (allocations.length === 0) {
    ElMessage.warning("请先填写分配数量");
    return;
  }

  const data = {
    inboundDetailId: currentDetail.value.id,
    allocations: allocations
  };

  allocateToMold(data).then(() => {
    ElMessage.success("分配成功");
    selectedMolds.value = [];
    return getList();
  }).then(() => {
    allocateOpen.value = false;
  });
}

function openFreeStockDialog(detail) {
  if (!canReleaseToFreeStock(detail)) {
    ElMessage.warning("当前入库明细没有可转空闲的未分配数量");
    return;
  }
  freeStockDetail.value = detail;
  freeStockForm.value = {
    freeStockQuantity: Number(toNumber(detail.unassignedQuantity).toFixed(3)),
    freeStockReasonType: "remainder",
    abnormalFlag: false,
    remark: ""
  };
  freeStockOpen.value = true;
}

function submitFreeStock() {
  const freeStockQuantity = toNumber(freeStockForm.value.freeStockQuantity);
  if (freeStockQuantity <= 0) {
    ElMessage.warning("请填写转空闲数量");
    return;
  }
  const data = {
    inboundDetailId: freeStockDetail.value.id,
    quantity: freeStockQuantity,
    reasonType: freeStockForm.value.freeStockReasonType,
    abnormalFlag: freeStockForm.value.abnormalFlag,
    remark: freeStockForm.value.remark
  };
  releaseInboundAllocationToFreeStock(data).then(() => {
    ElMessage.success("转空闲料成功");
    return getList();
  }).then(() => {
    freeStockOpen.value = false;
  });
}

function handleDelete(row) {
  const targetRows = row ? [row] : selectedAllocations.value;
  if (!targetRows.length) {
    ElMessage.warning("请选择要删除的分配记录");
    return;
  }
  if (targetRows.some(item => isAutoAllocation(item))) {
    ElMessage.warning("自动归属记录不支持在入库分配页面删除");
    return;
  }
  const allocationIds = row?.id || ids.value.join(',');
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
if (typeof route.query?.materialNo === 'string' && route.query.materialNo) {
  queryParams.value.materialNo = route.query.materialNo;
}
if (typeof route.query?.inboundNo === 'string' && route.query.inboundNo) {
  queryParams.value.inboundNo = route.query.inboundNo;
}

getList();
</script>

<style scoped>
.pending-card {
  margin-bottom: 12px;
}

.pending-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  font-weight: 600;
}

.pending-card__tip {
  color: #667085;
  font-size: 12px;
  font-weight: 400;
}

.allocation-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.allocation-toolbar__hint {
  color: #334155;
  font-weight: 600;
}

.allocation-toolbar__actions {
  display: flex;
  gap: 8px;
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

.allocation-dialog :deep(.el-dialog) {
  width: min(1120px, 95vw);
}

:deep(.material-name-column .cell) {
  white-space: normal;
  word-break: break-all;
  line-height: 20px;
}

:deep(.specification-column .cell) {
  white-space: nowrap;
}
</style>

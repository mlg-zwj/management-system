<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="批次号" prop="batchNo">
        <el-input
          v-model="queryParams.batchNo"
          placeholder="请输入批次号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料名称" prop="materialName">
        <el-input
          v-model="queryParams.materialName"
          placeholder="请输入物料名称"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="可用" value="available" />
          <el-option label="锁定" value="locked" />
          <el-option label="耗尽" value="depleted" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete()"
          v-hasPermi="['material:batch:remove']"
        >
          删除
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="warning"
          plain
          icon="RefreshRight"
          :disabled="transferDisabled"
          @click="handleTransfer()"
          v-hasPermi="['material:scrap:transfer']"
        >
          转闲置
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="batchList" class="batch-table" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="批次号" align="center" prop="batchNo" min-width="170" />
      <el-table-column label="物料编号" align="center" prop="materialNo" min-width="130" />
      <el-table-column label="材质" align="center" prop="materialName" min-width="120" />
      <el-table-column label="归属方式" align="center" prop="ownershipModeLabel" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.ownershipModeSnapshot === 'direct_assign' ? 'success' : 'info'">
            {{ scope.row.ownershipModeLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="分配状态" align="center" prop="assignmentStatusLabel" width="110">
        <template #default="scope">
          <el-tag :type="getAssignmentStatusTagType(scope.row.assignmentStatus)">
            {{ scope.row.assignmentStatusLabel || "-" }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="规格型号" align="center" prop="specification" min-width="160" />
      <el-table-column label="单位" align="center" prop="unit" width="80" />
      <el-table-column label="批次数量" align="center" prop="quantity" width="100" />
      <el-table-column label="剩余数量" align="center" prop="remainingQuantity" width="100" />
      <el-table-column label="已归属/已分配" align="center" prop="assignedQuantity" width="120" />
      <el-table-column label="未分配" align="center" prop="unassignedQuantity" width="100" />
      <el-table-column label="模具/零件" align="center" min-width="160" :show-overflow-tooltip="true">
        <template #default="scope">
          <span>{{ formatBatchTarget(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="单价" align="center" prop="unitPrice" width="100" />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="140" />
      <el-table-column label="供应商批次号" align="center" prop="supplierBatchNo" min-width="160" />
      <el-table-column label="入库单号" align="center" prop="inboundNo" min-width="150" />
      <el-table-column label="存放仓库" align="center" prop="warehouse" min-width="120" />
      <el-table-column label="存放位置" align="center" prop="location" min-width="110" />
      <el-table-column label="生产日期" align="center" prop="productionDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.productionDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="有效期" align="center" prop="expiryDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expiryDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'available'" type="success">可用</el-tag>
          <el-tag v-else-if="scope.row.status === 'locked'" type="warning">锁定</el-tag>
          <el-tag v-else type="danger">耗尽</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="160" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button
              link
              type="primary"
              icon="View"
              @click="handleDetail(scope.row)"
              v-hasPermi="['material:batch:query']"
            />
          </el-tooltip>
          <el-tooltip content="转闲置" placement="top">
            <el-button
              link
              type="primary"
              icon="RefreshRight"
              :disabled="!canTransfer(scope.row)"
              @click="handleTransfer(scope.row)"
              v-hasPermi="['material:scrap:transfer']"
            />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="primary"
              icon="Delete"
              @click="handleDelete(scope.row)"
              v-hasPermi="['material:batch:remove']"
            />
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

    <el-dialog title="转入闲置库存" v-model="transferOpen" width="560px" append-to-body>
      <el-form ref="transferRef" :model="transferForm" :rules="transferRules" label-width="110px">
        <el-form-item label="来源批次">
          <el-input v-model="transferForm.batchNo" disabled />
        </el-form-item>
        <el-form-item label="物料">
          <el-input :model-value="[transferForm.materialNo, transferForm.materialName].filter(Boolean).join(' / ')" disabled />
        </el-form-item>
        <el-form-item label="可转数量">
          <el-input :model-value="transferForm.maxQuantity" disabled />
        </el-form-item>
        <el-form-item label="转闲置数量" prop="transferQuantity">
          <el-input-number
            v-model="transferForm.transferQuantity"
            :min="0"
            :max="transferForm.maxQuantity"
            :precision="3"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="闲置类型">
          <el-input :model-value="getScrapCategoryLabel(transferForm.materialCategory)" disabled />
        </el-form-item>
        <el-form-item label="仓库" prop="warehouse">
          <el-input v-model="transferForm.warehouse" placeholder="默认沿用来源批次仓库" />
        </el-form-item>
        <el-form-item label="库位" prop="location">
          <el-input v-model="transferForm.location" placeholder="默认沿用来源批次库位" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="transferForm.remark" type="textarea" :rows="3" maxlength="300" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitTransfer">确定</el-button>
          <el-button @click="transferOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="title" v-model="open" width="880px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="批次号">{{ detailForm.batchNo }}</el-descriptions-item>
        <el-descriptions-item label="物料编号">{{ detailForm.materialNo }}</el-descriptions-item>
        <el-descriptions-item label="物料名称">{{ detailForm.materialName }}</el-descriptions-item>
        <el-descriptions-item label="归属方式">{{ detailForm.ownershipModeLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="规格型号">{{ detailForm.specification }}</el-descriptions-item>
        <el-descriptions-item label="分配状态">{{ detailForm.assignmentStatusLabel || "-" }}</el-descriptions-item>
        <el-descriptions-item label="单位">{{ detailForm.unit }}</el-descriptions-item>
        <el-descriptions-item label="批次数量">{{ detailForm.quantity }}</el-descriptions-item>
        <el-descriptions-item label="已归属/已分配">{{ detailForm.assignedQuantity }}</el-descriptions-item>
        <el-descriptions-item label="未分配">{{ detailForm.unassignedQuantity }}</el-descriptions-item>
        <el-descriptions-item label="单价">{{ detailForm.unitPrice }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.partnerName }}</el-descriptions-item>
        <el-descriptions-item label="供应商批次号">{{ detailForm.supplierBatchNo }}</el-descriptions-item>
        <el-descriptions-item label="模具编号">{{ detailForm.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="零件名称">{{ detailForm.partName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="共料组">{{ detailForm.sharedGroupCode || "-" }}</el-descriptions-item>
        <el-descriptions-item label="板件零件">{{ detailForm.boardPartName || detailForm.boardPartCode || "-" }}</el-descriptions-item>
        <el-descriptions-item label="库存识别键" :span="2">{{ detailForm.inventoryIdentityKey || "-" }}</el-descriptions-item>
        <el-descriptions-item label="存放仓库">{{ detailForm.warehouse }}</el-descriptions-item>
        <el-descriptions-item label="存放位置">{{ detailForm.location }}</el-descriptions-item>
        <el-descriptions-item label="生产日期">{{ parseTime(detailForm.productionDate, '{y}-{m}-{d}') }}</el-descriptions-item>
        <el-descriptions-item label="有效期">{{ parseTime(detailForm.expiryDate, '{y}-{m}-{d}') }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag v-if="detailForm.status === 'available'" type="success">可用</el-tag>
          <el-tag v-else-if="detailForm.status === 'locked'" type="warning">锁定</el-tag>
          <el-tag v-else type="danger">耗尽</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="备注">{{ detailForm.remark }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialBatch">
import { delMaterialBatch, getMaterialBatch, listMaterialBatch } from "@/api/material/batch";
import { transferScrapInventory } from "@/api/warehouse/scrapInventory";
import { parseTime } from "@/utils/ruoyi";
import { computed, getCurrentInstance, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";

const { proxy } = getCurrentInstance();

const batchList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const detailForm = ref({});
const ids = ref([]);
const multiple = ref(true);
const single = ref(true);
const selectedRows = ref([]);
const transferOpen = ref(false);
const transferDisabled = computed(() => single.value || !canTransfer(selectedRows.value[0]));

const transferForm = ref({
  sourceBatchId: undefined,
  batchNo: "",
  materialNo: "",
  materialName: "",
  materialCategory: "",
  maxQuantity: 0,
  transferQuantity: 1,
  warehouse: "",
  location: "",
  remark: ""
});

const transferRules = {
  transferQuantity: [{ required: true, message: "请输入转闲置数量", trigger: "change" }]
};

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    batchNo: undefined,
    materialName: undefined,
    status: undefined
  }
});

const { queryParams } = toRefs(data);

function getAssignmentStatusTagType(status) {
  if (status === "auto_assigned" || status === "fully_allocated") {
    return "success";
  }
  if (status === "partially_allocated" || status === "mixed_assignment") {
    return "warning";
  }
  return "info";
}

function formatBatchTarget(row = {}) {
  return [row.moldNo, row.partName ?? row.boardPartName].filter(Boolean).join(" / ") || "-";
}

function toNumber(value) {
  const numberValue = Number(value ?? 0);
  return Number.isFinite(numberValue) ? numberValue : 0;
}

function hasValue(value) {
  return value !== undefined && value !== null && value !== "";
}

function getBatchTransferableQuantity(row = {}) {
  const remainingQuantity = toNumber(row.remainingQuantity ?? row.remaining_quantity ?? row.quantity);
  const rawUnassignedQuantity = row.unassignedQuantity ?? row.unassigned_quantity;
  if (!hasValue(rawUnassignedQuantity)) {
    return remainingQuantity;
  }
  return Math.min(remainingQuantity, toNumber(rawUnassignedQuantity));
}

function canTransfer(row = {}) {
  return row.status === "available" && getBatchTransferableQuantity(row) > 0;
}

function getScrapCategoryLabel(materialCategory) {
  return materialCategory === "steel_plate" ? "钢料闲置" : "五金闲置";
}

function getList() {
  loading.value = true;
  listMaterialBatch(queryParams.value)
    .then(response => {
      batchList.value = response.rows || [];
      total.value = response.total || 0;
    })
    .finally(() => {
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
  selectedRows.value = selection;
  ids.value = selection.map(item => item.id);
  multiple.value = !selection.length;
  single.value = selection.length !== 1;
}

function handleDetail(row) {
  getMaterialBatch(row.id).then(response => {
    detailForm.value = response.data || response;
    open.value = true;
    title.value = "物料批次详情";
  });
}

function handleTransfer(row) {
  const target = row || selectedRows.value[0];
  if (!target?.id) {
    ElMessage.warning("请选择要转闲置的物料批次");
    return;
  }
  if (!canTransfer(target)) {
    ElMessage.warning("当前批次没有未分配数量，不能转闲置");
    return;
  }
  const maxQuantity = getBatchTransferableQuantity(target);
  transferForm.value = {
    sourceBatchId: target.id,
    batchNo: target.batchNo,
    materialNo: target.materialNo,
    materialName: target.materialName,
    materialCategory: target.materialCategory,
    maxQuantity,
    transferQuantity: Math.min(maxQuantity, 1),
    warehouse: target.warehouse || "",
    location: target.location || "",
    remark: ""
  };
  transferOpen.value = true;
}

async function submitTransfer() {
  await proxy.$refs["transferRef"].validate();
  const quantity = toNumber(transferForm.value.transferQuantity);
  if (quantity <= 0 || quantity > transferForm.value.maxQuantity) {
    ElMessage.warning("请检查转闲置数量");
    return;
  }
  await transferScrapInventory({
    sourceBatchId: transferForm.value.sourceBatchId,
    transferQuantity: quantity,
    warehouse: transferForm.value.warehouse,
    location: transferForm.value.location,
    remark: transferForm.value.remark
  });
  ElMessage.success("转闲置成功");
  transferOpen.value = false;
  getList();
}

async function handleDelete(row) {
  const batchIds = row?.id || ids.value.join(",");
  if (!batchIds) {
    ElMessage.warning("请选择要删除的物料批次");
    return;
  }
  await ElMessageBox.confirm(`是否确认删除物料批次编号为“${batchIds}”的数据项？`, "提示", {
    type: "warning"
  });
  await delMaterialBatch(batchIds);
  ElMessage.success("删除成功");
  getList();
}

getList();
</script>

<style scoped>
.batch-table :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
}
</style>

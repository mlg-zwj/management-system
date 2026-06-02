<template>
  <div class="app-container">
    <el-form :model="queryParams" :inline="true" class="outbound-query">
      <el-form-item label="出库单号">
        <el-input
          v-model="queryParams.outboundNo"
          placeholder="请输入出库单号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 140px">
          <el-option label="草稿" value="draft" />
          <el-option label="已确认" value="confirmed" />
        </el-select>
      </el-form-item>
      <el-form-item label="回调">
        <el-select v-model="queryParams.callbackStatus" placeholder="请选择回调状态" clearable style="width: 150px">
          <el-option label="成功" value="success" />
          <el-option label="失败" value="failed" />
          <el-option label="重试中" value="retrying" />
        </el-select>
      </el-form-item>
      <el-form-item label="供应商">
        <el-input
          v-model="queryParams.supplierName"
          placeholder="请输入供应商"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button
          type="primary"
          plain
          icon="Plus"
          @click="openCreateDialog"
          v-hasPermi="['warehouse:partInventoryOutbound:add']"
        >
          新增出库单
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="outboundList">
      <el-table-column label="出库单号" prop="outboundNo" min-width="170" :show-overflow-tooltip="true" />
      <el-table-column label="类型" prop="outboundType" width="110">
        <template #default="{ row }">{{ row.outboundType === "outsource" ? "委外" : row.outboundType || "-" }}</template>
      </el-table-column>
      <el-table-column label="状态" prop="status" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'confirmed' ? 'success' : 'info'" effect="plain">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="供应商" prop="supplierName" min-width="160" :show-overflow-tooltip="true" />
      <el-table-column label="回调状态" prop="callbackStatus" width="120">
        <template #default="{ row }">
          <el-tag :type="getCallbackTag(row.callbackStatus)" effect="plain">
            {{ getCallbackLabel(row.callbackStatus) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="出库时间" prop="outboundTime" width="160">
        <template #default="{ row }">{{ parseTime(row.outboundTime || row.confirmedAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="创建时间" prop="createdAt" width="160">
        <template #default="{ row }">{{ parseTime(row.createdAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="170" fixed="right">
        <template #default="{ row }">
          <el-tooltip content="详情" placement="top">
            <el-button
              link
              type="primary"
              icon="View"
              @click="handleDetail(row)"
              v-hasPermi="['warehouse:partInventoryOutbound:query']"
            />
          </el-tooltip>
          <el-tooltip v-if="row.status !== 'confirmed'" content="确认出库" placement="top">
            <el-button
              link
              type="primary"
              icon="Check"
              @click="handleConfirm(row)"
              v-hasPermi="['warehouse:partInventoryOutbound:confirm']"
            />
          </el-tooltip>
          <el-tooltip v-if="row.status === 'confirmed' && row.callbackStatus === 'failed'" content="重试回调" placement="top">
            <el-button
              link
              type="warning"
              icon="RefreshRight"
              @click="handleRetry(row)"
              v-hasPermi="['warehouse:partInventoryOutbound:callbackRetry']"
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

    <el-dialog title="新增半成品出库单" v-model="createOpen" width="1080px" append-to-body>
      <el-form :model="form" label-width="90px">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="供应商">
              <el-input v-model="form.supplierName" placeholder="请输入委外供应商" />
            </el-form-item>
          </el-col>
          <el-col :span="16">
            <el-form-item label="备注">
              <el-input v-model="form.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <div class="selector-layout">
        <section class="inventory-picker">
          <div class="panel-title">可出库半成品</div>
          <el-form :model="inventoryQuery" :inline="true" class="compact-query">
            <el-form-item label="模具">
              <el-input v-model="inventoryQuery.moldNo" clearable style="width: 140px" @keyup.enter="loadInventoryList" />
            </el-form-item>
            <el-form-item label="零件">
              <el-input v-model="inventoryQuery.partNo" clearable style="width: 140px" @keyup.enter="loadInventoryList" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" link @click="loadInventoryList">搜索</el-button>
            </el-form-item>
          </el-form>
          <el-table v-loading="inventoryLoading" :data="inventoryList" height="360">
            <el-table-column label="库存编号" prop="inventoryNo" min-width="150" />
            <el-table-column label="模具" prop="moldNo" width="120" />
            <el-table-column label="零件" prop="partNo" width="120" />
            <el-table-column label="数量" prop="quantity" width="90" />
            <el-table-column label="状态" prop="inventoryStatus" width="90">
              <template #default="{ row }">{{ getInventoryStatusLabel(row.inventoryStatus) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="80" align="center">
              <template #default="{ row }">
                <el-button type="primary" link @click="addItem(row)">加入</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>

        <section class="selected-items">
          <div class="panel-title">出库明细</div>
          <el-table :data="form.items" height="420">
            <el-table-column label="库存编号" prop="inventoryNo" min-width="150" />
            <el-table-column label="零件" prop="partNo" width="120" />
            <el-table-column label="名称" prop="partName" min-width="140" />
            <el-table-column label="出库数量" width="150">
              <template #default="{ row }">
                <el-input-number v-model="row.quantity" :min="0.001" :precision="3" :step="1" style="width: 125px" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="80" align="center">
              <template #default="{ $index }">
                <el-button type="danger" link @click="removeItem($index)">移除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>
      </div>

      <template #footer>
        <el-button @click="createOpen = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="submitCreate">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog title="半成品出库单详情" v-model="detailOpen" width="920px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="出库单号">{{ detail.outboundNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ getStatusLabel(detail.status) }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detail.supplierName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="回调状态">{{ getCallbackLabel(detail.callbackStatus) }}</el-descriptions-item>
        <el-descriptions-item label="回调错误" :span="2">{{ detail.callbackError || "-" }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detail.remark || "-" }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="detail.items || []" class="mt16">
        <el-table-column label="库存编号" prop="inventoryNo" min-width="160" />
        <el-table-column label="模具编号" prop="moldNo" width="130" />
        <el-table-column label="零件编号" prop="partNo" width="130" />
        <el-table-column label="零件名称" prop="partName" min-width="150" />
        <el-table-column label="数量" prop="quantity" width="100" />
        <el-table-column label="callbackRef" prop="callbackRef" min-width="210" :show-overflow-tooltip="true" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="PartInventoryOutbound">
import { getCurrentInstance, onMounted, reactive, ref, toRefs } from "vue";
import {
  confirmSemiFinishedOutbound,
  createSemiFinishedOutbound,
  getSemiFinishedOutbound,
  listPartInventory,
  listSemiFinishedOutbound,
  retrySemiFinishedOutboundCallback
} from "@/api/warehouse/partInventory";
import { parseTime } from "@/utils/ruoyi";

const { proxy } = getCurrentInstance();

const loading = ref(false);
const showSearch = ref(true);
const outboundList = ref([]);
const total = ref(0);
const createOpen = ref(false);
const detailOpen = ref(false);
const submitLoading = ref(false);
const inventoryLoading = ref(false);
const inventoryList = ref([]);
const detail = ref({});

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    outboundNo: undefined,
    status: undefined,
    supplierName: undefined,
    callbackStatus: undefined
  },
  inventoryQuery: {
    pageNum: 1,
    pageSize: 50,
    inventoryType: "semi_finished",
    inventoryStatus: "available",
    moldNo: undefined,
    partNo: undefined
  },
  form: {
    outboundType: "outsource",
    supplierName: undefined,
    remark: undefined,
    items: []
  }
});

const { queryParams, inventoryQuery, form } = toRefs(data);

function getList() {
  loading.value = true;
  listSemiFinishedOutbound(queryParams.value).then((response) => {
    outboundList.value = response.rows || response.data?.rows || [];
    total.value = response.total || response.data?.total || 0;
  }).finally(() => {
    loading.value = false;
  });
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryParams.value = {
    pageNum: 1,
    pageSize: 10,
    outboundNo: undefined,
    status: undefined,
    supplierName: undefined,
    callbackStatus: undefined
  };
  getList();
}

function openCreateDialog() {
  form.value = {
    outboundType: "outsource",
    supplierName: undefined,
    remark: undefined,
    items: []
  };
  createOpen.value = true;
  loadInventoryList();
}

function loadInventoryList() {
  inventoryLoading.value = true;
  listPartInventory(inventoryQuery.value).then((response) => {
    inventoryList.value = response.rows || response.data?.rows || [];
  }).finally(() => {
    inventoryLoading.value = false;
  });
}

function addItem(row) {
  if (form.value.items.some((item) => item.inventoryId === row.id)) {
    proxy.$modal.msgWarning("该库存已在明细中");
    return;
  }
  form.value.items.push({
    inventoryId: row.id,
    inventoryNo: row.inventoryNo,
    quantity: Number(row.quantity || 0),
    callbackRef: row.callbackRef,
    moldNo: row.moldNo,
    partNo: row.partNo,
    partName: row.partName
  });
}

function removeItem(index) {
  form.value.items.splice(index, 1);
}

function submitCreate() {
  if (!form.value.items.length) {
    proxy.$modal.msgWarning("请至少选择一条出库明细");
    return;
  }
  submitLoading.value = true;
  createSemiFinishedOutbound(form.value).then(() => {
    proxy.$modal.msgSuccess("新增成功");
    createOpen.value = false;
    getList();
  }).finally(() => {
    submitLoading.value = false;
  });
}

function handleDetail(row) {
  getSemiFinishedOutbound(row.id).then((response) => {
    detail.value = response.data || {};
    detailOpen.value = true;
  });
}

function handleConfirm(row) {
  proxy.$modal.confirm(`确认出库单 ${row.outboundNo} 已真实发货？`).then(() => {
    return confirmSemiFinishedOutbound(row.id);
  }).then(() => {
    proxy.$modal.msgSuccess("确认成功");
    getList();
  }).catch(() => {});
}

function handleRetry(row) {
  proxy.$modal.confirm(`重新发送出库单 ${row.outboundNo} 的排产回调？`).then(() => {
    return retrySemiFinishedOutboundCallback(row.id);
  }).then(() => {
    proxy.$modal.msgSuccess("已重试");
    getList();
  }).catch(() => {});
}

function getStatusLabel(value) {
  return { draft: "草稿", confirmed: "已确认" }[value] || value || "-";
}

function getCallbackLabel(value) {
  return { success: "成功", failed: "失败", retrying: "重试中" }[value] || value || "未回调";
}

function getCallbackTag(value) {
  return { success: "success", failed: "danger", retrying: "warning" }[value] || "info";
}

function getInventoryStatusLabel(value) {
  return {
    available: "可用",
    locked: "锁定",
    waiting_full_return: "待回齐",
    quality_hold: "质量锁定",
    depleted: "已扣完"
  }[value] || value || "-";
}

onMounted(() => {
  getList();
});
</script>

<style scoped>
.outbound-query {
  margin-bottom: 8px;
}

.selector-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 16px;
}

.inventory-picker,
.selected-items {
  min-width: 0;
}

.panel-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.compact-query {
  margin-bottom: 8px;
}

.mt16 {
  margin-top: 16px;
}
</style>

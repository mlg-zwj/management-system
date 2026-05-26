<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch" class="part-inventory-query">
      <el-form-item label="模具编号" prop="moldNo">
        <el-input
          v-model="queryParams.moldNo"
          placeholder="请输入模具编号"
          clearable
          style="width: 160px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="零件编号" prop="partNo">
        <el-input
          v-model="queryParams.partNo"
          placeholder="请输入零件编号"
          clearable
          style="width: 160px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input
          v-model="queryParams.deliveryNo"
          placeholder="请输入发货单号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="仓库" prop="warehouseId">
        <el-select v-model="queryParams.warehouseId" placeholder="请选择仓库" clearable filterable style="width: 180px">
          <el-option
            v-for="item in warehouseOptions"
            :key="item.id"
            :label="`${item.warehouseNo || ''} ${item.warehouseName || ''}`"
            :value="item.id"
          />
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
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['warehouse:partInventory:add']"
        >
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete()"
          v-hasPermi="['warehouse:partInventory:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table
      v-loading="loading"
      :data="inventoryList"
      class="part-inventory-table"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="发货单号" align="center" prop="deliveryNo" min-width="190" :show-overflow-tooltip="true" />
      <el-table-column label="来源单号" align="center" prop="sourceNo" min-width="190" :show-overflow-tooltip="true" />
      <el-table-column label="模具编号" align="center" prop="moldNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="零件编号" align="center" prop="partNo" width="95" :show-overflow-tooltip="true" />
      <el-table-column label="零件名称" align="center" prop="partName" width="120" :show-overflow-tooltip="true" />
      <el-table-column label="数量" align="center" width="70">
        <template #default="scope">
          <span>{{ formatQuantity(scope.row.quantity) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="单位" align="center" prop="unit" width="70" />
      <el-table-column label="库存类别" align="center" prop="inventoryType" width="100">
        <template #default="scope">
          <el-tag :type="getInventoryTypeTag(scope.row.inventoryType)" effect="plain">
            {{ scope.row.inventoryTypeLabel || getInventoryTypeLabel(scope.row.inventoryType) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="仓库" align="center" min-width="170" :show-overflow-tooltip="true">
        <template #default="scope">
          <span>{{ formatWarehouse(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="已完成工序" align="center" prop="completedOperationText" min-width="180" :show-overflow-tooltip="true">
        <template #default="scope">
          <span>{{ formatCompletedOperation(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" prop="updatedAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.updatedAt || scope.row.createdAt, "{y}-{m}-{d} {h}:{i}") }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="120" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button
              link
              type="primary"
              icon="View"
              @click="handleDetail(scope.row)"
              v-hasPermi="['warehouse:partInventory:query']"
            />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button
              link
              type="primary"
              icon="Edit"
              @click="handleUpdate(scope.row)"
              v-hasPermi="['warehouse:partInventory:edit']"
            />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="primary"
              icon="Delete"
              @click="handleDelete(scope.row)"
              v-hasPermi="['warehouse:partInventory:remove']"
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

    <el-dialog title="零件库存详情" v-model="open" width="920px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="库存编号">{{ detailForm.inventoryNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="库存类别">
          <el-tag :type="getInventoryTypeTag(detailForm.inventoryType)" effect="plain">
            {{ detailForm.inventoryTypeLabel || getInventoryTypeLabel(detailForm.inventoryType) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="仓库">{{ formatWarehouse(detailForm) }}</el-descriptions-item>
        <el-descriptions-item label="项目编号">{{ detailForm.projectNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="模具编号">{{ detailForm.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="模具名称">{{ detailForm.moldName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="零件编号">{{ detailForm.partNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="零件名称">{{ detailForm.partName || "-" }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ formatQuantity(detailForm.quantity) }}</el-descriptions-item>
        <el-descriptions-item label="单位">{{ detailForm.unit || "-" }}</el-descriptions-item>
        <el-descriptions-item label="已完成工序" :span="2">{{ formatCompletedOperation(detailForm) }}</el-descriptions-item>
        <el-descriptions-item label="阶段说明" :span="2">{{ detailForm.stageRemark || "-" }}</el-descriptions-item>
        <el-descriptions-item label="发货单号">{{ detailForm.deliveryNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="来源类型">{{ detailForm.sourceType || "-" }}</el-descriptions-item>
        <el-descriptions-item label="来源单号">{{ detailForm.sourceNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusTag(detailForm.status)" effect="plain">
            {{ detailForm.statusLabel || getStatusLabel(detailForm.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ parseTime(detailForm.createdAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ parseTime(detailForm.updatedAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detailForm.remark || "-" }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog :title="title" v-model="formOpen" width="920px" append-to-body @close="cancel">
      <el-form ref="partInventoryRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="库存类别" prop="inventoryType">
              <el-select v-model="form.inventoryType" placeholder="请选择库存类别" style="width: 100%" @change="handleFormTypeChange">
                <el-option label="半成品" value="semi_finished" />
                <el-option label="成品" value="finished" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="仓库" prop="warehouseId">
              <el-select v-model="form.warehouseId" placeholder="请选择仓库" filterable style="width: 100%">
                <el-option
                  v-for="item in formWarehouseOptions"
                  :key="item.id"
                  :label="`${item.warehouseNo || ''} ${item.warehouseName || ''}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具编号" prop="moldId">
              <el-select v-model="form.moldId" placeholder="请选择模具" filterable style="width: 100%" @change="handleFormMoldChange">
                <el-option
                  v-for="item in moldOptions"
                  :key="item.id"
                  :label="`${item.moldNo || ''} ${item.moldName || ''}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具名称" prop="moldName">
              <el-input v-model="form.moldName" placeholder="选择模具后自动带出" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="零件编号" prop="partId">
              <el-select
                v-model="form.partId"
                placeholder="请先选择模具"
                filterable
                style="width: 100%"
                :disabled="!form.moldId"
                @change="handleFormPartChange"
              >
                <el-option
                  v-for="item in partOptions"
                  :key="item.id"
                  :label="`${item.partNo || ''} ${item.partName || ''}`"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="form.partName" placeholder="选择零件后自动带出" disabled />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :min="0.001" :precision="3" :step="1" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位" prop="unit">
              <el-input v-model="form.unit" placeholder="请输入单位" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="已完成工序" prop="completedOperationText">
              <el-input
                v-model="form.completedOperationText"
                placeholder="半成品必填，如 S-Z-QC"
                :disabled="form.inventoryType === 'finished'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="可用" value="available" />
                <el-option label="锁定" value="locked" />
                <el-option label="已发货" value="shipped" />
                <el-option label="已耗尽" value="depleted" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="发货单号" prop="deliveryNo">
              <el-input v-model="form.deliveryNo" placeholder="请输入发货单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源单号" prop="sourceNo">
              <el-input v-model="form.sourceNo" placeholder="请输入来源单号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="来源类型" prop="sourceType">
              <el-input v-model="form.sourceType" placeholder="请输入来源类型" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="阶段说明" prop="stageRemark">
              <el-input v-model="form.stageRemark" placeholder="请输入阶段说明" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PartInventory">
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  addPartInventory,
  delPartInventory,
  getPartInventory,
  listPartInventory,
  updatePartInventory
} from "@/api/warehouse/partInventory";
import { listWarehouse } from "@/api/master/warehouse";
import { listMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { parseTime } from "@/utils/ruoyi";

const { proxy } = getCurrentInstance();

const inventoryList = ref([]);
const warehouseOptions = ref([]);
const moldOptions = ref([]);
const partOptions = ref([]);
const open = ref(false);
const formOpen = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const title = ref("");
const detailForm = ref({});
const ids = ref([]);
const multiple = ref(true);
const isEdit = ref(false);

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inventoryType: undefined,
    warehouseId: undefined,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    deliveryNo: undefined,
    completedOperationText: undefined,
    status: undefined
  }
});

const { queryParams } = toRefs(data);

const form = ref(getDefaultForm());
const rules = {
  inventoryType: [{ required: true, message: "请选择库存类别", trigger: "change" }],
  warehouseId: [{ required: true, message: "请选择仓库", trigger: "change" }],
  moldId: [{ required: true, message: "请选择模具", trigger: "change" }],
  partId: [{ required: true, message: "请选择零件", trigger: "change" }],
  quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }],
  completedOperationText: [
    {
      validator: (_rule, value, callback) => {
        if (form.value.inventoryType === "semi_finished" && !String(value || "").trim()) {
          callback(new Error("半成品必须填写已完成工序"));
          return;
        }
        callback();
      },
      trigger: "blur"
    }
  ]
};

const formWarehouseOptions = computed(() => {
  const targetType = form.value.inventoryType === "finished" ? 5 : 4;
  return warehouseOptions.value.filter(item => Number(item.warehouseType) === targetType);
});

function getDefaultForm() {
  return {
    id: undefined,
    inventoryNo: undefined,
    inventoryType: "semi_finished",
    warehouseId: undefined,
    projectNo: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    partId: undefined,
    partNo: undefined,
    partName: undefined,
    quantity: 1,
    unit: "件",
    completedOperationText: undefined,
    stageRemark: undefined,
    deliveryNo: undefined,
    sourceType: "manual",
    sourceNo: undefined,
    status: "available",
    remark: undefined
  };
}

function getInventoryTypeLabel(value) {
  const map = {
    semi_finished: "半成品",
    finished: "成品"
  };
  return map[value] || value || "-";
}

function getInventoryTypeTag(value) {
  return value === "finished" ? "success" : "warning";
}

function getStatusLabel(value) {
  const map = {
    available: "可用",
    locked: "锁定",
    shipped: "已发货",
    depleted: "已耗尽"
  };
  return map[value] || value || "-";
}

function getStatusTag(value) {
  const map = {
    available: "success",
    locked: "warning",
    shipped: "info",
    depleted: "danger"
  };
  return map[value] || "info";
}

function formatWarehouse(row = {}) {
  return [row.warehouseNo, row.warehouseName].filter(Boolean).join(" / ") || "-";
}

function formatQuantity(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return value;
  }
  return numeric.toLocaleString(undefined, { maximumFractionDigits: 3 });
}

function formatCompletedOperation(row = {}) {
  if (row.inventoryType === "finished" && !row.completedOperationText) {
    return "最终QC合格";
  }
  return row.completedOperationText || "-";
}

async function loadWarehouseOptions() {
  try {
    const responses = await Promise.all([
      listWarehouse({ pageNum: 1, pageSize: 200, warehouseType: 4, status: 1 }),
      listWarehouse({ pageNum: 1, pageSize: 200, warehouseType: 5, status: 1 })
    ]);
    const rows = responses.flatMap(response => response.rows || []);
    const map = new Map();
    rows.forEach(item => {
      if (item?.id != null) {
        map.set(item.id, item);
      }
    });
    warehouseOptions.value = Array.from(map.values());
  } catch (error) {
    ElMessage.error("获取仓库列表失败");
  }
}

async function loadMoldOptions() {
  const response = await listMold({ pageNum: 1, pageSize: 1000 });
  moldOptions.value = response.rows || [];
}

async function loadPartOptions(moldId) {
  if (!moldId) {
    partOptions.value = [];
    return;
  }
  const response = await listPart({ pageNum: 1, pageSize: 1000, moldId });
  partOptions.value = response.rows || [];
}

function getList() {
  loading.value = true;
  listPartInventory(queryParams.value)
    .then(response => {
      inventoryList.value = response.rows || [];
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
  ids.value = selection.map(item => item.id);
  multiple.value = !selection.length;
}

function handleDetail(row) {
  getPartInventory(row.id).then(response => {
    detailForm.value = response.data || response;
    open.value = true;
  });
}

function resetForm() {
  form.value = getDefaultForm();
  partOptions.value = [];
  proxy.resetForm("partInventoryRef");
}

function handleFormTypeChange() {
  form.value.warehouseId = undefined;
  if (form.value.inventoryType === "finished") {
    form.value.completedOperationText = "最终QC合格";
  } else if (form.value.completedOperationText === "最终QC合格") {
    form.value.completedOperationText = undefined;
  }
}

async function handleFormMoldChange(moldId) {
  const mold = moldOptions.value.find(item => item.id === moldId);
  form.value.moldId = mold?.id;
  form.value.moldNo = mold?.moldNo || undefined;
  form.value.moldName = mold?.moldName || undefined;
  form.value.partId = undefined;
  form.value.partNo = undefined;
  form.value.partName = undefined;
  await loadPartOptions(moldId);
}

function handleFormPartChange(partId) {
  const part = partOptions.value.find(item => item.id === partId);
  form.value.partId = part?.id;
  form.value.partNo = part?.partNo || undefined;
  form.value.partName = part?.partName || undefined;
}

function handleAdd() {
  resetForm();
  isEdit.value = false;
  title.value = "新增零件库存";
  formOpen.value = true;
}

function normalizeFormPayload() {
  return {
    ...form.value,
    quantity: Number(form.value.quantity || 0),
    completedOperationText: form.value.inventoryType === "finished" && !form.value.completedOperationText
      ? "最终QC合格"
      : form.value.completedOperationText
  };
}

async function hydrateSelectedMoldAndPart() {
  if (!form.value.moldId && form.value.moldNo) {
    const mold = moldOptions.value.find(item => item.moldNo === form.value.moldNo);
    form.value.moldId = mold?.id;
    form.value.moldName = form.value.moldName || mold?.moldName;
  }
  await loadPartOptions(form.value.moldId);
  if (!form.value.partId && form.value.partNo) {
    const part = partOptions.value.find(item => item.partNo === form.value.partNo);
    form.value.partId = part?.id;
    form.value.partName = form.value.partName || part?.partName;
  }
}

function handleUpdate(row) {
  getPartInventory(row.id).then(async response => {
    const data = response.data || response;
    form.value = {
      ...getDefaultForm(),
      ...data,
      quantity: data.quantity == null ? 1 : Number(data.quantity)
    };
    isEdit.value = true;
    title.value = "修改零件库存";
    formOpen.value = true;
    await hydrateSelectedMoldAndPart();
  });
}

function submitForm() {
  proxy.$refs.partInventoryRef.validate(valid => {
    if (!valid) {
      return;
    }
    const request = isEdit.value ? updatePartInventory : addPartInventory;
    request(normalizeFormPayload()).then(() => {
      ElMessage.success(isEdit.value ? "修改成功" : "新增成功");
      formOpen.value = false;
      getList();
    });
  });
}

function cancel() {
  formOpen.value = false;
  resetForm();
}

async function handleDelete(row) {
  const inventoryIds = row?.id || ids.value.join(",");
  if (!inventoryIds) {
    ElMessage.warning("请选择要删除的零件库存");
    return;
  }
  await ElMessageBox.confirm(`是否确认删除零件库存编号为“${inventoryIds}”的数据项？`, "提示", {
    type: "warning"
  });
  await delPartInventory(inventoryIds);
  ElMessage.success("删除成功");
  getList();
}

onMounted(() => {
  loadWarehouseOptions();
  loadMoldOptions();
  getList();
});
</script>

<style scoped>
.part-inventory-query {
  row-gap: 0;
}

.part-inventory-table :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
}
</style>

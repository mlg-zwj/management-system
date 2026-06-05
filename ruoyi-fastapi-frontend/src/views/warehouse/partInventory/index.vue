<template>
  <div class="app-container">
    <div v-if="!fixedInventoryType" class="inventory-type-bar">
      <el-tabs v-model="activeInventoryType" class="inventory-type-tabs" @tab-change="handleInventoryTabChange">
        <el-tab-pane
          v-for="item in inventoryTabs"
          :key="item.value"
          :label="item.label"
          :name="item.value"
        />
      </el-tabs>
    </div>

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
            v-for="item in activeWarehouseOptions"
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
          新增{{ currentInventoryMeta.label }}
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
      <el-table-column label="发货单号" align="center" prop="deliveryNo" min-width="190" :show-overflow-tooltip="true">
        <template #default="scope">
          <span>{{ formatDeliveryNo(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="来源单号" align="center" prop="sourceNo" min-width="190" :show-overflow-tooltip="true">
        <template #default="scope">
          <span>{{ formatSourceNo(scope.row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="库存来源" align="center" prop="sourceType" width="100">
        <template #default="scope">
          <el-tag :type="getSourceTypeTag(scope.row.sourceType)" effect="plain">
            {{ scope.row.sourceTypeLabel || getSourceTypeLabel(scope.row.sourceType) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="质检状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="getStatusTag(scope.row.status)" effect="plain">
            {{ scope.row.statusLabel || getStatusLabel(scope.row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="模具编号" align="center" prop="moldNo" min-width="130" :show-overflow-tooltip="true" />
      <el-table-column label="零件编号" align="center" prop="partNo" width="95" :show-overflow-tooltip="true" />
      <el-table-column label="零件名称" align="center" prop="partName" width="120" :show-overflow-tooltip="true" />
      <el-table-column label="数量" align="center" width="70">
        <template #default="scope">
          <span>{{ formatQuantity(scope.row.quantity) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="单位" align="center" prop="unit" width="70" />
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
        <el-descriptions-item label="发货单号">{{ formatDeliveryNo(detailForm) }}</el-descriptions-item>
        <el-descriptions-item label="库存来源">
          <el-tag :type="getSourceTypeTag(detailForm.sourceType)" effect="plain">
            {{ detailForm.sourceTypeLabel || getSourceTypeLabel(detailForm.sourceType) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="来源单号">{{ formatSourceNo(detailForm) }}</el-descriptions-item>
        <el-descriptions-item label="质检状态">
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
              <el-select v-model="form.inventoryType" placeholder="库存类别由当前页签决定" disabled style="width: 100%">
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
            <el-form-item v-if="form.inventoryType === 'semi_finished'" label="已完成工序" prop="completedOperationText">
              <el-input
                v-model="form.completedOperationText"
                placeholder="半成品必填，如 S-Z-QC"
              />
            </el-form-item>
            <el-form-item v-else label="完成状态">
              <el-input :model-value="'全部工序完成'" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="质检状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="待质检" value="pending_quality" />
                <el-option label="合格" value="qualified" />
                <el-option label="不合格" value="unqualified" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="发货单号" prop="deliveryNo">
              <el-input
                v-model="form.deliveryNo"
                placeholder="自制入库不填写"
                :disabled="form.sourceType === 'production'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源单号" prop="sourceNo">
              <el-input
                v-model="form.sourceNo"
                :placeholder="getSourceNoPlaceholder(form.sourceType)"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="库存来源" prop="sourceType">
              <el-select v-model="form.sourceType" placeholder="请选择库存来源" style="width: 100%" @change="handleSourceTypeChange">
                <el-option
                  v-for="item in sourceTypeOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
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
import { computed, getCurrentInstance, onMounted, reactive, ref, toRefs, watch } from "vue";
import { useRoute } from "vue-router";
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
const route = useRoute();

const inventoryList = ref([]);
const warehouseOptions = ref([]);
const moldOptions = ref([]);
const partOptions = ref([]);
const allowedInventoryTypes = ["semi_finished", "finished"];
const fixedInventoryType = computed(() => {
  const rawValue = route.query.fixedInventoryType ?? route.meta?.fixedInventoryType;
  const value = Array.isArray(rawValue) ? rawValue[0] : rawValue;
  return allowedInventoryTypes.includes(value) ? value : "";
});
const routeInventoryType = computed(() => {
  const rawValue = fixedInventoryType.value || route.query.inventoryType;
  const value = Array.isArray(rawValue) ? rawValue[0] : rawValue;
  return allowedInventoryTypes.includes(value) ? value : "semi_finished";
});
const activeInventoryType = ref(routeInventoryType.value);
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

const sourceTypeOptions = [
  { label: "委外入库", value: "outsource", tag: "warning" },
  { label: "自制入库", value: "production", tag: "success" },
  { label: "手工调整", value: "manual", tag: "info" }
];

const inventoryTabs = [
  { label: "半成品库存", value: "semi_finished" },
  { label: "成品库存", value: "finished" }
];

const currentInventoryMeta = computed(() => {
  return inventoryTabs.find(item => item.value === activeInventoryType.value) || inventoryTabs[0];
});

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    inventoryType: "semi_finished",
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

const activeWarehouseOptions = computed(() => {
  return getPartWarehouseOptions(activeInventoryType.value);
});

const form = ref(getDefaultForm());
const rules = {
  inventoryType: [{ required: true, message: "请选择库存类别", trigger: "change" }],
  warehouseId: [{ required: true, message: "请选择仓库", trigger: "change" }],
  moldId: [{ required: true, message: "请选择模具", trigger: "change" }],
  partId: [{ required: true, message: "请选择零件", trigger: "change" }],
  sourceType: [{ required: true, message: "请选择库存来源", trigger: "change" }],
  sourceNo: [
    {
      validator: (_rule, value, callback) => {
        if (["production", "outsource"].includes(form.value.sourceType) && !String(value || "").trim()) {
          callback(new Error(form.value.sourceType === "production" ? "自制入库必须填写工单号" : "委外入库必须填写委外采购单"));
          return;
        }
        callback();
      },
      trigger: "blur"
    }
  ],
  deliveryNo: [
    {
      validator: (_rule, value, callback) => {
        if (form.value.sourceType === "outsource" && !String(value || "").trim()) {
          callback(new Error("委外入库必须填写供应商发货单号"));
          return;
        }
        callback();
      },
      trigger: "blur"
    }
  ],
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
  return getPartWarehouseOptions(form.value.inventoryType);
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
    status: "pending_quality",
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

function getInventoryTypeFullLabel(value) {
  const map = {
    semi_finished: "半成品库存",
    finished: "成品库存"
  };
  return map[value] || getInventoryTypeLabel(value);
}

function getInventoryTypeTag(value) {
  return value === "finished" ? "success" : "warning";
}

function getStatusLabel(value) {
  const map = {
    pending_quality: "待质检",
    qualified: "合格",
    unqualified: "不合格"
  };
  return map[value] || value || "-";
}

function getStatusTag(value) {
  const map = {
    pending_quality: "warning",
    qualified: "success",
    unqualified: "danger"
  };
  return map[value] || "info";
}

function getSourceTypeLabel(value) {
  return sourceTypeOptions.find(item => item.value === value)?.label || value || "-";
}

function getSourceTypeTag(value) {
  return sourceTypeOptions.find(item => item.value === value)?.tag || "info";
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
    return "全部工序完成";
  }
  return row.completedOperationText || "-";
}

function formatDeliveryNo(row = {}) {
  return row.sourceType === "production" ? "-" : row.deliveryNo || "-";
}

function formatSourceNo(row = {}) {
  return row.sourceNo || "-";
}

function getWarehouseKind(row = {}) {
  return row.warehouseKind ?? row.warehouse_kind;
}

function getWarehouseBusinessScope(row = {}) {
  return row.businessScope ?? row.business_scope;
}

function getWarehouseDefaultInventoryType(row = {}) {
  return row.defaultInventoryType ?? row.default_inventory_type;
}

function isWarehouseEnabled(row = {}) {
  return row.status === undefined || row.status === null || Number(row.status) === 1;
}

function isPhysicalWarehouse(row = {}) {
  const kind = getWarehouseKind(row);
  return kind !== "virtual";
}

function isPartWarehouse(row = {}) {
  const scope = getWarehouseBusinessScope(row);
  if (scope) {
    return ["part", "general"].includes(scope);
  }
  const legacyType = Number(row.warehouseType ?? row.warehouse_type);
  return [4, 5].includes(legacyType);
}

function getWarehouseInventoryPriority(row = {}, inventoryType) {
  const defaultInventoryType = getWarehouseDefaultInventoryType(row);
  if (defaultInventoryType === inventoryType) {
    return 0;
  }
  if (!defaultInventoryType && getWarehouseBusinessScope(row) === "general") {
    return 1;
  }
  return 2;
}

function getPartWarehouseOptions(inventoryType) {
  const availableWarehouses = warehouseOptions.value
    .filter(item => isWarehouseEnabled(item) && isPhysicalWarehouse(item) && isPartWarehouse(item));
  const matchedDefaultWarehouses = availableWarehouses
    .filter(item => getWarehouseDefaultInventoryType(item) === inventoryType);
  const fallbackGeneralWarehouses = availableWarehouses
    .filter(item => !getWarehouseDefaultInventoryType(item) && getWarehouseBusinessScope(item) === "general");
  const candidateWarehouses = matchedDefaultWarehouses.length ? matchedDefaultWarehouses : fallbackGeneralWarehouses;

  return candidateWarehouses
    .slice()
    .sort((a, b) => {
      const priorityDiff = getWarehouseInventoryPriority(a, inventoryType) - getWarehouseInventoryPriority(b, inventoryType);
      if (priorityDiff !== 0) {
        return priorityDiff;
      }
      return String(a.warehouseNo || a.warehouseName || "").localeCompare(String(b.warehouseNo || b.warehouseName || ""), "zh-Hans-CN");
    });
}

function getSourceNoPlaceholder(sourceType) {
  if (sourceType === "production") {
    return "请输入工单号";
  }
  if (sourceType === "outsource") {
    return "请输入委外采购单";
  }
  return "请输入来源单号";
}

async function loadWarehouseOptions() {
  try {
    const response = await listWarehouse({ pageNum: 1, pageSize: 1000, status: 1 });
    warehouseOptions.value = response.rows || [];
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
  if (fixedInventoryType.value) {
    activeInventoryType.value = fixedInventoryType.value;
  }
  queryParams.value.inventoryType = activeInventoryType.value;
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
  queryParams.value.inventoryType = activeInventoryType.value;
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

function handleInventoryTabChange(name) {
  if (fixedInventoryType.value) {
    activeInventoryType.value = fixedInventoryType.value;
    queryParams.value.inventoryType = fixedInventoryType.value;
    return;
  }
  activeInventoryType.value = name;
  queryParams.value.inventoryType = name;
  queryParams.value.warehouseId = undefined;
  queryParams.value.pageNum = 1;
  ids.value = [];
  multiple.value = true;
  getList();
}

function handleSourceTypeChange(value) {
  if (value === "production") {
    form.value.deliveryNo = undefined;
    form.value.status = "qualified";
  } else if (value === "outsource") {
    form.value.status = "pending_quality";
  }
  proxy.$refs.partInventoryRef?.clearValidate(["deliveryNo", "sourceNo"]);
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

function findMoldByRecord(record = {}) {
  return moldOptions.value.find(item => {
    return item.id === record.moldId || item.moldNo === record.moldNo;
  });
}

function ensurePartOptionFromRecord(record = {}) {
  if (!record.partNo) {
    return;
  }
  const exists = partOptions.value.some(item => {
    return item.id === record.partId || item.partNo === record.partNo;
  });
  if (exists) {
    return;
  }
  partOptions.value = [
    {
      id: record.partId || `inventory-${record.id || record.partNo}`,
      partNo: record.partNo,
      partName: record.partName,
      moldId: record.moldId,
      moldNo: record.moldNo
    },
    ...partOptions.value
  ];
}

function handleAdd() {
  resetForm();
  form.value.inventoryType = activeInventoryType.value;
  isEdit.value = false;
  title.value = `新增${currentInventoryMeta.value.label}`;
  formOpen.value = true;
}

function normalizeFormPayload() {
  const isProduction = form.value.sourceType === "production";
  return {
    ...form.value,
    deliveryNo: isProduction ? undefined : form.value.deliveryNo,
    quantity: Number(form.value.quantity || 0),
    completedOperationText: form.value.inventoryType === "finished" && !form.value.completedOperationText
      ? "全部工序完成"
      : form.value.completedOperationText
  };
}

async function hydrateSelectedMoldAndPart() {
  const mold = findMoldByRecord(form.value);
  if (mold) {
    form.value.moldId = mold.id;
    form.value.moldNo = form.value.moldNo || mold.moldNo;
    form.value.moldName = form.value.moldName || mold.moldName;
  }
  await loadPartOptions(form.value.moldId);
  ensurePartOptionFromRecord(form.value);
  if (form.value.partNo) {
    const part = partOptions.value.find(item => item.id === form.value.partId || item.partNo === form.value.partNo);
    if (part) {
      form.value.partId = part.id;
      form.value.partNo = form.value.partNo || part.partNo;
      form.value.partName = form.value.partName || part.partName;
    }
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
    title.value = `修改${getInventoryTypeFullLabel(form.value.inventoryType)}`;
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

watch(
  () => routeInventoryType.value,
  value => {
    activeInventoryType.value = value;
    queryParams.value.inventoryType = value;
    queryParams.value.warehouseId = undefined;
    queryParams.value.pageNum = 1;
    getList();
  }
);

onMounted(() => {
  loadWarehouseOptions();
  loadMoldOptions();
  queryParams.value.inventoryType = activeInventoryType.value;
  getList();
});
</script>

<style scoped>
.inventory-type-bar {
  display: flex;
  align-items: center;
  min-height: 40px;
  margin-bottom: 14px;
  border-bottom: 1px solid #e5e7eb;
}

.inventory-type-tabs {
  width: 100%;
}

.inventory-type-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.inventory-type-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.inventory-type-tabs :deep(.el-tabs__item) {
  height: 40px;
  padding: 0 22px;
  font-weight: 600;
}

.part-inventory-query {
  row-gap: 0;
}

.part-inventory-table :deep(.cell) {
  white-space: nowrap;
  word-break: keep-all;
}
</style>

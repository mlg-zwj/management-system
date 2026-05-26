<template>
  <div class="app-container outsource-batch-page">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="批次号" prop="batchNo">
        <el-input v-model="queryParams.batchNo" placeholder="请输入批次号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="委外范围" prop="outsourceScope">
        <el-select v-model="queryParams.outsourceScope" placeholder="请选择" clearable style="width: 150px">
          <el-option label="零件委外" value="part" />
          <el-option label="工序委外" value="operation" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 130px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8" style="margin-left: 0; margin-right: 0;">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:outsourceBatch:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['system:outsourceBatch:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:outsourceBatch:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Tickets" :disabled="single" @click="handleItems" v-hasPermi="['system:outsourceBatch:query']">明细维护</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Download" @click="handleExport" v-hasPermi="['system:outsourceBatch:export']">导出</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="batchList" border fit @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="48" align="center" fixed="left" />
      <el-table-column label="序号" type="index" :index="indexMethod" width="64" align="center" fixed="left" />
      <el-table-column label="批次号" align="center" prop="batchNo" min-width="170" show-overflow-tooltip fixed="left" />
      <el-table-column label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="模具名称" align="center" prop="moldName" min-width="160" show-overflow-tooltip />
      <el-table-column label="委外范围" align="center" prop="outsourceScope" width="110">
        <template #default="scope">
          <el-tag :type="outsourceScopeTagType(scope.row.outsourceScope)" effect="light" class="scope-tag">
            {{ outsourceScopeLabel(scope.row.outsourceScope) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="供应商" align="center" prop="supplierName" min-width="150" show-overflow-tooltip />
      <el-table-column label="明细数" align="center" prop="itemCount" width="90" />
      <el-table-column label="数量合计" align="center" prop="totalQuantity" width="110">
        <template #default="scope">{{ formatNumber(scope.row.totalQuantity, 3) }}</template>
      </el-table-column>
      <el-table-column label="金额合计" align="center" prop="totalAmount" width="120">
        <template #default="scope">{{ formatNumber(scope.row.totalAmount, 2) }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag :type="statusTagType(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="导出次数" align="center" prop="exportCount" width="100" />
      <el-table-column label="最后导出" align="center" prop="lastExportTime" width="160">
        <template #default="scope">{{ formatDateTime(scope.row.lastExportTime) }}</template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">{{ formatDateTime(scope.row.createdAt) }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="200" class-name="small-padding fixed-width" fixed="right">
        <template #default="scope">
          <el-tooltip content="明细维护" placement="top">
            <el-button link type="primary" icon="Tickets" @click="handleItems(scope.row)" v-hasPermi="['system:outsourceBatch:query']"></el-button>
          </el-tooltip>
          <el-tooltip v-if="canSendBatch(scope.row)" content="发外" placement="top">
            <el-button link type="primary" icon="Position" @click="handleSend(scope.row)" v-hasPermi="['system:outsourceBatch:edit']"></el-button>
          </el-tooltip>
          <el-tooltip v-if="canCompleteBatch(scope.row)" content="完成" placement="top">
            <el-button link type="primary" icon="CircleCheck" @click="handleComplete(scope.row)" v-hasPermi="['system:outsourceBatch:edit']"></el-button>
          </el-tooltip>
          <el-tooltip v-if="canCancelBatch(scope.row)" content="作废" placement="top">
            <el-button link type="primary" icon="CircleClose" @click="handleCancelBatch(scope.row)" v-hasPermi="['system:outsourceBatch:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['system:outsourceBatch:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['system:outsourceBatch:remove']"></el-button>
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="导出委外采购单" v-model="exportOpen" width="960px" append-to-body>
      <el-form :inline="true">
        <el-form-item label="委外类型">
          <el-radio-group v-model="exportScope" @change="handleExportScopeChange">
            <el-radio-button label="part">零件委外</el-radio-button>
            <el-radio-button label="operation">工序委外</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="exportScope === 'operation'" label="工序编号" required>
          <el-select
            v-model="selectedOperationNo"
            filterable
            clearable
            :loading="operationLoading"
            placeholder="请先选择工序编号"
            style="width: 240px"
            @change="handleExportOperationChange"
          >
            <el-option
              v-for="item in operationOptions"
              :key="item.operationNo"
              :label="`${item.operationNo} / ${item.operationName || '-'}`"
              :value="item.operationNo"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <el-table
        ref="exportTableRef"
        v-loading="exportLoading"
        :data="exportOptions"
        border
        fit
        height="420"
        highlight-current-row
        @selection-change="handleOperationExportSelectionChange"
        @current-change="handleExportSelectionChange"
        @row-click="handleExportRowClick"
      >
        <el-table-column v-if="exportScope === 'operation'" type="selection" width="52" align="center" />
        <el-table-column v-else width="52" align="center">
          <template #default="scope">
            <el-radio v-model="selectedExportKey" :label="scope.row.exportKey">
              <span></span>
            </el-radio>
          </template>
        </el-table-column>
        <el-table-column v-if="exportScope === 'part'" label="模具号" align="center" prop="moldNo" min-width="150" show-overflow-tooltip />
        <el-table-column v-if="exportScope === 'part'" label="模具名称" align="center" prop="moldName" min-width="160" show-overflow-tooltip />
        <el-table-column v-if="exportScope === 'operation'" label="批次号" align="center" prop="batchNo" min-width="170" show-overflow-tooltip />
        <el-table-column v-if="exportScope === 'operation'" label="工序编号" align="center" prop="operationNo" width="100" />
        <el-table-column v-if="exportScope === 'operation'" label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
        <el-table-column label="批次数" align="center" prop="batchCount" width="90" />
        <el-table-column label="明细数" align="center" prop="itemCount" width="90" />
        <el-table-column label="数量合计" align="center" prop="totalQuantity" width="110">
          <template #default="scope">{{ formatNumber(scope.row.totalQuantity, 3) }}</template>
        </el-table-column>
        <el-table-column label="金额合计" align="center" prop="totalAmount" width="120">
          <template #default="scope">{{ formatNumber(scope.row.totalAmount, 2) }}</template>
        </el-table-column>
        <el-table-column label="供应商" align="center" prop="supplierName" min-width="150" show-overflow-tooltip />
        <el-table-column v-if="exportScope === 'part'" label="包含批次" align="center" prop="batchNos" min-width="220" show-overflow-tooltip />
      </el-table>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :loading="exporting" :disabled="!canConfirmExport" @click="confirmExportSelection">导出</el-button>
          <el-button @click="exportOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog :title="title" v-model="open" width="880px" append-to-body>
      <el-form ref="batchRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="批次号" prop="batchNo">
              <el-input v-model="form.batchNo" placeholder="不填则自动生成" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="委外范围" prop="outsourceScope">
              <el-select v-model="form.outsourceScope" placeholder="请选择委外范围" style="width: 100%">
                <el-option label="零件委外" value="part" />
                <el-option label="工序委外" value="operation" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目编号" prop="projectNo">
              <el-input v-model="form.projectNo" placeholder="请输入项目编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="模具号" prop="moldNo">
              <el-input v-model="form.moldNo" placeholder="请输入模具号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模具名称" prop="moldName">
              <el-input v-model="form.moldName" placeholder="请输入模具名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商" prop="supplierName">
              <el-input v-model="form.supplierName" placeholder="请输入供应商" />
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

    <el-drawer v-model="itemsOpen" size="86%" append-to-body direction="rtl" class="batch-items-drawer">
      <template #header>
        <span>委外批次明细</span>
      </template>
      <el-descriptions :column="4" border class="batch-summary">
        <el-descriptions-item label="批次号">{{ currentBatch.batchNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ currentBatch.moldNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="委外范围">
          <el-tag :type="outsourceScopeTagType(currentBatch.outsourceScope)" effect="light">{{ outsourceScopeLabel(currentBatch.outsourceScope) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(currentBatch.status)">{{ statusLabel(currentBatch.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="明细数">{{ currentBatch.itemCount || 0 }}</el-descriptions-item>
        <el-descriptions-item label="数量合计">{{ formatNumber(currentBatch.totalQuantity, 3) }}</el-descriptions-item>
        <el-descriptions-item label="金额合计">{{ formatNumber(currentBatch.totalAmount, 2) }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ currentBatch.supplierName || '-' }}</el-descriptions-item>
      </el-descriptions>

      <el-row :gutter="10" class="mb8 batch-item-toolbar">
        <el-col :span="1.5">
          <el-button type="primary" plain icon="Plus" :disabled="!canMaintainCurrentBatch" @click="openOrderSelect" v-hasPermi="['system:outsourceBatch:edit']">加入明细</el-button>
        </el-col>
        <el-col :span="1.5">
          <el-button type="danger" plain icon="Delete" :disabled="itemMultiple || !canMaintainCurrentBatch" @click="handleRemoveItems" v-hasPermi="['system:outsourceBatch:edit']">移除</el-button>
        </el-col>
      </el-row>

      <el-table v-loading="itemsLoading" :data="itemList" border fit @selection-change="handleItemSelectionChange">
        <el-table-column type="selection" width="48" align="center" fixed="left" />
        <el-table-column label="序号" type="index" :index="itemIndexMethod" width="64" align="center" fixed="left" />
        <el-table-column label="源单" align="center" prop="sourceNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="委外单号" align="center" prop="orderNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="零件编号" align="center" prop="partNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="零件名称" align="center" prop="partName" min-width="150" show-overflow-tooltip />
        <el-table-column label="工序" align="center" prop="operationName" min-width="140" show-overflow-tooltip />
        <el-table-column label="数量" align="center" prop="quantity" width="90">
          <template #default="scope">{{ formatNumber(scope.row.quantity, 2) }}</template>
        </el-table-column>
        <el-table-column label="核算单价" align="center" prop="accountingUnitPrice" width="110">
          <template #default="scope">{{ formatNumber(scope.row.accountingUnitPrice, 2) }}</template>
        </el-table-column>
        <el-table-column label="核算工艺" align="center" prop="accountingProcess" min-width="150" show-overflow-tooltip />
        <el-table-column label="加工费" align="center" prop="accountingProcessingFee" width="110">
          <template #default="scope">{{ formatNumber(scope.row.accountingProcessingFee, 2) }}</template>
        </el-table-column>
        <el-table-column label="总计费用" align="center" prop="totalAmount" width="110">
          <template #default="scope">{{ formatNumber(scope.row.totalAmount, 2) }}</template>
        </el-table-column>
        <el-table-column label="操作" align="center" width="90" fixed="right">
          <template #default="scope">
            <el-tooltip content="移除" placement="top">
              <el-button link type="primary" icon="Delete" :disabled="!canMaintainCurrentBatch" @click="handleRemoveItems(scope.row)" v-hasPermi="['system:outsourceBatch:edit']"></el-button>
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>
      <pagination v-show="itemTotal > 0" :total="itemTotal" v-model:page="itemQuery.pageNum" v-model:limit="itemQuery.pageSize" @pagination="getItemList" />
    </el-drawer>

    <el-dialog title="选择委外明细" v-model="orderSelectOpen" width="1180px" append-to-body>
      <el-alert type="info" :closable="false" show-icon class="select-alert">
        <template #title>
          {{ orderSelectHint }}
        </template>
      </el-alert>
      <el-form ref="orderQueryRef" :model="orderQuery" :inline="true">
        <el-form-item label="源单" prop="sourceNo">
          <el-input v-model="orderQuery.sourceNo" placeholder="请输入源单" clearable style="width: 180px" @keyup.enter="handleOrderQuery" />
        </el-form-item>
        <el-form-item label="零件编号" prop="partNo">
          <el-input v-model="orderQuery.partNo" placeholder="请输入零件编号" clearable style="width: 180px" @keyup.enter="handleOrderQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleOrderQuery">搜索</el-button>
          <el-button icon="Refresh" @click="resetOrderQuery">重置</el-button>
        </el-form-item>
      </el-form>
      <el-table v-loading="orderLoading" :data="orderList" border fit height="420" @selection-change="handleOrderSelectionChange">
        <el-table-column type="selection" width="48" align="center" fixed="left" />
        <el-table-column label="源单" align="center" prop="sourceNo" min-width="150" show-overflow-tooltip fixed="left" />
        <el-table-column label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
        <el-table-column label="零件编号" align="center" prop="partNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="零件名称" align="center" prop="partName" min-width="150" show-overflow-tooltip />
        <el-table-column label="委外范围" align="center" prop="outsourceScope" width="110">
          <template #default="scope">
            <el-tag :type="outsourceScopeTagType(scope.row.outsourceScope)" effect="light" class="scope-tag">
              {{ outsourceScopeLabel(scope.row.outsourceScope) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="工序" align="center" prop="operationName" min-width="140" show-overflow-tooltip />
        <el-table-column label="数量" align="center" prop="quantity" width="90">
          <template #default="scope">{{ formatNumber(scope.row.quantity, 2) }}</template>
        </el-table-column>
        <el-table-column label="核算工艺" align="center" prop="accountingProcess" min-width="150" show-overflow-tooltip />
        <el-table-column label="总计费用" align="center" prop="totalAmount" width="110">
          <template #default="scope">{{ formatNumber(scope.row.totalAmount, 2) }}</template>
        </el-table-column>
      </el-table>
      <pagination v-show="orderTotal > 0" :total="orderTotal" v-model:page="orderQuery.pageNum" v-model:limit="orderQuery.pageSize" @pagination="getOrderList" />
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :disabled="!selectedOrderIds.length" @click="confirmAddItems">加入批次</el-button>
          <el-button @click="orderSelectOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="OutsourceBatch">
import {
  addOutsourceBatch,
  addOutsourceBatchItems,
  cancelOutsourceBatch,
  completeOutsourceBatch,
  delOutsourceBatch,
  delOutsourceBatchItems,
  exportOutsourceBatch,
  getOutsourceBatch,
  listOutsourceBatch,
  listOutsourceBatchItems,
  sendOutsourceBatch,
  updateOutsourceBatch
} from "@/api/production/outsourceBatch";
import { listOutsourceOrder } from "@/api/production/outsourceOrder";
import { listOperation } from "@/api/system/operation";
import { parseTime } from "@/utils/ruoyi";
import { computed, getCurrentInstance, reactive, ref, toRefs } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";

const { proxy } = getCurrentInstance();

const batchList = ref([]);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const open = ref(false);
const title = ref("");

const itemsOpen = ref(false);
const currentBatch = ref({});
const itemsLoading = ref(false);
const itemList = ref([]);
const itemTotal = ref(0);
const itemIds = ref([]);
const itemMultiple = ref(true);

const orderSelectOpen = ref(false);
const orderLoading = ref(false);
const orderList = ref([]);
const orderTotal = ref(0);
const selectedOrderIds = ref([]);

const exportOpen = ref(false);
const exportLoading = ref(false);
const exporting = ref(false);
const exportScope = ref("part");
const exportOptions = ref([]);
const exportTableRef = ref();
const selectedExportKey = ref(undefined);
const selectedExportRows = ref([]);
const selectedOperationNo = ref("");
const operationOptions = ref([]);
const operationLoading = ref(false);

const statusOptions = [
  { label: "草稿", value: 0, tagType: "info" },
  { label: "已导出", value: 1, tagType: "warning" },
  { label: "已发外", value: 2, tagType: "primary" },
  { label: "已完成", value: 3, tagType: "success" },
  { label: "已作废", value: 4, tagType: "danger" }
];

const data = reactive({
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    batchNo: undefined,
    moldNo: undefined,
    outsourceScope: undefined,
    status: undefined
  },
  form: {},
  rules: {
    outsourceScope: [{ required: true, message: "委外范围不能为空", trigger: "change" }],
    moldNo: [{ required: true, message: "模具号不能为空", trigger: "blur" }]
  },
  itemQuery: {
    pageNum: 1,
    pageSize: 10
  },
  orderQuery: {
    pageNum: 1,
    pageSize: 10,
    sourceNo: undefined,
    partNo: undefined
  }
});

const { queryParams, form, rules, itemQuery, orderQuery } = toRefs(data);

const canMaintainCurrentBatch = computed(() => [0, 1].includes(Number(currentBatch.value?.status ?? 0)));
const selectedExportOption = computed(() => exportOptions.value.find(item => item.exportKey === selectedExportKey.value));
const canConfirmExport = computed(() => {
  if (exportScope.value === "operation") {
    return Boolean(selectedOperationNo.value) && selectedExportRows.value.length > 0;
  }
  return Boolean(selectedExportOption.value);
});
const orderSelectHint = computed(() => {
  const scopeLabel = outsourceScopeLabel(currentBatch.value?.outsourceScope);
  if (normalizeScope(currentBatch.value?.outsourceScope) === "operation") {
    return `当前批次可加入委外范围为 ${scopeLabel} 的不同模具、零件明细`;
  }
  return `当前批次只可加入模具号为 ${currentBatch.value?.moldNo || "-"}、委外范围为 ${scopeLabel} 的委外明细`;
});

function firstDefined(...values) {
  return values.find((item) => item !== undefined && item !== null);
}

function normalizeScope(value, row = {}) {
  const scope = String(value || "").trim().toLowerCase();
  if (scope === "operation") {
    return "operation";
  }
  if (scope === "part") {
    return "part";
  }
  return row.operationId || row.operation_id ? "operation" : "part";
}

function normalizeBatch(row = {}) {
  return {
    ...row,
    batchNo: firstDefined(row.batchNo, row.batch_no),
    projectId: firstDefined(row.projectId, row.project_id),
    projectNo: firstDefined(row.projectNo, row.project_no),
    moldId: firstDefined(row.moldId, row.mold_id),
    moldNo: firstDefined(row.moldNo, row.mold_no),
    moldName: firstDefined(row.moldName, row.mold_name),
    outsourceScope: normalizeScope(firstDefined(row.outsourceScope, row.outsource_scope), row),
    supplierId: firstDefined(row.supplierId, row.supplier_id),
    supplierName: firstDefined(row.supplierName, row.supplier_name),
    itemCount: firstDefined(row.itemCount, row.item_count, 0),
    totalQuantity: firstDefined(row.totalQuantity, row.total_quantity, 0),
    totalAmount: firstDefined(row.totalAmount, row.total_amount, 0),
    exportCount: firstDefined(row.exportCount, row.export_count, 0),
    lastExportTime: firstDefined(row.lastExportTime, row.last_export_time),
    createdAt: firstDefined(row.createdAt, row.created_at),
    updatedAt: firstDefined(row.updatedAt, row.updated_at)
  };
}

function normalizeOrder(row = {}) {
  const outsourceScope = normalizeScope(firstDefined(row.outsourceScope, row.outsource_scope), row);
  const sourceNo = firstDefined(row.sourceNo, row.source_no);
  return {
    ...row,
    orderNo: firstDefined(row.orderNo, row.order_no),
    sourceNo: sourceNo === "manual" ? undefined : sourceNo,
    moldId: firstDefined(row.moldId, row.mold_id),
    moldNo: firstDefined(row.moldNo, row.mold_no),
    partNo: firstDefined(row.partNo, row.part_no),
    partName: firstDefined(row.partName, row.part_name),
    operationNo: firstDefined(row.operationNo, row.operation_no),
    operationName: firstDefined(row.operationName, row.operation_name),
    outsourceScope,
    accountingUnitPrice: firstDefined(row.accountingUnitPrice, row.accounting_unit_price, row.unitPrice, row.unit_price),
    accountingProcess: firstDefined(row.accountingProcess, row.accounting_process, row.processName, row.process_name),
    accountingProcessingFee: firstDefined(row.accountingProcessingFee, row.accounting_processing_fee),
    totalAmount: firstDefined(row.totalAmount, row.total_amount)
  };
}

function normalizeOperation(row = {}) {
  return {
    ...row,
    operationNo: firstDefined(row.operationNo, row.operation_no),
    operationName: firstDefined(row.operationName, row.operation_name)
  };
}

function normalizeOperationCode(value) {
  return String(value || "").trim().toUpperCase();
}

function isSingleOperationRow(row = {}) {
  const accountingProcess = String(row.accountingProcess || row.accounting_process || "").trim();
  return accountingProcess && !accountingProcess.includes("-");
}

function rowMatchesSelectedOperation(row = {}) {
  const operationNo = normalizeOperationCode(selectedOperationNo.value);
  if (!operationNo) {
    return false;
  }
  return normalizeOperationCode(row.operationNo || row.operation_no) === operationNo
    || (isSingleOperationRow(row) && normalizeOperationCode(row.accountingProcess || row.accounting_process) === operationNo);
}

function getList() {
  loading.value = true;
  listOutsourceBatch(queryParams.value).then(response => {
    batchList.value = (response.rows || []).map(item => normalizeBatch(item));
    total.value = response.total || 0;
  }).finally(() => {
    loading.value = false;
  });
}

function indexMethod(index) {
  return (queryParams.value.pageNum - 1) * queryParams.value.pageSize + index + 1;
}

function itemIndexMethod(index) {
  return (itemQuery.value.pageNum - 1) * itemQuery.value.pageSize + index + 1;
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
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function reset() {
  form.value = {
    id: undefined,
    batchNo: undefined,
    projectId: undefined,
    projectNo: undefined,
    moldId: undefined,
    moldNo: undefined,
    moldName: undefined,
    outsourceScope: "part",
    supplierId: undefined,
    supplierName: undefined,
    remark: undefined
  };
  proxy.resetForm("batchRef");
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "新增委外批次";
}

function handleUpdate(row) {
  reset();
  const batchId = row?.id || ids.value[0];
  getOutsourceBatch(batchId).then(response => {
    form.value = normalizeBatch(response.data || response);
    open.value = true;
    title.value = "修改委外批次";
  });
}

function cancel() {
  open.value = false;
  reset();
}

function submitForm() {
  proxy.$refs["batchRef"].validate(valid => {
    if (!valid) {
      return;
    }
    const request = form.value.id ? updateOutsourceBatch(form.value) : addOutsourceBatch(form.value);
    request.then(() => {
      ElMessage.success(form.value.id ? "修改成功" : "新增成功");
      open.value = false;
      getList();
    });
  });
}

function handleDelete(row) {
  const batchIds = row?.id || ids.value.join(",");
  if (!batchIds) {
    ElMessage.warning("请选择需要删除的委外批次");
    return;
  }
  ElMessageBox.confirm('是否确认删除委外批次编号为"' + batchIds + '"的数据项？', "警告", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  }).then(() => {
    return delOutsourceBatch(batchIds);
  }).then(() => {
    ElMessage.success("删除成功");
    getList();
  }).catch(() => {});
}

function canSendBatch(row = {}) {
  return Number(row.status ?? 0) === 1;
}

function canCompleteBatch(row = {}) {
  return Number(row.status ?? 0) === 2;
}

function canCancelBatch(row = {}) {
  return ![3, 4].includes(Number(row.status ?? 0));
}

function refreshAfterStatusChange(batchId) {
  getList();
  if (currentBatch.value?.id === batchId) {
    refreshCurrentBatch();
  }
}

function handleSend(row) {
  ElMessageBox.confirm(`是否确认将委外批次"${row.batchNo}"标记为已发外？`, "提示", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  }).then(() => {
    return sendOutsourceBatch(row.id);
  }).then(() => {
    ElMessage.success("发外成功");
    refreshAfterStatusChange(row.id);
  }).catch(() => {});
}

function handleComplete(row) {
  ElMessageBox.confirm(`是否确认将委外批次"${row.batchNo}"标记为已完成？`, "提示", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  }).then(() => {
    return completeOutsourceBatch(row.id);
  }).then(() => {
    ElMessage.success("完成成功");
    refreshAfterStatusChange(row.id);
  }).catch(() => {});
}

function handleCancelBatch(row) {
  ElMessageBox.confirm(`是否确认作废委外批次"${row.batchNo}"？`, "警告", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  }).then(() => {
    return cancelOutsourceBatch(row.id);
  }).then(() => {
    ElMessage.success("作废成功");
    refreshAfterStatusChange(row.id);
  }).catch(() => {});
}

function buildExportFilename(batch = {}) {
  const targetNo = batch.exportName || batch.batchNo || batch.batch_no || batch.moldNo || batch.mold_no || "未选批次";
  return `委外采购单_${targetNo}_${parseTime(new Date(), "{y}{m}{d}{h}{i}")}.xlsx`;
}

function buildExportQuery(scope) {
  const query = {
    ...queryParams.value,
    pageNum: 1,
    pageSize: 1000,
    outsourceScope: scope
  };
  delete query.status;
  if (scope === "part") {
    delete query.batchNo;
  }
  return query;
}

function buildMoldExportOptions(rows = []) {
  const groupMap = new Map();
  rows.forEach(row => {
    if (!Number(row.itemCount || 0)) {
      return;
    }
    const moldKey = row.moldId ? `id:${row.moldId}` : `no:${row.moldNo || "未填写模具号"}`;
    const current = groupMap.get(moldKey) || {
      exportKey: moldKey,
      id: row.id,
      moldId: row.moldId,
      moldNo: row.moldNo || "未填写模具号",
      moldName: row.moldName,
      supplierName: row.supplierName,
      batchCount: 0,
      itemCount: 0,
      totalQuantity: 0,
      totalAmount: 0,
      batchNos: "",
      batchNoList: []
    };
    current.id = current.id || row.id;
    current.batchCount += 1;
    current.itemCount += Number(row.itemCount || 0);
    current.totalQuantity += Number(row.totalQuantity || 0);
    current.totalAmount += Number(row.totalAmount || 0);
    if (row.batchNo && !current.batchNoList.includes(row.batchNo)) {
      current.batchNoList.push(row.batchNo);
    }
    if (!current.moldName && row.moldName) {
      current.moldName = row.moldName;
    }
    if (!current.supplierName && row.supplierName) {
      current.supplierName = row.supplierName;
    }
    groupMap.set(moldKey, current);
  });
  return Array.from(groupMap.values()).map(item => ({
    ...item,
    batchNos: item.batchNoList.join("、"),
    exportName: item.moldNo
  }));
}

function buildBatchExportOptions(rows = []) {
  return rows
    .filter(row => Number(row.itemCount || 0))
    .map(row => ({
      ...row,
      exportKey: String(row.id),
      batchCount: 1,
      exportName: row.batchNo
    }));
}

async function loadOperationOptions() {
  if (operationOptions.value.length || operationLoading.value) {
    return;
  }
  operationLoading.value = true;
  try {
    const response = await listOperation({ pageNum: 1, pageSize: 1000 });
    const optionMap = new Map();
    (response.rows || []).map(item => normalizeOperation(item)).forEach(item => {
      const operationNo = normalizeOperationCode(item.operationNo);
      if (operationNo && !optionMap.has(operationNo)) {
        optionMap.set(operationNo, {
          ...item,
          operationNo
        });
      }
    });
    operationOptions.value = Array.from(optionMap.values());
  } finally {
    operationLoading.value = false;
  }
}

async function buildOperationBatchExportOptions(rows = []) {
  const candidates = rows.filter(row => Number(row.itemCount || 0));
  const optionRows = await Promise.all(candidates.map(async row => {
    const response = await listOutsourceBatchItems(row.id, { pageNum: 1, pageSize: 1000 });
    const matchedItems = (response.rows || []).map(item => normalizeOrder(item)).filter(rowMatchesSelectedOperation);
    if (!matchedItems.length) {
      return null;
    }
    return {
      ...row,
      exportKey: String(row.id),
      batchCount: 1,
      operationNo: normalizeOperationCode(selectedOperationNo.value),
      itemCount: matchedItems.length,
      totalQuantity: matchedItems.reduce((sum, item) => sum + Number(item.quantity || 0), 0),
      totalAmount: matchedItems.reduce((sum, item) => sum + Number(item.totalAmount || 0), 0),
      exportName: `${normalizeOperationCode(selectedOperationNo.value)}_${row.batchNo}`
    };
  }));
  return optionRows.filter(Boolean);
}

async function loadExportOptions() {
  exportLoading.value = true;
  selectedExportKey.value = undefined;
  selectedExportRows.value = [];
  try {
    if (exportScope.value === "operation") {
      await loadOperationOptions();
      if (!selectedOperationNo.value) {
        exportOptions.value = [];
        return;
      }
    }
    const response = await listOutsourceBatch(buildExportQuery(exportScope.value));
    const rows = (response.rows || []).map(item => normalizeBatch(item));
    exportOptions.value = exportScope.value === "part"
      ? buildMoldExportOptions(rows)
      : await buildOperationBatchExportOptions(rows);
  } finally {
    exportLoading.value = false;
  }
}

function handleExport() {
  exportScope.value = queryParams.value.outsourceScope || "part";
  exportOpen.value = true;
  loadExportOptions();
}

function handleExportScopeChange() {
  selectedOperationNo.value = "";
  selectedExportRows.value = [];
  loadExportOptions();
}

function handleExportOperationChange() {
  selectedExportRows.value = [];
  loadExportOptions();
}

function handleExportSelectionChange(row) {
  if (exportScope.value === "operation") {
    return;
  }
  if (row?.exportKey) {
    selectedExportKey.value = row.exportKey;
  }
}

function handleOperationExportSelectionChange(selection) {
  if (exportScope.value === "operation") {
    selectedExportRows.value = selection || [];
  }
}

function handleExportRowClick(row, column) {
  if (exportScope.value === "operation") {
    if (column?.type === "selection") {
      return;
    }
    exportTableRef.value?.toggleRowSelection(row);
  } else {
    handleExportSelectionChange(row);
  }
}

async function confirmExportSelection() {
  if (exportScope.value === "operation") {
    if (!selectedOperationNo.value) {
      ElMessage.warning("请先选择工序编号");
      return;
    }
    if (!selectedExportRows.value.length) {
      ElMessage.warning("请选择需要导出的批次");
      return;
    }
  } else if (!selectedExportOption.value?.id) {
    ElMessage.warning("请选择需要导出的模具");
    return;
  }
  exporting.value = true;
  let exportedBatchIds = [];
  try {
    if (exportScope.value === "operation") {
      const batchIds = selectedExportRows.value.map(item => item.id).filter(Boolean);
      const firstBatch = selectedExportRows.value[0];
      exportedBatchIds = batchIds;
      await exportOutsourceBatch(firstBatch.id, buildExportFilename({
        exportName: `${normalizeOperationCode(selectedOperationNo.value)}_${batchIds.length}个批次`
      }), {
        batchIds: batchIds.join(","),
        operationNo: normalizeOperationCode(selectedOperationNo.value)
      });
      selectedExportRows.value = [];
    } else {
      exportedBatchIds = [selectedExportOption.value.id];
      await exportOutsourceBatch(selectedExportOption.value.id, buildExportFilename(selectedExportOption.value));
    }
    exportOpen.value = false;
    getList();
    if (currentBatch.value?.id && exportedBatchIds.includes(currentBatch.value.id)) {
      refreshCurrentBatch();
    }
  } finally {
    exporting.value = false;
  }
}

function handleItems(row) {
  const batchId = row?.id || ids.value[0];
  getOutsourceBatch(batchId).then(response => {
    currentBatch.value = normalizeBatch(response.data || response || row);
    itemQuery.value.pageNum = 1;
    itemIds.value = [];
    itemMultiple.value = true;
    itemsOpen.value = true;
    getItemList();
  });
}

function getItemList() {
  if (!currentBatch.value?.id) {
    return;
  }
  itemsLoading.value = true;
  listOutsourceBatchItems(currentBatch.value.id, itemQuery.value).then(response => {
    itemList.value = (response.rows || []).map(item => normalizeOrder(item));
    itemTotal.value = response.total || 0;
  }).finally(() => {
    itemsLoading.value = false;
  });
}

function handleItemSelectionChange(selection) {
  itemIds.value = selection.map(item => item.id);
  itemMultiple.value = !selection.length;
}

function handleRemoveItems(row) {
  const removeIds = row?.id || itemIds.value.join(",");
  if (!removeIds) {
    ElMessage.warning("请选择需要移除的批次明细");
    return;
  }
  ElMessageBox.confirm('是否确认从当前批次移除编号为"' + removeIds + '"的明细？', "警告", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning"
  }).then(() => {
    return delOutsourceBatchItems(removeIds);
  }).then(() => {
    ElMessage.success("移除成功");
    refreshCurrentBatch();
    getItemList();
    getList();
  }).catch(() => {});
}

function refreshCurrentBatch() {
  if (!currentBatch.value?.id) {
    return;
  }
  getOutsourceBatch(currentBatch.value.id).then(response => {
    currentBatch.value = normalizeBatch(response.data || response);
  });
}

function openOrderSelect() {
  if (!currentBatch.value?.id) {
    ElMessage.warning("请先选择委外批次");
    return;
  }
  if (!canMaintainCurrentBatch.value) {
    ElMessage.warning("只有草稿或已导出状态的委外批次允许维护明细");
    return;
  }
  selectedOrderIds.value = [];
  orderQuery.value = {
    pageNum: 1,
    pageSize: 10,
    sourceNo: undefined,
    partNo: undefined
  };
  orderSelectOpen.value = true;
  getOrderList();
}

function buildOrderQuery() {
  const query = {
    ...orderQuery.value,
    outsourceScope: currentBatch.value.outsourceScope
  };
  if (normalizeScope(currentBatch.value.outsourceScope) === "part") {
    query.moldId = currentBatch.value.moldId;
    query.moldNo = currentBatch.value.moldNo;
  }
  return query;
}

function getOrderList() {
  orderLoading.value = true;
  listOutsourceOrder(buildOrderQuery()).then(response => {
    orderList.value = (response.rows || []).map(item => normalizeOrder(item));
    orderTotal.value = response.total || 0;
  }).finally(() => {
    orderLoading.value = false;
  });
}

function handleOrderQuery() {
  orderQuery.value.pageNum = 1;
  getOrderList();
}

function resetOrderQuery() {
  proxy.resetForm("orderQueryRef");
  handleOrderQuery();
}

function handleOrderSelectionChange(selection) {
  selectedOrderIds.value = selection.map(item => item.id);
}

function confirmAddItems() {
  if (!selectedOrderIds.value.length) {
    ElMessage.warning("请选择需要加入批次的委外明细");
    return;
  }
  addOutsourceBatchItems(currentBatch.value.id, { outsourceOrderIds: selectedOrderIds.value }).then(() => {
    ElMessage.success("加入成功");
    orderSelectOpen.value = false;
    refreshCurrentBatch();
    getItemList();
    getList();
  });
}

function outsourceScopeLabel(scope) {
  return String(scope || "").trim().toLowerCase() === "operation" ? "工序委外" : "零件委外";
}

function outsourceScopeTagType(scope) {
  return String(scope || "").trim().toLowerCase() === "operation" ? "success" : "danger";
}

function statusLabel(value) {
  const option = statusOptions.find(item => Number(item.value) === Number(value ?? 0));
  return option?.label || "-";
}

function statusTagType(value) {
  const option = statusOptions.find(item => Number(item.value) === Number(value ?? 0));
  return option?.tagType || "info";
}

function formatNumber(value, precision = 2) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const numberValue = Number(value);
  return Number.isNaN(numberValue) ? value : numberValue.toFixed(precision);
}

function formatDateTime(value) {
  return parseTime(value, "{y}-{m}-{d} {h}:{i}:{s}") || "-";
}

getList();
</script>

<style scoped>
.outsource-batch-page :deep(.el-table .cell) {
  white-space: nowrap;
}

.outsource-batch-page :deep(.scope-tag) {
  min-width: 72px;
  justify-content: center;
}

.batch-summary {
  margin-bottom: 14px;
}

.batch-item-toolbar {
  margin-left: 0;
  margin-right: 0;
}

.select-alert {
  margin-bottom: 12px;
}
</style>

<template>
  <div class="app-container outsource-order-page">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="源单" prop="sourceNo">
        <el-input v-model="queryParams.sourceNo" placeholder="请输入源单" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="模具号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="零件编号" prop="partNo">
        <el-input v-model="queryParams.partNo" placeholder="请输入零件编号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8" style="margin-left: 0; margin-right: 0;">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:outsourceOrder:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate" v-hasPermi="['system:outsourceOrder:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:outsourceOrder:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="Download" @click="openMoldExportDialog" v-hasPermi="['system:outsourceOrder:list']">按模具导出</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="outsourceOrderList" border fit @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="48" align="center" fixed="left" />
      <el-table-column label="序号" type="index" :index="indexMethod" width="64" align="center" fixed="left" />
      <el-table-column label="源单" align="center" prop="sourceNo" min-width="150" show-overflow-tooltip fixed="left" />
      <el-table-column label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="零件编号" align="center" prop="partNo" min-width="160" show-overflow-tooltip />
      <el-table-column label="零件名称" align="center" prop="partName" min-width="160" show-overflow-tooltip />
      <el-table-column label="委外范围" align="center" prop="outsourceScopeLabel" width="110">
        <template #default="scope">
          <el-tag :type="outsourceScopeTagType(scope.row.outsourceScope)" effect="light" class="outsource-scope-tag">
            {{ formatOutsourceScopeLabel(scope.row.outsourceScopeLabel, scope.row.outsourceScope) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="委外发起时间" align="center" prop="outsourceStartTime" width="160">
        <template #default="scope">{{ formatDateTime(scope.row.outsourceStartTime) }}</template>
      </el-table-column>
      <el-table-column label="材质" align="center" prop="material" min-width="110" show-overflow-tooltip />
      <el-table-column label="长" align="center" prop="length" width="90" />
      <el-table-column label="宽" align="center" prop="width" width="90" />
      <el-table-column label="高" align="center" prop="height" width="90" />
      <el-table-column label="数量" align="center" prop="quantity" width="90" />
      <el-table-column label="理论重量（kg）" align="center" prop="theoreticalWeight" width="130" />
      <el-table-column label="热处理" align="center" prop="heatTreatment" min-width="120" show-overflow-tooltip />
      <el-table-column label="核算单价" align="center" prop="accountingUnitPrice" width="110">
        <template #default="scope">{{ formatAmount(scope.row.accountingUnitPrice) }}</template>
      </el-table-column>
      <el-table-column label="核算热处理费" align="center" prop="accountingHeatTreatmentFee" width="130">
        <template #default="scope">{{ formatAmount(scope.row.accountingHeatTreatmentFee) }}</template>
      </el-table-column>
      <el-table-column label="核算加工工艺" align="center" prop="accountingProcess" min-width="150" show-overflow-tooltip />
      <el-table-column label="核算加工费" align="center" prop="accountingProcessingFee" width="120">
        <template #default="scope">{{ formatAmount(scope.row.accountingProcessingFee) }}</template>
      </el-table-column>
      <el-table-column label="总计费用" align="center" prop="totalAmount" width="120">
        <template #default="scope">{{ formatAmount(scope.row.totalAmount) }}</template>
      </el-table-column>
      <el-table-column label="请购行备注" align="center" prop="requestLineRemark" min-width="180" show-overflow-tooltip />
      <el-table-column label="需求发货日期" align="center" prop="requiredShipDate" width="130">
        <template #default="scope">{{ formatDate(scope.row.requiredShipDate) }}</template>
      </el-table-column>
      <el-table-column label="需求收货日期" align="center" prop="requiredReceiveDate" width="130">
        <template #default="scope">{{ formatDate(scope.row.requiredReceiveDate) }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="210" class-name="small-padding fixed-width" fixed="right">
        <template #default="scope">
          <el-tooltip content="详情" placement="top">
            <el-button link type="primary" icon="View" @click="handleDetail(scope.row)" v-hasPermi="['system:outsourceOrder:query']"></el-button>
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['system:outsourceOrder:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['system:outsourceOrder:remove']"></el-button>
          </el-tooltip>
          <el-tooltip content="申请撤单" placement="top">
            <el-button link type="warning" icon="DocumentRemove" @click="requestCancelConfirm(scope.row)" v-hasPermi="['supplierProcessConfirm:create']"></el-button>
          </el-tooltip>
          <el-tooltip content="执行撤单" placement="top">
            <el-button link type="danger" icon="CircleClose" @click="executeCancel(scope.row)" v-hasPermi="['supplierProcessConfirm:cancel']"></el-button>
          </el-tooltip>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="title" v-model="open" width="1080px" append-to-body>
      <el-form ref="outsourceOrderRef" :model="form" :rules="rules" label-width="120px">
        <div class="form-section-title">基础信息</div>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="委外单号" prop="orderNo">
              <el-input v-model="form.orderNo" placeholder="自动生成" disabled />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="源单" prop="sourceNo">
              <el-input v-model="form.sourceNo" placeholder="请输入源单" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="模具号" prop="moldNo">
              <el-input v-model="form.moldNo" placeholder="请输入模具号" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="零件编号" prop="partNo">
              <el-input v-model="form.partNo" placeholder="请输入零件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="零件名称" prop="partName">
              <el-input v-model="form.partName" placeholder="请输入零件名称" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="材质" prop="material">
              <el-input v-model="form.material" placeholder="请输入材质" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="委外范围" prop="outsourceScope">
              <el-select v-model="form.outsourceScope" style="width: 100%">
                <el-option label="零件委外" value="part" />
                <el-option label="工序委外" value="operation" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <div class="form-section-title">规格重量</div>
        <el-row :gutter="20">
          <el-col :span="6">
            <el-form-item label="长" prop="length">
              <el-input-number v-model="form.length" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="宽" prop="width">
              <el-input-number v-model="form.width" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="高" prop="height">
              <el-input-number v-model="form.height" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="数量" prop="quantity">
              <el-input-number v-model="form.quantity" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="理论重量（kg）" prop="theoreticalWeight">
              <el-input-number v-model="form.theoreticalWeight" :precision="3" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="热处理" prop="heatTreatment">
              <el-input v-model="form.heatTreatment" placeholder="请输入热处理" />
            </el-form-item>
          </el-col>
        </el-row>

        <div class="form-section-title">核算费用</div>
        <el-row :gutter="20">
          <el-col :span="6">
            <el-form-item label="核算单价" prop="accountingUnitPrice">
              <el-input-number v-model="form.accountingUnitPrice" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="核算热处理费" prop="accountingHeatTreatmentFee">
              <el-input-number v-model="form.accountingHeatTreatmentFee" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="核算加工费" prop="accountingProcessingFee">
              <el-input-number v-model="form.accountingProcessingFee" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="总计费用" prop="totalAmount">
              <el-input-number v-model="form.totalAmount" :precision="2" :min="0" controls-position="right" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="核算加工工艺" prop="accountingProcess">
          <el-input v-model="form.accountingProcess" type="textarea" :rows="2" placeholder="请输入核算加工工艺" />
        </el-form-item>

        <div class="form-section-title">需求信息</div>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="需求发货日期" prop="requiredShipDate">
              <el-date-picker clearable v-model="form.requiredShipDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择需求发货日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="需求收货日期" prop="requiredReceiveDate">
              <el-date-picker clearable v-model="form.requiredReceiveDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择需求收货日期" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="请购行备注" prop="requestLineRemark">
          <el-input v-model="form.requestLineRemark" type="textarea" :rows="3" placeholder="请输入请购行备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确定</el-button>
          <el-button @click="cancel">取消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="委外采购详情" v-model="detailOpen" width="1100px" append-to-body>
      <el-descriptions :column="3" border>
        <el-descriptions-item v-for="item in detailFields" :key="item.prop" :label="item.label">
          <template v-if="item.prop === 'outsourceScopeLabel'">
            <el-tag :type="outsourceScopeTagType(detailForm.outsourceScope)" effect="light" class="outsource-scope-tag">
              {{ formatOutsourceScopeLabel(detailForm.outsourceScopeLabel, detailForm.outsourceScope) }}
            </el-tag>
          </template>
          <template v-else>
            {{ item.formatter ? item.formatter(detailForm[item.prop]) : (detailForm[item.prop] ?? '-') }}
          </template>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog title="选择导出模具" v-model="moldExportOpen" width="960px" append-to-body>
      <el-form ref="moldExportQueryRef" :model="moldExportQuery" :inline="true">
        <el-form-item label="项目编号" prop="projectNo">
          <el-input v-model="moldExportQuery.projectNo" placeholder="请输入项目编号" clearable style="width: 180px" @keyup.enter="handleMoldExportQuery" />
        </el-form-item>
        <el-form-item label="模具编号" prop="moldNo">
          <el-input v-model="moldExportQuery.moldNo" placeholder="请输入模具编号" clearable style="width: 180px" @keyup.enter="handleMoldExportQuery" />
        </el-form-item>
        <el-form-item label="模具名称" prop="moldName">
          <el-input v-model="moldExportQuery.moldName" placeholder="请输入模具名称" clearable style="width: 180px" @keyup.enter="handleMoldExportQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleMoldExportQuery">搜索</el-button>
          <el-button icon="Refresh" @click="resetMoldExportQuery">重置</el-button>
        </el-form-item>
      </el-form>
      <el-table
        ref="moldExportTableRef"
        v-loading="moldExportLoading"
        :data="moldExportList"
        class="mold-export-table"
        border
        highlight-current-row
        height="360"
        @current-change="handleMoldExportCurrentChange"
      >
        <el-table-column label="项目编号" align="center" prop="projectNo" min-width="140" show-overflow-tooltip />
        <el-table-column label="模具编号" align="center" prop="moldNo" min-width="150" show-overflow-tooltip />
        <el-table-column label="模具名称" align="center" prop="moldName" min-width="160" show-overflow-tooltip />
        <el-table-column label="模具类型" align="center" prop="moldType" width="120" show-overflow-tooltip />
        <el-table-column label="状态" align="center" prop="status" width="110">
          <template #default="scope">
            <el-tag :type="moldStatusTag(scope.row.status)">{{ moldStatusLabel(scope.row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="委外明细" align="center" prop="orderCount" width="100" />
        <el-table-column label="计划完成" align="center" prop="plannedEndTime" width="130">
          <template #default="scope">{{ formatDate(scope.row.plannedEndTime) }}</template>
        </el-table-column>
      </el-table>
      <pagination v-show="moldExportTotal > 0" :total="moldExportTotal" v-model:page="moldExportQuery.pageNum" v-model:limit="moldExportQuery.pageSize" @pagination="getMoldExportList" />
      <el-form :inline="true" class="mold-export-scope-form">
        <el-form-item label="委外范围" required>
          <el-radio-group v-model="selectedExportScope" :disabled="!selectedExportMold">
            <el-radio-button label="part" :disabled="isExportScopeDisabled('part')">零件委外</el-radio-button>
            <el-radio-button label="operation" :disabled="isExportScopeDisabled('operation')">工序委外</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" :disabled="!selectedExportMold || !selectedExportScope" @click="confirmMoldExport">导出</el-button>
          <el-button @click="moldExportOpen = false">取消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="OutsourceOrder">
import { listOutsourceOrder, listOutsourceOrderMold, getOutsourceOrder, delOutsourceOrder, addOutsourceOrder, updateOutsourceOrder, exportOutsourcePurchaseByMold } from "@/api/production/outsourceOrder";
import { createSupplierProcessConfirm, executeSupplierProcessCancel, listSupplierProcessConfirm } from "@/api/supplierProcessConfirm";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, getCurrentInstance, onMounted, watch } from 'vue';
import { useRoute } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

const { proxy } = getCurrentInstance();
const route = useRoute();

const outsourceOrderList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const detailOpen = ref(false);
const detailForm = ref({});
const moldExportOpen = ref(false);
const moldExportLoading = ref(false);
const moldExportList = ref([]);
const moldExportTotal = ref(0);
const selectedExportMold = ref(null);
const selectedExportScope = ref(undefined);
const moldExportTableRef = ref(null);

const detailFields = [
  { label: '源单', prop: 'sourceNo' },
  { label: '模具号', prop: 'moldNo' },
  { label: '零件编号', prop: 'partNo' },
  { label: '零件名称', prop: 'partName' },
  { label: '委外范围', prop: 'outsourceScopeLabel' },
  { label: '委外发起时间', prop: 'outsourceStartTime', formatter: formatDateTime },
  { label: '材质', prop: 'material' },
  { label: '长', prop: 'length' },
  { label: '宽', prop: 'width' },
  { label: '高', prop: 'height' },
  { label: '数量', prop: 'quantity' },
  { label: '理论重量（kg）', prop: 'theoreticalWeight' },
  { label: '热处理', prop: 'heatTreatment' },
  { label: '核算单价', prop: 'accountingUnitPrice', formatter: formatAmount },
  { label: '核算热处理费', prop: 'accountingHeatTreatmentFee', formatter: formatAmount },
  { label: '核算加工工艺', prop: 'accountingProcess' },
  { label: '核算加工费', prop: 'accountingProcessingFee', formatter: formatAmount },
  { label: '总计费用', prop: 'totalAmount', formatter: formatAmount },
  { label: '请购行备注', prop: 'requestLineRemark' },
  { label: '需求发货日期', prop: 'requiredShipDate', formatter: formatDate },
  { label: '需求收货日期', prop: 'requiredReceiveDate', formatter: formatDate }
];

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    sourceNo: undefined,
    projectId: undefined,
    moldId: undefined,
    moldNo: undefined,
    partNo: undefined
  },
  moldExportQuery: {
    pageNum: 1,
    pageSize: 10,
    projectNo: undefined,
    moldNo: undefined,
    moldName: undefined
  },
  rules: {
    quantity: [{ required: true, message: "数量不能为空", trigger: "blur" }]
  }
});

const { queryParams, moldExportQuery, form, rules } = toRefs(data);

function firstDefined(...values) {
  return values.find((item) => item !== undefined && item !== null);
}

function normalizeOutsourceOrder(order = {}) {
  const outsourceScope = firstDefined(order.outsourceScope, order.outsource_scope, '')
  const normalizedOutsourceScope = String(outsourceScope || '').trim().toLowerCase() || (
    order.operationId || order.operation_id || order.operationName || order.operation_name ? 'operation' : 'part'
  )
  return {
    ...order,
    orderNo: firstDefined(order.orderNo, order.order_no),
    sourceNo: firstDefined(order.sourceNo, order.source_no),
    moldNo: firstDefined(order.moldNo, order.mold_no),
    partNo: firstDefined(order.partNo, order.part_no),
    partName: firstDefined(order.partName, order.part_name),
    outsourceScope: normalizedOutsourceScope,
    outsourceScopeLabel: normalizedOutsourceScope === 'operation' ? '工序委外' : '零件委外',
    theoreticalWeight: firstDefined(order.theoreticalWeight, order.theoretical_weight),
    heatTreatment: firstDefined(order.heatTreatment, order.heat_treatment),
    accountingUnitPrice: firstDefined(order.accountingUnitPrice, order.accounting_unit_price, order.unitPrice, order.unit_price),
    accountingHeatTreatmentFee: firstDefined(order.accountingHeatTreatmentFee, order.accounting_heat_treatment_fee),
    accountingProcess: firstDefined(order.accountingProcess, order.accounting_process, order.processName, order.process_name),
    accountingProcessingFee: firstDefined(order.accountingProcessingFee, order.accounting_processing_fee),
    totalAmount: firstDefined(order.totalAmount, order.total_amount),
    requestLineRemark: firstDefined(order.requestLineRemark, order.request_line_remark),
    requiredShipDate: firstDefined(order.requiredShipDate, order.required_ship_date),
    requiredReceiveDate: firstDefined(order.requiredReceiveDate, order.required_receive_date),
    outsourceStartTime: firstDefined(order.outsourceStartTime, order.outsource_start_time)
  };
}

function getList() {
  loading.value = true;
  listOutsourceOrder(queryParams.value).then(response => {
    outsourceOrderList.value = (response.rows || []).map(item => normalizeOutsourceOrder(item));
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

function indexMethod(index) {
  return (queryParams.value.pageNum - 1) * queryParams.value.pageSize + index + 1;
}

function formatAmount(value) {
  if (value === undefined || value === null || value === '') {
    return '-';
  }
  const numberValue = Number(value);
  return Number.isNaN(numberValue) ? value : numberValue.toFixed(2);
}

function formatDate(value) {
  return parseTime(value, '{y}-{m}-{d}') || '-';
}

function formatDateTime(value) {
  return parseTime(value, '{y}-{m}-{d} {h}:{i}:{s}') || '-';
}

function formatOutsourceScopeLabel(label, scope) {
  return label || (String(scope || '').trim().toLowerCase() === 'operation' ? '工序委外' : '零件委外');
}

function outsourceScopeTagType(scope) {
  return String(scope || '').trim().toLowerCase() === 'operation' ? 'success' : 'danger';
}

function getMoldScopeCount(mold, scope) {
  const field = scope === 'operation' ? 'operationCount' : 'partCount';
  const snakeField = scope === 'operation' ? 'operation_count' : 'part_count';
  const value = firstDefined(mold?.[field], mold?.[snakeField]);
  return value === undefined || value === null || value === '' ? null : Number(value);
}

function getOnlyAvailableExportScope(mold) {
  const partCount = getMoldScopeCount(mold, 'part');
  const operationCount = getMoldScopeCount(mold, 'operation');
  if (partCount > 0 && operationCount === 0) {
    return 'part';
  }
  if (operationCount > 0 && partCount === 0) {
    return 'operation';
  }
  return undefined;
}

function isExportScopeDisabled(scope) {
  if (!selectedExportMold.value) {
    return true;
  }
  return getMoldScopeCount(selectedExportMold.value, scope) === 0;
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  applyRouteQuery(false);
  handleQuery();
}

function buildExportFilename(mold) {
  const moldNo = mold?.moldNo || mold?.mold_no || mold?.moldName || mold?.mold_name || '未选模具';
  return `委外采购单_${moldNo}_${parseTime(new Date(), '{y}{m}{d}{h}{i}')}.xlsx`;
}

function openMoldExportDialog() {
  moldExportOpen.value = true;
  selectedExportMold.value = null;
  selectedExportScope.value = undefined;
  if (queryParams.value.moldNo && !moldExportQuery.value.moldNo) {
    moldExportQuery.value.moldNo = queryParams.value.moldNo;
  }
  getMoldExportList();
}

function getMoldExportList() {
  moldExportLoading.value = true;
  listOutsourceOrderMold(moldExportQuery.value).then(response => {
    moldExportList.value = response.rows || [];
    moldExportTotal.value = response.total || 0;
    selectedExportMold.value = null;
    selectedExportScope.value = undefined;
    moldExportLoading.value = false;
  }).catch(() => {
    moldExportLoading.value = false;
  });
}

function handleMoldExportQuery() {
  moldExportQuery.value.pageNum = 1;
  getMoldExportList();
}

function resetMoldExportQuery() {
  proxy.resetForm("moldExportQueryRef");
  handleMoldExportQuery();
}

function handleMoldExportCurrentChange(row) {
  selectedExportMold.value = row || null;
  selectedExportScope.value = getOnlyAvailableExportScope(row);
}

async function confirmMoldExport(row) {
  const mold = row?.id || row?.moldNo || row?.mold_no ? row : selectedExportMold.value;
  if (!mold?.id && !mold?.moldNo && !mold?.mold_no) {
    ElMessage.warning('请先选择要导出的模具');
    return;
  }
  if (!selectedExportScope.value) {
    ElMessage.warning('请选择委外范围');
    return;
  }
  if (isExportScopeDisabled(selectedExportScope.value)) {
    ElMessage.warning('当前模具没有该委外范围的可导出明细');
    return;
  }
  const params = {
    pageNum: 1,
    pageSize: 10,
    exportScope: 'all',
    moldNo: mold.moldNo || mold.mold_no,
    exactMoldNo: true,
    outsourceScope: selectedExportScope.value
  };
  await exportOutsourcePurchaseByMold(params, buildExportFilename(mold));
  moldExportOpen.value = false;
}

function applyRouteQuery(resetPage = true) {
  queryParams.value.projectId = route.query.projectId ? Number(route.query.projectId) : undefined;
  queryParams.value.moldId = route.query.moldId ? Number(route.query.moldId) : undefined;
  queryParams.value.moldNo = route.query.moldNo ? String(route.query.moldNo) : undefined;
  if (resetPage) {
    queryParams.value.pageNum = 1;
  }
}

function handleSelectionChange(selection) {
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function reset() {
  form.value = {
    id: undefined,
    orderNo: undefined,
    sourceNo: undefined,
    moldNo: undefined,
    partNo: undefined,
    partName: undefined,
    outsourceScope: 'part',
    material: undefined,
    length: undefined,
    width: undefined,
    height: undefined,
    quantity: 1,
    theoreticalWeight: undefined,
    heatTreatment: undefined,
    accountingUnitPrice: undefined,
    accountingHeatTreatmentFee: undefined,
    accountingProcess: undefined,
    accountingProcessingFee: undefined,
    totalAmount: undefined,
    requestLineRemark: undefined,
    requiredShipDate: undefined,
    requiredReceiveDate: undefined,
    status: 0,
    priority: 0
  };
  proxy.resetForm("outsourceOrderRef");
}

function cancel() {
  open.value = false;
  reset();
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "新增委外采购";
}

function handleUpdate(row) {
  reset();
  const id = row?.id || ids.value;
  getOutsourceOrder(id).then(response => {
    form.value = normalizeOutsourceOrder(response);
    open.value = true;
    title.value = "修改委外采购";
  });
}

function submitForm() {
  proxy.$refs["outsourceOrderRef"].validate(valid => {
    if (valid) {
      const request = form.value.id !== undefined ? updateOutsourceOrder(form.value) : addOutsourceOrder(form.value);
      request.then(() => {
        ElMessage.success(form.value.id !== undefined ? "修改成功" : "新增成功");
        open.value = false;
        getList();
      });
    }
  });
}

function handleDelete(row) {
  const outsourceOrderIds = row?.id || ids.value;
  ElMessageBox.confirm('是否确认删除委外采购编号为"' + outsourceOrderIds + '"的数据项？', '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(function () {
    return delOutsourceOrder(outsourceOrderIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

function handleDetail(row) {
  detailForm.value = normalizeOutsourceOrder(row);
  detailOpen.value = true;
}

async function requestCancelConfirm(row = {}) {
  if (!row?.id) return;
  const result = await ElMessageBox.prompt("请输入撤单原因", `申请撤单：${row.orderNo || row.id}`, {
    confirmButtonText: "提交",
    cancelButtonText: "取消",
    inputType: "textarea",
    inputValidator: value => Boolean(String(value || "").trim()),
    inputErrorMessage: "请填写撤单原因",
  });
  await createSupplierProcessConfirm({
    sourceType: "outsourcing_order",
    sourceId: row.id,
    operationType: "cancel",
    requestReason: result.value,
  });
  ElMessage.success("已发起供应商确认");
}

async function findLatestConfirmedCancel(row = {}) {
  const response = await listSupplierProcessConfirm({
    pageNum: 1,
    pageSize: 1,
    sourceType: "outsourcing_order",
    sourceId: row.id,
    operationType: "cancel",
    confirmStatus: "confirmed",
  });
  return (response.rows || [])[0];
}

async function executeCancel(row = {}) {
  if (!row?.id) return;
  const confirm = await findLatestConfirmedCancel(row);
  if (!confirm) {
    ElMessage.warning("未找到已确认的供应商撤单确认任务");
    return;
  }
  if (confirm.processedResult === "processed") {
    ElMessage.warning("供应商已加工，不允许撤单");
    return;
  }
  await ElMessageBox.confirm(`确认撤销委外单“${row.orderNo || row.id}”？`, "提示", { type: "warning" });
  await executeSupplierProcessCancel({
    sourceType: "outsourcing_order",
    sourceId: row.id,
    confirmId: confirm.id,
  });
  ElMessage.success("撤单成功");
  getList();
}

function moldStatusLabel(value) {
  return (
    {
      designing: '设计中',
      machining: '加工中',
      assembling: '组装中',
      completed: '已完成',
      missing_program: '缺程序单',
      0: '设计中',
      1: '加工中',
      2: '组装中',
      3: '已完成'
    }[value] || value || '-'
  );
}

function moldStatusTag(value) {
  return (
    {
      designing: 'primary',
      machining: 'warning',
      assembling: 'info',
      completed: 'success',
      missing_program: 'danger',
      0: 'primary',
      1: 'warning',
      2: 'info',
      3: 'success'
    }[value] || 'info'
  );
}

onMounted(() => {
  applyRouteQuery();
  getList();
});

watch(
  () => `${route.query.t ?? ''}-${route.query.projectId ?? ''}-${route.query.moldId ?? ''}-${route.query.moldNo ?? ''}`,
  () => {
    applyRouteQuery();
    getList();
  }
);
</script>

<style scoped>
.outsource-order-page :deep(.el-table .cell) {
  white-space: nowrap;
}

.outsource-order-page :deep(.mold-export-table .el-table__body tr) {
  cursor: pointer;
}

.outsource-order-page :deep(.mold-export-table .el-table__body tr:hover > td.el-table__cell) {
  background-color: #ecf5ff;
}

.outsource-order-page :deep(.mold-export-table .el-table__body tr.current-row > td.el-table__cell) {
  background-color: #d9ecff;
}

.mold-export-scope-form {
  margin-top: 14px;
}

.outsource-order-page :deep(.outsource-scope-tag) {
  min-width: 72px;
  justify-content: center;
}

.form-section-title {
  margin: 4px 0 14px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary);
  color: #1f2937;
  font-size: 14px;
  font-weight: 600;
  line-height: 1;
}

.form-section-title:not(:first-child) {
  margin-top: 18px;
}
</style>

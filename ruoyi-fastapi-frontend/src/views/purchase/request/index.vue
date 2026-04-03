<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" v-show="showSearch">
      <el-form-item label="申请单号" prop="requestNo">
        <el-input
          v-model="queryParams.requestNo"
          placeholder="请输入申请单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待审批" :value="0" />
          <el-option label="已审批" :value="1" />
          <el-option label="已下单" :value="2" />
          <el-option label="已完成" :value="3" />
          <el-option label="已取消" :value="4" />
        </el-select>
      </el-form-item>
      <el-form-item label="来源类型" prop="requestType">
        <el-select v-model="queryParams.requestType" placeholder="请选择" clearable style="width: 150px">
          <el-option label="BOM驱动" :value="1" />
          <el-option label="手动申请" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item label="模具编号" prop="moldNo">
        <el-input
          v-model="queryParams.moldNo"
          placeholder="请输入模具编号"
          clearable
          style="width: 180px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="物料编号" prop="materialNo">
        <el-input
          v-model="queryParams.materialNo"
          placeholder="请输入物料编号"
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

    <el-card shadow="never" class="guide-card">
      <div class="guide-card__content">
        <div>
          <div class="guide-card__title">采购申请业务入口</div>
          <div class="guide-card__desc">
            承接 BOM 缺料转采购、审批待办和后续转单动作，先看来源，再进入下一步处理。
          </div>
        </div>
        <div class="guide-card__actions">
          <el-button :type="queryParams.requestType === undefined ? 'primary' : 'default'" @click="applyQuickFilter({ requestType: undefined })">全部来源</el-button>
          <el-button :type="Number(queryParams.requestType) === 1 ? 'primary' : 'default'" @click="applyQuickFilter({ requestType: 1 })">BOM驱动</el-button>
          <el-button :type="Number(queryParams.status) === 0 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 0 })">待审批</el-button>
          <el-button :type="Number(queryParams.status) === 1 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 1 })">已审批</el-button>
          <el-button :type="Number(queryParams.status) === 2 ? 'primary' : 'default'" @click="applyQuickFilter({ status: 2 })">已下单</el-button>
        </div>
      </div>
      <div class="guide-card__focus">{{ requestFocusText }}</div>
    </el-card>

    <el-row :gutter="12" class="summary-row">
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: queryParams.requestType === undefined && queryParams.status === undefined }" @click="applyQuickFilter({ requestType: undefined, status: undefined })">
          <div class="summary-label">当前结果数</div>
          <div class="summary-value">{{ total }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.requestType) === 1 }" @click="applyQuickFilter({ requestType: 1 })">
          <div class="summary-label">BOM驱动</div>
          <div class="summary-value primary">{{ bomDrivenCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.status) === 0 }" @click="applyQuickFilter({ status: 0 })">
          <div class="summary-label">待审批</div>
          <div class="summary-value warning">{{ pendingApprovalCount }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :md="6">
        <el-card shadow="hover" class="summary-card clickable" :class="{ active: Number(queryParams.status) === 2 }" @click="applyQuickFilter({ status: 2 })">
          <div class="summary-label">已下单</div>
          <div class="summary-value success">{{ orderedCount }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['purchase:request:add']">新增</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Edit" :disabled="single" @click="handleUpdate()" v-hasPermi="['purchase:request:edit']">修改</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete()" v-hasPermi="['purchase:request:remove']">删除</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="success" plain icon="Check" :disabled="single" @click="handleApprove()" v-hasPermi="['purchase:request:approve']">审批</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="info" plain icon="Close" :disabled="single" @click="handleCancel()" v-hasPermi="['purchase:request:cancel']">取消</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="warning" plain icon="ShoppingCart" :disabled="multiple" @click="handleConvertToOrder()" v-hasPermi="['purchase:order:add']">转采购订单</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="requestList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="申请单号" align="center" prop="requestNo" width="170" />
      <el-table-column label="申请标题" align="center" prop="title" :show-overflow-tooltip="true" />
      <el-table-column label="关联模具" align="center" prop="moldNo" width="150" />
      <el-table-column label="来源物料" align="center" prop="materialNo" width="140" />
      <el-table-column label="申请类型" align="center" prop="requestType" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.requestType === 1 ? 'primary' : 'info'" size="small">
            {{ scope.row.requestType === 1 ? 'BOM驱动' : '手动申请' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="来源说明" align="center" min-width="180" show-overflow-tooltip>
        <template #default="scope">
          {{ requestSourceSummary(scope.row) }}
        </template>
      </el-table-column>
      <el-table-column label="预估金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="申请人" align="center" prop="applicantName" width="100" />
      <el-table-column label="申请部门" align="center" prop="department" width="120" />
      <el-table-column label="期望到货日期" align="center" prop="expectedDate" width="120">
        <template #default="scope">
          <span>{{ parseTime(scope.row.expectedDate, '{y}-{m}-{d}') }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 0" type="warning">待审批</el-tag>
          <el-tag v-else-if="scope.row.status === 1" type="primary">已审批</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">已下单</el-tag>
          <el-tag v-else-if="scope.row.status === 3" type="success">已完成</el-tag>
          <el-tag v-else type="danger">已取消</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="下一步动作" align="center" min-width="150">
        <template #default="scope">
          <el-tag :type="nextStepType(scope.row.status)" effect="plain">
            {{ nextStepLabel(scope.row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="380" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-button link type="primary" @click="handleOpenNextStep(scope.row)">下一步</el-button>
          <el-button link type="warning" @click="handleViewSourceMold(scope.row)">模具</el-button>
          <el-button link type="success" @click="handleViewSourceBom(scope.row)">BOM</el-button>
          <el-tooltip content="修改" placement="top" v-if="scope.row.status === 0">
            <el-button link type="primary" icon="Edit" @click="handleUpdate(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="scope.row.status === 0 || scope.row.status === 4">
            <el-button link type="primary" icon="Delete" @click="handleDelete(scope.row)" v-hasPermi="['purchase:request:remove']"></el-button>
          </el-tooltip>
          <el-tooltip content="审批" placement="top" v-if="scope.row.status === 0">
            <el-button link type="success" icon="Check" @click="handleApprove(scope.row)" v-hasPermi="['purchase:request:approve']"></el-button>
          </el-tooltip>
          <el-tooltip content="取消" placement="top" v-if="scope.row.status === 0 || scope.row.status === 1">
            <el-button link type="info" icon="Close" @click="handleCancel(scope.row)" v-hasPermi="['purchase:request:cancel']"></el-button>
          </el-tooltip>
          <el-tooltip content="转采购订单" placement="top" v-if="scope.row.status === 1 || scope.row.status === 2">
            <el-button link type="warning" icon="ShoppingCart" @click="handleConvertToOrder(scope.row)" v-hasPermi="['purchase:order:add']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="900px" append-to-body>
      <el-steps :active="currentStep" finish-status="success" simple class="mb20">
        <el-step title="选择模具" />
        <el-step title="物料需求" />
        <el-step title="申请信息" />
      </el-steps>

      <div v-show="currentStep === 0">
        <el-form :model="moldQueryParams" ref="moldQueryRef" :inline="true" class="mb10">
          <el-form-item label="模具编号" prop="moldNo">
            <el-input v-model="moldQueryParams.moldNo" placeholder="请输入模具编号" clearable style="width: 150px" @keyup.enter="getMoldList" />
          </el-form-item>
          <el-form-item label="模具名称" prop="moldName">
            <el-input v-model="moldQueryParams.moldName" placeholder="请输入模具名称" clearable style="width: 150px" @keyup.enter="getMoldList" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" @click="getMoldList">搜索</el-button>
          </el-form-item>
        </el-form>
        <el-table v-loading="moldLoading" :data="moldList" highlight-current-row @current-change="handleMoldSelect" height="350px">
          <el-table-column label="选择" width="60" align="center">
            <template #default="scope">
              <el-radio :label="scope.row.id" v-model="selectedMoldId">&nbsp;</el-radio>
            </template>
          </el-table-column>
          <el-table-column label="模具编号" align="center" prop="moldNo" width="120" />
          <el-table-column label="模具名称" align="center" prop="moldName" />
          <el-table-column label="所属项目" align="center" prop="projectName" width="150" />
          <el-table-column label="交期" align="center" prop="deliveryDate" width="120">
            <template #default="scope">
              <span>{{ parseTime(scope.row.deliveryDate, '{y}-{m}-{d}') }}</span>
            </template>
          </el-table-column>
          <el-table-column label="物料齐套" align="center" prop="materialComplete" width="100">
            <template #default="scope">
              <el-tag :type="scope.row.materialComplete === 1 || scope.row.materialComplete === true ? 'success' : 'danger'" size="small">
                {{ scope.row.materialComplete === 1 || scope.row.materialComplete === true ? '已齐套' : '未齐套' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <pagination
          v-show="moldTotal > 0"
          :total="moldTotal"
          v-model:page="moldQueryParams.pageNum"
          v-model:limit="moldQueryParams.pageSize"
          @pagination="getMoldList"
          :page-sizes="[10, 20, 50]"
        />
      </div>

      <div v-show="currentStep === 1">
        <el-alert v-if="selectedMold" :title="'模具: ' + selectedMold.moldNo + ' - ' + selectedMold.moldName" type="info" class="mb10" :closable="false" />
        <el-table ref="bomTableRef" v-loading="bomLoading" :data="bomList" height="350px" @selection-change="handleBomSelectionChange">
          <el-table-column type="selection" width="55" align="center" :selectable="checkBomSelectable" />
          <el-table-column label="物料名称" align="center" prop="materialName" />
          <el-table-column label="规格型号" align="center" prop="specification" width="120" />
          <el-table-column label="需求量" align="center" prop="quantity" width="80" />
          <el-table-column label="单位" align="center" prop="unit" width="60" />
          <el-table-column label="库存量" align="center" prop="stockQuantity" width="80" />
          <el-table-column label="缺料量" align="center" prop="shortageQuantity" width="80">
            <template #default="scope">
              <span :class="{ 'text-danger': scope.row.shortageQuantity > 0 }">{{ scope.row.shortageQuantity }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" align="center" width="100">
            <template #default="scope">
              <el-tag v-if="scope.row.shortageQuantity <= 0" type="success" size="small">库存充足</el-tag>
              <el-tag v-else-if="scope.row.isPurchased === 1" type="warning" size="small">采购中</el-tag>
              <el-tag v-else type="danger" size="small">待采购</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <div class="mt10">
          <el-tag type="info">共 {{ bomList.length }} 种物料，缺料 {{ shortageCount }} 种</el-tag>
        </div>
      </div>

      <div v-show="currentStep === 2">
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-form ref="requestRef" :model="form" :rules="rules" label-width="120px">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="申请标题" prop="title">
                <el-input v-model="form.title" placeholder="请输入申请标题" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="申请部门" prop="department">
                <el-input v-model="form.department" placeholder="请输入申请部门" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="期望到货日期" prop="expectedDate">
                <el-date-picker clearable v-model="form.expectedDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="预估金额" prop="totalAmount">
                <el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="备注" prop="remark">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
          </el-form-item>
          <el-form-item label="采购明细">
            <el-table :data="selectedBomList" size="small" max-height="200px">
              <el-table-column label="物料名称" align="center" prop="materialName" />
              <el-table-column label="规格型号" align="center" prop="specification" width="120" />
              <el-table-column label="设变影响" align="center" width="100">
                <template #default="scope">
                  <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger" size="small">待复核</el-tag>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="采购数量" align="center" prop="purchaseQuantity" width="100">
                <template #default="scope">
                  <el-input-number v-model="scope.row.purchaseQuantity" :min="0" :precision="2" size="small" style="width: 90px" />
                </template>
              </el-table-column>
              <el-table-column label="单位" align="center" prop="unit" width="60" />
            </el-table>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="currentStep > 0" @click="prevStep">上一步</el-button>
          <el-button v-if="currentStep < 2" type="primary" @click="nextStep" :disabled="!canNextStep">下一步</el-button>
          <el-button v-if="currentStep === 2" type="primary" @click="submitForm" :loading="submitting">提 交</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseRequest">
import {
  listPurchaseRequest,
  getPurchaseRequest,
  delPurchaseRequest,
  addPurchaseRequest,
  updatePurchaseRequest,
  listPurchaseRequestDetail,
  addPurchaseRequestDetail,
  delPurchaseRequestDetail,
  listMoldForPurchase,
  getMoldBomShortage,
  approvePurchaseRequest,
  cancelPurchaseRequest
} from "@/api/purchase/request";
import { getMold } from "@/api/system/mold";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, computed, getCurrentInstance, nextTick, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useRoute, useRouter } from 'vue-router';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();

const requestList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const selectedRequestRows = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const currentStep = ref(0);
const submitting = ref(false);
const isEdit = ref(false);

const moldList = ref([]);
const moldLoading = ref(false);
const moldTotal = ref(0);
const selectedMoldId = ref(null);
const selectedMold = ref(null);
const bomTableRef = ref(null);

const bomList = ref([]);
const bomLoading = ref(false);
const selectedBomList = ref([]);
const originalRequestDetailIds = ref([]);
const requestContextCache = ref({});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    requestNo: undefined,
    status: undefined,
    requestType: undefined,
    moldNo: undefined,
    materialNo: undefined
  },
  moldQueryParams: {
    pageNum: 1,
    pageSize: 10,
    moldNo: undefined,
    moldName: undefined
  },
  rules: {
    title: [{ required: true, message: "申请标题不能为空", trigger: "blur" }],
    expectedDate: [{ required: true, message: "期望到货日期不能为空", trigger: "change" }]
  }
});

const { queryParams, form, rules, moldQueryParams } = toRefs(data);

const shortageCount = computed(() => {
  return bomList.value.filter(item => item.shortageQuantity > 0).length;
});
const bomDrivenCount = computed(() => requestList.value.filter(item => Number(item.requestType) === 1).length);
const pendingApprovalCount = computed(() => requestList.value.filter(item => Number(item.status) === 0).length);
const orderedCount = computed(() => requestList.value.filter(item => Number(item.status) === 2).length);
const requestFocusText = computed(() => {
  if (route.query.fromBom === '1') {
    const parts = [queryParams.value.moldNo, queryParams.value.materialNo].filter(Boolean).join(' / ');
    return `当前从 BOM 业务链路进入采购申请页${parts ? `，正在查看 ${parts}` : ''}。`;
  }
  if (Number(queryParams.value.requestType) === 1) {
    return `当前聚焦 BOM 驱动采购申请，共 ${bomDrivenCount.value} 条，优先处理缺料转采购的闭环动作。`;
  }
  if (Number(queryParams.value.status) === 0) {
    return `当前聚焦待审批采购申请，共 ${pendingApprovalCount.value} 条，可直接从这里进入审批或跳转审批中心。`;
  }
  if (Number(queryParams.value.status) === 2) {
    return `当前聚焦已下单采购申请，共 ${orderedCount.value} 条，建议继续跟进采购进度和到货闭环。`;
  }
  return `当前页承接 BOM 驱动、审批待办和转采购订单动作，共 ${total.value} 条申请。`;
});

const canNextStep = computed(() => {
  if (currentStep.value === 0) {
    return selectedMoldId.value !== null;
  }
  if (currentStep.value === 1) {
    return selectedBomList.value.length > 0;
  }
  return true;
});

function getList() {
  loading.value = true;
  listPurchaseRequest(queryParams.value).then(response => {
    requestList.value = response.rows;
    total.value = response.total;
    loading.value = false;
  }).catch(() => {
    loading.value = false;
  });
}

async function getMoldList() {
  moldLoading.value = true;
  try {
    const response = await listMoldForPurchase(moldQueryParams.value);
    moldList.value = response.rows;
    moldTotal.value = response.total;
  } finally {
    moldLoading.value = false;
  }
}

function handleMoldSelect(row) {
  if (row) {
    selectedMoldId.value = row.id;
    selectedMold.value = row;
  }
}

function buildSelectedBomMap() {
  return new Map(
    selectedBomList.value.map(item => [item.id || item.bomId, item])
  );
}

function mergeBomRowWithSelected(row, selectedMap) {
  const existing = selectedMap.get(row.id) || {};
  return {
    ...existing,
    ...row,
    bomId: row.id ?? row.bomId ?? existing.bomId,
    materialId: row.materialId ?? row.material_id ?? existing.materialId ?? existing.material_id,
    materialNo: row.materialNo ?? row.material_no ?? existing.materialNo ?? existing.material_no,
    materialName: row.materialName || row.material_name || existing.materialName || existing.material_name,
    material_name: row.material_name || row.materialName || existing.material_name || existing.materialName,
    specification: row.specification || existing.specification,
    unit: row.unit || existing.unit,
    partId: row.partId ?? row.part_id ?? existing.partId ?? existing.part_id,
    partName: row.partName || row.part_name || existing.partName || existing.part_name,
    purchaseQuantity: existing.purchaseQuantity ?? row.purchaseQuantity ?? row.shortageQuantity
  };
}

async function loadBomData() {
  if (!selectedMoldId.value) return;
  bomLoading.value = true;
  try {
    const response = await getMoldBomShortage(selectedMoldId.value);
    const selectedMap = buildSelectedBomMap();
    bomList.value = (response.data || []).map(row => mergeBomRowWithSelected(row, selectedMap));
    await nextTick();
    const selectedIds = new Set(
      selectedBomList.value
        .map(item => item.id || item.bomId)
        .filter(item => item !== undefined && item !== null)
    );
    bomList.value.forEach(row => {
      if (selectedIds.has(row.id)) {
        bomTableRef.value?.toggleRowSelection(row, true);
      }
    });
  } finally {
    bomLoading.value = false;
  }
}

function checkBomSelectable(row) {
  return row.shortageQuantity > 0 && row.isPurchased !== 1;
}

function handleBomSelectionChange(selection) {
  const selectedMap = buildSelectedBomMap();
  selectedBomList.value = selection.map(item => mergeBomRowWithSelected(item, selectedMap));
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
  queryParams.value.requestType = undefined;
  queryParams.value.moldNo = undefined;
  queryParams.value.materialNo = undefined;
  handleQuery();
}

function handleSelectionChange(selection) {
  selectedRequestRows.value = selection;
  ids.value = selection.map(item => item.id);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function findSelectedRequestRow(row, requestId) {
  if (row) {
    return row;
  }
  if (selectedRequestRows.value.length === 1) {
    return selectedRequestRows.value[0];
  }
  if (requestId === undefined || requestId === null) {
    return undefined;
  }
  return requestList.value.find(item => String(item.id) === String(requestId));
}

function getRequestRowStatus(row) {
  return Number(row?.status ?? -1);
}

function getSelectedRequestRows(row) {
  if (row) {
    return [row];
  }
  return selectedRequestRows.value.slice();
}

function nextStepLabel(status) {
  return (
    {
      0: '去审批中心处理',
      1: '转采购订单',
      2: '查看采购进度',
      3: '查看到货/入库',
      4: '重新发起申请'
    }[Number(status)] || '查看详情'
  );
}

function nextStepType(status) {
  return (
    {
      0: 'warning',
      1: 'primary',
      2: 'success',
      3: 'success',
      4: 'info'
    }[Number(status)] || 'info'
  );
}

function requestSourceSummary(row = {}) {
  const sourceType = Number(row.requestType) === 1 ? '来源于 BOM 缺料闭环' : '来源于手动发起'
  const mold = row.moldNo ? `模具 ${row.moldNo}` : ''
  const material = row.materialNo ? `物料 ${row.materialNo}` : ''
  return [sourceType, mold, material].filter(Boolean).join(' / ') || '-'
}

function handleAdd() {
  reset();
  isEdit.value = false;
  currentStep.value = 0;
  selectedMoldId.value = null;
  selectedMold.value = null;
  bomList.value = [];
  selectedBomList.value = [];
  originalRequestDetailIds.value = [];
  open.value = true;
  title.value = "新建采购申请";
  getMoldList();
}

async function loadRequestDetails(requestId) {
  const detailResponse = await listPurchaseRequestDetail({
    requestId,
    pageNum: 1,
    pageSize: 1000
  });
  const details = detailResponse.rows || [];
  originalRequestDetailIds.value = details.map(item => item.id).filter(item => item !== undefined && item !== null);
  selectedBomList.value = details.map(item => ({
    ...item,
    purchaseQuantity: item.quantity
  }));
  if (!details.length) {
    return;
  }
  const firstDetail = details[0];
  if (!firstDetail.moldId) {
    return;
  }
  selectedMoldId.value = firstDetail.moldId;
  try {
    const moldResponse = await getMold(firstDetail.moldId);
    selectedMold.value = moldResponse.data || {
      id: firstDetail.moldId,
      moldNo: firstDetail.moldNo,
      moldName: ''
    };
  } catch {
    selectedMold.value = {
      id: firstDetail.moldId,
      moldNo: firstDetail.moldNo,
      moldName: ''
    };
  }
  await loadBomData();
}

async function ensureRequestContext(row) {
  const requestId = row?.id;
  if (!requestId) {
    return null;
  }
  if (requestContextCache.value[requestId]) {
    return requestContextCache.value[requestId];
  }
  const detailResponse = await listPurchaseRequestDetail({
    requestId,
    pageNum: 1,
    pageSize: 1000
  });
  const details = detailResponse.rows || [];
  const firstDetail = details[0];
  const context = firstDetail
    ? {
        requestId,
        moldId: firstDetail.moldId,
        moldNo: firstDetail.moldNo,
        partId: firstDetail.partId,
        partName: firstDetail.partName,
        materialNo: firstDetail.materialNo,
        materialName: firstDetail.materialName,
        bomId: firstDetail.bomId || firstDetail.id
      }
    : null;
  requestContextCache.value = {
    ...requestContextCache.value,
    [requestId]: context
  };
  return context;
}

async function handleViewSourceMold(row) {
  try {
    const context = await ensureRequestContext(row);
    if (!context?.moldId) {
      ElMessage.warning('当前申请单缺少来源模具信息');
      return;
    }
    router.push(`/system/mold-detail/index/${context.moldId}`);
  } catch (error) {
    console.error('加载请购来源模具失败:', error);
    ElMessage.error('加载来源模具失败，请稍后重试');
  }
}

async function handleViewSourceBom(row) {
  try {
    const context = await ensureRequestContext(row);
    if (!context?.moldId) {
      ElMessage.warning('当前申请单缺少来源 BOM 上下文');
      return;
    }
    router.push({
      path: '/system/bom',
      query: {
        moldId: String(context.moldId),
        partId: context.partId ? String(context.partId) : undefined,
        materialNo: context.materialNo || undefined,
        activeTab: 'detail',
        t: String(Date.now())
      }
    });
  } catch (error) {
    console.error('加载请购来源 BOM 失败:', error);
    ElMessage.error('加载来源 BOM 失败，请稍后重试');
  }
}

async function handleOpenNextStep(row) {
  try {
    const status = Number(row?.status);
    if (status === 0) {
      router.push({
        path: '/workflow/myTodo',
        query: {
          t: String(Date.now())
        }
      });
      return;
    }
    if (status === 1) {
      await handleConvertToOrder(row);
      return;
    }
    if (status === 2 || status === 3) {
      const context = await ensureRequestContext(row);
      if (!context?.moldId) {
        ElMessage.warning('当前申请单缺少采购进度上下文');
        return;
      }
      router.push({
        path: '/system/bom',
        query: {
          moldId: String(context.moldId),
          activeTab: 'purchaseProgress',
          materialNo: context.materialNo || undefined,
          t: String(Date.now())
        }
      });
      return;
    }
    handleAdd();
  } catch (error) {
    console.error('打开请购下一步失败:', error);
    ElMessage.error('打开下一步操作失败，请稍后重试');
  }
}

async function handleUpdate(row) {
  reset();
  const requestId = row?.id || ids.value[0];
  isEdit.value = true;
  selectedMoldId.value = null;
  selectedMold.value = null;
  bomList.value = [];
  selectedBomList.value = [];
  originalRequestDetailIds.value = [];
  try {
    await getMoldList();
    const response = await getPurchaseRequest(requestId);
    form.value = {
      ...form.value,
      ...(response.data || {})
    };
    await loadRequestDetails(requestId);
    currentStep.value = 2;
    open.value = true;
    title.value = "修改采购申请";
  } catch (error) {
    console.error('加载采购申请失败:', error);
  }
}

async function applyRouteQuery() {
  const nextQuery = { ...queryParams.value };
  if (route.query.status !== undefined && route.query.status !== null && route.query.status !== '') {
    nextQuery.status = Number(route.query.status);
  }
  if (route.query.requestNo) {
    nextQuery.requestNo = String(route.query.requestNo);
  }
  if (route.query.materialNo) {
    nextQuery.materialNo = String(route.query.materialNo);
  }
  if (route.query.fromBom === '1') {
    nextQuery.requestType = 1;
  }
  if (route.query.requestType !== undefined && route.query.requestType !== null && route.query.requestType !== '') {
    nextQuery.requestType = Number(route.query.requestType);
  }
  if (route.query.moldNo) {
    nextQuery.moldNo = String(route.query.moldNo);
  } else if (route.query.moldId) {
    const moldId = Number(route.query.moldId);
    if (moldId) {
      try {
        const moldResponse = await getMold(moldId);
        nextQuery.moldNo = moldResponse?.data?.moldNo || undefined;
      } catch (error) {
        console.error('根据路由参数加载模具编号失败:', error);
      }
    }
  }
  queryParams.value = nextQuery;
}

async function handleRouteAutoOpen() {
  if (route.query.autoOpen !== '1') {
    return
  }
  const requestId = Number(route.query.requestId)
  if (!requestId) {
    return
  }
  await handleUpdate({ id: requestId })
  const nextQuery = { ...route.query }
  delete nextQuery.requestId
  delete nextQuery.autoOpen
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

function nextStep() {
  if (currentStep.value === 0 && !selectedMoldId.value) {
    ElMessage.warning("请选择模具");
    return;
  }
  if (currentStep.value === 1) {
    if (selectedBomList.value.length === 0) {
      ElMessage.warning("请选择需要采购的物料");
      return;
    }
  }
  if (currentStep.value === 0) {
    loadBomData();
  }
  currentStep.value++;
}

function prevStep() {
  currentStep.value--;
}

async function createRequestDetails(requestId) {
  const detailRequests = selectedBomList.value.map(item => addPurchaseRequestDetail({
    requestId,
    bomId: item.id || item.bomId,
    materialId: item.materialId,
    materialNo: item.materialNo,
    materialName: item.materialName || item.material_name,
    specification: item.specification,
    unit: item.unit,
    quantity: item.purchaseQuantity,
    moldId: selectedMoldId.value,
    moldNo: selectedMold.value?.moldNo,
    partId: item.partId,
    partName: item.partName
  }));
  await Promise.all(detailRequests);
}

async function submitForm() {
  const valid = await proxy.$refs["requestRef"].validate().catch(() => false);
  if (!valid) {
    return;
  }
  submitting.value = true;
  const data = {
    ...form.value,
    requestType: 1
  };
  try {
    if (isEdit.value && form.value.id) {
      await updatePurchaseRequest(data);
      if (originalRequestDetailIds.value.length > 0) {
        await delPurchaseRequestDetail(originalRequestDetailIds.value.join(','));
      }
      if (selectedBomList.value.length > 0) {
        await createRequestDetails(form.value.id);
      }
      ElMessage.success("修改成功");
    } else {
      const response = await addPurchaseRequest(data);
      const requestId = response.data?.id;
      if (requestId && selectedBomList.value.length > 0) {
        await createRequestDetails(requestId);
      }
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  } finally {
    submitting.value = false;
  }
}

function reset() {
  isEdit.value = false;
  form.value = {
    id: undefined,
    requestType: 1,
    title: undefined,
    department: undefined,
    expectedDate: undefined,
    totalAmount: 0,
    remark: undefined
  };
  currentStep.value = 0;
  selectedMoldId.value = null;
  selectedMold.value = null;
  bomList.value = [];
  selectedBomList.value = [];
  originalRequestDetailIds.value = [];
  proxy.resetForm("requestRef");
}

function handleDelete(row) {
  const requestIds = row.id || ids.value;
  ElMessageBox.confirm('是否确认删除采购申请编号为"' + requestIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delPurchaseRequest(requestIds);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

async function handleApprove(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条采购申请");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的采购申请");
    return;
  }
  if (getRequestRowStatus(selectedRow) !== 0) {
    ElMessage.warning("只有待审批状态的采购申请才能审批");
    return;
  }
  try {
    await ElMessageBox.confirm('是否确认审批通过该采购申请？', '提示', {
      type: 'warning'
    });
    await approvePurchaseRequest(requestId);
    ElMessage.success("审批成功");
    getList();
  } catch {
    // 用户取消
  }
}

async function handleCancel(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条采购申请");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的采购申请");
    return;
  }
  const status = getRequestRowStatus(selectedRow);
  if (status !== 0 && status !== 1) {
    ElMessage.warning("只有待审批或已审批状态的采购申请才能取消");
    return;
  }
  try {
    await ElMessageBox.confirm('是否确认取消该采购申请？', '提示', {
      type: 'warning'
    });
    await cancelPurchaseRequest(requestId);
    ElMessage.success("取消成功");
    getList();
  } catch {
    // 用户取消
  }
}

async function handleConvertToOrder(row) {
  const selectedRows = getSelectedRequestRows(row);
  if (!selectedRows.length) {
    ElMessage.warning("请至少选择一条采购申请");
    return;
  }
  const invalidRow = selectedRows.find(item => ![1, 2].includes(getRequestRowStatus(item)));
  if (invalidRow) {
    ElMessage.warning("只有已审批或采购中的采购申请才能转采购订单");
    return;
  }
  const requestIds = selectedRows
    .map(item => item.id)
    .filter(item => item !== undefined && item !== null);
  router.push({
    path: '/purchase/order',
    query: {
      fromRequest: '1',
      requestId: requestIds.length === 1 ? String(requestIds[0]) : undefined,
      requestIds: requestIds.length > 1 ? requestIds.join(',') : undefined
    }
  });
}

function cancel() {
  open.value = false;
  reset();
}

onMounted(async () => {
  await applyRouteQuery();
  getList();
  await handleRouteAutoOpen();
});
</script>

<style scoped>
.mb10 {
  margin-bottom: 10px;
}
.mb20 {
  margin-bottom: 20px;
}
.mt10 {
  margin-top: 10px;
}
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
  font-weight: bold;
}
</style>

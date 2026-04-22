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
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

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
      <el-col :span="1.5">
        <el-button type="info" plain icon="Connection" :disabled="multiple" @click="handleMatchRequest()" v-hasPermi="['purchase:request:edit']">匹配供应商</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="requestList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="申请单号" align="center" prop="requestNo" width="170" />
      <el-table-column label="申请标题" align="center" prop="title" :show-overflow-tooltip="true" />
      <el-table-column label="关联模具" align="center" prop="moldNo" width="150" />
      <el-table-column label="申请类型" align="center" prop="requestType" width="100">
        <template #default="scope">
          <el-tag :type="getRequestTypeTag(scope.row.requestType)" size="small">
            {{ getRequestTypeLabel(scope.row.requestType) }}
          </el-tag>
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
      <el-table-column label="创建时间" align="center" prop="createdAt" width="160">
        <template #default="scope">
          <span>{{ parseTime(scope.row.createdAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="320" class-name="small-padding fixed-width">
        <template #default="scope">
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
          <el-tooltip content="匹配供应商" placement="top" v-if="scope.row.status === 0 || scope.row.status === 1 || scope.row.status === 2">
            <el-button link type="info" icon="Connection" @click="handleMatchRequest(scope.row)" v-hasPermi="['purchase:request:edit']"></el-button>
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

    <el-dialog :title="title" v-model="open" width="1380px" append-to-body>
      <el-steps :active="currentStep" finish-status="success" simple class="mb20">
        <el-step title="选择模具" />
        <el-step title="选择零件" />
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
              <el-radio :label="scope.row.id" v-model="selectedMoldId" :disabled="isReadOnly">&nbsp;</el-radio>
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
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-table v-loading="partLoading" :data="partList" highlight-current-row @current-change="(row) => handlePartSelect(row)" height="350px">
          <el-table-column label="选择" width="60" align="center">
            <template #default="scope">
              <el-radio :label="String(scope.row.id)" v-model="selectedPartKey" :disabled="isReadOnly">&nbsp;</el-radio>
            </template>
          </el-table-column>
          <el-table-column label="零件编号" align="center" min-width="140">
            <template #default="scope">
              <span>{{ scope.row.partNo || scope.row.part_no || (scope.row.isVirtual ? '公共物料' : '-') }}</span>
            </template>
          </el-table-column>
          <el-table-column label="零件名称" align="center" min-width="220">
            <template #default="scope">
              <span>{{ scope.row.partName || scope.row.part_name || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="图号" align="center" min-width="160">
            <template #default="scope">
              <span>{{ scope.row.drawingNo || scope.row.drawing_no || '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="分类" align="center" min-width="120">
            <template #default="scope">
              <span>{{ scope.row.category || (scope.row.isVirtual ? '模具公共' : '-') }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div v-show="currentStep === 2">
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-alert v-if="selectedPartDisplayName" :title="'零件: ' + selectedPartDisplayName" type="success" class="mb10" :closable="false" />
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
          <el-table-column label="可补采量" align="center" width="90">
            <template #default="scope">
              <span :class="{ 'text-danger': getPendingPurchaseQuantity(scope.row) > 0 }">{{ getPendingPurchaseQuantity(scope.row) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" align="center" width="100">
            <template #default="scope">
              <el-tag :type="purchaseDemandStatusTag(scope.row)" size="small">
                {{ resolvePurchaseDemandStatus(scope.row) }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <div class="mt10">
          <el-tag type="info">共 {{ bomList.length }} 种物料，缺料 {{ shortageCount }} 种</el-tag>
        </div>
      </div>

      <div v-show="currentStep === 3">
        <el-alert
          v-if="selectedMold"
          :title="'模具: ' + selectedMold.moldNo + (selectedMold.moldName ? ' - ' + selectedMold.moldName : '')"
          type="info"
          class="mb10"
          :closable="false"
        />
        <el-alert v-if="selectedPartDisplayName" :title="'零件: ' + selectedPartDisplayName" type="success" class="mb10" :closable="false" />
        <el-form ref="requestRef" :model="form" :rules="rules" label-width="120px">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="申请标题" prop="title">
                <el-input v-model="form.title" placeholder="请输入申请标题" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="申请部门" prop="department">
                <el-input v-model="form.department" placeholder="请输入申请部门" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="期望到货日期" prop="expectedDate">
                <el-date-picker clearable v-model="form.expectedDate" type="date" value-format="YYYY-MM-DD" placeholder="请选择" style="width: 100%" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="预估金额" prop="totalAmount">
                <el-input-number v-model="form.totalAmount" :precision="2" :min="0" style="width: 100%" :disabled="isReadOnly" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="备注" prop="remark">
            <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" :disabled="isReadOnly" />
          </el-form-item>
          <el-form-item label="采购明细">
            <el-table :data="selectedBomList" size="small" max-height="200px">
              <el-table-column label="物料名称" align="center" prop="materialName" />
              <el-table-column label="物料分类" align="center" width="120">
                <template #default="scope">
                  <span>{{ scope.row.materialCategoryLabel || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column label="采购策略" align="center" width="120">
                <template #default="scope">
                  <span>{{ scope.row.procurementStrategyLabel || "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column label="供应商/待确认" align="center" min-width="180">
                <template #default="scope">
                  <el-select
                    v-model="scope.row.supplierId"
                    placeholder="可留空，后续再确认"
                    filterable
                    clearable
                    size="small"
                    style="width: 100%"
                    :disabled="isReadOnly"
                    @change="(value) => handleRequestDetailSupplierChange(scope.row, value)"
                  >
                    <el-option
                      v-for="item in getMaterialSupplierOptions(scope.row)"
                      :key="item.supplierId"
                      :label="item.supplierName"
                      :value="item.supplierId"
                    />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="规格型号" align="center" prop="specification" width="120" />
              <el-table-column label="设变影响" align="center" width="100">
                <template #default="scope">
                  <el-tag v-if="Number(scope.row.designChangeImpactFlag || 0) === 1" type="danger" size="small">待复核</el-tag>
                  <span v-else>-</span>
                </template>
              </el-table-column>
              <el-table-column label="采购数量" align="center" prop="purchaseQuantity" width="100">
                <template #default="scope">
                  <el-input-number v-model="scope.row.purchaseQuantity" :min="0" :max="getPendingPurchaseQuantity(scope.row)" :precision="2" size="small" style="width: 90px" :disabled="isReadOnly" />
                </template>
              </el-table-column>
              <el-table-column label="单位" align="center" prop="unit" width="60" />
              <el-table-column label="供应商候选" align="center" width="160">
                <template #default="scope">
                  <div class="candidate-actions">
                    <el-button
                      v-if="scope.row.id"
                      link
                      type="info"
                      size="small"
                      @click="handleMatchDetail(scope.row)"
                      :disabled="isReadOnly"
                    >
                      匹配
                    </el-button>
                    <el-button
                      v-if="scope.row.id"
                      link
                      type="primary"
                      size="small"
                      @click="openCandidateDialog(scope.row)"
                    >
                      查看候选
                    </el-button>
                    <span v-if="!scope.row.id" class="candidate-tip-inline">保存后可匹配</span>
                  </div>
                </template>
              </el-table-column>
            </el-table>
            <div class="request-detail-tip">
              供应商在第一阶段允许留空。系统如果存在默认供应商会自动带出，也可以在后续采购决策阶段再确认。
            </div>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="!isReadOnly && currentStep > 0" @click="prevStep">上一步</el-button>
          <el-button v-if="!isReadOnly && currentStep < 3" type="primary" @click="nextStep" :disabled="!canNextStep">下一步</el-button>
          <el-button v-if="!isReadOnly && currentStep === 3" type="primary" @click="submitForm" :loading="submitting">提 交</el-button>
          <el-button @click="cancel">{{ isReadOnly ? '关 闭' : '取 消' }}</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="供应商候选列表" v-model="candidateOpen" width="920px" append-to-body>
      <el-table v-loading="candidateLoading" :data="candidateList" max-height="420">
        <el-table-column label="排名" align="center" prop="rankNo" width="80" />
        <el-table-column label="供应商" align="center" prop="partnerName" min-width="220" show-overflow-tooltip />
        <el-table-column label="匹配分" align="center" prop="matchScore" width="100" />
        <el-table-column label="总分" align="center" prop="totalScore" width="100" />
        <el-table-column label="来源" align="center" prop="sourceType" width="140" show-overflow-tooltip />
        <el-table-column label="匹配原因" align="center" prop="matchReason" min-width="260" show-overflow-tooltip />
      </el-table>
      <el-empty v-if="!candidateLoading && !candidateList.length" description="当前还没有候选供应商" />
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
  cancelPurchaseRequest,
  matchPurchaseRequestSuppliers,
  matchPurchaseRequestDetailSuppliers,
  listPurchaseRequestDetailSupplierCandidates
} from "@/api/purchase/request";
import { getMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { listMaterialSupplierOptions } from "@/api/master/material";
import { parseTime } from "@/utils/ruoyi";
import { ref, reactive, toRefs, computed, getCurrentInstance, nextTick, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { useRoute, useRouter } from 'vue-router';

const { proxy } = getCurrentInstance();
const route = useRoute();
const router = useRouter();
const PUBLIC_PART_KEY = "__public_part__";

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
const dialogMode = ref("edit");

const moldList = ref([]);
const moldLoading = ref(false);
const moldTotal = ref(0);
const selectedMoldId = ref(null);
const selectedMold = ref(null);
const partList = ref([]);
const partLoading = ref(false);
const selectedPartKey = ref(null);
const selectedPart = ref(null);
const bomTableRef = ref(null);

const allBomList = ref([]);
const bomLoading = ref(false);
const selectedBomList = ref([]);
const originalRequestDetailIds = ref([]);
const materialSupplierOptionsMap = ref({});
const candidateOpen = ref(false);
const candidateLoading = ref(false);
const candidateList = ref([]);

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    requestNo: undefined,
    status: undefined,
    requestTypeList: '1,2'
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

const bomList = computed(() => {
  if (!selectedPartKey.value) {
    return [];
  }
  return allBomList.value.filter(item => resolvePartKey(item) === selectedPartKey.value);
});

const shortageCount = computed(() => {
  return bomList.value.filter(item => item.shortageQuantity > 0).length;
});

const isReadOnly = computed(() => dialogMode.value === "view");

const selectedPartDisplayName = computed(() => {
  return selectedPart.value ? resolvePartLabel(selectedPart.value) : "";
});

const canNextStep = computed(() => {
  if (currentStep.value === 0) {
    return selectedMoldId.value !== null;
  }
  if (currentStep.value === 1) {
    return !!selectedPartKey.value;
  }
  if (currentStep.value === 2) {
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

function getRequestTypeLabel(requestType) {
  const typeMap = {
    1: 'BOM驱动',
    2: '手动申请',
    3: '板料采购'
  };
  return typeMap[Number(requestType)] || '未知类型';
}

function getRequestTypeTag(requestType) {
  const tagMap = {
    1: 'primary',
    2: 'info',
    3: 'success'
  };
  return tagMap[Number(requestType)] || 'info';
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

function resolvePartKey(row = {}) {
  const partId = row.partId ?? row.part_id ?? row.id;
  return partId === undefined || partId === null || partId === "" ? PUBLIC_PART_KEY : String(partId);
}

function resolvePartLabel(row = {}) {
  if (row.isVirtual) {
    return row.partName || row.part_name || "模具公共物料";
  }
  return row.partName || row.part_name || row.partNo || row.part_no || `零件#${row.id}`;
}

function getBomRowId(row = {}) {
  return row.bomId ?? row.bom_id ?? row.id;
}

function resetPartAndBomState() {
  partList.value = [];
  partLoading.value = false;
  selectedPartKey.value = null;
  selectedPart.value = null;
  allBomList.value = [];
  selectedBomList.value = [];
}

function handleMoldSelect(row) {
  if (row) {
    const changed = String(selectedMoldId.value ?? "") !== String(row.id);
    selectedMoldId.value = row.id;
    selectedMold.value = row;
    if (changed) {
      resetPartAndBomState();
    }
  }
}

function buildSelectedBomMap() {
  return new Map(
    selectedBomList.value.map(item => [getBomRowId(item), item])
  );
}

function normalizeExpectedDate(value) {
  if (!value) {
    return undefined;
  }
  if (typeof value === "string") {
    return value.slice(0, 10);
  }
  return parseTime(value, "{y}-{m}-{d}") || undefined;
}

function normalizeRequestFormPayload(source = {}) {
  return {
    ...source,
    expectedDate: normalizeExpectedDate(source.expectedDate ?? source.expected_date)
  };
}

const PROCUREMENT_META_LABELS = {
  hardware_standard: "五金",
  steel_plate: "钢料/板材",
  auxiliary: "辅材",
  project_custom: "项目非标",
  outsource_supply: "委外供料",
};

function normalizeMaterialCategory(value, fallbackRequestType = 1, materialId = undefined) {
  const normalized = String(value || "").trim().toLowerCase();
  if (PROCUREMENT_META_LABELS[normalized]) {
    return normalized;
  }
  if (fallbackRequestType === 3) {
    return "steel_plate";
  }
  if (!materialId) {
    return "project_custom";
  }
  if (normalized.includes("辅") || normalized.includes("aux")) {
    return "auxiliary";
  }
  if (
    normalized.includes("钢") ||
    normalized.includes("板") ||
    normalized.includes("steel") ||
    normalized.includes("plate") ||
    normalized.includes("模架")
  ) {
    return "steel_plate";
  }
  if (normalized.includes("委外") || normalized.includes("outsource") || normalized.includes("直送")) {
    return "outsource_supply";
  }
  if (normalized.includes("项目") || normalized.includes("非标") || normalized.includes("custom") || normalized.includes("project")) {
    return "project_custom";
  }
  return "hardware_standard";
}

function normalizeProcurementStrategy(value, materialCategory) {
  const normalized = String(value || "").trim().toLowerCase();
  if (PROCUREMENT_META_LABELS[normalized]) {
    return normalized;
  }
  return normalizeMaterialCategory(materialCategory);
}

function resolveProcurementMeta(source = {}, fallbackRequestType = 1) {
  const materialId = source.materialId ?? source.material_id;
  const materialCategory = normalizeMaterialCategory(
    source.materialCategory ?? source.material_category ?? source.category,
    fallbackRequestType,
    materialId
  );
  const procurementStrategy = normalizeProcurementStrategy(
    source.procurementStrategy ?? source.procurement_strategy,
    materialCategory
  );
  return {
    materialCategory,
    procurementStrategy,
    materialCategoryLabel: PROCUREMENT_META_LABELS[materialCategory] || materialCategory || "-",
    procurementStrategyLabel: PROCUREMENT_META_LABELS[procurementStrategy] || procurementStrategy || "-",
  };
}

function mergeBomRowWithSelected(row, selectedMap) {
  const existing = selectedMap.get(getBomRowId(row)) || {};
  const pendingPurchaseQuantity = getPendingPurchaseQuantity(row);
  const procurementMeta = resolveProcurementMeta(
    {
      ...row,
      ...existing,
      materialCategory: existing.materialCategory ?? existing.material_category ?? row.materialCategory ?? row.material_category ?? row.category,
      procurementStrategy: existing.procurementStrategy ?? existing.procurement_strategy ?? row.procurementStrategy ?? row.procurement_strategy,
    },
    1
  );
  return {
    ...existing,
    ...row,
    bomId: getBomRowId(row) ?? existing.bomId,
    materialId: row.materialId ?? row.material_id ?? existing.materialId ?? existing.material_id,
    materialNo: row.materialNo ?? row.material_no ?? existing.materialNo ?? existing.material_no,
    materialName: row.materialName || row.material_name || existing.materialName || existing.material_name,
    material_name: row.material_name || row.materialName || existing.material_name || existing.materialName,
    specification: row.specification || existing.specification,
    unit: row.unit || existing.unit,
    partId: row.partId ?? row.part_id ?? existing.partId ?? existing.part_id,
    partName: row.partName || row.part_name || existing.partName || existing.part_name,
    materialCategory: procurementMeta.materialCategory,
    procurementStrategy: procurementMeta.procurementStrategy,
    materialCategoryLabel: procurementMeta.materialCategoryLabel,
    procurementStrategyLabel: procurementMeta.procurementStrategyLabel,
    supplierId: existing.supplierId ?? existing.supplier_id ?? row.supplierId ?? row.supplier_id,
    supplierName: existing.supplierName || existing.supplier_name || row.supplierName || row.supplier_name,
    pendingPurchaseQuantity: pendingPurchaseQuantity,
    purchaseQuantity: existing.purchaseQuantity ?? row.purchaseQuantity ?? pendingPurchaseQuantity
  };
}

function normalizeMaterialSupplierOption(source = {}) {
  return {
    supplierId: source.supplierId ?? source.supplier_id,
    supplierName: source.supplierName ?? source.supplier_name,
    isDefault: Number(source.isDefault ?? source.is_default ?? 0),
    priority: source.priority ?? 100,
    unitPrice: source.unitPrice ?? source.unit_price,
    leadDays: source.leadDays ?? source.lead_days,
    minOrderQty: source.minOrderQty ?? source.min_order_qty,
  };
}

function getMaterialId(row = {}) {
  return row.materialId ?? row.material_id;
}

function getMaterialSupplierOptions(row = {}) {
  const materialId = getMaterialId(row);
  if (!materialId) {
    return [];
  }
  return materialSupplierOptionsMap.value[String(materialId)] || [];
}

function pickAutoSupplier(options = []) {
  const activeOptions = options.filter(item => item.supplierId);
  const defaultOption = activeOptions.find(item => Number(item.isDefault || 0) === 1);
  if (defaultOption) {
    return defaultOption;
  }
  return activeOptions.length === 1 ? activeOptions[0] : undefined;
}

function fillRowSupplierIfNeeded(row) {
  if (row.supplierId) {
    const existing = getMaterialSupplierOptions(row).find(item => String(item.supplierId) === String(row.supplierId));
    if (existing && !row.supplierName) {
      row.supplierName = existing.supplierName;
    }
    return;
  }
  const picked = pickAutoSupplier(getMaterialSupplierOptions(row));
  if (picked) {
    row.supplierId = picked.supplierId;
    row.supplierName = picked.supplierName;
  }
}

async function loadSupplierOptionsForRows(rows) {
  const materialIds = [...new Set(rows.map(item => getMaterialId(item)).filter(Boolean).map(item => String(item)))];
  const missingIds = materialIds.filter(item => !materialSupplierOptionsMap.value[item]);
  if (missingIds.length) {
    const loadedPairs = await Promise.all(
      missingIds.map(async (materialId) => {
        const response = await listMaterialSupplierOptions(materialId);
        return [materialId, (response.data || []).map(item => normalizeMaterialSupplierOption(item))];
      })
    );
    materialSupplierOptionsMap.value = {
      ...materialSupplierOptionsMap.value,
      ...Object.fromEntries(loadedPairs),
    };
  }
  rows.forEach(fillRowSupplierIfNeeded);
}

function handleRequestDetailSupplierChange(row, value) {
  const picked = getMaterialSupplierOptions(row).find(item => String(item.supplierId) === String(value));
  row.supplierName = picked?.supplierName;
}

function buildPartOptions(partRows = [], bomRows = []) {
  const options = partRows.map(item => ({
    ...item,
    id: item.id,
    partNo: item.partNo ?? item.part_no,
    partName: item.partName ?? item.part_name,
    drawingNo: item.drawingNo ?? item.drawing_no,
  }));
  const hasPublicMaterial = bomRows.some(item => resolvePartKey(item) === PUBLIC_PART_KEY);
  if (hasPublicMaterial) {
    options.unshift({
      id: PUBLIC_PART_KEY,
      partNo: "公共物料",
      partName: "模具公共物料",
      category: "模具公共",
      isVirtual: true,
    });
  }
  return options;
}

function syncSelectedPartFromKey() {
  selectedPart.value = partList.value.find(item => String(item.id) === String(selectedPartKey.value)) || null;
  if (!selectedPart.value) {
    selectedPartKey.value = null;
  }
}

async function restoreBomSelection() {
  await nextTick();
  bomTableRef.value?.clearSelection?.();
  const selectedIds = new Set(
    selectedBomList.value
      .map(item => getBomRowId(item))
      .filter(item => item !== undefined && item !== null)
  );
  bomList.value.forEach(row => {
    if (selectedIds.has(getBomRowId(row))) {
      bomTableRef.value?.toggleRowSelection(row, true);
    }
  });
}

async function loadPartList() {
  if (!selectedMoldId.value) {
    partList.value = [];
    return;
  }
  partLoading.value = true;
  try {
    const response = await listPart({
      moldId: selectedMoldId.value,
      pageNum: 1,
      pageSize: 1000,
    });
    partList.value = buildPartOptions(response.rows || [], allBomList.value);
    syncSelectedPartFromKey();
  } finally {
    partLoading.value = false;
  }
}

async function loadBomData() {
  if (!selectedMoldId.value) return;
  bomLoading.value = true;
  try {
    const response = await getMoldBomShortage(selectedMoldId.value);
    const selectedMap = buildSelectedBomMap();
    allBomList.value = (response.data || []).map(row => mergeBomRowWithSelected(row, selectedMap));
    await loadSupplierOptionsForRows(allBomList.value);
    await restoreBomSelection();
  } finally {
    bomLoading.value = false;
  }
}

async function handlePartSelect(row, options = {}) {
  if (!row) {
    return;
  }
  selectedPartKey.value = String(row.id);
  selectedPart.value = row;
  if (options.preserveSelection) {
    await restoreBomSelection();
    return;
  }
  selectedBomList.value = [];
  await nextTick();
  bomTableRef.value?.clearSelection?.();
}

function checkBomSelectable(row) {
  if (isReadOnly.value) {
    return false;
  }
  return getPendingPurchaseQuantity(row) > 0;
}

function toQuantity(value) {
  const num = Number(value ?? 0);
  return Number.isFinite(num) ? num : 0;
}

function getPendingPurchaseQuantity(row = {}) {
  const backendValue = row.pendingPurchaseQuantity ?? row.pending_purchase_quantity;
  if (backendValue !== undefined && backendValue !== null) {
    return Math.max(0, toQuantity(backendValue));
  }
  const shortageQuantity = toQuantity(row.shortageQuantity ?? row.shortage_quantity);
  const requestedQuantity = toQuantity(row.requestedQuantity ?? row.requested_quantity);
  const orderedQuantity = toQuantity(row.orderedQuantity ?? row.ordered_quantity);
  const inboundQuantity = toQuantity(row.inboundQuantity ?? row.inbound_quantity);
  const openPurchaseQuantity = Math.max(0, Math.max(requestedQuantity, orderedQuantity) - inboundQuantity);
  return Math.max(0, shortageQuantity - openPurchaseQuantity);
}

function resolvePurchaseDemandStatus(row = {}) {
  const shortageQuantity = Number(row.shortageQuantity ?? row.shortage_quantity ?? 0);
  if (shortageQuantity <= 0) {
    return "库存充足";
  }
  const purchaseStatus = row.purchaseStatus ?? row.purchase_status;
  if (purchaseStatus) {
    return purchaseStatus;
  }
  return Number(row.isPurchased ?? row.is_purchased ?? 0) === 1 ? "已请购" : "待采购";
}

function purchaseDemandStatusTag(row = {}) {
  const status = resolvePurchaseDemandStatus(row);
  const tagMap = {
    库存充足: "success",
    已满足: "success",
    部分到货: "warning",
    已下单: "primary",
    已请购: "warning",
    待采购: "danger"
  };
  return tagMap[status] || "info";
}

async function handleBomSelectionChange(selection) {
  const selectedMap = buildSelectedBomMap();
  selectedBomList.value = selection.map(item => mergeBomRowWithSelected(item, selectedMap));
  await loadSupplierOptionsForRows(selectedBomList.value);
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

function normalizeCandidate(source = {}) {
  return {
    id: source.id,
    requestDetailId: source.requestDetailId ?? source.request_detail_id,
    partnerId: source.partnerId ?? source.partner_id,
    partnerName: source.partnerName ?? source.partner_name,
    matchScore: Number(source.matchScore ?? source.match_score ?? 0),
    rankScore: Number(source.rankScore ?? source.rank_score ?? 0),
    totalScore: Number(source.totalScore ?? source.total_score ?? 0),
    matchReason: source.matchReason ?? source.match_reason,
    sourceType: source.sourceType ?? source.source_type,
    rankNo: source.rankNo ?? source.rank_no,
  };
}

async function openCandidateDialog(row) {
  if (!row?.id) {
    ElMessage.warning("请先保存采购明细，再查看候选供应商");
    return;
  }
  candidateOpen.value = true;
  candidateLoading.value = true;
  try {
    const response = await listPurchaseRequestDetailSupplierCandidates(row.id);
    candidateList.value = (response.data || response.rows || []).map(item => normalizeCandidate(item));
  } finally {
    candidateLoading.value = false;
  }
}

async function handleMatchDetail(row) {
  if (!row?.id) {
    ElMessage.warning("请先保存采购明细，再匹配供应商");
    return;
  }
  await matchPurchaseRequestDetailSuppliers(row.id);
  ElMessage.success("该明细的供应商候选已更新");
  await openCandidateDialog(row);
}

async function handleMatchRequest(row) {
  const selectedRows = getSelectedRequestRows(row);
  if (!selectedRows.length) {
    ElMessage.warning("请至少选择一条采购申请");
    return;
  }
  const normalizedRows = selectedRows.filter(item => [0, 1, 2].includes(getRequestRowStatus(item)));
  if (!normalizedRows.length) {
    ElMessage.warning("只有待审批、已审批或采购中的申请可执行供应商匹配");
    return;
  }
  const requestIds = normalizedRows
    .map(item => Number(item.id))
    .filter(item => Number.isInteger(item) && item > 0);
  let totalCandidateCount = 0;
  for (const requestId of requestIds) {
    const response = await matchPurchaseRequestSuppliers(requestId);
    const payload = response.data || {};
    totalCandidateCount += Number(payload.totalCandidateCount ?? payload.total_candidate_count ?? 0);
  }
  ElMessage.success(`供应商匹配完成，共更新 ${totalCandidateCount} 条候选记录`);
}

function handleAdd() {
  reset();
  isEdit.value = false;
  dialogMode.value = "edit";
  currentStep.value = 0;
  selectedMoldId.value = null;
  selectedMold.value = null;
  resetPartAndBomState();
  originalRequestDetailIds.value = [];
  open.value = true;
  title.value = "新建物料采购";
  getMoldList();
}

function resolveDetailPartKey(details = []) {
  const firstDetail = details.find(item => item);
  if (!firstDetail) {
    return null;
  }
  return resolvePartKey(firstDetail);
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
    ...resolveProcurementMeta(item, Number(form.value.requestType || item.requestType || item.request_type || 1)),
    supplierId: item.supplierId ?? item.supplier_id,
    supplierName: item.supplierName ?? item.supplier_name,
    purchaseQuantity: item.quantity
  }));
  selectedPartKey.value = resolveDetailPartKey(details);
  await loadSupplierOptionsForRows(selectedBomList.value);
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
  await loadPartList();
  if (selectedPartKey.value) {
    await handlePartSelect(selectedPart.value, { preserveSelection: true });
  }
}

async function openRequestDialog(row, mode = "edit") {
  reset();
  const requestId = row?.id || ids.value[0];
  const selectedRow = findSelectedRequestRow(row, requestId);
  const currentStatus = getRequestRowStatus(selectedRow);
  dialogMode.value = mode === "view" || currentStatus !== 0 ? "view" : "edit";
  isEdit.value = dialogMode.value === "edit";
  selectedMoldId.value = null;
  selectedMold.value = null;
  resetPartAndBomState();
  originalRequestDetailIds.value = [];
  try {
    await getMoldList();
    const response = await getPurchaseRequest(requestId);
    const payload = response.data || {};
    form.value = {
      ...form.value,
      ...normalizeRequestFormPayload(payload)
    };
    await loadRequestDetails(requestId);
    currentStep.value = 3;
    open.value = true;
    title.value = dialogMode.value === "view" ? "查看物料采购" : "修改物料采购";
  } catch (error) {
    console.error('加载物料采购失败:', error);
  }
}

async function handleUpdate(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  const currentStatus = getRequestRowStatus(selectedRow);
  if (currentStatus !== 0) {
    await openRequestDialog(selectedRow || { id: requestId }, "view");
    return;
  }
  await openRequestDialog(selectedRow || { id: requestId }, "edit");
}

async function handleRouteAutoOpen() {
  if (route.query.autoOpen !== '1') {
    return
  }
  const requestId = Number(route.query.requestId)
  if (!requestId) {
    return
  }
  try {
    const detailResponse = await getPurchaseRequest(requestId)
    const detail = detailResponse?.data || detailResponse || {}
    const mode = Number(detail?.status ?? -1) === 0 ? "edit" : "view"
    await openRequestDialog({ id: requestId, status: detail?.status }, mode)
  } catch (error) {
    console.error('自动打开物料采购失败:', error)
  }
  const nextQuery = { ...route.query }
  delete nextQuery.requestId
  delete nextQuery.autoOpen
  await router.replace({
    path: route.path,
    query: nextQuery
  })
}

async function nextStep() {
  if (currentStep.value === 0) {
    if (!selectedMoldId.value) {
      ElMessage.warning("请选择模具");
      return;
    }
    await loadBomData();
    await loadPartList();
    if (!partList.value.length) {
      ElMessage.warning("当前模具下没有可选零件");
      return;
    }
  }
  if (currentStep.value === 1 && !selectedPartKey.value) {
    ElMessage.warning("请选择零件");
    return;
  }
  if (currentStep.value === 2 && selectedBomList.value.length === 0) {
    ElMessage.warning("请选择需要采购的物料");
    return;
  }
  currentStep.value++;
}

function prevStep() {
  currentStep.value--;
}

async function createRequestDetails(requestId) {
  const detailRequests = selectedBomList.value.map(item => addPurchaseRequestDetail({
    requestId,
    bomId: getBomRowId(item),
    materialId: item.materialId,
    materialNo: item.materialNo,
    materialName: item.materialName || item.material_name,
    specification: item.specification,
    unit: item.unit,
    quantity: item.purchaseQuantity,
    materialCategory: item.materialCategory,
    procurementStrategy: item.procurementStrategy,
    supplierId: item.supplierId,
    supplierName: item.supplierName,
    moldId: selectedMoldId.value,
    moldNo: selectedMold.value?.moldNo,
    partId: item.partId,
    partName: item.partName
  }));
  await Promise.all(detailRequests);
}

async function submitForm() {
  if (isReadOnly.value) {
    return;
  }
  const valid = await proxy.$refs["requestRef"].validate().catch(() => false);
  if (!valid) {
    return;
  }
  const invalidQuantityRows = selectedBomList.value.filter(item => {
    const purchaseQuantity = toQuantity(item.purchaseQuantity);
    const pendingPurchaseQuantity = getPendingPurchaseQuantity(item);
    return purchaseQuantity <= 0 || purchaseQuantity > pendingPurchaseQuantity;
  });
  if (invalidQuantityRows.length > 0) {
    ElMessage.warning("采购数量必须大于 0，且不能超过可补采量");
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
  dialogMode.value = "edit";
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
  resetPartAndBomState();
  originalRequestDetailIds.value = [];
  proxy.resetForm("requestRef");
}

function handleDelete(row) {
  const requestIds = row?.id ?? ids.value;
  const normalizedIds = Array.isArray(requestIds) ? requestIds.filter(item => item !== undefined && item !== null) : [requestIds];
  if (!normalizedIds.length) {
    ElMessage.warning("请选择需要删除的物料采购");
    return;
  }
  const requestIdText = normalizedIds.join(",");
  ElMessageBox.confirm('是否确认删除物料采购编号为"' + requestIds + '"的数据项？', '提示', {
    type: 'warning'
  }).then(function() {
    return delPurchaseRequest(requestIdText);
  }).then(() => {
    getList();
    ElMessage.success("删除成功");
  }).catch(() => {});
}

async function handleApprove(row) {
  const requestId = row?.id || ids.value[0];
  if (!requestId) {
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的物料采购");
    return;
  }
  if (getRequestRowStatus(selectedRow) !== 0) {
    ElMessage.warning("只有待审批状态的物料采购才能审批");
    return;
  }
  try {
    await ElMessageBox.confirm('是否确认审批通过该物料采购？', '提示', {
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
    ElMessage.warning("请选择一条物料采购");
    return;
  }
  const selectedRow = findSelectedRequestRow(row, requestId);
  if (!selectedRow) {
    ElMessage.warning("未找到选中的物料采购");
    return;
  }
  const status = getRequestRowStatus(selectedRow);
  if (status !== 0 && status !== 1) {
    ElMessage.warning("只有待审批或已审批状态的物料采购才能取消");
    return;
  }
  try {
    await ElMessageBox.confirm('是否确认取消该物料采购？', '提示', {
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
    ElMessage.warning("请至少选择一条物料采购");
    return;
  }
  const invalidRow = selectedRows.find(item => ![1, 2].includes(getRequestRowStatus(item)));
  if (invalidRow) {
    ElMessage.warning("只有已审批或采购中的物料采购才能转采购订单");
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
.text-danger {
  color: #f56c6c;
  font-weight: bold;
}
.request-detail-tip {
  margin-top: 8px;
  color: #909399;
  font-size: 12px;
  line-height: 1.6;
}
.candidate-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.candidate-tip-inline {
  color: #909399;
  font-size: 12px;
}
</style>

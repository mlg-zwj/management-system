<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="变更单号" prop="changeNo">
        <el-input
          v-model="queryParams.changeNo"
          placeholder="请输入变更单号"
          clearable
          style="width: 200px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="变更归属" prop="changeCategory">
        <el-select v-model="queryParams.changeCategory" placeholder="请选择变更归属" clearable style="width: 160px">
          <el-option v-for="item in changeCategoryOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="变更类型" prop="changeType">
        <el-select v-model="queryParams.changeType" placeholder="请选择变更类型" clearable style="width: 180px">
          <el-option v-for="item in filterChangeTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 160px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Plus" @click="handleAdd" v-hasPermi="['system:deliveryChange:add']">新增变更</el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button type="danger" plain icon="Delete" :disabled="multiple" @click="handleDelete" v-hasPermi="['system:deliveryChange:remove']">删除</el-button>
      </el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="dataList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="变更单号" align="center" prop="changeNo" width="160" />
      <el-table-column label="变更归属" align="center" width="100">
        <template #default="scope">
          <el-tag type="info">{{ changeCategoryLabel(scope.row.changeCategory) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="变更类型" align="center" width="120">
        <template #default="scope">
          <el-tag :type="changeTypeTag(scope.row.changeType)">{{ changeTypeLabel(scope.row.changeType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="目标对象" align="center" min-width="220" :show-overflow-tooltip="true">
        <template #default="scope">
          {{ targetDisplay(scope.row) }}
        </template>
      </el-table-column>
      <el-table-column label="变更原因" align="center" prop="changeReason" min-width="220" :show-overflow-tooltip="true" />
      <el-table-column label="影响等级" align="center" width="100">
        <template #default="scope">
          <el-tag :type="impactLevelTag(scope.row.impactLevel)">{{ impactLevelLabel(scope.row.impactLevel) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="责任人" align="center" width="140">
        <template #default="scope">
          {{ scope.row.responsibleUserName || '-' }}
        </template>
      </el-table-column>
      <el-table-column label="评估状态" align="center" width="100">
        <template #default="scope">
          <el-tag :type="scope.row.evaluationStatus === 'completed' ? 'success' : 'warning'">
            {{ evaluationStatusLabel(scope.row.evaluationStatus) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" width="110">
        <template #default="scope">
          <el-tag :type="statusTag(scope.row.status)">{{ statusLabel(scope.row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="createdAt" width="170">
        <template #default="scope">
          {{ formatDateTime(scope.row.createdAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="200">
        <template #default="scope">
          <el-tooltip content="查看" placement="top">
            <el-button link type="primary" icon="View" @click.stop="handleView(scope.row)" v-hasPermi="['system:deliveryChange:query']" />
          </el-tooltip>
          <el-tooltip content="修改" placement="top">
            <el-button link type="primary" icon="Edit" @click.stop="handleEdit(scope.row)" v-hasPermi="['system:deliveryChange:edit']" />
          </el-tooltip>
          <el-tooltip content="审批" placement="top" v-if="canApprove(scope.row)">
            <el-button link type="primary" icon="Check" @click.stop="handleApprove(scope.row)" v-hasPermi="['system:deliveryChange:approve']" />
          </el-tooltip>
          <el-tooltip content="删除" placement="top" v-if="canDeleteRow(scope.row)">
            <el-button link type="primary" icon="Delete" @click.stop="handleDelete(scope.row)" v-hasPermi="['system:deliveryChange:remove']" />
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

    <el-dialog :title="title" v-model="open" width="980px" append-to-body>
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="120px">
        <el-divider content-position="left">基础信息</el-divider>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="变更归属" prop="changeCategory">
              <el-select v-model="form.changeCategory" placeholder="请选择变更归属" style="width: 100%" :disabled="coreFieldsReadonly">
                <el-option v-for="item in changeCategoryOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="变更类型" prop="changeType">
              <el-select v-model="form.changeType" placeholder="请选择变更类型" style="width: 100%" :disabled="coreFieldsReadonly">
                <el-option v-for="item in formChangeTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="变更日期" prop="changeDate">
              <el-date-picker
                v-model="form.changeDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择变更日期"
                style="width: 100%"
                :disabled="coreFieldsReadonly"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">目标对象</el-divider>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="对象类型" prop="targetType">
              <el-select v-model="form.targetType" placeholder="请选择对象类型" style="width: 100%" :disabled="coreFieldsReadonly" @change="handleTargetTypeChange">
                <el-option v-for="item in targetTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="16">
            <el-form-item label="目标对象" prop="targetId">
              <el-select
                v-model="form.targetId"
                placeholder="请选择目标对象"
                filterable
                clearable
                style="width: 100%"
                :disabled="coreFieldsReadonly"
                @change="handleTargetChange"
              >
                <el-option v-for="item in targetOptions" :key="item.id" :label="buildTargetLabel(item)" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="对象编号">
              <el-input v-model="form.targetNo" readonly />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="对象名称">
              <el-input v-model="form.targetName" readonly />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">来源与变更内容</el-divider>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="来源类型" prop="sourceType">
              <el-input v-model="form.sourceType" placeholder="请输入来源类型" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="来源单号" prop="sourceNo">
              <el-input v-model="form.sourceNo" placeholder="请输入来源单号" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20" v-if="isScheduleType(form.changeType)">
          <el-col :span="12">
            <el-form-item label="原交期" prop="originalDate">
              <el-date-picker
                v-model="form.originalDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择原交期"
                style="width: 100%"
                :disabled="coreFieldsReadonly"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新交期" prop="newDate">
              <el-date-picker
                v-model="form.newDate"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="请选择新交期"
                style="width: 100%"
                :disabled="coreFieldsReadonly"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20" v-if="isScheduleType(form.changeType)">
          <el-col :span="12">
            <el-form-item label="变更天数">
              <el-input :model-value="changeDaysText" readonly />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="变更金额" prop="changeAmount">
              <el-input-number v-model="form.changeAmount" :precision="2" :min="0" style="width: 100%" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20" v-else>
          <el-col :span="12">
            <el-form-item label="变更前内容" prop="beforeContent">
              <el-input v-model="form.beforeContent" type="textarea" :rows="3" placeholder="请输入变更前内容" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="变更后内容" prop="afterContent">
              <el-input v-model="form.afterContent" type="textarea" :rows="3" placeholder="请输入变更后内容" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20" v-if="form.changeType === 'amount'">
          <el-col :span="12">
            <el-form-item label="变更金额" prop="changeAmount">
              <el-input-number v-model="form.changeAmount" :precision="2" :min="0" style="width: 100%" :disabled="coreFieldsReadonly" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="变更原因" prop="changeReason">
          <el-input v-model="form.changeReason" type="textarea" :rows="3" placeholder="请输入变更原因" :disabled="coreFieldsReadonly" />
        </el-form-item>

        <el-divider content-position="left">影响评估与跟踪</el-divider>
        <el-form-item label="影响环节" prop="impactScope">
          <el-checkbox-group v-model="form.impactScope">
            <el-checkbox v-for="item in impactScopeOptions" :key="item.value" :label="item.value">{{ item.label }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="影响等级" prop="impactLevel">
              <el-select v-model="form.impactLevel" placeholder="请选择影响等级" clearable style="width: 100%">
                <el-option v-for="item in impactLevelOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="评估状态" prop="evaluationStatus">
              <el-select v-model="form.evaluationStatus" placeholder="请选择评估状态" style="width: 100%">
                <el-option v-for="item in evaluationStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8" v-if="form.id">
            <el-form-item label="单据状态" prop="status">
              <el-select v-model="form.status" placeholder="请选择单据状态" style="width: 100%">
                <el-option v-for="item in editStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="影响说明" prop="impactDesc">
          <el-input v-model="form.impactDesc" type="textarea" :rows="3" placeholder="请输入影响说明" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="责任部门" prop="responsibleDeptId">
              <el-select v-model="form.responsibleDeptId" placeholder="请选择责任部门" clearable filterable style="width: 100%">
                <el-option v-for="item in deptOptions" :key="item.id" :label="item.name" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="责任人" prop="responsibleUserName">
              <el-input v-model="form.responsibleUserName" placeholder="请输入责任人" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="同步状态" prop="syncStatus">
              <el-select v-model="form.syncStatus" placeholder="请选择同步状态" style="width: 100%">
                <el-option v-for="item in syncStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="审批变更" v-model="approveOpen" width="560px" append-to-body>
      <el-form ref="approveFormRef" :model="approveForm" :rules="approveRules" label-width="100px">
        <el-form-item label="变更单号">
          <span>{{ currentChange.changeNo }}</span>
        </el-form-item>
        <el-form-item label="目标对象">
          <span>{{ targetDisplay(currentChange) }}</span>
        </el-form-item>
        <el-form-item label="审批结果" prop="status">
          <el-radio-group v-model="approveForm.status">
            <el-radio value="approved">通过</el-radio>
            <el-radio value="rejected">拒绝</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审批备注" prop="approvalRemark">
          <el-input v-model="approveForm.approvalRemark" type="textarea" :rows="3" placeholder="请输入审批备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitApprove">确 定</el-button>
          <el-button @click="approveOpen = false">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog title="变更详情" v-model="viewOpen" width="860px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="变更单号">{{ currentChange.changeNo || '-' }}</el-descriptions-item>
        <el-descriptions-item label="变更归属">{{ changeCategoryLabel(currentChange.changeCategory) }}</el-descriptions-item>
        <el-descriptions-item label="变更类型">{{ changeTypeLabel(currentChange.changeType) }}</el-descriptions-item>
        <el-descriptions-item label="目标对象">{{ targetDisplay(currentChange) }}</el-descriptions-item>
        <el-descriptions-item label="变更原因" :span="2">{{ currentChange.changeReason || '-' }}</el-descriptions-item>
        <el-descriptions-item label="责任部门">{{ currentChange.responsibleDeptName || '-' }}</el-descriptions-item>
        <el-descriptions-item label="责任人">{{ currentChange.responsibleUserName || '-' }}</el-descriptions-item>
        <el-descriptions-item label="评估状态">{{ evaluationStatusLabel(currentChange.evaluationStatus) }}</el-descriptions-item>
        <el-descriptions-item label="单据状态">{{ statusLabel(currentChange.status) }}</el-descriptions-item>
        <el-descriptions-item label="影响环节" :span="2">{{ impactScopeText(currentChange.impactScope) }}</el-descriptions-item>
        <el-descriptions-item label="影响说明" :span="2">{{ currentChange.impactDesc || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ currentChange.remark || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup name="ChangeManagement">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  listDeliveryChange,
  getDeliveryChange,
  addDeliveryChange,
  updateDeliveryChange,
  delDeliveryChange,
  approveDeliveryChange,
} from "@/api/system/deliveryChange";
import { listContract } from "@/api/system/contract";
import { listProject } from "@/api/system/project";
import { listMold } from "@/api/system/mold";
import { listPart } from "@/api/system/part";
import { listDept } from "@/api/system/dept";

const route = useRoute();
const router = useRouter();

const queryRef = ref();
const formRef = ref();
const approveFormRef = ref();
const dataList = ref([]);
const contractOptions = ref([]);
const projectOptions = ref([]);
const moldOptions = ref([]);
const partOptions = ref([]);
const deptOptions = ref([]);
const referencesLoaded = ref(false);
const open = ref(false);
const approveOpen = ref(false);
const viewOpen = ref(false);
const loading = ref(false);
const showSearch = ref(true);
const ids = ref([]);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const currentChange = ref({});
const lastLaunchKey = ref("");

const changeCategoryOptions = [
  { label: "合同", value: "contract" },
  { label: "项目", value: "project" },
  { label: "模具", value: "mold" },
  { label: "零件", value: "part" },
];

const targetTypeOptions = changeCategoryOptions;

const baseChangeTypeOptions = [
  { label: "金额变更", value: "amount" },
  { label: "交期变更", value: "schedule" },
  { label: "设计变更", value: "design" },
  { label: "条款变更", value: "clause" },
  { label: "其他变更", value: "other" },
];

const legacyChangeTypeOptions = [
  { label: "交期延期", value: "delay" },
  { label: "交期提前", value: "advance" },
  { label: "客户要求", value: "customer_request" },
  { label: "内部原因", value: "internal" },
];

const filterChangeTypeOptions = [...baseChangeTypeOptions, ...legacyChangeTypeOptions];

const impactScopeOptions = [
  { label: "采购", value: "purchase" },
  { label: "BOM", value: "bom" },
  { label: "加工", value: "machining" },
  { label: "装配", value: "assembly" },
  { label: "交付", value: "delivery" },
  { label: "付款", value: "payment" },
];

const impactLevelOptions = [
  { label: "低", value: "low" },
  { label: "中", value: "medium" },
  { label: "高", value: "high" },
];

const evaluationStatusOptions = [
  { label: "待评估", value: "pending" },
  { label: "已评估", value: "completed" },
];

const syncStatusOptions = [
  { label: "待同步", value: "pending" },
  { label: "手工处理", value: "manual" },
  { label: "已完成", value: "done" },
];

const statusOptions = [
  { label: "草稿", value: "draft" },
  { label: "待审批", value: "pending" },
  { label: "已通过", value: "approved" },
  { label: "已拒绝", value: "rejected" },
  { label: "处理中", value: "processing" },
  { label: "已关闭", value: "closed" },
  { label: "已取消", value: "cancelled" },
];

const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  changeNo: undefined,
  changeCategory: undefined,
  changeType: undefined,
  contractId: undefined,
  projectId: undefined,
  moldId: undefined,
  status: undefined,
});

function newForm() {
  return {
    id: undefined,
    changeNo: undefined,
    changeCategory: undefined,
    changeType: undefined,
    targetType: undefined,
    targetId: undefined,
    targetNo: undefined,
    targetName: undefined,
    sourceType: undefined,
    sourceId: undefined,
    sourceNo: undefined,
    impactScope: [],
    impactLevel: undefined,
    impactDesc: undefined,
    evaluationStatus: "pending",
    beforeContent: undefined,
    afterContent: undefined,
    changeReason: undefined,
    changeAmount: undefined,
    changeDate: undefined,
    responsibleDeptId: undefined,
    responsibleDeptName: undefined,
    responsibleUserId: undefined,
    responsibleUserName: undefined,
    syncStatus: "pending",
    status: "draft",
    remark: undefined,
    originalDate: undefined,
    newDate: undefined,
    changeDays: undefined,
    approvalRemark: undefined,
    createdAt: undefined,
  };
}

const form = ref(newForm());

const approveForm = ref({
  id: undefined,
  status: "approved",
  approvalRemark: undefined,
});

const approveRules = {
  status: [{ required: true, message: "请选择审批结果", trigger: "change" }],
};

const formChangeTypeOptions = computed(() => {
  const currentValue = form.value.changeType;
  const currentLegacy = legacyChangeTypeOptions.find((item) => item.value === currentValue);
  return currentLegacy ? [...baseChangeTypeOptions, currentLegacy] : baseChangeTypeOptions;
});

const targetOptions = computed(() => {
  if (form.value.targetType === "contract") return contractOptions.value;
  if (form.value.targetType === "project") return projectOptions.value;
  if (form.value.targetType === "mold") return moldOptions.value;
  if (form.value.targetType === "part") return partOptions.value;
  return [];
});

const formRules = computed(() => {
  const rules = {
    changeCategory: [{ required: true, message: "请选择变更归属", trigger: "change" }],
    changeType: [{ required: true, message: "请选择变更类型", trigger: "change" }],
    targetType: [{ required: true, message: "请选择对象类型", trigger: "change" }],
    targetId: [{ required: true, message: "请选择目标对象", trigger: "change" }],
    changeReason: [{ required: true, message: "请输入变更原因", trigger: "blur" }],
    changeAmount: [],
    originalDate: [],
    newDate: [],
  };
  if (form.value.changeType === "amount") {
    rules.changeAmount.push({ required: true, message: "请输入变更金额", trigger: "blur" });
  }
  if (isScheduleType(form.value.changeType)) {
    rules.originalDate.push({ required: true, message: "请选择原交期", trigger: "change" });
    rules.newDate.push({ required: true, message: "请选择新交期", trigger: "change" });
  }
  return rules;
});

const editStatusOptions = computed(() => {
  const map = {
    draft: ["draft", "processing", "closed", "cancelled"],
    pending: ["pending", "cancelled"],
    approved: ["approved", "processing", "closed", "cancelled"],
    rejected: ["rejected", "cancelled"],
    processing: ["processing", "closed", "cancelled"],
    closed: ["closed"],
    cancelled: ["cancelled"],
  };
  const allowed = map[form.value.status] || statusOptions.map((item) => item.value);
  return statusOptions.filter((item) => allowed.includes(item.value));
});

const coreFieldsReadonly = computed(() => Boolean(form.value.id) && ["approved", "closed"].includes(form.value.status));

const changeDaysText = computed(() => {
  if (form.value.changeDays === undefined || form.value.changeDays === null) {
    return "-";
  }
  return `${form.value.changeDays > 0 ? "+" : ""}${form.value.changeDays}天`;
});

function num(value) {
  if (value === undefined || value === null || value === "") return undefined;
  const parsed = Number(value);
  return Number.isNaN(parsed) ? undefined : parsed;
}

function splitCsv(value) {
  if (Array.isArray(value)) return value.filter(Boolean);
  if (!value) return [];
  return String(value)
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function dateOnly(value) {
  if (!value) return undefined;
  return String(value).slice(0, 10);
}

function formatDate(value) {
  return dateOnly(value) || "";
}

function formatDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value).replace("T", " ").slice(0, 19);
  }
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")} ${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}:${String(date.getSeconds()).padStart(2, "0")}`;
}

function changeCategoryLabel(value) {
  return changeCategoryOptions.find((item) => item.value === value)?.label || "-";
}

function changeTypeLabel(value) {
  return (
    {
      amount: "金额变更",
      schedule: "交期变更",
      design: "设计变更",
      clause: "条款变更",
      other: "其他变更",
      delay: "交期延期",
      advance: "交期提前",
      customer_request: "客户要求",
      internal: "内部原因",
    }[value] || value || "-"
  );
}

function changeTypeTag(value) {
  return (
    {
      amount: "success",
      schedule: "warning",
      design: "danger",
      clause: "info",
      other: "",
      delay: "warning",
      advance: "success",
      customer_request: "info",
      internal: "danger",
    }[value] || "info"
  );
}

function impactLevelLabel(value) {
  return impactLevelOptions.find((item) => item.value === value)?.label || "-";
}

function impactLevelTag(value) {
  return ({ low: "info", medium: "warning", high: "danger" })[value] || "info";
}

function evaluationStatusLabel(value) {
  return evaluationStatusOptions.find((item) => item.value === value)?.label || "-";
}

function syncStatusLabel(value) {
  return syncStatusOptions.find((item) => item.value === value)?.label || "-";
}

function statusLabel(value) {
  return statusOptions.find((item) => item.value === value)?.label || "-";
}

function statusTag(value) {
  return (
    {
      draft: "info",
      pending: "warning",
      approved: "success",
      rejected: "danger",
      processing: "primary",
      closed: "success",
      cancelled: "info",
    }[value] || "info"
  );
}

function impactScopeText(value) {
  const list = splitCsv(value);
  if (!list.length) return "-";
  return list.map((item) => impactScopeOptions.find((scope) => scope.value === item)?.label || item).join("、");
}

function isScheduleType(changeType) {
  return ["schedule", "delay", "advance", "customer_request", "internal"].includes(changeType);
}

function requiresApproval(changeType) {
  return isScheduleType(changeType);
}

function inferTarget(source = {}) {
  const contractId = num(source.contractId ?? source.contract_id);
  const projectId = num(source.projectId ?? source.project_id);
  const moldId = num(source.moldId ?? source.mold_id);

  if (moldId) {
    return {
      type: "mold",
      id: moldId,
      no: source.moldNo ?? source.mold_no,
      name: source.moldName ?? source.mold_name,
      category: "mold",
    };
  }
  if (projectId) {
    return {
      type: "project",
      id: projectId,
      no: source.projectNo ?? source.project_no,
      name: source.projectName ?? source.project_name,
      category: "project",
    };
  }
  if (contractId) {
    const contractNo = source.contractNo ?? source.contract_no;
    return {
      type: "contract",
      id: contractId,
      no: contractNo,
      name: source.contractName ?? source.contract_name ?? contractNo,
      category: "contract",
    };
  }
  return { type: undefined, id: undefined, no: undefined, name: undefined, category: undefined };
}

function normalizeRow(source = {}) {
  const inferredTarget = inferTarget(source);
  const changeType = source.changeType ?? source.change_type;
  return {
    ...newForm(),
    id: num(source.id),
    changeNo: source.changeNo ?? source.change_no,
    changeCategory: source.changeCategory ?? source.change_category ?? inferredTarget.category,
    changeType,
    targetType: source.targetType ?? source.target_type ?? inferredTarget.type,
    targetId: num(source.targetId ?? source.target_id ?? inferredTarget.id),
    targetNo: source.targetNo ?? source.target_no ?? inferredTarget.no,
    targetName: source.targetName ?? source.target_name ?? inferredTarget.name,
    sourceType: source.sourceType ?? source.source_type,
    sourceId: num(source.sourceId ?? source.source_id),
    sourceNo: source.sourceNo ?? source.source_no,
    impactScope: splitCsv(source.impactScope ?? source.impact_scope),
    impactLevel: source.impactLevel ?? source.impact_level,
    impactDesc: source.impactDesc ?? source.impact_desc ?? source.impactAssessment ?? source.impact_assessment,
    evaluationStatus: source.evaluationStatus ?? source.evaluation_status ?? "pending",
    beforeContent: source.beforeContent ?? source.before_content,
    afterContent: source.afterContent ?? source.after_content,
    changeReason: source.changeReason ?? source.change_reason ?? source.reason,
    changeAmount: source.changeAmount ?? source.change_amount,
    changeDate: dateOnly(source.changeDate ?? source.change_date),
    responsibleDeptId: num(source.responsibleDeptId ?? source.responsible_dept_id),
    responsibleDeptName: source.responsibleDeptName ?? source.responsible_dept_name,
    responsibleUserId: num(source.responsibleUserId ?? source.responsible_user_id),
    responsibleUserName: source.responsibleUserName ?? source.responsible_user_name,
    syncStatus: source.syncStatus ?? source.sync_status ?? "pending",
    status: source.status ?? (requiresApproval(changeType) ? "pending" : "draft"),
    remark: source.remark,
    originalDate: dateOnly(source.originalDate ?? source.original_date),
    newDate: dateOnly(source.newDate ?? source.new_date),
    changeDays: num(source.changeDays ?? source.change_days),
    approvalRemark: source.approvalRemark ?? source.approval_remark,
    createdAt: source.createdAt ?? source.created_at,
  };
}

function normalizePageList(response) {
  if (Array.isArray(response?.rows)) return response.rows;
  if (Array.isArray(response?.data)) return response.data;
  if (Array.isArray(response)) return response;
  return [];
}

function flattenDeptTree(list = []) {
  const result = [];
  list.forEach((item) => {
    if (!item) return;
    result.push(item);
    if (Array.isArray(item.children) && item.children.length) {
      result.push(...flattenDeptTree(item.children));
    }
  });
  return result;
}

function normalizeReferenceOptions(list, type) {
  return normalizePageList(list)
    .map((item) => {
      if (type === "contract") {
        return { id: num(item.id), no: item.contractNo ?? item.contract_no, name: item.contractName ?? item.contract_name };
      }
      if (type === "project") {
        return { id: num(item.id), no: item.projectNo ?? item.project_no, name: item.projectName ?? item.project_name };
      }
      if (type === "mold") {
        return { id: num(item.id), no: item.moldNo ?? item.mold_no, name: item.moldName ?? item.mold_name };
      }
      if (type === "part") {
        return { id: num(item.id), no: item.partNo ?? item.part_no, name: item.partName ?? item.part_name };
      }
      return item;
    })
    .filter((item) => item.id);
}

function buildTargetLabel(item) {
  return [item.no, item.name].filter(Boolean).join(" - ") || `ID:${item.id}`;
}

function targetDisplay(row) {
  return [row.targetNo, row.targetName].filter(Boolean).join(" - ") || "-";
}

async function loadReferenceData() {
  if (referencesLoaded.value) return;
  const [contractRes, projectRes, moldRes, partRes, deptRes] = await Promise.all([
    listContract({ pageNum: 1, pageSize: 1000 }).catch(() => ({})),
    listProject({ pageNum: 1, pageSize: 1000 }).catch(() => ({})),
    listMold({ pageNum: 1, pageSize: 1000 }).catch(() => ({})),
    listPart({ pageNum: 1, pageSize: 1000 }).catch(() => ({})),
    listDept().catch(() => ({})),
  ]);

  contractOptions.value = normalizeReferenceOptions(contractRes, "contract");
  projectOptions.value = normalizeReferenceOptions(projectRes, "project");
  moldOptions.value = normalizeReferenceOptions(moldRes, "mold");
  partOptions.value = normalizeReferenceOptions(partRes, "part");

  const deptList = flattenDeptTree(normalizePageList(deptRes));
  deptOptions.value = deptList
    .map((item) => ({
      id: num(item.deptId ?? item.dept_id ?? item.id),
      name: item.deptName ?? item.dept_name,
    }))
    .filter((item) => item.id);

  referencesLoaded.value = true;
}

async function getList() {
  loading.value = true;
  try {
    const res = await listDeliveryChange(queryParams.value);
    dataList.value = (res?.rows ?? []).map((item) => normalizeRow(item));
    total.value = res?.total ?? 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  queryRef.value?.resetFields();
  applyRouteQuery(false);
  handleQuery();
}

function applyRouteQuery(resetPage = true) {
  queryParams.value.contractId = route.query.contractId ? num(route.query.contractId) : undefined;
  queryParams.value.projectId = route.query.projectId ? num(route.query.projectId) : undefined;
  queryParams.value.moldId = route.query.moldId ? num(route.query.moldId) : undefined;
  if (route.query.changeType) {
    queryParams.value.changeType = String(route.query.changeType);
  }
  if (route.query.status) {
    queryParams.value.status = String(route.query.status);
  }
  if (resetPage) {
    queryParams.value.pageNum = 1;
  }
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.id);
  multiple.value = selection.length === 0;
}

function resetForm() {
  formRef.value?.resetFields();
  form.value = newForm();
}

async function handleAdd() {
  await loadReferenceData();
  resetForm();
  title.value = "新增变更";
  open.value = true;
}

async function handleEdit(row) {
  await loadReferenceData();
  const res = await getDeliveryChange(row.id);
  form.value = normalizeRow(res?.data || row);
  title.value = "修改变更";
  open.value = true;
}

async function handleView(row) {
  const res = await getDeliveryChange(row.id);
  currentChange.value = normalizeRow(res?.data || row);
  viewOpen.value = true;
}

async function handleApprove(row) {
  const res = await getDeliveryChange(row.id);
  currentChange.value = normalizeRow(res?.data || row);
  approveForm.value = {
    id: row.id,
    status: "approved",
    approvalRemark: undefined,
  };
  approveOpen.value = true;
}

function buildPayload() {
  const payload = {
    ...form.value,
    changeCategory: form.value.changeCategory || form.value.targetType,
    impactScope: splitCsv(form.value.impactScope).join(","),
  };

  const selectedTarget = targetOptions.value.find((item) => item.id === form.value.targetId);
  if (selectedTarget) {
    payload.targetNo = selectedTarget.no;
    payload.targetName = selectedTarget.name;
  }

  const selectedDept = deptOptions.value.find((item) => item.id === form.value.responsibleDeptId);
  if (selectedDept) {
    payload.responsibleDeptName = selectedDept.name;
  }

  if (isScheduleType(payload.changeType)) {
    payload.beforeContent = payload.beforeContent || payload.originalDate;
    payload.afterContent = payload.afterContent || payload.newDate;
    if (!payload.changeDate) {
      payload.changeDate = payload.newDate;
    }
  } else {
    payload.originalDate = undefined;
    payload.newDate = undefined;
    payload.changeDays = undefined;
  }

  if (!payload.id) {
    payload.status = requiresApproval(payload.changeType) ? "pending" : "draft";
  }

  return payload;
}

function submitForm() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return;
    const payload = buildPayload();
    if (payload.id) {
      await updateDeliveryChange(payload);
      ElMessage.success("修改成功");
    } else {
      await addDeliveryChange(payload);
      ElMessage.success("新增成功");
    }
    open.value = false;
    getList();
  });
}

async function submitApprove() {
  approveFormRef.value?.validate(async (valid) => {
    if (!valid) return;
    await approveDeliveryChange(approveForm.value);
    ElMessage.success("审批成功");
    approveOpen.value = false;
    getList();
  });
}

function canApprove(row) {
  return row.status === "pending";
}

function canDeleteRow(row) {
  return ["draft", "pending", "rejected", "cancelled"].includes(row.status);
}

function handleDelete(row) {
  const value = row?.id ?? ids.value.join(",");
  const label = row?.changeNo || ids.value.join("、") || value;
  if (!value) {
    ElMessage.warning("请选择需要删除的数据");
    return;
  }
  ElMessageBox.confirm(`是否确认删除变更单号为"${label}"的数据项？`, "提示", {
    type: "warning",
  })
    .then(() => delDeliveryChange(value))
    .then(() => {
      ElMessage.success("删除成功");
      getList();
    })
    .catch(() => {});
}

function cancel() {
  open.value = false;
  resetForm();
}

function handleTargetTypeChange() {
  form.value.targetId = undefined;
  form.value.targetNo = undefined;
  form.value.targetName = undefined;
  if (!form.value.changeCategory) {
    form.value.changeCategory = form.value.targetType;
  }
}

function handleTargetChange() {
  const selected = targetOptions.value.find((item) => item.id === form.value.targetId);
  if (!selected) {
    form.value.targetNo = undefined;
    form.value.targetName = undefined;
    return;
  }
  form.value.targetNo = selected.no;
  form.value.targetName = selected.name;
  if (!form.value.changeCategory) {
    form.value.changeCategory = form.value.targetType;
  }
}

async function openLaunchFromRoute() {
  const launchKey = route.fullPath;
  if (lastLaunchKey.value === launchKey || route.query.launch !== "1") {
    return;
  }

  await loadReferenceData();
  resetForm();
  form.value.changeCategory = route.query.changeCategory || route.query.targetType || undefined;
  form.value.targetType = route.query.targetType || undefined;
  form.value.targetId = num(route.query.targetId);
  form.value.targetNo = route.query.targetNo || undefined;
  form.value.targetName = route.query.targetName || undefined;
  if (form.value.targetType && form.value.targetId) {
    handleTargetChange();
  }
  title.value = "发起变更";
  open.value = true;
  lastLaunchKey.value = launchKey;
}

async function applyPhase4WorkbenchFocus() {
  const focus = String(route.query.focus || "").trim();
  if (focus !== "delivery-change" || !route.query.changeNo) {
    return;
  }
  queryParams.value.changeNo = String(route.query.changeNo);
  queryParams.value.pageNum = 1;
  await getList();
  const nextQuery = { ...route.query };
  delete nextQuery.focus;
  delete nextQuery.changeNo;
  await router.replace({
    path: route.path,
    query: nextQuery,
  });
}

watch(
  () => [form.value.originalDate, form.value.newDate],
  ([originalDate, newDate]) => {
    if (!originalDate || !newDate) {
      form.value.changeDays = undefined;
      return;
    }
    const original = new Date(originalDate);
    const next = new Date(newDate);
    form.value.changeDays = Math.round((next.getTime() - original.getTime()) / (24 * 60 * 60 * 1000));
  }
);

watch(
  () => form.value.changeType,
  (value) => {
    if (!isScheduleType(value)) {
      form.value.originalDate = undefined;
      form.value.newDate = undefined;
      form.value.changeDays = undefined;
    }
    formRef.value?.clearValidate?.();
  }
);

watch(
  () => form.value.responsibleDeptId,
  (value) => {
    const selected = deptOptions.value.find((item) => item.id === value);
    form.value.responsibleDeptName = selected?.name;
  }
);

watch(
  () => route.fullPath,
  async () => {
    await applyPhase4WorkbenchFocus();
    applyRouteQuery();
    getList();
    openLaunchFromRoute();
  }
);

onMounted(async () => {
  applyRouteQuery();
  await Promise.all([loadReferenceData(), getList()]);
  await applyPhase4WorkbenchFocus();
  openLaunchFromRoute();
});
</script>

<style scoped>
.dialog-footer {
  text-align: right;
}
</style>

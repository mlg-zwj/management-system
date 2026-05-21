<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="价格类型" prop="priceType">
        <el-select v-model="queryParams.priceType" clearable placeholder="请选择" style="width: 120px">
          <el-option label="钢料" value="steel" />
          <el-option label="五金" value="hardware" />
        </el-select>
      </el-form-item>
      <el-form-item label="动作" prop="actionType">
        <el-select v-model="queryParams.actionType" clearable placeholder="请选择" style="width: 120px">
          <el-option label="新增" value="create" />
          <el-option label="修改" value="update" />
          <el-option label="停用" value="disable" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" clearable placeholder="请选择" style="width: 120px">
          <el-option label="待审批" value="pending" />
          <el-option label="已通过" value="approved" />
          <el-option label="已驳回" value="rejected" />
        </el-select>
      </el-form-item>
      <el-form-item label="物料" prop="materialName">
        <el-input v-model="queryParams.materialName" clearable placeholder="请输入物料" style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" class="mb8" />

    <el-table v-loading="loading" :data="rows">
      <el-table-column label="价格类型" prop="priceType" width="100"><template #default="{ row }">{{ typeLabel(row.priceType) }}</template></el-table-column>
      <el-table-column label="动作" prop="actionType" width="100"><template #default="{ row }">{{ actionLabel(row.actionType) }}</template></el-table-column>
      <el-table-column label="物料" prop="materialName" min-width="170" show-overflow-tooltip />
      <el-table-column label="供应商" prop="supplierName" min-width="180" show-overflow-tooltip />
      <el-table-column label="原价格" prop="beforePrice" width="120" align="right"><template #default="{ row }">{{ money(row.beforePrice) }}</template></el-table-column>
      <el-table-column label="新价格" prop="afterPrice" width="120" align="right"><template #default="{ row }">{{ money(row.afterPrice) }}</template></el-table-column>
      <el-table-column label="状态" prop="status" width="110"><template #default="{ row }"><el-tag :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag></template></el-table-column>
      <el-table-column label="申请时间" prop="appliedAt" width="170" />
      <el-table-column label="操作" fixed="right" width="160" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="Check" :disabled="row.status !== 'pending'" @click="openAction(row, 'approve')" v-hasPermi="['purchase:priceApproval:approve']" />
          <el-button link type="danger" icon="Close" :disabled="row.status !== 'pending'" @click="openAction(row, 'reject')" v-hasPermi="['purchase:priceApproval:reject']" />
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="actionTitle" v-model="actionOpen" width="520px" append-to-body>
      <el-form :model="actionForm" label-width="90px">
        <el-form-item label="审批意见">
          <el-input v-model="actionForm.approvalComment" type="textarea" :rows="4" placeholder="请输入审批意见" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="submitting" @click="submitAction">确定</el-button>
        <el-button @click="actionOpen = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchasePriceApproval">
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { approvePriceApproval, listPriceApproval, rejectPriceApproval } from "@/api/purchase/priceApproval";

const queryRef = ref();
const loading = ref(false);
const showSearch = ref(true);
const rows = ref([]);
const total = ref(0);
const actionOpen = ref(false);
const actionMode = ref("approve");
const activeRow = ref(null);
const submitting = ref(false);
const actionForm = ref({ approvalComment: "" });
const queryParams = ref(newQuery());
const actionTitle = computed(() => actionMode.value === "approve" ? "通过价格审批" : "驳回价格审批");

function newQuery() {
  return { pageNum: 1, pageSize: 10, priceType: undefined, actionType: undefined, materialName: undefined, status: undefined };
}

function typeLabel(value) { return { steel: "钢料", hardware: "五金" }[value] || value || "-"; }
function actionLabel(value) { return { create: "新增", update: "修改", disable: "停用" }[value] || value || "-"; }
function statusLabel(value) { return { pending: "待审批", approved: "已通过", rejected: "已驳回" }[value] || value || "-"; }
function statusType(value) { return { pending: "warning", approved: "success", rejected: "danger" }[value] || "info"; }
function money(value) { return value === undefined || value === null || value === "" ? "-" : Number(value).toFixed(4); }

async function getList() {
  loading.value = true;
  try {
    const res = await listPriceApproval(queryParams.value);
    rows.value = res?.rows || [];
    total.value = res?.total || 0;
  } finally {
    loading.value = false;
  }
}

function handleQuery() { queryParams.value.pageNum = 1; getList(); }
function resetQuery() { queryRef.value?.resetFields(); queryParams.value = newQuery(); handleQuery(); }

function openAction(row, mode) {
  activeRow.value = row;
  actionMode.value = mode;
  actionForm.value = { approvalComment: "" };
  actionOpen.value = true;
}

async function submitAction() {
  if (!activeRow.value) return;
  submitting.value = true;
  try {
    const fn = actionMode.value === "approve" ? approvePriceApproval : rejectPriceApproval;
    await fn(activeRow.value.id, actionForm.value);
    ElMessage.success(actionMode.value === "approve" ? "审批已通过" : "审批已驳回");
    actionOpen.value = false;
    getList();
  } finally {
    submitting.value = false;
  }
}

onMounted(getList);
</script>

<template>
  <div class="app-container">
    <section class="page-header-card">
      <div>
        <div class="page-header-card__eyebrow">异常处理</div>
        <h1 class="page-header-card__title">异常处理</h1>
        <p class="page-header-card__desc">
          这里统一处理发货退回、到货缺失、到货破损等异常记录，保持异常与发货执行闭环一致。
        </p>
      </div>
    </section>

    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="采购单号" prop="purchaseOrderNo">
        <el-input v-model="queryParams.purchaseOrderNo" placeholder="请输入采购单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable filterable style="width: 220px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="异常类型" prop="exceptionType">
        <el-select v-model="queryParams.exceptionType" placeholder="请选择" clearable style="width: 180px">
          <el-option v-for="item in exceptionTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="处理状态" prop="processStatus">
        <el-select v-model="queryParams.processStatus" placeholder="请选择" clearable style="width: 180px">
          <el-option label="已登记" value="created" />
          <el-option label="处理中" value="processing" />
          <el-option label="已关闭" value="closed" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="exceptionList">
      <el-table-column label="发货单号" align="center" prop="deliveryNo" width="170" show-overflow-tooltip />
      <el-table-column label="采购单号" align="center" prop="purchaseOrderNo" width="170" show-overflow-tooltip />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="160" show-overflow-tooltip />
      <el-table-column label="物料" align="center" prop="materialName" min-width="160" show-overflow-tooltip />
      <el-table-column label="退回数量" align="center" prop="exceptionQty" width="100" />
      <el-table-column label="异常类型" align="center" prop="exceptionType" width="140">
        <template #default="scope">{{ getExceptionTypeLabel(scope.row.exceptionType) }}</template>
      </el-table-column>
      <el-table-column label="处理状态" align="center" prop="processStatus" width="110">
        <template #default="scope">
          <el-tag :type="getProcessStatusTag(scope.row.processStatus)">{{ getProcessStatusLabel(scope.row.processStatus) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="处理说明" align="center" prop="processRemark" min-width="200" show-overflow-tooltip />
      <el-table-column label="物流单号" align="center" prop="logisticsNo" width="150" show-overflow-tooltip />
      <el-table-column label="记录时间" align="center" prop="createdAt" width="170">
        <template #default="scope">{{ parseTime(scope.row.createdAt, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="180" fixed="right">
        <template #default="scope">
          <el-button
            v-if="scope.row.processStatus !== 'closed'"
            link
            type="primary"
            @click="openActionDialog(scope.row, scope.row.processStatus === 'processing' ? 'closed' : 'processing')"
            v-hasPermi="['purchase:supplierDeliveryException:handle']"
          >
            {{ scope.row.processStatus === 'processing' ? '关闭' : '处理' }}
          </el-button>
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

    <el-dialog v-model="actionOpen" :title="actionMode === 'closed' ? '关闭异常记录' : '处理异常记录'" width="520px" append-to-body>
      <el-form :model="actionForm" label-width="100px">
        <el-form-item label="处理状态">
          <el-tag :type="getProcessStatusTag(actionMode)">{{ getProcessStatusLabel(actionMode) }}</el-tag>
        </el-form-item>
        <el-form-item label="处理说明">
          <el-input v-model="actionForm.processRemark" type="textarea" :rows="4" placeholder="请输入处理说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitAction">确定</el-button>
        <el-button @click="actionOpen = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseSupplierDeliveryException">
import { getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { useRoute } from "vue-router";
import { listPartner } from "@/api/system/partner";
import {
  actionPurchaseSupplierDeliveryException,
  listPurchaseSupplierDeliveryException,
} from "@/api/purchase/supplierDelivery";

const { proxy } = getCurrentInstance();
const route = useRoute();
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const exceptionList = ref([]);
const partnerOptions = ref([]);
const actionOpen = ref(false);
const actionMode = ref("processing");
const currentRow = ref(undefined);
const actionForm = ref({ processRemark: undefined });
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  deliveryNo: undefined,
  purchaseOrderNo: undefined,
  partnerId: undefined,
  exceptionType: undefined,
  processStatus: undefined,
});

const exceptionTypeOptions = [
  { label: "数量不符", value: "quantity_mismatch" },
  { label: "包装破损", value: "package_damage" },
  { label: "材质问题", value: "material_issue" },
  { label: "质检不合格", value: "quality_ng" },
  { label: "其他", value: "other" },
];

function getExceptionTypeLabel(value) {
  return exceptionTypeOptions.find(item => item.value === value)?.label || value || "-";
}

function getProcessStatusLabel(value) {
  if (value === "processing") return "处理中";
  if (value === "closed") return "已关闭";
  return "已登记";
}

function getProcessStatusTag(value) {
  if (value === "processing") return "warning";
  if (value === "closed") return "success";
  return "info";
}

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseSupplierDeliveryException(queryParams.value);
    exceptionList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 2 });
  partnerOptions.value = response.rows || [];
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function openActionDialog(row, mode) {
  currentRow.value = row;
  actionMode.value = mode;
  actionForm.value = { processRemark: row.processRemark };
  actionOpen.value = true;
}

function applyWorkbenchFocus() {
  const focus = String(route.query.focus || "").trim();
  if (focus !== "exception") {
    return;
  }
  if (route.query.purchaseOrderNo && !queryParams.value.purchaseOrderNo) {
    queryParams.value.purchaseOrderNo = String(route.query.purchaseOrderNo);
  }
  ElMessage.info("当前从采购工作台进入，请优先处理异常记录并回到发货执行闭环。");
}

async function submitAction() {
  if (!currentRow.value) return;
  await ElMessageBox.confirm(`是否将异常记录更新为“${getProcessStatusLabel(actionMode.value)}”？`, "提示", { type: "warning" });
  await actionPurchaseSupplierDeliveryException(currentRow.value.id, {
    processStatus: actionMode.value,
    processRemark: actionForm.value.processRemark,
  });
  ElMessage.success("处理成功");
  actionOpen.value = false;
  getList();
}

onMounted(async () => {
  await getPartnerOptions();
  applyWorkbenchFocus();
  getList();
});
</script>

<style scoped>
.page-header-card {
  margin-bottom: 16px;
  padding: 20px 24px;
  border: 1px solid #e4e8f1;
  border-radius: 18px;
  background: #fff;
}

.page-header-card__eyebrow {
  font-size: 12px;
  letter-spacing: 0.12em;
  color: #6b7280;
  text-transform: uppercase;
}

.page-header-card__title {
  margin: 10px 0 12px;
  font-size: 28px;
  line-height: 1.1;
  color: #111827;
}

.page-header-card__desc {
  margin: 0;
  max-width: 860px;
  color: #4b5563;
  line-height: 1.7;
}
</style>

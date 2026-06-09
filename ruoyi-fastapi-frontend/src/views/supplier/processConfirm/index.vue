<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="来源单号" prop="sourceNo">
        <el-input v-model="queryParams.sourceNo" placeholder="请输入来源单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="操作类型" prop="operationType">
        <el-select v-model="queryParams.operationType" placeholder="请选择" clearable style="width: 160px">
          <el-option label="撤单" value="cancel" />
          <el-option label="退单" value="return" />
          <el-option label="换供应商" value="change_supplier" />
        </el-select>
      </el-form-item>
      <el-form-item label="确认状态" prop="confirmStatus">
        <el-select v-model="queryParams.confirmStatus" placeholder="请选择" clearable style="width: 160px">
          <el-option label="待确认" value="pending" />
          <el-option label="已确认" value="confirmed" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="confirmList">
      <el-table-column label="确认单号" align="center" prop="confirmNo" width="170" />
      <el-table-column label="来源单号" align="center" prop="sourceNo" width="170" show-overflow-tooltip />
      <el-table-column label="来源类型" align="center" width="110">
        <template #default="scope">{{ sourceTypeLabel(scope.row.sourceType) }}</template>
      </el-table-column>
      <el-table-column label="操作类型" align="center" width="120">
        <template #default="scope">
          <el-tag>{{ operationTypeLabel(scope.row.operationType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发起原因" align="left" prop="requestReason" min-width="220" show-overflow-tooltip />
      <el-table-column label="发起时间" align="center" prop="requestTime" width="170">
        <template #default="scope">{{ parseTime(scope.row.requestTime, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
      <el-table-column label="确认状态" align="center" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.confirmStatus === 'confirmed'" type="success">已确认</el-tag>
          <el-tag v-else type="warning">待确认</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="加工结果" align="center" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.processedResult === 'not_processed'" type="success">未加工</el-tag>
          <el-tag v-else-if="scope.row.processedResult === 'processed'" type="danger">已加工</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="供应商备注" align="left" prop="supplierRemark" min-width="180" show-overflow-tooltip />
      <el-table-column label="操作" align="center" width="160" fixed="right">
        <template #default="scope">
          <el-button
            v-if="scope.row.confirmStatus === 'pending'"
            link
            type="primary"
            icon="Edit"
            @click="openConfirm(scope.row)"
            v-hasPermi="['supplier:processConfirm:confirm']"
          >
            确认
          </el-button>
          <el-button v-else link type="primary" icon="View" @click="openDetail(scope.row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog :title="confirmDialogTitle" v-model="confirmOpen" width="620px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="确认单号">{{ activeRow.confirmNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="来源单号">{{ activeRow.sourceNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="来源类型">{{ sourceTypeLabel(activeRow.sourceType) }}</el-descriptions-item>
        <el-descriptions-item label="操作类型">{{ operationTypeLabel(activeRow.operationType) }}</el-descriptions-item>
        <el-descriptions-item label="发起原因" :span="2">{{ activeRow.requestReason || "-" }}</el-descriptions-item>
      </el-descriptions>
      <el-form ref="confirmRef" :model="confirmForm" :rules="rules" label-width="90px" style="margin-top: 16px">
        <el-form-item label="加工结果" prop="processedResult">
          <el-radio-group v-model="confirmForm.processedResult" :disabled="activeRow.confirmStatus === 'confirmed'">
            <el-radio-button label="not_processed">未加工</el-radio-button>
            <el-radio-button label="processed">已加工</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="confirmForm.supplierRemark" type="textarea" :rows="3" maxlength="500" show-word-limit :disabled="activeRow.confirmStatus === 'confirmed'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button v-if="activeRow.confirmStatus !== 'confirmed'" type="primary" :loading="submitLoading" @click="submitConfirm">提交</el-button>
        <el-button @click="confirmOpen = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="SupplierProcessConfirm">
import { computed, getCurrentInstance, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { confirmSupplierProcess, listSupplierOwnProcessConfirm } from "@/api/supplierProcessConfirm";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const submitLoading = ref(false);
const showSearch = ref(true);
const confirmOpen = ref(false);
const total = ref(0);
const confirmList = ref([]);
const activeRow = ref({});
const confirmForm = ref({ processedResult: "not_processed", supplierRemark: undefined });
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  sourceNo: undefined,
  operationType: undefined,
  confirmStatus: "pending",
});

const rules = {
  processedResult: [{ required: true, message: "请选择加工结果", trigger: "change" }],
};

const confirmDialogTitle = computed(() => (activeRow.value.confirmStatus === "confirmed" ? "确认详情" : "加工状态确认"));

function sourceTypeLabel(value) {
  const map = {
    purchase_order: "采购单",
    outsourcing_order: "委外单",
  };
  return map[value] || value || "-";
}

function operationTypeLabel(value) {
  const map = {
    cancel: "撤单",
    return: "退单",
    change_supplier: "换供应商",
  };
  return map[value] || value || "-";
}

async function getList() {
  loading.value = true;
  try {
    const response = await listSupplierOwnProcessConfirm(queryParams.value);
    confirmList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

function openConfirm(row = {}) {
  activeRow.value = row;
  confirmForm.value = {
    processedResult: "not_processed",
    supplierRemark: undefined,
  };
  confirmOpen.value = true;
}

function openDetail(row = {}) {
  activeRow.value = row;
  confirmForm.value = {
    processedResult: row.processedResult,
    supplierRemark: row.supplierRemark,
  };
  confirmOpen.value = true;
}

async function submitConfirm() {
  try {
    await proxy.$refs.confirmRef.validate();
  } catch {
    return;
  }
  const resultLabel = confirmForm.value.processedResult === "processed" ? "已加工" : "未加工";
  await ElMessageBox.confirm(`确认提交“${resultLabel}”？提交后不能自行修改。`, "提示", { type: "warning" });
  submitLoading.value = true;
  try {
    await confirmSupplierProcess({
      confirmId: activeRow.value.id,
      processedResult: confirmForm.value.processedResult,
      supplierRemark: confirmForm.value.supplierRemark,
    });
    ElMessage.success("确认成功");
    confirmOpen.value = false;
    getList();
  } finally {
    submitLoading.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

getList();
</script>

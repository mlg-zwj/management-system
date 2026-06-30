<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="模具号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 180px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待报价" value="quote_pending" />
          <el-option label="已报价" value="quote_replied" />
          <el-option label="已关闭" value="closed" />
        </el-select>
      </el-form-item>
      <el-form-item label="截止时间">
        <el-date-picker
          v-model="deadlineRange"
          type="daterange"
          range-separator="-"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          style="width: 240px"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="quoteList">
      <el-table-column label="任务号" align="center" prop="sourceNo" width="170" show-overflow-tooltip />
      <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
      <el-table-column label="物料号" align="center" prop="materialNo" width="150" show-overflow-tooltip />
      <el-table-column label="物料" align="center" prop="materialName" min-width="180" show-overflow-tooltip />
      <el-table-column label="规格" align="center" prop="specification" width="140" show-overflow-tooltip />
      <el-table-column label="数量" align="center" prop="quantity" width="90" />
      <el-table-column label="要求交期" align="center" prop="requiredDeliveryDate" width="120">
        <template #default="scope">{{ parseTime(scope.row.requiredDeliveryDate, "{y}-{m}-{d}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="报价截止" align="center" prop="deadlineAt" width="160">
        <template #default="scope">{{ parseTime(scope.row.deadlineAt, "{y}-{m}-{d} {h}:{i}") || "-" }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="110">
        <template #default="scope">
          <el-tag :type="scope.row.status === 'quote_replied' ? 'success' : scope.row.status === 'quote_pending' ? 'warning' : 'info'">
            {{ scope.row.statusLabel || scope.row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="已报价" align="center" width="160">
        <template #default="scope">
          <span v-if="scope.row.reply?.totalPrice">总价 {{ scope.row.reply.totalPrice }}</span>
          <span v-else-if="scope.row.reply?.unitPrice">单价 {{ scope.row.reply.unitPrice }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="160" fixed="right">
        <template #default="scope">
          <el-button
            v-if="scope.row.status === 'quote_pending' || scope.row.status === 'quote_replied'"
            link
            type="primary"
            @click="openQuote(scope.row)"
          >
            {{ scope.row.status === "quote_replied" ? "更新报价" : "报价" }}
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

    <el-dialog title="提交报价" v-model="quoteOpen" width="620px" append-to-body>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="任务号">{{ currentTask.sourceNo }}</el-descriptions-item>
        <el-descriptions-item label="模具号">{{ currentTask.moldNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="物料">{{ currentTask.materialName || currentTask.materialNo || "-" }}</el-descriptions-item>
        <el-descriptions-item label="要求交期">{{ parseTime(currentTask.requiredDeliveryDate, "{y}-{m}-{d}") || "-" }}</el-descriptions-item>
      </el-descriptions>
      <el-form ref="quoteRef" :model="quoteForm" :rules="quoteRules" label-width="100px" style="margin-top: 16px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="单价">
              <el-input-number v-model="quoteForm.unitPrice" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="总价">
              <el-input-number v-model="quoteForm.totalPrice" :precision="2" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="可交期" prop="deliveryDate">
              <el-date-picker v-model="quoteForm.deliveryDate" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="quoteForm.remark" type="textarea" :rows="3" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button type="primary" :loading="quoteSubmitting" @click="submitQuote">提交报价</el-button>
        <el-button @click="quoteOpen = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="SupplierQuote">
import { getCurrentInstance, nextTick, ref } from "vue";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { listSupplierQuoteTask, submitSupplierQuoteTask } from "@/api/supplier/quote";

const { proxy } = getCurrentInstance();

const loading = ref(false);
const showSearch = ref(true);
const quoteList = ref([]);
const total = ref(0);
const deadlineRange = ref([]);
const quoteOpen = ref(false);
const quoteSubmitting = ref(false);
const quoteRef = ref(null);
const currentTask = ref({});
const quoteForm = ref(createQuoteForm());
const queryParams = ref({ pageNum: 1, pageSize: 10, moldNo: undefined, status: undefined });
const quoteRules = {
  deliveryDate: [{ required: true, message: "请选择可交期", trigger: "change" }],
};

function createQuoteForm() {
  return {
    unitPrice: undefined,
    totalPrice: undefined,
    deliveryDate: "",
    remark: "",
    attachments: [],
    linePrices: [],
  };
}

async function getList() {
  loading.value = true;
  try {
    const [beginTime, endTime] = deadlineRange.value || [];
    const response = await listSupplierQuoteTask({
      ...queryParams.value,
      beginTime,
      endTime,
    });
    quoteList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function openQuote(row) {
  currentTask.value = row;
  const defaultDeliveryDate = row.reply?.deliveryDate || row.requiredDeliveryDate || row.expectedDate || row.deliveryDate;
  quoteForm.value = {
    ...createQuoteForm(),
    unitPrice: row.reply?.unitPrice,
    totalPrice: row.reply?.totalPrice,
    deliveryDate: defaultDeliveryDate ? parseTime(defaultDeliveryDate, "{y}-{m}-{d}") : "",
    remark: row.reply?.remark || "",
  };
  quoteOpen.value = true;
  await nextTick();
  quoteRef.value?.clearValidate?.();
}

async function submitQuote() {
  await quoteRef.value?.validate?.();
  if (!quoteForm.value.unitPrice && !quoteForm.value.totalPrice && !quoteForm.value.linePrices.length) {
    ElMessage.warning("请填写单价、总价或明细报价");
    return;
  }
  quoteSubmitting.value = true;
  try {
    await submitSupplierQuoteTask(currentTask.value.id, quoteForm.value);
    ElMessage.success("报价成功");
    quoteOpen.value = false;
    await getList();
  } finally {
    quoteSubmitting.value = false;
  }
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  deadlineRange.value = [];
  proxy.resetForm("queryRef");
  handleQuery();
}

getList();
</script>

<template>
  <div class="app-container supplier-ai-page">
    <div class="supplier-ai-page__header">
      <div>
        <h2>采购 AI 会话</h2>
        <p>查看当前供应商相关采购订单，并发起或继续订单会话。</p>
      </div>
      <div class="supplier-ai-page__actions">
        <el-button icon="Refresh" @click="getOrders">刷新</el-button>
        <el-button type="primary" icon="ChatDotRound" @click="openAllConversations">全部会话</el-button>
      </div>
    </div>

    <el-form ref="queryRef" :model="queryParams" :inline="true" class="supplier-ai-page__filters">
      <el-form-item label="订单号" prop="orderNo">
        <el-input
          v-model="queryParams.orderNo"
          placeholder="请输入订单号"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="接单状态" prop="supplierConfirmStatus">
        <el-select v-model="queryParams.supplierConfirmStatus" placeholder="请选择" clearable style="width: 160px">
          <el-option label="待接单" :value="0" />
          <el-option label="已接单" :value="1" />
          <el-option label="已拒绝" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="orderList" border>
      <el-table-column label="订单号" align="center" prop="orderNo" min-width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="预计到货" align="center" prop="expectedDate" width="130">
        <template #default="scope">{{ parseTime(scope.row.expectedDate, "{y}-{m}-{d}") }}</template>
      </el-table-column>
      <el-table-column label="金额" align="center" prop="totalAmount" width="120" />
      <el-table-column label="接单状态" align="center" prop="supplierConfirmStatus" width="120">
        <template #default="scope">
          <el-tag v-if="scope.row.supplierConfirmStatus === 1" type="success">已接单</el-tag>
          <el-tag v-else-if="scope.row.supplierConfirmStatus === 2" type="danger">已拒绝</el-tag>
          <el-tag v-else type="warning">待接单</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="备注" align="center" prop="supplierConfirmRemark" min-width="180" show-overflow-tooltip />
      <el-table-column label="操作" align="center" width="150" fixed="right">
        <template #default="scope">
          <el-button link type="primary" icon="ChatDotRound" @click="openOrderConversation(scope.row)">打开会话</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getOrders"
    />

    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="supplier"
      title="采购 AI 会话"
      :resolve-payload="conversationResolvePayload"
      :list-params="conversationListParams"
    />
  </div>
</template>

<script setup name="SupplierAiConversation">
import { getCurrentInstance, ref } from "vue";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { listSupplierPurchaseOrder } from "@/api/supplier/order";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";

const { proxy } = getCurrentInstance();

const loading = ref(false);
const orderList = ref([]);
const total = ref(0);
const conversationOpen = ref(false);
const conversationResolvePayload = ref(null);
const conversationListParams = ref({});
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  orderNo: undefined,
  supplierConfirmStatus: undefined,
});

async function getOrders() {
  loading.value = true;
  try {
    const response = await listSupplierPurchaseOrder(queryParams.value);
    orderList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

function openAllConversations() {
  conversationResolvePayload.value = null;
  conversationListParams.value = {};
  conversationOpen.value = true;
}

function openOrderConversation(row = {}) {
  const orderId = row.id ?? row.orderId ?? row.order_id;
  if (!orderId) {
    ElMessage.warning("缺少采购订单信息");
    return;
  }
  conversationResolvePayload.value = {
    bizStage: "order",
    orderId,
  };
  conversationListParams.value = { orderId };
  conversationOpen.value = true;
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getOrders();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

getOrders();
</script>

<style scoped>
.supplier-ai-page__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
  padding: 16px 18px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.supplier-ai-page__header h2 {
  margin: 0;
  font-size: 18px;
  color: #1f2937;
}

.supplier-ai-page__header p {
  margin: 6px 0 0;
  color: #6b7280;
}

.supplier-ai-page__actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.supplier-ai-page__filters {
  padding: 16px 16px 0;
  margin-bottom: 14px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

@media (max-width: 768px) {
  .supplier-ai-page__header {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

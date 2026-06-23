<template>
  <div class="app-container">
    <el-form :model="queryParams" :inline="true">
      <el-form-item label="模具号" prop="moldNo">
        <el-input v-model="queryParams.moldNo" placeholder="请输入模具号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" :loading="loading" @click="handleQuery">查询</el-button>
      </el-form-item>
    </el-form>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="采购订单" name="orders">
        <el-table v-loading="loading" :data="result.orders" border>
          <el-table-column label="订单号" prop="orderNo" min-width="150" show-overflow-tooltip />
          <el-table-column label="模具号" prop="moldNo" width="140" show-overflow-tooltip />
          <el-table-column label="接单状态" prop="supplierConfirmStatus" width="110">
            <template #default="scope">{{ orderStatusLabel(scope.row.supplierConfirmStatus) }}</template>
          </el-table-column>
          <el-table-column label="承诺交期" prop="supplierPromisedDeliveryDate" width="130">
            <template #default="scope">{{ parseTime(scope.row.supplierPromisedDeliveryDate, "{y}-{m}-{d}") || "-" }}</template>
          </el-table-column>
          <el-table-column label="发货状态" min-width="170">
            <template #default="scope">
              已发 {{ formatNumber(scope.row.deliveryQuantity) }} / 待发 {{ formatNumber(scope.row.pendingDeliveryQuantity) }}
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="发货单" name="deliveries">
        <el-table v-loading="loading" :data="result.deliveries" border>
          <el-table-column label="发货单号" prop="deliveryNo" min-width="160" show-overflow-tooltip />
          <el-table-column label="模具号" prop="moldNo" width="140" show-overflow-tooltip />
          <el-table-column label="发货数量" prop="deliveryQty" width="100" />
          <el-table-column label="状态" prop="status" width="120" />
          <el-table-column label="二维码地址" prop="qrCodeUrl" min-width="260" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="异常/延期" name="exceptions">
        <el-table v-loading="loading" :data="result.exceptions" border>
          <el-table-column label="订单号" prop="purchaseOrderNo" min-width="150" show-overflow-tooltip />
          <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
          <el-table-column label="异常类型" prop="exceptionType" width="120" />
          <el-table-column label="数量" prop="exceptionQty" width="90" />
          <el-table-column label="状态" prop="processStatus" width="110" />
          <el-table-column label="说明" prop="remark" min-width="260" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup name="SupplierMoldQuery">
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { getSupplierQueryByMold } from "@/api/supplier/query";

const loading = ref(false);
const activeTab = ref("orders");
const queryParams = ref({ moldNo: "", pageSize: 50 });
const result = ref({ orders: [], deliveries: [], exceptions: [] });

function formatNumber(value) {
  const number = Number(value || 0);
  return Number.isFinite(number) ? Number(number.toFixed(3)).toString() : "0";
}

function orderStatusLabel(value) {
  const map = { 0: "待接单", 1: "已接单", 2: "已拒绝" };
  return map[Number(value ?? 0)] || "-";
}

async function handleQuery() {
  if (!String(queryParams.value.moldNo || "").trim()) {
    ElMessage.warning("请输入模具号");
    return;
  }
  loading.value = true;
  try {
    const response = await getSupplierQueryByMold(queryParams.value);
    result.value = response.data || { orders: [], deliveries: [], exceptions: [] };
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="供应商" prop="partnerId">
        <el-select v-model="queryParams.partnerId" placeholder="请选择供应商" clearable filterable style="width: 220px">
          <el-option v-for="item in partnerOptions" :key="item.id" :label="item.partnerName" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 160px">
          <el-option label="已发货" value="shipping" />
          <el-option label="部分入库" value="partial_received" />
          <el-option label="全部入库" value="received" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="deliveryList">
      <el-table-column label="发货单号" align="center" prop="deliveryNo" width="170" />
      <el-table-column label="采购订单" align="center" prop="purchaseOrderNo" width="170" />
      <el-table-column label="供应商" align="center" prop="partnerName" min-width="160" show-overflow-tooltip />
      <el-table-column label="发货数量" align="center" prop="deliveryQty" width="100" />
      <el-table-column label="已入库" align="center" prop="receivedQty" width="100" />
      <el-table-column label="物流单号" align="center" prop="logisticsNo" width="150" show-overflow-tooltip />
      <el-table-column label="预计到货" align="center" prop="expectedArrivalTime" width="130">
        <template #default="scope">{{ parseTime(scope.row.expectedArrivalTime, "{y}-{m}-{d}") }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 'received'" type="success">全部入库</el-tag>
          <el-tag v-else-if="scope.row.status === 'partial_received'" type="warning">部分入库</el-tag>
          <el-tag v-else-if="scope.row.status === 'cancelled'" type="info">已取消</el-tag>
          <el-tag v-else type="primary">已发货</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="220" fixed="right">
        <template #default="scope">
          <el-button link type="primary" @click="openDetail(scope.row)">详情</el-button>
          <el-button v-if="scope.row.status !== 'received' && scope.row.status !== 'cancelled'" link type="success" @click="handleInbound(scope.row)">生成入库单</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" v-model:page="queryParams.pageNum" v-model:limit="queryParams.pageSize" @pagination="getList" />

    <el-dialog title="供应商发货详情" v-model="detailOpen" width="920px" append-to-body>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="发货单号">{{ detailForm.deliveryNo }}</el-descriptions-item>
        <el-descriptions-item label="供应商">{{ detailForm.partnerName }}</el-descriptions-item>
        <el-descriptions-item label="物流单号">{{ detailForm.logisticsNo }}</el-descriptions-item>
      </el-descriptions>
      <el-table :data="detailList" border style="margin-top: 16px">
        <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
        <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
        <el-table-column label="发货数量" prop="deliveryQty" width="100" />
        <el-table-column label="已入库" prop="receivedQty" width="100" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="PurchaseSupplierDelivery">
import { getCurrentInstance, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { listPartner } from "@/api/system/partner";
import {
  createInboundFromSupplierDelivery,
  getPurchaseSupplierDelivery,
  listPurchaseSupplierDelivery,
} from "@/api/purchase/supplierDelivery";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const detailOpen = ref(false);
const deliveryList = ref([]);
const partnerOptions = ref([]);
const detailForm = ref({});
const detailList = ref([]);
const queryParams = ref({ pageNum: 1, pageSize: 10, deliveryNo: undefined, partnerId: undefined, status: undefined });

async function getList() {
  loading.value = true;
  try {
    const response = await listPurchaseSupplierDelivery(queryParams.value);
    deliveryList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function getPartnerOptions() {
  const response = await listPartner({ pageSize: 1000, partnerType: 2 });
  partnerOptions.value = response.rows || [];
}

async function openDetail(row) {
  const response = await getPurchaseSupplierDelivery(row.id);
  detailForm.value = response.data || {};
  detailList.value = detailForm.value.detailList || detailForm.value.detail_list || [];
  detailOpen.value = true;
}

async function handleInbound(row) {
  await ElMessageBox.confirm(`根据发货单 "${row.deliveryNo}" 生成入库单？`, "提示", { type: "warning" });
  await createInboundFromSupplierDelivery(row.id);
  ElMessage.success("已生成入库单，请到入库管理确认");
  getList();
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

onMounted(async () => {
  await getPartnerOptions();
  getList();
});
</script>

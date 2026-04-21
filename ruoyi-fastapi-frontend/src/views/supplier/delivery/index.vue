<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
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

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5"><el-button type="primary" plain icon="Plus" @click="handleAdd">新增发货</el-button></el-col>
      <right-toolbar v-model:showSearch="showSearch" @queryTable="getList" />
    </el-row>

    <el-table v-loading="loading" :data="deliveryList">
      <el-table-column label="发货单号" align="center" prop="deliveryNo" width="170" />
      <el-table-column label="采购订单" align="center" prop="purchaseOrderNo" width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
      <el-table-column label="零件号" align="center" prop="partNo" min-width="180" show-overflow-tooltip />
      <el-table-column label="发货数量" align="center" prop="deliveryQty" width="100" />
      <el-table-column label="已入库" align="center" prop="receivedQty" width="100" />
      <el-table-column label="物流单号" align="center" prop="logisticsNo" min-width="140" show-overflow-tooltip />
      <el-table-column label="发货时间" align="center" prop="deliveryTime" width="150">
        <template #default="scope">{{ parseTime(scope.row.deliveryTime, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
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
      <el-table-column label="操作" align="center" width="120">
        <template #default="scope">
          <el-button
            v-if="Number(scope.row.receivedQty || 0) <= 0 && scope.row.status !== 'cancelled'"
            link
            type="danger"
            @click="handleCancel(scope.row)"
          >
            取消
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

    <el-dialog title="新增发货单" v-model="open" width="980px" append-to-body>
      <el-form ref="deliveryRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="采购订单" prop="purchaseOrderId">
              <el-select v-model="form.purchaseOrderId" placeholder="请选择已接单采购订单" filterable style="width: 100%" @change="handleOrderChange">
                <el-option v-for="item in orderOptions" :key="item.id" :label="item.orderNo" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物流单号" prop="logisticsNo">
              <el-input v-model="form.logisticsNo" placeholder="请输入物流单号或送货单号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计到货" prop="expectedArrivalTime">
              <el-date-picker v-model="form.expectedArrivalTime" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-table :data="detailList" border>
          <el-table-column label="模具号" prop="moldNo" width="140" show-overflow-tooltip />
          <el-table-column label="零件号" prop="partNo" min-width="180" show-overflow-tooltip />
          <el-table-column label="物料" prop="materialName" min-width="160" show-overflow-tooltip />
          <el-table-column label="规格" prop="specification" width="140" show-overflow-tooltip />
          <el-table-column label="订单数量" prop="quantity" width="100" />
          <el-table-column label="剩余可发" prop="remainingQuantity" width="100" />
          <el-table-column label="本次发货" width="160">
            <template #default="scope">
              <el-input-number
                v-model="scope.row.deliveryQty"
                :precision="3"
                :min="0"
                :max="Number(scope.row.remainingQuantity || scope.row.quantity || 0)"
                style="width: 100%"
              />
            </template>
          </el-table-column>
        </el-table>
      </el-form>
      <template #footer>
        <el-button type="primary" @click="submitForm">确定</el-button>
        <el-button @click="open = false">取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="SupplierDelivery">
import { getCurrentInstance, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { parseTime } from "@/utils/ruoyi";
import { getSupplierPurchaseOrder, listSupplierPurchaseOrder } from "@/api/supplier/order";
import { addSupplierDelivery, cancelSupplierDelivery, listSupplierDelivery } from "@/api/supplier/delivery";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const showSearch = ref(true);
const open = ref(false);
const total = ref(0);
const deliveryList = ref([]);
const orderOptions = ref([]);
const detailList = ref([]);
const queryParams = ref({ pageNum: 1, pageSize: 10, deliveryNo: undefined, status: undefined });
const form = ref({});
const rules = {
  purchaseOrderId: [{ required: true, message: "请选择采购订单", trigger: "change" }],
};

async function getList() {
  loading.value = true;
  try {
    const response = await listSupplierDelivery(queryParams.value);
    deliveryList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

async function loadOrderOptions() {
  const response = await listSupplierPurchaseOrder({ pageNum: 1, pageSize: 1000, supplierConfirmStatus: 1 });
  orderOptions.value = response.rows || [];
}

async function handleOrderChange(orderId) {
  detailList.value = [];
  if (!orderId) return;
  const response = await getSupplierPurchaseOrder(orderId);
  const order = response.data || {};
  detailList.value = (order.detailList || order.detail_list || []).map(item => ({
    id: item.id,
    moldNo: item.moldNo ?? item.mold_no,
    partNo: item.partNo ?? item.part_no,
    materialName: item.materialName ?? item.material_name,
    specification: item.specification,
    quantity: Number(item.quantity || 0),
    remainingQuantity: Number(item.remainingQuantity ?? item.remaining_quantity ?? item.quantity ?? 0),
    deliveryQty: Number(item.remainingQuantity ?? item.remaining_quantity ?? item.quantity ?? 0),
  }));
}

async function handleAdd() {
  form.value = { purchaseOrderId: undefined, logisticsNo: undefined, expectedArrivalTime: undefined };
  detailList.value = [];
  await loadOrderOptions();
  open.value = true;
}

async function submitForm() {
  try {
    await proxy.$refs.deliveryRef.validate();
  } catch {
    return;
  }
  const selectedDetails = detailList.value.filter(item => Number(item.deliveryQty || 0) > 0);
  if (!selectedDetails.length) return ElMessage.warning("请填写本次发货数量");
  await addSupplierDelivery({
    ...form.value,
    detailList: selectedDetails.map(item => ({
      purchaseOrderDetailId: item.id,
      deliveryQty: Number(item.deliveryQty || 0),
    })),
  });
  ElMessage.success("发货成功");
  open.value = false;
  getList();
}

async function handleCancel(row) {
  await ElMessageBox.confirm(`是否取消发货单 "${row.deliveryNo}"？`, "提示", { type: "warning" });
  await cancelSupplierDelivery(row.id);
  ElMessage.success("取消成功");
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

getList();
</script>

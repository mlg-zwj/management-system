<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="发货单号" prop="deliveryNo">
        <el-input v-model="queryParams.deliveryNo" placeholder="请输入发货单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="采购单号" prop="purchaseOrderNo">
        <el-input v-model="queryParams.purchaseOrderNo" placeholder="请输入采购单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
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
      <el-table-column label="异常说明" align="center" prop="remark" min-width="240" show-overflow-tooltip />
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />
  </div>
</template>

<script setup name="SupplierDeliveryException">
import { getCurrentInstance, ref } from "vue";
import { parseTime } from "@/utils/ruoyi";
import { listSupplierDeliveryException } from "@/api/supplier/delivery";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const exceptionList = ref([]);
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  deliveryNo: undefined,
  purchaseOrderNo: undefined,
  exceptionType: undefined,
  processStatus: undefined,
});

const exceptionTypeOptions = [
  { label: "发货单修改", value: "delivery_modify" },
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
    const response = await listSupplierDeliveryException(queryParams.value);
    exceptionList.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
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

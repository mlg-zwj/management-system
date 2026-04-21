<template>
  <div class="app-container">
    <el-form ref="queryRef" :model="queryParams" :inline="true" v-show="showSearch">
      <el-form-item label="入库单号" prop="inboundNo">
        <el-input v-model="queryParams.inboundNo" placeholder="请输入入库单号" clearable style="width: 220px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择" clearable style="width: 150px">
          <el-option label="待入库" :value="0" />
          <el-option label="已入库" :value="1" />
          <el-option label="已取消" :value="2" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="inboundList">
      <el-table-column label="入库单号" align="center" prop="inboundNo" width="170" />
      <el-table-column label="采购订单" align="center" prop="orderNo" width="170" />
      <el-table-column label="模具号" align="center" prop="moldNo" width="140" show-overflow-tooltip />
      <el-table-column label="零件号" align="center" prop="partNo" min-width="180" show-overflow-tooltip />
      <el-table-column label="总数量" align="center" prop="totalQuantity" width="100" />
      <el-table-column label="入库日期" align="center" prop="inboundDate" width="150">
        <template #default="scope">{{ parseTime(scope.row.inboundDate, "{y}-{m}-{d} {h}:{i}") }}</template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="100">
        <template #default="scope">
          <el-tag v-if="scope.row.status === 1" type="success">已入库</el-tag>
          <el-tag v-else-if="scope.row.status === 2" type="info">已取消</el-tag>
          <el-tag v-else type="warning">待入库</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="检验结果" align="center" prop="inspectResult" width="110">
        <template #default="scope">
          <el-tag v-if="scope.row.inspectResult === 1" type="success">合格</el-tag>
          <el-tag v-else-if="scope.row.inspectResult === 2" type="danger">不合格</el-tag>
          <span v-else>待检</span>
        </template>
      </el-table-column>
      <el-table-column label="异常/备注" align="center" prop="remark" min-width="220" show-overflow-tooltip />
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

<script setup name="SupplierInbound">
import { getCurrentInstance, ref } from "vue";
import { parseTime } from "@/utils/ruoyi";
import { listSupplierInbound } from "@/api/supplier/delivery";

const { proxy } = getCurrentInstance();
const loading = ref(false);
const showSearch = ref(true);
const total = ref(0);
const inboundList = ref([]);
const queryParams = ref({ pageNum: 1, pageSize: 10, inboundNo: undefined, status: undefined });

async function getList() {
  loading.value = true;
  try {
    const response = await listSupplierInbound(queryParams.value);
    inboundList.value = response.rows || [];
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

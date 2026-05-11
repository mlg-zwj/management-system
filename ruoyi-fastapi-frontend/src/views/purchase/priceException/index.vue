<template>
  <div class="app-container">
    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Refresh" :loading="loading" @click="getList">刷新</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="rows">
      <el-table-column label="异常类型" prop="exceptionLabel" width="130">
        <template #default="{ row }"><el-tag :type="tagType(row.exceptionType)">{{ row.exceptionLabel }}</el-tag></template>
      </el-table-column>
      <el-table-column label="物料编码/材质" prop="materialNo" width="150" />
      <el-table-column label="物料名称" prop="materialName" min-width="180" show-overflow-tooltip />
      <el-table-column label="供应商" prop="supplierName" min-width="180" show-overflow-tooltip />
      <el-table-column label="风险等级" prop="riskLevel" width="100">
        <template #default="{ row }"><el-tag :type="row.riskLevel === 'danger' ? 'danger' : 'warning'">{{ row.riskLevel === "danger" ? "高" : "中" }}</el-tag></template>
      </el-table-column>
      <el-table-column label="说明" prop="description" min-width="220" show-overflow-tooltip />
      <el-table-column label="操作" fixed="right" width="100" align="center">
        <template #default>
          <el-button link type="primary" icon="Finished" disabled v-hasPermi="['purchase:priceException:resolve']" />
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup name="PurchasePriceException">
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { listPriceException } from "@/api/purchase/priceException";

const loading = ref(false);
const rows = ref([]);

function tagType(value) {
  return value === "duplicate_active_price" ? "warning" : "danger";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listPriceException();
    rows.value = res?.data || [];
  } catch (error) {
    ElMessage.error(error?.message || "加载异常价格失败");
  } finally {
    loading.value = false;
  }
}

onMounted(getList);
</script>

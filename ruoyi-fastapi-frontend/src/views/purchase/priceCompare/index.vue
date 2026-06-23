<template>
  <div class="app-container">
    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="Refresh" :loading="loading" @click="getList">刷新</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="rows" row-key="materialNo">
      <el-table-column label="物料编码/材质" prop="materialNo" width="150" />
      <el-table-column label="物料名称" prop="materialName" min-width="180" show-overflow-tooltip />
      <el-table-column label="报价供应商数" prop="supplierCount" width="120" align="center" />
      <el-table-column label="最低价" prop="lowestPrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.lowestPrice) }}</template>
      </el-table-column>
      <el-table-column label="次低价" prop="secondLowestPrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.secondLowestPrice) }}</template>
      </el-table-column>
      <el-table-column label="均价" prop="averagePrice" width="120" align="right">
        <template #default="{ row }">{{ money(row.averagePrice) }}</template>
      </el-table-column>
      <el-table-column label="价差" prop="priceSpread" width="120" align="right">
        <template #default="{ row }">{{ money(row.priceSpread) }}</template>
      </el-table-column>
      <el-table-column label="推荐供应商" prop="recommendedSupplierName" min-width="180" show-overflow-tooltip />
      <el-table-column label="风险" prop="riskLevel" width="100">
        <template #default="{ row }">
          <el-tag :type="row.riskLevel === 'normal' ? 'success' : 'warning'">{{ row.riskLevel === "normal" ? "正常" : "关注" }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" fixed="right" width="100" align="center">
        <template #default="{ row }">
          <el-button link type="primary" icon="View" @click="openDetail(row)" v-hasPermi="['purchase:priceCompare:detail']" />
        </template>
      </el-table-column>
    </el-table>

    <el-dialog title="报价明细" v-model="detailOpen" width="1040px" append-to-body>
      <el-table :data="activeRow?.quotes || []">
        <el-table-column label="供应商" prop="supplierName" min-width="180" />
        <el-table-column label="价格" prop="unitPrice" width="140" align="right"><template #default="{ row }">{{ money(row.unitPrice) }}</template></el-table-column>
        <el-table-column label="来源" prop="sourceType" width="120"><template #default="{ row }">{{ sourceLabel(row.sourceType) }}</template></el-table-column>
        <el-table-column label="供应商交期" prop="supplierDeliveryDate" width="150"><template #default="{ row }">{{ dateText(row.supplierDeliveryDate) }}</template></el-table-column>
        <el-table-column label="状态" prop="quoteStatus" width="110"><template #default="{ row }">{{ statusLabel(row.quoteStatus) }}</template></el-table-column>
        <el-table-column label="备注" prop="quoteRemark" min-width="180" show-overflow-tooltip />
        <el-table-column label="谈后价" prop="negotiatedPrice" width="160" align="right">
          <template #default="{ row }">
            <el-input-number v-model="row.negotiatedPrice" :min="0" :precision="4" :step="1" controls-position="right" style="width: 132px" />
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup name="PurchasePriceCompare">
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { listPriceCompare } from "@/api/purchase/priceCompare";

const loading = ref(false);
const rows = ref([]);
const detailOpen = ref(false);
const activeRow = ref(null);

function money(value) { return value === undefined || value === null || value === "" ? "-" : Number(value).toFixed(4); }
function sourceLabel(value) { return { steel: "钢料", hardware: "五金" }[value] || value || "-"; }
function dateText(value) { return value ? String(value).slice(0, 10) : "-"; }
function statusLabel(value) {
  return {
    approved: "已报价",
    active: "有效",
    pending: "审批中",
    rejected: "已驳回",
    available: "可用",
  }[value] || value || "-";
}

async function getList() {
  loading.value = true;
  try {
    const res = await listPriceCompare();
    rows.value = res?.data || [];
  } catch (error) {
    ElMessage.error(error?.message || "加载物料比价失败");
  } finally {
    loading.value = false;
  }
}

function openDetail(row) {
  activeRow.value = row;
  detailOpen.value = true;
}

onMounted(getList);
</script>

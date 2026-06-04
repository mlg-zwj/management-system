<template>
  <div class="app-container procurement-conversation-page">
    <el-form :model="queryParams" :inline="true">
      <el-form-item label="关键词">
        <el-input v-model="queryParams.keyword" clearable placeholder="订单号/供应商" style="width: 220px" @keyup.enter="getList" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="queryParams.status" clearable placeholder="全部" style="width: 150px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="getList">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="rows">
      <el-table-column label="外部询价单" prop="externalInquiryId" min-width="170" show-overflow-tooltip />
      <el-table-column label="供应商" min-width="190" show-overflow-tooltip>
        <template #default="{ row }">{{ row.supplierName || row.supplierCode || "-" }}</template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="外部会话" prop="externalSessionId" min-width="230" show-overflow-tooltip />
      <el-table-column label="外部任务" prop="externalOrderId" min-width="230" show-overflow-tooltip />
      <el-table-column label="更新时间" width="170">
        <template #default="{ row }">{{ formatTime(row.lastMessageAt || row.updatedAt || row.createdAt) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openConversation(row)">查看会话</el-button>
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

    <ProcurementConversationDialog
      v-model="conversationOpen"
      mode="admin"
      title="采购会话管理"
      :list-params="conversationListParams"
    />
  </div>
</template>

<script setup name="AiProcurementConversation">
import { ref } from "vue";
import ProcurementConversationDialog from "@/components/ProcurementConversationDialog.vue";
import { listProcurementConversation } from "@/api/ai/procurementConversation";

const statusOptions = [
  { label: "已发询价", value: "inquiry_sent" },
  { label: "报价待确认", value: "quote_draft_from_file" },
  { label: "已报价", value: "quote_submitted" },
  { label: "已中标", value: "awarded" },
  { label: "未中标", value: "not_awarded" },
  { label: "已接单", value: "order_accepted" },
  { label: "已拒单", value: "order_rejected" },
];

const loading = ref(false);
const rows = ref([]);
const total = ref(0);
const conversationOpen = ref(false);
const conversationListParams = ref({});
const queryParams = ref({
  pageNum: 1,
  pageSize: 10,
  keyword: undefined,
  status: undefined,
});

async function getList() {
  loading.value = true;
  try {
    const response = await listProcurementConversation(queryParams.value);
    rows.value = response.rows || [];
    total.value = response.total || 0;
  } finally {
    loading.value = false;
  }
}

function resetQuery() {
  queryParams.value = {
    pageNum: 1,
    pageSize: 10,
    keyword: undefined,
    status: undefined,
  };
  getList();
}

function openConversation(row = {}) {
  conversationListParams.value = row.externalInquiryId ? { keyword: row.externalInquiryId } : {};
  conversationOpen.value = true;
}

function statusLabel(status) {
  return Object.fromEntries(statusOptions.map((item) => [item.value, item.label]))[status] || "未知状态";
}

function statusTagType(status) {
  return {
    inquiry_sent: "primary",
    quote_draft_from_file: "warning",
    quote_submitted: "success",
    awarded: "success",
    not_awarded: "info",
    order_accepted: "success",
    order_rejected: "danger",
  }[status] || "info";
}

function formatTime(value) {
  if (!value) return "-";
  return String(value).replace("T", " ").slice(0, 19);
}

getList();
</script>

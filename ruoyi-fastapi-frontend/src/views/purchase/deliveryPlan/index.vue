<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryRef" :inline="true" label-width="88px">
      <el-form-item label="订单号">
        <el-input v-model="queryParams.purchaseOrderNo" clearable placeholder="采购订单号" @keyup.enter="getList" />
      </el-form-item>
      <el-form-item label="收货方式">
        <el-select v-model="queryParams.receiveMode" clearable placeholder="全部" style="width: 180px">
          <el-option label="本公司收货" value="company_warehouse" />
          <el-option label="直送委外" value="direct_to_outsource" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="getList">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="planList">
      <el-table-column label="计划号" prop="planNo" min-width="150" />
      <el-table-column label="物料" prop="materialName" min-width="160" />
      <el-table-column label="数量" prop="plannedQuantity" width="100" />
      <el-table-column label="收货方式" prop="receiveMode" width="120">
        <template #default="{ row }">{{ receiveModeLabel(row.receiveMode) }}</template>
      </el-table-column>
      <el-table-column label="收货点/委外商" min-width="180">
        <template #default="{ row }">{{ row.receiveSiteName || row.receiverPartnerName || '-' }}</template>
      </el-table-column>
      <el-table-column label="实收" width="110" align="right">
        <template #default="{ row }">{{ row.receiptReceivedQuantity ?? row.receivedQuantity ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="收货单" min-width="150" :show-overflow-tooltip="true">
        <template #default="{ row }">{{ row.receiptNo || '-' }}</template>
      </el-table-column>
      <el-table-column label="虚拟流水" min-width="220" :show-overflow-tooltip="true">
        <template #default="{ row }">
          <div class="flow-stack">
            <span>入：{{ row.virtualInboundFlowNo || '-' }}</span>
            <span>出：{{ row.virtualOutboundFlowNo || '-' }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="地址" prop="addressSnapshot" min-width="220" />
      <el-table-column label="状态" prop="status" width="140" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'company_pending_confirm'" link type="primary" @click="openCompanyConfirm(row)">
            公司复核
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

    <el-dialog title="本公司复核" v-model="companyConfirm.open" width="560px" append-to-body>
      <el-form :model="companyConfirm.form" label-width="130px">
        <el-form-item label="确认数量">
          <el-input-number v-model="companyConfirm.form.confirmedQuantity" :min="0" :precision="3" />
        </el-form-item>
        <el-form-item label="采购入库单价">
          <el-input-number v-model="companyConfirm.form.purchaseInPrice" :min="0" :precision="4" />
        </el-form-item>
        <el-form-item label="委外出库单价">
          <el-input-number v-model="companyConfirm.form.outsourceOutPrice" :min="0" :precision="4" />
        </el-form-item>
        <el-form-item label="价差原因">
          <el-input v-model="companyConfirm.form.priceDiffReason" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="companyConfirm.open = false">取消</el-button>
        <el-button type="primary" @click="submitCompanyConfirm">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { companyConfirmPurchaseDeliveryPlan, listPurchaseDeliveryPlan } from '@/api/purchase/deliveryPlan'

const loading = ref(false)
const total = ref(0)
const planList = ref([])
const queryParams = reactive({
  pageNum: 1,
  pageSize: 10,
  purchaseOrderNo: null,
  receiveMode: null
})

const companyConfirm = reactive({
  open: false,
  row: null,
  form: {
    deliveryPlanId: null,
    receiptId: null,
    confirmedQuantity: 0,
    qualifiedQuantity: 0,
    purchaseInPrice: 0,
    outsourceOutPrice: 0,
    priceDiffReason: '',
    createVirtualFlows: true
  }
})

function receiveModeLabel(value) {
  return value === 'direct_to_outsource' ? '直送委外' : '本公司收货'
}

function getList() {
  loading.value = true
  listPurchaseDeliveryPlan(queryParams).then(response => {
    planList.value = response.rows || response.data?.rows || []
    total.value = response.total || response.data?.total || 0
  }).finally(() => {
    loading.value = false
  })
}

function resetQuery() {
  queryParams.pageNum = 1
  queryParams.purchaseOrderNo = null
  queryParams.receiveMode = null
  getList()
}

function openCompanyConfirm(row) {
  if (!row.receiptId) {
    ElMessage.warning('请先完成加工商收货确认')
    return
  }
  companyConfirm.row = row
  companyConfirm.form.deliveryPlanId = row.id
  companyConfirm.form.receiptId = row.receiptId
  companyConfirm.form.confirmedQuantity = row.receiptReceivedQuantity || row.receivedQuantity || row.plannedQuantity || 0
  companyConfirm.form.qualifiedQuantity = row.receiptQualifiedQuantity || row.receiptReceivedQuantity || row.receivedQuantity || row.plannedQuantity || 0
  companyConfirm.form.purchaseInPrice = row.purchaseInPrice || 0
  companyConfirm.form.outsourceOutPrice = row.outsourceOutPrice || 0
  companyConfirm.form.priceDiffReason = ''
  companyConfirm.form.createVirtualFlows = true
  companyConfirm.open = true
}

function submitCompanyConfirm() {
  if (!companyConfirm.form.receiptId) {
    ElMessage.warning('缺少加工商收货记录，不能复核')
    return
  }
  companyConfirm.form.createVirtualFlows = true
  companyConfirmPurchaseDeliveryPlan(companyConfirm.form).then(() => {
    ElMessage.success('复核成功，虚拟出入库流水已生成')
    companyConfirm.open = false
    getList()
  })
}

getList()
</script>

<style scoped>
.flow-stack {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.35;
}
</style>

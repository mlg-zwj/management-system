<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="工单">
        <el-select v-model="orderId" filterable placeholder="选择工单" style="width:320px" @change="onOrderChange">
          <el-option v-for="o in orders" :key="o.id" :label="`${o.order_no} - ${o.project_name}`" :value="o.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :disabled="!orderId" @click="openShip">录入发货</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="shipments" border>
      <el-table-column label="发货单号" prop="shipment_no" width="180" />
      <el-table-column label="物流" prop="logistics_company" width="120" />
      <el-table-column label="运单号" prop="tracking_no" width="140" />
      <el-table-column label="发货时间" width="160" align="center">
        <template #default="scope">
          {{ formatDateTimeMinute(scope.row.shipped_at) }}
        </template>
      </el-table-column>
      <el-table-column label="明细">
        <template #default="scope">
          <span v-for="ln in scope.row.lines || []" :key="ln.id" class="line-tag">
            {{ ln.part_no }}×{{ ln.qty }}
          </span>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="shipOpen" title="原料发货录入" width="720px">
      <el-form :model="shipForm" label-width="100px">
        <el-form-item label="物流公司"><el-input v-model="shipForm.logistics_company" /></el-form-item>
        <el-form-item label="运单号"><el-input v-model="shipForm.tracking_no" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="shipForm.remark" type="textarea" /></el-form-item>
      </el-form>
      <el-table :data="parts" border size="small" class="ship-parts-table">
        <el-table-column label="零件号" prop="part_no" min-width="110" />
        <el-table-column label="名称" prop="part_name" min-width="100" show-overflow-tooltip />
        <el-table-column label="订单量" prop="order_qty" width="88" align="center" />
        <el-table-column label="已发" prop="material_shipped_qty" width="72" align="center" />
        <el-table-column label="本次发货" min-width="148" align="center" class-name="col-ship-qty">
          <template #default="scope">
            <el-input-number
              v-model="scope.row._ship_qty"
              :min="0"
              :max="Math.max(0, scope.row.order_qty - scope.row.material_shipped_qty)"
              size="small"
              controls-position="right"
              class="ship-qty-input"
            />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="shipOpen = false">取消</el-button>
        <el-button type="primary" @click="submitShip">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialShip">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { useRoute } from 'vue-router'
import { listFulfillmentOrders, getOrderParts, createMaterialShipment, listMaterialShipments } from '@/api/entrust/fulfillment'
import { formatDateTimeMinute } from '@/utils/entrustShipment'

const { proxy } = getCurrentInstance()
const route = useRoute()
const loading = ref(false)
const orders = ref([])
const orderId = ref(null)
const parts = ref([])
const shipments = ref([])
const shipOpen = ref(false)
const shipForm = ref({ logistics_company: '', tracking_no: '', remark: '' })

function loadOrders() {
  listFulfillmentOrders().then(res => {
    orders.value = (res.data || []).filter(o => o.material_preparation !== 'supplier')
  })
}

function onOrderChange() {
  if (!orderId.value) return
  loading.value = true
  Promise.all([
    getOrderParts(orderId.value),
    listMaterialShipments(orderId.value),
  ]).then(([pRes, sRes]) => {
    parts.value = (pRes.data || []).filter(p => p.material_required).map(p => ({ ...p, _ship_qty: 0 }))
    shipments.value = sRes.data || []
    loading.value = false
  }).catch(() => { loading.value = false })
}

function openShip() {
  if (!orderId.value) {
    proxy.$modal.msgWarning('请先选择工单')
    return
  }
  shipForm.value = { logistics_company: '', tracking_no: '', remark: '' }
  getOrderParts(orderId.value).then(res => {
    parts.value = (res.data || []).filter(p => p.material_required).map(p => ({ ...p, _ship_qty: 0 }))
    if (!parts.value.length) {
      proxy.$modal.msgWarning('该工单暂无零件明细，请确认询价范围或报价行已维护')
      return
    }
    shipOpen.value = true
  })
}

function submitShip() {
  const lines = parts.value.filter(p => p._ship_qty > 0).map(p => ({
    order_part_id: p.id,
    qty: p._ship_qty,
  }))
  if (!lines.length) {
    proxy.$modal.msgWarning('请填写发货数量')
    return
  }
  createMaterialShipment({
    order_id: orderId.value,
    lines,
    ...shipForm.value,
  }).then(() => {
    proxy.$modal.msgSuccess('已录入')
    shipOpen.value = false
    onOrderChange()
  })
}

onMounted(() => {
  loadOrders()
  const oid = route.query.order_id
  if (oid) {
    orderId.value = Number(oid)
    onOrderChange()
  }
})
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.line-tag { margin-right: 8px; }

.ship-parts-table :deep(.col-ship-qty .cell) {
  overflow: visible;
  padding: 4px 8px;
}

.ship-qty-input {
  width: 100%;
}

.ship-qty-input :deep(.el-input-number) {
  width: 100%;
}
</style>

<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="工单">
        <el-select v-model="orderIds" multiple filterable collapse-tags collapse-tags-tooltip placeholder="选择工单" style="width:400px" @change="onOrderChange">
          <el-option v-for="o in orders" :key="o.id" :label="`${o.order_no} - ${o.project_name}`" :value="o.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :disabled="!orderIds.length" @click="openShip">新建发货</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="shipments" border>
      <el-table-column label="发货单号" prop="shipment_no" width="180" />
      <el-table-column label="委外类型" width="100" align="center">
        <template #default="scope">
          {{ scope.row.outsource_type === 'operation' ? '工序委外' : scope.row.outsource_type === 'mold' ? '模具委外' : '零件委外' }}
        </template>
      </el-table-column>
      <el-table-column label="物流" prop="logistics_company" width="120" show-overflow-tooltip />
      <el-table-column label="状态" width="100" align="center">
        <template #default="scope">
          <el-tag :type="productShipmentStatusType(scope.row.status)" size="small">
            {{ productShipmentStatusLabel(scope.row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发货时间" width="160" align="center">
        <template #default="scope">
          {{ formatDateTimeMinute(scope.row.shipped_at) }}
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="shipOpen" title="成品发货" width="780px" class="ship-dialog" destroy-on-close>
      <el-form :model="shipForm" label-width="90px">
        <el-form-item label="物流公司"><el-input v-model="shipForm.logistics_company" /></el-form-item>
        <el-form-item label="运单号"><el-input v-model="shipForm.tracking_no" /></el-form-item>
        <el-form-item label="发货地"><el-input v-model="shipForm.ship_from" /></el-form-item>
        <el-form-item label="收货地"><el-input v-model="shipForm.ship_to" /></el-form-item>
      </el-form>
      <div style="margin-bottom:8px;display:flex;justify-content:space-between;align-items:center">
        <span style="font-size:13px;color:#909399">共 {{ allParts.length }} 个零件</span>
        <el-button size="small" @click="fillAllQty">全部填满</el-button>
      </div>
      <el-table :data="allParts" border size="small" class="ship-parts-table">
        <el-table-column label="工单号" prop="order_no" width="180" />
        <el-table-column label="模具号" prop="mold_code" width="140" />
        <el-table-column label="零件号" prop="part_no" min-width="120" />
        <el-table-column label="订单量" prop="order_qty" width="80" align="center" />
        <el-table-column label="已发" prop="product_shipped_qty" width="68" align="center" />
        <el-table-column label="目标仓库" width="100" align="center">
          <template #default="scope">
            <el-tag v-if="scope.row.target_warehouse === '成品库'" type="success" size="small">成品库</el-tag>
            <el-tag v-else-if="scope.row.target_warehouse === '半成品库'" type="warning" size="small">半成品库</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="本次" min-width="148" align="center" class-name="col-ship-qty">
          <template #default="scope">
            <el-input-number
              v-model="scope.row._ship_qty"
              :min="0"
              :max="Math.max(0, scope.row.order_qty - scope.row.product_shipped_qty)"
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

<script setup name="ProductShip">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { getMyOrders } from '@/api/entrust/inquiry'
import { getOrderParts, createProductShipment, listProductShipments } from '@/api/entrust/fulfillment'
import {
  formatDateTimeMinute,
  productShipmentStatusLabel,
  productShipmentStatusType,
} from '@/utils/entrustShipment'

const { proxy } = getCurrentInstance()
const loading = ref(false)
const orders = ref([])
const orderIds = ref([])
const allParts = ref([])
const shipments = ref([])
const shipOpen = ref(false)
const shipForm = ref({ logistics_company: '', tracking_no: '', ship_from: '', ship_to: '' })

function loadOrders() {
  getMyOrders().then(res => {
    orders.value = (res.data || []).filter(o =>
      o.status === 'open' && ['producing', 'shipping', 'material_receiving', 'accepted'].includes(o.stage)
    )
  })
}

function onOrderChange() {
  if (!orderIds.value.length) {
    allParts.value = []
    shipments.value = []
    return
  }
  loading.value = true
  const partsPromise = Promise.all(orderIds.value.map(id => getOrderParts(id).then(r => ({ id, parts: r.data || [] }))))
  const shipPromise = Promise.all(orderIds.value.map(id => listProductShipments(id).then(r => (r.data || []))))
  Promise.all([partsPromise, shipPromise]).then(([partsResults, shipResults]) => {
    const orderMap = {}
    for (const o of orders.value) orderMap[o.id] = o
    allParts.value = partsResults.flatMap(r => {
      const order = orderMap[r.id]
      return r.parts.map(p => ({
        ...p,
        _ship_qty: 0,
        order_id: r.id,
        order_no: order?.order_no || '',
      }))
    })
    shipments.value = shipResults.flat()
    loading.value = false
  }).catch(() => { loading.value = false })
}

function openShip() {
  if (!orderIds.value.length) {
    proxy.$modal.msgWarning('请先选择工单')
    return
  }
  // 默认地址：发货地取第一个工单的供应商地址，收货地固定
  const orderMap = {}
  for (const o of orders.value) orderMap[o.id] = o
  const firstOrder = orderMap[orderIds.value[0]]
  shipForm.value = {
    logistics_company: '',
    tracking_no: '',
    ship_from: firstOrder?.supplier_address || '',
    ship_to: '青岛瑞利杰金属有限公司',
  }
  // 刷新零件数据
  Promise.all(orderIds.value.map(id => getOrderParts(id).then(r => ({ id, parts: r.data || [] })))).then(partsResults => {
    const orderMap2 = {}
    for (const o of orders.value) orderMap2[o.id] = o
    allParts.value = partsResults.flatMap(r => {
      const order = orderMap2[r.id]
      return r.parts.map(p => ({
        ...p,
        _ship_qty: 0,
        order_id: r.id,
        order_no: order?.order_no || '',
      }))
    })
    if (!allParts.value.length) {
      proxy.$modal.msgWarning('所选工单暂无零件明细')
      return
    }
    shipOpen.value = true
  })
}

function fillAllQty() {
  for (const p of allParts.value) {
    const remain = Math.max(0, p.order_qty - p.product_shipped_qty)
    p._ship_qty = remain
  }
}

function submitShip() {
  const lines = allParts.value.filter(p => p._ship_qty > 0)
  if (!lines.length) {
    proxy.$modal.msgWarning('请填写发货数量')
    return
  }
  // 按 order_id 分组
  const groups = {}
  for (const p of lines) {
    const oid = p.order_id
    if (!groups[oid]) groups[oid] = []
    groups[oid].push({ order_part_id: p.id, qty: p._ship_qty })
  }
  const promises = Object.entries(groups).map(([orderId, items]) =>
    createProductShipment({ order_id: Number(orderId), lines: items, ...shipForm.value })
  )
  Promise.all(promises).then(() => {
    proxy.$modal.msgSuccess('发货已提交')
    shipOpen.value = false
    onOrderChange()
  })
}

onMounted(loadOrders)
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }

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

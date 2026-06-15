<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item label="工单">
        <el-select v-model="orderId" filterable placeholder="选择工单" style="width:320px" @change="onOrderChange">
          <el-option v-for="o in orders" :key="o.id" :label="`${o.order_no} - ${o.project_name || ''}`" :value="o.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :disabled="!orderId" @click="openShip">录入发货</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="shipments" border>
      <el-table-column label="发货单号" prop="shipment_no" width="180" />
      <el-table-column label="来源" width="110" align="center">
        <template #default="scope">
          <el-tag v-if="scope.row.source_type === 'material_stock'" type="success" size="small">物料库</el-tag>
          <el-tag v-else-if="scope.row.source_type === 'purchase_direct'" type="warning" size="small">采购直发</el-tag>
          <el-tag v-else-if="scope.row.source_type === 'semi_finished_stock'" type="info" size="small">半成品库</el-tag>
          <el-tag v-else size="small">{{ scope.row.source_type }}</el-tag>
        </template>
      </el-table-column>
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

    <el-dialog v-model="shipOpen" title="原料发货录入" width="900px" destroy-on-close>
      <div v-if="supplyInfo" class="ship-split-wrap">
        <el-descriptions :column="3" border size="small" class="mb8">
          <el-descriptions-item label="工单">{{ supplyInfo.order?.order_no }}</el-descriptions-item>
          <el-descriptions-item label="委外类型">
            <el-tag v-if="supplyInfo.order?.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
            <el-tag v-else-if="supplyInfo.order?.outsource_type === 'mold'" type="success" size="small">模具委外</el-tag>
            <el-tag v-else type="primary" size="small">零件委外</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="加工方">{{ supplyInfo.supplier?.name || '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-alert type="info" :closable="false" class="mb8" show-icon>
          <template #title>
            系统自动计算：物料库优先发货（按库存量），不足部分自动走采购直发。数量不可修改，确认后发货。
          </template>
        </el-alert>

        <el-table :data="shipParts" border size="small" class="ship-parts-table">
          <el-table-column label="零件号" prop="part_no" min-width="110" />
          <el-table-column label="名称" prop="part_name" min-width="90" show-overflow-tooltip />
          <el-table-column label="需求量" prop="remaining_qty" width="80" align="center" />
          <el-table-column label="物料库库存" width="100" align="center">
            <template #default="scope">
              <span :class="{'text-warn': scope.row.inventory_qty <= 0}">{{ scope.row.inventory_qty }}</span>
            </template>
          </el-table-column>
          <el-table-column label="采购可用" width="90" align="center">
            <template #default="scope">
              <span>{{ scope.row.purchase_qty }}</span>
            </template>
          </el-table-column>
          <el-table-column label="采购订单" min-width="180">
            <template #default="scope">
              <template v-if="scope.row.purchase_orders && scope.row.purchase_orders.length">
                <div v-for="po in scope.row.purchase_orders" :key="po.order_no" class="po-info">
                  <span class="po-order">{{ po.order_no }}</span>
                  <span class="po-supplier">（{{ po.partner_name }}，{{ po.quantity }}）</span>
                </div>
              </template>
              <span v-else style="color:#c0c4cc">—</span>
            </template>
          </el-table-column>
          <el-table-column label="物料库发货" width="100" align="center">
            <template #default="scope">
              <span v-if="scope.row.stock_qty > 0" class="text-stock">{{ scope.row.stock_qty }}</span>
              <span v-else class="text-muted">0</span>
            </template>
          </el-table-column>
          <el-table-column label="采购直发" width="90" align="center">
            <template #default="scope">
              <span v-if="scope.row.direct_qty > 0" class="text-direct">{{ scope.row.direct_qty }}</span>
              <span v-else class="text-muted">0</span>
            </template>
          </el-table-column>
          <el-table-column label="半成品发货" width="100" align="center">
            <template #default="scope">
              <span v-if="scope.row.semi_qty > 0" class="text-semi">{{ scope.row.semi_qty }}</span>
              <span v-else class="text-muted">-</span>
            </template>
          </el-table-column>
        </el-table>

        <el-form :model="shipForm" label-width="100px" class="mt8">
          <el-form-item label="物流公司"><el-input v-model="shipForm.logistics_company" /></el-form-item>
          <el-form-item label="运单号"><el-input v-model="shipForm.tracking_no" /></el-form-item>
          <el-form-item label="备注"><el-input v-model="shipForm.remark" type="textarea" /></el-form-item>
        </el-form>
      </div>
      <div v-else style="text-align:center;color:#999;padding:20px">加载中...</div>
      <template #footer>
        <el-button @click="shipOpen = false">取消</el-button>
        <el-button type="primary" @click="submitShip" :disabled="!shipParts.length">确认发货</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="MaterialShip">
import { ref, computed, onMounted, getCurrentInstance } from 'vue'
import { useRoute } from 'vue-router'
import { listFulfillmentOrders } from '@/api/entrust/fulfillment'
import { getSupplyInfo, createAutoSplitShipment, listSupplyShipments } from '@/api/entrust/materialSupply'
import { formatDateTimeMinute } from '@/utils/entrustShipment'

const { proxy } = getCurrentInstance()
const route = useRoute()
const loading = ref(false)
const orders = ref([])
const orderId = ref(null)
const shipments = ref([])
const shipOpen = ref(false)
const shipForm = ref({ logistics_company: '', tracking_no: '', remark: '' })
const supplyInfo = ref(null)

// 拆分后的发货表格
const shipParts = computed(() => {
  if (!supplyInfo.value) return []
  const parts = supplyInfo.value.parts || []
  return parts.filter(p => p.remaining_qty > 0 && p.material_required).map(p => {
    const allowed = p.allowed_sources || []
    let stock_qty = 0
    let direct_qty = 0
    let semi_qty = 0

    if (allowed.includes('semi_finished_stock') && !allowed.includes('material_stock')) {
      // 工序委外非首工序
      semi_qty = Math.min(p.remaining_qty, p.semi_finished_qty || 0)
    } else {
      // 零件委外 / 工序委外首工序
      stock_qty = Math.min(p.remaining_qty, p.inventory_qty || 0)
      direct_qty = p.remaining_qty - stock_qty
    }

    return {
      ...p,
      stock_qty,
      direct_qty,
      semi_qty,
    }
  })
})

function loadOrders() {
  return listFulfillmentOrders().then(res => {
    orders.value = (res.data || []).filter(o => o.material_preparation !== 'supplier')
  })
}

function onOrderChange() {
  if (!orderId.value) return
  loading.value = true
  listSupplyShipments(orderId.value).then(res => {
    shipments.value = res.data || []
    loading.value = false
  }).catch(() => { loading.value = false })
}

function openShip() {
  if (!orderId.value) {
    proxy.$modal.msgWarning('请先选择工单')
    return
  }
  shipForm.value = { logistics_company: '', tracking_no: '', remark: '' }
  supplyInfo.value = null
  getSupplyInfo(orderId.value).then(res => {
    supplyInfo.value = res.data || null
    if (!shipParts.value.length) {
      proxy.$modal.msgWarning('该工单暂无需要发货的零件')
      return
    }
    shipOpen.value = true
  })
}

function submitShip() {
  const lines = shipParts.value.map(p => ({
    order_part_id: p.id,
    qty: p.remaining_qty,
  }))
  if (!lines.length) {
    proxy.$modal.msgWarning('没有需要发货的零件')
    return
  }

  // 提示拆分详情
  const stockTotal = shipParts.value.reduce((s, p) => s + p.stock_qty, 0)
  const directTotal = shipParts.value.reduce((s, p) => s + p.direct_qty, 0)
  const semiTotal = shipParts.value.reduce((s, p) => s + p.semi_qty, 0)
  let msg = '确认发货？'
  const parts = []
  if (stockTotal > 0) parts.push(`物料库 ${stockTotal}`)
  if (directTotal > 0) parts.push(`采购直发 ${directTotal}`)
  if (semiTotal > 0) parts.push(`半成品库 ${semiTotal}`)
  if (parts.length > 1) msg = `将自动拆分为：${parts.join('、')}。确认发货？`

  proxy.$modal.confirm(msg).then(() => {
    return createAutoSplitShipment(orderId.value, {
      lines,
      logistics_company: shipForm.value.logistics_company || undefined,
      tracking_no: shipForm.value.tracking_no || undefined,
      remark: shipForm.value.remark || undefined,
    })
  }).then(res => {
    proxy.$modal.msgSuccess('发货已录入')
    shipOpen.value = false
    onOrderChange()
  }).catch(() => {})
}

onMounted(() => {
  loadOrders().then(() => {
    applyRouteQuery()
  })
})

function applyRouteQuery() {
  const orderNo = String(route.query.orderNo || route.query.order_no || '').trim()
  if (orderNo) {
    const matched = orders.value.find(o => String(o.order_no || '') === orderNo)
    if (matched) {
      orderId.value = matched.id
      onOrderChange()
      if (String(route.query.autoOpen || '') === '1') {
        openShip()
      }
      return
    }
  }
  const oid = route.query.order_id
  if (oid) {
    orderId.value = Number(oid)
    onOrderChange()
    if (String(route.query.autoOpen || '') === '1') {
      openShip()
    }
  }
}
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
.mt8 { margin-top: 8px; }
.line-tag { margin-right: 8px; }

.ship-parts-table :deep(.col-ship-qty .cell) {
  overflow: visible;
  padding: 4px 8px;
}

.text-muted { color: #c0c4cc; }
.text-warn { color: #E6A23C; font-weight: 600; }
.text-stock { color: #67C23A; font-weight: 600; }
.text-direct { color: #E6A23C; font-weight: 600; }
.text-semi { color: #409EFF; font-weight: 600; }

.po-info { margin-bottom: 2px; font-size: 13px; }
.po-order { color: #409EFF; font-weight: 500; }
.po-supplier { color: #909399; }
</style>

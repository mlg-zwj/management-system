<template>
  <div class="app-container">
    <el-form :inline="true" class="mb8">
      <el-form-item>
        <el-button type="primary" icon="Refresh" @click="loadData">刷新</el-button>
      </el-form-item>
    </el-form>

    <div v-loading="loading">
      <el-collapse v-model="expanded" v-if="groups.length">
        <el-collapse-item v-for="g in groups" :key="g.shipment_id" :name="g.shipment_id">
          <template #title>
            <div style="display:flex;align-items:center;gap:12px;width:100%">
              <span style="font-weight:bold">{{ g.shipment_no }}</span>
              <span style="color:#909399">{{ g.order_no }}</span>
              <span style="margin-left:auto;color:#67c23a;font-weight:bold">
                {{ g.received_count }}/{{ g.total_count }} 已收货
              </span>
            </div>
          </template>

          <el-table :data="g.lines" border size="small" @selection-change="val => onSelectionChange(g.shipment_id, val)">
            <el-table-column type="selection" width="45" :selectable="row => row.receipt_status === 'pending'" />
            <el-table-column label="零件编号" prop="part_no" width="140" />
            <el-table-column label="零件名称" prop="part_name" width="160" />
            <el-table-column label="发货量" prop="qty" width="80" align="center" />
            <el-table-column label="已收量" prop="received_qty" width="80" align="center" />
            <el-table-column label="状态" width="100" align="center">
              <template #default="scope">
                <el-tag :type="statusType(scope.row.receipt_status)" size="small">{{ statusLabel(scope.row.receipt_status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" align="center" fixed="right">
              <template #default="scope">
                <el-button v-if="scope.row.receipt_status === 'pending'" link type="primary" @click="openSingle(g, scope.row)">收货</el-button>
                <span v-else style="color:#909399">已处理</span>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:8px">
            <el-button type="primary" size="small" :disabled="!getSelected(g.shipment_id).length" @click="batchConfirm(g)">
              批量确认收货 ({{ getSelected(g.shipment_id).length }})
            </el-button>
          </div>
        </el-collapse-item>
      </el-collapse>
      <el-empty v-else description="暂无待收货的成品" />
    </div>

    <!-- 单个收货弹窗 -->
    <el-dialog v-model="singleOpen" title="确认收货" width="500px" destroy-on-close>
      <el-form :model="singleForm" label-width="90px">
        <el-form-item label="零件">{{ singleForm.part_no }}</el-form-item>
        <el-form-item label="发货量">{{ singleForm.qty }}</el-form-item>
        <el-form-item label="实收数量">
          <el-input-number v-model="singleForm.received_qty" :min="0" :max="singleForm.qty" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="singleForm.receipt_status">
            <el-radio value="received">全部收到</el-radio>
            <el-radio value="partial">部分收货</el-radio>
            <el-radio value="problem">有异常</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="singleForm.receipt_status === 'problem'" label="问题描述">
          <el-input v-model="singleForm.problem_note" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="singleOpen = false">取消</el-button>
        <el-button type="primary" @click="submitSingle">确认</el-button>
      </template>
    </el-dialog>

    <!-- 批量收货弹窗 -->
    <el-dialog v-model="batchOpen" title="批量确认收货" width="600px" destroy-on-close>
      <el-table :data="batchLines" border size="small">
        <el-table-column label="零件" prop="part_no" width="120" />
        <el-table-column label="发货量" prop="qty" width="80" align="center" />
        <el-table-column label="实收" width="110" align="center">
          <template #default="scope">
            <el-input-number v-model="scope.row.received_qty" :min="0" :max="scope.row.qty" size="small" style="width:100%" />
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="scope">
            <el-select v-model="scope.row.receipt_status" size="small">
              <el-option label="全部收到" value="received" />
              <el-option label="部分收货" value="partial" />
              <el-option label="有异常" value="problem" />
            </el-select>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="batchOpen = false">取消</el-button>
        <el-button type="primary" @click="submitBatch">确认收货</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="ProductReceipt">
import { ref, onMounted, getCurrentInstance } from 'vue'
import { listFulfillmentOrders, listProductShipments, confirmProductReceipt } from '@/api/entrust/fulfillment'

const { proxy } = getCurrentInstance()
const loading = ref(false)
const groups = ref([])
const expanded = ref([])
const selectedMap = ref({})

const singleOpen = ref(false)
const singleForm = ref({})
const batchOpen = ref(false)
const batchLines = ref([])
const batchShipmentId = ref(null)

function statusLabel(s) { return { pending: '未收货', received: '已收货', partial: '部分收货', problem: '异常' }[s] || s }
function statusType(s) { return { pending: 'info', received: 'success', partial: 'warning', problem: 'danger' }[s] || 'info' }
function getSelected(id) { return selectedMap.value[id] || [] }
function onSelectionChange(id, val) { selectedMap.value[id] = val }

function loadData() {
  loading.value = true
  selectedMap.value = {}
  listFulfillmentOrders().then(async res => {
    const orders = res.data || []
    const result = []
    for (const o of orders) {
      try {
        const shipRes = await listProductShipments(o.id)
        const ships = (shipRes.data || []).filter(s => s.status !== 'received')
        for (const s of ships) {
          const lines = (s.lines || []).map(ln => ({ ...ln, shipment_id: s.id }))
          if (!lines.length) continue
          const received = lines.filter(l => l.receipt_status !== 'pending').length
          result.push({
            shipment_id: s.id,
            shipment_no: s.shipment_no,
            order_no: o.order_no || '',
            lines,
            total_count: lines.length,
            received_count: received,
          })
        }
      } catch (e) { /* skip */ }
    }
    groups.value = result
    expanded.value = result.map(g => g.shipment_id)
    loading.value = false
  }).catch(() => { loading.value = false })
}

function openSingle(group, line) {
  singleForm.value = {
    shipment_id: line.shipment_id,
    line_id: line.id,
    part_no: line.part_no,
    qty: line.qty,
    received_qty: line.qty,
    receipt_status: 'received',
    problem_note: '',
  }
  singleOpen.value = true
}

function submitSingle() {
  confirmProductReceipt(singleForm.value.shipment_id, {
    lines: [{
      line_id: singleForm.value.line_id,
      received_qty: singleForm.value.received_qty,
      receipt_status: singleForm.value.receipt_status,
      problem_note: singleForm.value.problem_note || undefined,
    }],
  }).then(() => {
    proxy.$modal.msgSuccess('已确认收货')
    singleOpen.value = false
    loadData()
  })
}

function batchConfirm(group) {
  const lines = selectedMap.value[group.shipment_id] || []
  if (!lines.length) return
  batchShipmentId.value = group.shipment_id
  batchLines.value = lines.map(l => ({
    line_id: l.id,
    part_no: l.part_no,
    qty: l.qty,
    received_qty: l.qty,
    receipt_status: 'received',
  }))
  batchOpen.value = true
}

function submitBatch() {
  confirmProductReceipt(batchShipmentId.value, {
    lines: batchLines.value.map(ln => ({
      line_id: ln.line_id,
      received_qty: ln.received_qty,
      receipt_status: ln.receipt_status,
    })),
  }).then(() => {
    proxy.$modal.msgSuccess('批量收货成功')
    batchOpen.value = false
    loadData()
  })
}

onMounted(loadData)
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>

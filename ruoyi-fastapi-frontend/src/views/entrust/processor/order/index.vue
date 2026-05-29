<template>
   <div class="app-container">
      <el-form :inline="true" :model="queryParams" class="mb8">
         <el-form-item label="阶段">
            <el-select v-model="queryParams.stage" placeholder="全部" clearable style="width:160px">
               <el-option label="待接单" value="pending_accept" />
               <el-option label="原料收货" value="material_receiving" />
               <el-option label="生产中" value="producing" />
               <el-option label="成品在途" value="shipping" />
               <el-option label="已交付" value="delivered" />
            </el-select>
         </el-form-item>
         <el-form-item>
            <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
            <el-button icon="Refresh" @click="resetQuery">重置</el-button>
         </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="pagedList" border>
         <el-table-column label="工单号" prop="order_no" width="180" />
         <el-table-column label="项目名称" prop="project_name" :show-overflow-tooltip="true" />
         <el-table-column label="项目编号" prop="project_no" width="140" />
         <el-table-column label="模具号" width="140">
            <template #default="scope">
               {{ firstPartFromOrder(scope.row).mold_code || '-' }}
            </template>
         </el-table-column>
         <el-table-column label="委外类型" width="100" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.outsource_type === 'operation'" type="warning" size="small">工序委外</el-tag>
               <el-tag v-else type="primary" size="small">零件委外</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="金额" width="110" align="center">
            <template #default="scope">
               <span v-if="scope.row.unit_price" style="color:#F56C6C;font-weight:bold">¥{{ scope.row.unit_price }}</span>
               <span v-else>-</span>
            </template>
         </el-table-column>
         <el-table-column label="交期" width="110" align="center">
            <template #default="scope">{{ scope.row.delivery_date || '-' }}</template>
         </el-table-column>
         <el-table-column label="阶段" width="110" align="center">
            <template #default="scope">
               <el-tag v-if="scope.row.status === 'rejected'" type="danger" size="small">已拒绝</el-tag>
               <el-tag v-else :type="scope.row.stage === 'delivered' ? 'success' : 'warning'" size="small">
                  {{ displayStatus(scope.row) }}
               </el-tag>
            </template>
         </el-table-column>
         <el-table-column label="制单日期" width="170" align="center">
            <template #default="scope">
               {{ scope.row.created_at ? scope.row.created_at.replace('T', ' ').substring(0, 19) : '-' }}
            </template>
         </el-table-column>
         <el-table-column label="操作" align="center" width="280" fixed="right">
            <template #default="scope">
               <template v-if="isPending(scope.row)">
                  <el-button link type="success" @click="doAcceptOrder(scope.row)">确认接单</el-button>
                  <el-button link type="danger" @click="doRejectOrder(scope.row)">拒绝</el-button>
               </template>
               <el-button v-if="scope.row.stage === 'material_receiving'" link type="warning" @click="goMaterialReceipt">原料收货</el-button>
               <el-button v-if="['producing','shipping','material_receiving'].includes(scope.row.stage)" link type="success" @click="goProductShip">成品发货</el-button>
               <el-button link type="primary" @click="goDrawings(scope.row)">图纸</el-button>
            </template>
         </el-table-column>
      </el-table>

      <pagination
         v-show="filteredList.length > 0"
         :total="filteredList.length"
         v-model:page="queryParams.page_num"
         v-model:limit="queryParams.page_size"
      />
   </div>
</template>

<script setup name="ProcessorOrder">
import { ref, computed, onMounted, onActivated, getCurrentInstance } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getMyOrders, acceptOrder, rejectOrder } from '@/api/entrust/inquiry'
import { displayOrderStatus, isPendingAccept } from '@/utils/entrustOrder'

const { proxy } = getCurrentInstance()
const router = useRouter()
const route = useRoute()

const loading = ref(false)
const orderList = ref([])
const queryParams = ref({
   page_num: 1,
   page_size: 10,
   stage: '',
})

const filteredList = computed(() => {
   if (!queryParams.value.stage) return orderList.value
   if (queryParams.value.stage === 'pending_accept') {
      return orderList.value.filter(o => isPendingAccept(o))
   }
   return orderList.value.filter(o => o.stage === queryParams.value.stage)
})

function displayStatus(row) {
   return displayOrderStatus(row)
}
function isPending(row) {
   return isPendingAccept(row)
}
function goMaterialReceipt() {
   router.push('/entrust/material-receipt')
}
function goProductShip() {
   router.push('/entrust/product-ship')
}

const pagedList = computed(() => {
   const start = (queryParams.value.page_num - 1) * queryParams.value.page_size
   return filteredList.value.slice(start, start + queryParams.value.page_size)
})

function getList() {
   loading.value = true
   getMyOrders().then(res => {
      orderList.value = res.data || []
      loading.value = false
   }).catch(() => { loading.value = false })
}

function handleQuery() {
   queryParams.value.page_num = 1
}

function resetQuery() {
   queryParams.value.stage = ''
   queryParams.value.page_num = 1
}

function doAcceptOrder(order) {
   proxy.$modal.confirm('确认接单「' + order.order_no + '」？').then(() => acceptOrder(order.id)).then(() => {
      proxy.$modal.msgSuccess('已确认接单')
      getList()
   }).catch(() => {})
}

function doRejectOrder(order) {
   proxy.$prompt('请输入拒绝原因（可选）', '拒绝接单', {
      confirmButtonText: '确认拒绝',
      cancelButtonText: '取消',
      inputPlaceholder: '拒绝原因',
   }).then(({ value }) => rejectOrder(order.id, value || '')).then(() => {
      proxy.$modal.msgSuccess('已拒绝接单')
      getList()
   }).catch(() => {})
}

function firstPartFromOrder(row) {
   const scope = row.scope_json || []
   if (!scope.length) return { mold_code: '', part_code: '' }
   const p = scope[0]
   return {
      mold_code: p.mold_code || '',
      part_code: p.part_no || p.part_code || '',
   }
}

function goDrawings(row) {
   const { mold_code, part_code } = firstPartFromOrder(row)
   router.push({
      path: '/entrust/processor-drawing',
      query: { mold_code, part_code },
   })
}

function applyRouteQuery() {
   const stage = route.query.stage
   if (stage) queryParams.value.stage = String(stage)
}

onMounted(() => {
   applyRouteQuery()
   getList()
})
onActivated(() => {
   applyRouteQuery()
   getList()
})
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>

<template>
   <div class="app-container">
      <!-- 统计卡片 -->
      <el-row :gutter="16" class="mb16">
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" :class="{ 'stat-active': filterStatus === 'pending' }" style="cursor:pointer" @click="setFilter('pending', null)">
               <div class="stat-num">{{ stats.pending }}</div>
               <div class="stat-label">待处理</div>
            </el-card>
         </el-col>
         <el-col :span="4" v-for="item in typeStats" :key="item.key">
            <el-card shadow="hover" class="stat-card" :class="{ 'stat-active': filterType === item.key }" style="cursor:pointer" @click="setFilter(null, item.key)">
               <div class="stat-num">{{ item.count }}</div>
               <div class="stat-label">{{ item.label }}</div>
            </el-card>
         </el-col>
      </el-row>

      <!-- 筛选 -->
      <el-form :inline="true" class="mb8">
         <el-form-item label="状态">
            <el-select v-model="filterStatus" placeholder="全部" clearable style="width:120px" @change="loadList">
               <el-option label="待处理" value="pending" />
               <el-option label="处理中" value="processing" />
               <el-option label="已完成" value="completed" />
               <el-option label="已取消" value="cancelled" />
            </el-select>
         </el-form-item>
         <el-form-item label="类型">
            <el-select v-model="filterType" placeholder="全部" clearable style="width:140px" @change="loadList">
               <el-option v-for="item in typeStats" :key="item.key" :label="item.label" :value="item.key" />
            </el-select>
         </el-form-item>
         <el-form-item>
            <el-button icon="Refresh" @click="loadAll">刷新</el-button>
         </el-form-item>
      </el-form>

      <!-- 待办列表 -->
      <el-table :data="todoList" v-loading="loading" border>
         <el-table-column label="类型" width="120" align="center">
            <template #default="scope">
               <el-tag :type="todoTypeTag(scope.row.todoType)" size="small">{{ scope.row.todoTypeLabel }}</el-tag>
            </template>
         </el-table-column>
         <el-table-column label="标题" prop="title" show-overflow-tooltip />
         <el-table-column label="描述" prop="description" show-overflow-tooltip min-width="200" />
         <el-table-column label="截止时间" width="160" align="center">
            <template #default="scope">
               <span v-if="scope.row.dueAt">{{ formatTime(scope.row.dueAt) }}</span>
               <span v-else style="color:#c0c4cc">—</span>
            </template>
         </el-table-column>
         <el-table-column label="催办次数" width="90" align="center" v-if="filterType === 'followup_response' || !filterType">
            <template #default="scope">
               <el-badge v-if="scope.row.remindCount > 0" :value="scope.row.remindCount" type="danger">
                  <span style="font-size:12px;color:#909399">{{ scope.row.remindCount }}次</span>
               </el-badge>
               <span v-else style="color:#c0c4cc">—</span>
            </template>
         </el-table-column>
         <el-table-column label="状态" width="100" align="center">
            <template #default="scope">
               <el-tag :type="todoStatusTag(scope.row.status)" size="small">
                  {{ scope.row.statusLabel || todoStatusLabel(scope.row.status) }}
               </el-tag>
            </template>
         </el-table-column>
         <el-table-column label="操作" width="200" align="center">
            <template #default="scope">
               <template v-if="scope.row.status === 'pending' || scope.row.status === 'processing'">
                  <el-button v-if="scope.row.todoType === 'inquiry_response'" link type="primary" @click="goInquiry(scope.row)">填写报价</el-button>
                  <el-button v-if="scope.row.todoType === 'order_accept'" link type="success" @click="openAcceptDialog(scope.row)">接单/拒单</el-button>
                  <el-button v-if="scope.row.todoType === 'followup_response'" link type="warning" @click="openFollowupDialog(scope.row)">回复催单</el-button>
                  <el-button v-if="scope.row.todoType === 'material_receipt_confirm'" link type="primary" @click="goMaterialReceipt(scope.row)">确认收料</el-button>
                  <el-button v-if="scope.row.todoType === 'progress_report'" link type="primary" @click="goProgress(scope.row)">上报进度</el-button>
               </template>
               <span v-else style="color:#c0c4cc">{{ scope.row.completedAt ? formatTime(scope.row.completedAt) : '' }}</span>
            </template>
         </el-table-column>
      </el-table>

      <pagination v-show="total > 0" :total="total" v-model:page="pageNum" v-model:limit="pageSize" @pagination="loadList" />

      <!-- 催单回复弹窗 -->
      <el-dialog v-model="followupDialogVisible" title="回复催单" width="500px">
         <el-form :model="followupForm" label-width="120px">
            <el-form-item label="工单号">
               <span style="font-weight:bold">{{ followupForm.orderNo }}</span>
            </el-form-item>
            <el-form-item label="催办内容">
               <span style="color:#606266">{{ followupForm.reminderText }}</span>
            </el-form-item>
            <el-form-item label="是否影响交期">
               <el-radio-group v-model="followupForm.affectsDelivery">
                  <el-radio :value="false">不影响交期</el-radio>
                  <el-radio :value="true">影响交期</el-radio>
               </el-radio-group>
            </el-form-item>
            <el-form-item v-if="followupForm.affectsDelivery" label="新预计交期" required>
               <el-date-picker v-model="followupForm.newDeliveryDate" type="date" placeholder="选择日期" value-format="YYYY-MM-DDTHH:mm:ss" style="width:100%" />
            </el-form-item>
            <el-form-item label="备注说明">
               <el-input v-model="followupForm.remark" type="textarea" :rows="3" placeholder="如有需要请说明原因" />
            </el-form-item>
         </el-form>
         <template #footer>
            <el-button @click="followupDialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="submitLoading" @click="submitFollowup">确认回复</el-button>
         </template>
      </el-dialog>

      <!-- 接单/拒单弹窗 -->
      <el-dialog v-model="acceptDialogVisible" title="工单接单确认" width="500px">
         <el-descriptions :column="1" border>
            <el-descriptions-item label="工单号">{{ acceptForm.orderNo }}</el-descriptions-item>
            <el-descriptions-item label="项目">{{ acceptForm.projectNo }}</el-descriptions-item>
         </el-descriptions>
         <div style="margin-top:16px">
            <el-input v-model="acceptForm.reason" type="textarea" :rows="2" placeholder="拒绝原因（如拒绝请填写）" />
         </div>
         <template #footer>
            <el-button @click="acceptDialogVisible = false">取消</el-button>
            <el-button type="danger" :loading="submitLoading" @click="submitAccept(false)">拒绝接单</el-button>
            <el-button type="success" :loading="submitLoading" @click="submitAccept(true)">确认接单</el-button>
         </template>
      </el-dialog>
   </div>
</template>

<script setup name="ProcessorTodo">
import { ref, computed, onMounted, onActivated } from 'vue'
import { useRouter } from 'vue-router'
import { getTodoList, getTodoStats, completeTodo, respondFollowup, startTodo } from '@/api/entrust/todo'
import { acceptOrder, rejectOrder } from '@/api/entrust/inquiry'
import {
   ENTRUST_PROCESSOR_INQUIRY_PATH,
   ENTRUST_MATERIAL_RECEIPT_PATH,
   ENTRUST_PROCESSOR_PATH,
} from '@/utils/entrustRoutes'

const { proxy } = getCurrentInstance()
const router = useRouter()

const loading = ref(false)
const submitLoading = ref(false)
const todoList = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(20)
const filterStatus = ref('pending')
const filterType = ref(null)
const stats = ref({ pending: 0, inquiryResponse: 0, orderAccept: 0, followupResponse: 0, progressReport: 0, materialReceiptConfirm: 0 })

const typeStats = computed(() => [
   { key: 'inquiry_response', label: '询价回复', count: stats.value.inquiryResponse },
   { key: 'order_accept', label: '工单接单', count: stats.value.orderAccept },
   { key: 'followup_response', label: '催单回复', count: stats.value.followupResponse },
   { key: 'progress_report', label: '进度上报', count: stats.value.progressReport },
   { key: 'material_receipt_confirm', label: '来料确认', count: stats.value.materialReceiptConfirm },
])

const followupDialogVisible = ref(false)
const followupForm = ref({ todoId: null, orderNo: '', reminderText: '', affectsDelivery: false, newDeliveryDate: null, remark: '' })

const acceptDialogVisible = ref(false)
const acceptForm = ref({ todoId: null, orderId: null, orderNo: '', projectNo: '', reason: '' })

function setFilter(status, type) {
   if (status !== null) {
      filterStatus.value = filterStatus.value === status ? null : status
   }
   if (type !== null) {
      filterType.value = filterType.value === type ? null : type
   }
   pageNum.value = 1
   loadList()
}

async function loadList() {
   loading.value = true
   try {
      const res = await getTodoList({
         status: filterStatus.value || undefined,
         todo_type: filterType.value || undefined,
         page_num: pageNum.value,
         page_size: pageSize.value,
      })
      if (res.code === 200) {
         todoList.value = res.rows || []
         total.value = res.total || 0
      }
   } catch (e) {
   } finally {
      loading.value = false
   }
}

async function loadStats() {
   try {
      const res = await getTodoStats()
      if (res.code === 200) {
         stats.value = res.data || {}
      }
   } catch (e) {}
}

function loadAll() {
   loadStats()
   loadList()
}

function todoTypeTag(type) {
   return {
      inquiry_response: 'primary',
      order_accept: 'success',
      followup_response: 'warning',
      progress_report: '',
      material_receipt_confirm: 'info',
   }[type] || ''
}

function todoStatusLabel(status) {
   return {
      pending: '待处理',
      processing: '处理中',
      completed: '已完成',
      cancelled: '已取消',
      expired: '已过期',
   }[status] || status || '—'
}

function todoStatusTag(status) {
   if (status === 'pending') return 'warning'
   if (status === 'processing') return ''
   if (status === 'completed') return 'success'
   return 'info'
}

function patchTodoRow(todoId, patch) {
   const index = todoList.value.findIndex(item => item.id === todoId)
   if (index >= 0) {
      todoList.value[index] = { ...todoList.value[index], ...patch }
   }
}

async function markTodoProcessing(row) {
   if (!row?.id || row.status !== 'pending') return
   try {
      const res = await startTodo(row.id)
      if (res.code === 200 && res.data) {
         patchTodoRow(row.id, res.data)
      } else {
         patchTodoRow(row.id, { status: 'processing', statusLabel: '处理中' })
      }
   } catch (e) {
      patchTodoRow(row.id, { status: 'processing', statusLabel: '处理中' })
   }
}

function formatTime(val) {
   if (!val) return ''
   return String(val).replace('T', ' ').substring(0, 16)
}

function goInquiry(row) {
   markTodoProcessing(row)
   const inquiryId = row.payload?.inquiryId
   router.push({ path: ENTRUST_PROCESSOR_INQUIRY_PATH, query: { invitation_id: inquiryId, action: 'quote' } })
}

function goMaterialReceipt(row) {
   markTodoProcessing(row)
   const orderId = row.payload?.orderId || row.refId
   const query = { order_id: orderId }
   if (row.payload?.shipmentId) {
      query.shipment_id = row.payload.shipmentId
   }
   router.push({ path: ENTRUST_MATERIAL_RECEIPT_PATH, query })
}

function goProgress(row) {
   markTodoProcessing(row)
   router.push({ path: ENTRUST_PROCESSOR_PATH, query: { tab: 'progress', order_id: row.refId } })
}

function openFollowupDialog(row) {
   markTodoProcessing(row)
   followupForm.value = {
      todoId: row.id,
      orderNo: row.payload?.orderNo || '',
      reminderText: row.payload?.reminderText || row.description || '',
      affectsDelivery: false,
      newDeliveryDate: null,
      remark: '',
   }
   followupDialogVisible.value = true
}

async function submitFollowup() {
   if (followupForm.value.affectsDelivery && !followupForm.value.newDeliveryDate) {
      proxy.$modal.msgWarning('影响交期时请选择新的预计交期')
      return
   }
   submitLoading.value = true
   try {
      const res = await respondFollowup(followupForm.value.todoId, {
         affects_delivery: followupForm.value.affectsDelivery,
         new_delivery_date: followupForm.value.newDeliveryDate,
         remark: followupForm.value.remark,
      })
      if (res.code === 200) {
         proxy.$modal.msgSuccess('催单回复已提交')
         followupDialogVisible.value = false
         loadAll()
      }
   } catch (e) {
   } finally {
      submitLoading.value = false
   }
}

function openAcceptDialog(row) {
   markTodoProcessing(row)
   acceptForm.value = {
      todoId: row.id,
      orderId: row.payload?.orderId || row.refId,
      orderNo: row.payload?.orderNo || '',
      projectNo: row.payload?.projectNo || '',
      reason: '',
   }
   acceptDialogVisible.value = true
}

async function submitAccept(accept) {
   submitLoading.value = true
   try {
      if (accept) {
         await acceptOrder(acceptForm.value.orderId)
      } else {
         await rejectOrder(acceptForm.value.orderId, acceptForm.value.reason || '')
      }
      await completeTodo(acceptForm.value.todoId, {
         accepted: accept,
         reason: acceptForm.value.reason,
      })
      proxy.$modal.msgSuccess(accept ? '已确认接单' : '已拒绝接单')
      acceptDialogVisible.value = false
      loadAll()
   } catch (e) {
   } finally {
      submitLoading.value = false
   }
}

onMounted(() => loadAll())
onActivated(() => loadAll())
</script>

<style scoped>
.mb16 { margin-bottom: 16px; }
.mb8 { margin-bottom: 8px; }
.stat-card { text-align: center; padding: 16px 0; transition: all 0.2s; }
.stat-card:hover { transform: translateY(-2px); }
.stat-card .stat-num { font-size: 28px; font-weight: bold; color: #303133; }
.stat-card .stat-label { font-size: 13px; color: #909399; margin-top: 4px; }
.stat-active { border-color: #409EFF; box-shadow: 0 0 8px rgba(64,158,255,0.3); }
.stat-active .stat-num { color: #409EFF; }
</style>

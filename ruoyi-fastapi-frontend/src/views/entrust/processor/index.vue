<template>
   <div class="app-container">
      <!-- 未关联提示 -->
      <div v-if="!supplierInfo.id" style="text-align:center;padding:60px;color:#999">
         <el-icon size="48"><WarningFilled /></el-icon>
         <p style="margin-top:16px">当前账号未关联加工方信息，请联系管理员绑定</p>
      </div>

      <template v-else>
         <!-- 加工方信息 -->
         <el-card shadow="hover" class="mb16">
            <template #header>
               <span style="font-weight:bold">加工方工作台 — {{ supplierInfo.name }}</span>
            </template>
            <el-descriptions :column="3" border>
               <el-descriptions-item label="加工方名称">{{ supplierInfo.name }}</el-descriptions-item>
               <el-descriptions-item label="联系人">{{ supplierInfo.contact_name || '-' }}</el-descriptions-item>
               <el-descriptions-item label="电话">{{ supplierInfo.contact_phone || '-' }}</el-descriptions-item>
               <el-descriptions-item label="地区">{{ [supplierInfo.province, supplierInfo.city, supplierInfo.district].filter(Boolean).join(' ') || '-' }}</el-descriptions-item>
               <el-descriptions-item label="地址">{{ supplierInfo.address || '-' }}</el-descriptions-item>
               <el-descriptions-item label="状态">
                  <el-tag v-if="supplierInfo.status === 'active'" type="success">正常</el-tag>
                  <el-tag v-else type="danger">停用</el-tag>
               </el-descriptions-item>
            </el-descriptions>
         </el-card>

         <!-- 统计卡片 -->
         <el-row :gutter="16" class="mb16">
            <el-col :span="8">
               <router-link :to="ENTRUST_MY_ORDER_PATH">
                  <el-card shadow="hover" class="stat-card stat-warning" style="cursor:pointer">
                     <div class="stat-num">{{ pendingOrders }}</div>
                     <div class="stat-label">待接单</div>
                  </el-card>
               </router-link>
            </el-col>
            <el-col :span="8">
               <router-link :to="ENTRUST_MY_ORDER_PATH">
                  <el-card shadow="hover" class="stat-card stat-primary" style="cursor:pointer">
                     <div class="stat-num">{{ activeOrderCount }}</div>
                     <div class="stat-label">进行中工单</div>
                  </el-card>
               </router-link>
            </el-col>
            <el-col :span="8">
               <router-link :to="ENTRUST_CHAT_PATH">
                  <el-card shadow="hover" class="stat-card stat-danger" style="cursor:pointer">
                     <div class="stat-num">{{ recentSessions.length }}</div>
                     <div class="stat-label">会话</div>
                  </el-card>
               </router-link>
            </el-col>
         </el-row>

         <el-row :gutter="16" class="mb16" v-if="pendingInvitations.length">
            <el-col :span="24">
               <el-card shadow="hover">
                  <template #header>
                     <span style="font-weight:bold">收到的委外询价</span>
                  </template>
                  <div v-for="inv in pendingInvitations" :key="inv.invitation_id" class="task-item">
                     <div class="task-title">{{ inv.title }}</div>
                     <div class="task-meta">
                        <span>截止报价：{{ inv.deadline || '无' }} | 交付：{{ inv.delivery_date || '-' }}</span>
                        <el-tag v-if="inv.invitation_status === 'draft_quoted'" type="warning" size="small">填写中</el-tag>
                        <el-tag v-else-if="inv.invitation_status === 'quoted'" type="success" size="small">已报价</el-tag>
                        <el-tag v-else type="info" size="small">待报价</el-tag>
                     </div>
                     <div style="margin-top:8px;display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap">
                        <el-button
                           v-if="canFillQuote(inv)"
                           size="small"
                           type="primary"
                           @click="goQuote(inv)"
                        >填写报价</el-button>
                        <el-button size="small" @click="goDrawings(inv)">查看图纸</el-button>
                        <el-button size="small" @click="goChat(inv)">联系询价方</el-button>
                     </div>
                  </div>
               </el-card>
            </el-col>
         </el-row>

         <el-row :gutter="16">
            <!-- 待接单工单 -->
            <el-col :span="24">
               <el-card shadow="hover">
                  <template #header>
                     <div style="display:flex;justify-content:space-between;align-items:center">
                        <span style="font-weight:bold">待接单工单</span>
                        <router-link :to="ENTRUST_MY_ORDER_PATH">
                           <el-button link type="primary">全部工单</el-button>
                        </router-link>
                     </div>
                  </template>
                  <div v-if="pendingOrderList.length">
                     <div v-for="order in pendingOrderList" :key="order.id" class="task-item">
                        <div class="task-title">{{ order.order_no }}</div>
                        <div class="task-meta">
                           <span>{{ order.project_name || '' }} | ¥{{ order.unit_price || '-' }}</span>
                        </div>
                        <div style="margin-top:8px;display:flex;gap:8px;justify-content:flex-end">
                           <el-button type="success" size="small" @click="doAcceptOrder(order)">确认接单</el-button>
                           <el-button type="danger" size="small" @click="doRejectOrder(order)">拒绝</el-button>
                        </div>
                     </div>
                  </div>
                  <div v-else class="empty-tip">暂无待接单工单</div>
               </el-card>
            </el-col>
         </el-row>

         <!-- 已接单工单 -->
         <el-card shadow="hover" class="mb16" style="margin-top:16px" v-if="acceptedOrders.length">
            <template #header>
               <span style="font-weight:bold">已接单工单</span>
            </template>
            <el-table :data="acceptedOrders" border size="small">
               <el-table-column label="工单号" prop="order_no" width="180" />
               <el-table-column label="项目" prop="project_name" :show-overflow-tooltip="true" />
               <el-table-column label="金额" width="120" align="center">
                  <template #default="scope">
                     <span v-if="scope.row.unit_price" style="color:#F56C6C;font-weight:bold">¥{{ scope.row.unit_price }}</span>
                     <span v-else>-</span>
                  </template>
               </el-table-column>
               <el-table-column label="状态" width="100" align="center">
                  <template #default="scope">
                     <el-tag type="warning" size="small">{{ displayOrderStatus(scope.row) }}</el-tag>
                  </template>
               </el-table-column>
               <el-table-column label="制单日期" width="170" align="center">
                  <template #default="scope">
                     {{ scope.row.created_at ? scope.row.created_at.replace('T', ' ').substring(0, 19) : '-' }}
                  </template>
               </el-table-column>
            </el-table>
         </el-card>

         <el-row :gutter="16" style="margin-top:16px">
            <!-- 最近消息 -->
            <el-col :span="12">
               <el-card shadow="hover" class="panel-card">
                  <template #header>
                     <div style="display:flex;justify-content:space-between;align-items:center">
                        <span style="font-weight:bold">最近消息</span>
                        <router-link :to="ENTRUST_CHAT_PATH">
                           <el-button link type="primary">查看全部</el-button>
                        </router-link>
                     </div>
                  </template>
                  <div v-if="recentSessions.length">
                     <div v-for="s in recentSessions" :key="s.id" class="msg-item" @click="$router.push(ENTRUST_CHAT_PATH)">
                        <div class="msg-name">{{ s.ourUserName || '我方联系人' }}</div>
                        <div class="msg-preview">{{ s.lastMessage || '暂无消息' }}</div>
                     </div>
                  </div>
                  <div v-else class="empty-tip">暂无消息</div>
               </el-card>
            </el-col>
            <!-- 最近异常 -->
            <el-col :span="12">
               <el-card shadow="hover" class="panel-card">
                  <template #header>
                     <div style="display:flex;justify-content:space-between;align-items:center">
                        <span style="font-weight:bold">最近异常</span>
                        <router-link :to="ENTRUST_PROCESSOR_EXCEPTION_PATH">
                           <el-button link type="primary">查看全部</el-button>
                        </router-link>
                     </div>
                  </template>
                  <div v-if="recentExceptions.length">
                     <div
                        v-for="ex in recentExceptions"
                        :key="ex.id"
                        class="exc-item"
                        @click="goExceptionDetail(ex)"
                     >
                        <div class="exc-head">
                           <span class="exc-title">{{ ex.title }}</span>
                           <el-tag :type="exceptionStatusTag(ex.status)" size="small">{{ exceptionStatusLabel(ex.status) }}</el-tag>
                        </div>
                        <div class="exc-preview">
                           {{ ex.order_no || '工单' }}
                           · {{ exceptionTypeLabel(ex.exception_type) }}
                           <span v-if="ex.severity === 'critical'" class="exc-sev"> · 严重</span>
                           · {{ formatDateTime(ex.created_at) }}
                        </div>
                     </div>
                  </div>
                  <div v-else class="empty-tip">暂无异常记录</div>
               </el-card>
            </el-col>
         </el-row>
      </template>
   </div>
</template>

<script setup name="Processor">
import { ref, computed, onMounted, onActivated } from 'vue'
import { getCurrentSupplierProfile } from '@/api/entrust/supplier'
import { useRouter } from 'vue-router'
import { getMyOrders, getMyInvitations, acceptOrder, rejectOrder } from '@/api/entrust/inquiry'
import { displayOrderStatus, isPendingAccept } from '@/utils/entrustOrder'
import { getChatSessions } from '@/api/entrust/chat'
import { listExceptions } from '@/api/entrust/exception'
import { WarningFilled } from '@element-plus/icons-vue'
import {
   ENTRUST_CHAT_PATH,
   ENTRUST_MY_ORDER_PATH,
   ENTRUST_PROCESSOR_DRAWING_PATH,
   ENTRUST_PROCESSOR_EXCEPTION_PATH,
   ENTRUST_PROCESSOR_INQUIRY_PATH,
} from '@/utils/entrustRoutes'

const { proxy } = getCurrentInstance()
const router = useRouter()

const supplierInfo = ref({})
const stats = ref({
   completedCount: 0,
})
const recentSessions = ref([])
const recentExceptions = ref([])
const myOrders = ref([])
const myInvitations = ref([])

const pendingInvitations = computed(() =>
   myInvitations.value.filter(i => i.invitation_status === 'sent' || i.invitation_status === 'draft_quoted')
)
const pendingOrderList = computed(() => myOrders.value.filter(o => isPendingAccept(o)))
const acceptedOrders = computed(() => myOrders.value.filter(o => o.status === 'open' && o.stage !== 'pending_accept'))
const pendingOrders = computed(() => pendingOrderList.value.length)
const activeOrderCount = computed(() => myOrders.value.filter(o => o.status === 'open' && !['pending_accept', 'delivered'].includes(o.stage)).length)

function doAcceptOrder(order) {
   proxy.$modal.confirm('确认接单「' + order.order_no + '」？').then(() => {
      return acceptOrder(order.id)
   }).then(() => {
      proxy.$modal.msgSuccess('已确认接单')
      loadMyOrders()
   }).catch(() => {})
}

function doRejectOrder(order) {
   proxy.$prompt('请输入拒绝原因（可选）', '拒绝接单', {
      confirmButtonText: '确认拒绝',
      cancelButtonText: '取消',
      inputPlaceholder: '拒绝原因',
   }).then(({ value }) => {
      return rejectOrder(order.id, value || '')
   }).then(() => {
      proxy.$modal.msgSuccess('已拒绝接单')
      loadMyOrders()
   }).catch(() => {})
}

async function loadMyOrders() {
   try {
      const res = await getMyOrders()
      if (res.code === 200) {
         myOrders.value = res.data || []
      }
   } catch (e) {}
}

async function loadMyInvitations() {
   try {
      const res = await getMyInvitations()
      if (res.code === 200) {
         myInvitations.value = res.data || []
      }
   } catch (e) {}
}

function firstPartFromScope(scope) {
   if (!scope || !scope.length) return { mold_code: '', part_code: '' }
   const p = scope[0]
   return { mold_code: p.mold_code || '', part_code: p.part_no || p.part_code || '' }
}

function goDrawings(inv) {
   const { mold_code, part_code } = firstPartFromScope(inv.scope_json)
   router.push({ path: ENTRUST_PROCESSOR_DRAWING_PATH, query: { mold_code, part_code } })
}

function canFillQuote(inv) {
   return inv.invitation_status === 'sent' || inv.invitation_status === 'draft_quoted'
}

function goQuote(inv) {
   router.push({
      path: ENTRUST_PROCESSOR_INQUIRY_PATH,
      query: { invitation_id: inv.invitation_id, action: 'quote' },
   })
}

function goChat(inv) {
   const q = inv.created_by ? { our_user_id: inv.created_by } : {}
   router.push({ path: ENTRUST_CHAT_PATH, query: q })
}

function exceptionTypeLabel(type) {
   const m = {
      material_quality: '来料质量',
      material_shortage: '原料短缺',
      processing_error: '加工异常',
      dimension_error: '尺寸偏差',
      delay: '生产延期',
      quality_fail: '质检不合格',
      other: '其他',
   }
   return m[type] || type || '-'
}

function exceptionStatusLabel(status) {
   return { open: '待处理', processing: '处理中', resolved: '已解决' }[status] || status
}

function exceptionStatusTag(status) {
   return { open: 'danger', processing: 'warning', resolved: 'success' }[status] || 'info'
}

function formatDateTime(val) {
   if (!val) return '-'
   return String(val).replace('T', ' ').substring(0, 16)
}

function goExceptionDetail(ex) {
   router.push({ path: ENTRUST_PROCESSOR_EXCEPTION_PATH, query: { highlight_id: ex.id } })
}

async function loadWorkbench() {
   getCurrentSupplierProfile().then(res => {
      if (res.code === 200 && res.data) {
         supplierInfo.value = res.data
      }
   }).catch(() => {})

   loadMyOrders()
   loadMyInvitations()

   try {
      const sRes = await getChatSessions()
      if (sRes.code === 200) {
         recentSessions.value = (sRes.data || []).slice(0, 5)
      }
   } catch (e) {}

   try {
      const eRes = await listExceptions({ page_num: 1, page_size: 5 })
      if (eRes.code === 200) {
         recentExceptions.value = eRes.rows || []
      }
   } catch (e) {}
}

onMounted(() => loadWorkbench())
onActivated(() => loadWorkbench())
</script>

<style scoped>
.mb16 { margin-bottom: 16px; }
.stat-card { text-align: center; padding: 20px 0; }
.stat-card .stat-num { font-size: 36px; font-weight: bold; color: #303133; }
.stat-card .stat-label { font-size: 14px; color: #909399; margin-top: 8px; }
.stat-card.stat-primary .stat-num { color: #409EFF; }
.stat-card.stat-success .stat-num { color: #67C23A; }
.stat-card.stat-danger .stat-num { color: #F56C6C; }
.stat-card.stat-warning .stat-num { color: #E6A23C; }
.task-item {
   padding: 10px 0; border-bottom: 1px solid #f2f3f5;
}
.task-item:hover { background: #f5f7fa; margin: 0 -20px; padding: 10px 20px; }
.task-item:last-child { border-bottom: none; }
.task-title { font-size: 14px; font-weight: 500; color: #303133; }
.task-meta { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; font-size: 12px; color: #909399; }
.empty-tip { text-align: center; color: #c0c4cc; padding: 40px 0; }
.msg-item {
   padding: 10px 0; border-bottom: 1px solid #f2f3f5; cursor: pointer;
   position: relative; transition: background 0.2s;
}
.msg-item:hover { background: #f5f7fa; margin: 0 -20px; padding: 10px 20px; }
.msg-item:last-child { border-bottom: none; }
.msg-name { font-size: 14px; font-weight: 500; }
.msg-preview { font-size: 12px; color: #909399; margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.msg-badge { position: absolute; right: 0; top: 10px; }
.panel-card { min-height: 220px; }
.exc-item {
   padding: 10px 0; border-bottom: 1px solid #f2f3f5; cursor: pointer;
   transition: background 0.2s;
}
.exc-item:hover { background: #fef0f0; margin: 0 -20px; padding: 10px 20px; }
.exc-item:last-child { border-bottom: none; }
.exc-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.exc-title { font-size: 14px; font-weight: 500; color: #303133; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.exc-preview { font-size: 12px; color: #909399; margin-top: 4px; }
.exc-sev { color: #F56C6C; font-weight: 500; }
</style>

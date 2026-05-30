<template>
   <div class="app-container">
      <!-- 欢迎 -->
      <div class="welcome-bar">
         <div>
            <span style="font-size:18px;font-weight:bold">{{ greeting }}，{{ userStore.nickName || userStore.name }}</span>
            <span style="color:#909399;margin-left:12px">今天有 {{ totalPending }} 项待处理</span>
         </div>
      </div>

      <!-- 统计卡片 -->
      <el-row :gutter="16" class="mb16">
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" @click="goTo('inquiry', 'sent')">
               <div class="stat-num" style="color:#409EFF">{{ newQuotes }}</div>
               <div class="stat-label">收到新报价</div>
            </el-card>
         </el-col>
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" @click="goTo('inquiry')">
               <div class="stat-num" style="color:#909399">{{ myInquiries }}</div>
               <div class="stat-label">我发出的询价</div>
            </el-card>
         </el-col>
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" @click="goTo('project')">
               <div class="stat-num" style="color:#67C23A">{{ myProjects }}</div>
               <div class="stat-label">我负责的项目</div>
            </el-card>
         </el-col>
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" @click="goTo('chat')">
               <div class="stat-num" style="color:#F56C6C">{{ chatSessionCount }}</div>
               <div class="stat-label">会话</div>
            </el-card>
         </el-col>
         <el-col :span="4">
            <el-card shadow="hover" class="stat-card" @click="goTo('exception', 'open')">
               <div class="stat-num" :style="{ color: pendingExceptions > 0 ? '#E6A23C' : '#c0c4cc' }">{{ pendingExceptions }}</div>
               <div class="stat-label">待处理异常</div>
            </el-card>
         </el-col>
      </el-row>

      <el-row :gutter="16">
         <!-- 最新报价 -->
         <el-col :span="24">
            <el-card shadow="hover">
               <template #header>
                  <div style="display:flex;justify-content:space-between;align-items:center">
                     <span style="font-weight:bold">最新报价</span>
                     <el-button link type="primary" @click="goTo('inquiry')">查看全部</el-button>
                  </div>
               </template>
               <div v-if="quotedInquiries.length">
                  <div v-for="q in quotedInquiries" :key="q.id" class="task-item">
                     <div class="task-title">{{ q.title }}</div>
                     <div class="task-meta">
                        <span>{{ q.status === 'sent' ? '已发送' : q.status }}</span>
                        <el-tag v-if="q.status === 'sent'" type="success" size="small">有报价</el-tag>
                     </div>
                  </div>
               </div>
               <div v-else class="empty-tip">暂无新报价</div>
            </el-card>
         </el-col>
      </el-row>

      <el-row :gutter="16" style="margin-top:16px">
         <!-- 我负责的项目 -->
         <el-col :span="8">
            <el-card shadow="hover">
               <template #header>
                  <div style="display:flex;justify-content:space-between;align-items:center">
                     <span style="font-weight:bold">我负责的项目</span>
                     <el-button link type="primary" @click="goTo('project')">查看全部</el-button>
                  </div>
               </template>
               <div v-if="myProjectList.length">
                  <div v-for="p in myProjectList" :key="p.id" class="task-item" @click="goToProject(p.id)">
                     <div class="task-title">{{ p.name }}</div>
                     <div class="task-meta">
                        <span>{{ p.customer }}</span>
                        <el-tag :type="statusTagType(p.status)" size="small">{{ statusLabel(p.status) }}</el-tag>
                     </div>
                  </div>
               </div>
               <div v-else class="empty-tip">暂无项目</div>
            </el-card>
         </el-col>

         <!-- 最近会话 -->
         <el-col :span="8">
            <el-card shadow="hover" class="panel-card">
               <template #header>
                  <div style="display:flex;justify-content:space-between;align-items:center">
                     <span style="font-weight:bold">最近会话</span>
                     <el-button link type="primary" @click="goTo('chat')">查看全部</el-button>
                  </div>
               </template>
               <div v-if="recentSessions.length">
                  <div v-for="s in recentSessions" :key="s.id" class="task-item" @click="goTo('chat')">
                     <div class="task-title">{{ s.supplierName || s.ourUserName || '对话' }}</div>
                     <div class="task-meta">
                        <span class="preview-text">{{ s.lastMessage }}</span>
                        <el-tag v-if="s.status" size="small" type="info">{{ s.status }}</el-tag>
                     </div>
                  </div>
               </div>
               <div v-else class="empty-tip">暂无会话</div>
            </el-card>
         </el-col>

         <!-- 最近异常 -->
         <el-col :span="8">
            <el-card shadow="hover" class="panel-card">
               <template #header>
                  <div style="display:flex;justify-content:space-between;align-items:center">
                     <span style="font-weight:bold">最近异常</span>
                     <el-button link type="primary" @click="goTo('exception')">查看全部</el-button>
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
                        · {{ ex.reporter_role === 'processor' ? '加工方' : '我方' }}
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
   </div>
</template>

<script setup name="Workbench">
import { ref, computed, onMounted, onActivated } from 'vue'
import { useRouter } from 'vue-router'
import useUserStore from '@/store/modules/user'
import { listProject } from '@/api/entrust/project'
import { listInquiry } from '@/api/entrust/inquiry'
import { getChatSessions } from '@/api/entrust/chat'
import { listExceptions } from '@/api/entrust/exception'
import { ENTRUST_CHAT_PATH } from '@/utils/entrustRoutes'

const router = useRouter()
const userStore = useUserStore()

const newQuotes = ref(0)
const myInquiries = ref(0)
const myProjects = ref(0)
const chatSessionCount = ref(0)
const pendingExceptions = ref(0)
const quotedInquiries = ref([])
const myProjectList = ref([])
const recentSessions = ref([])
const recentExceptions = ref([])

const totalPending = computed(() => newQuotes.value + pendingExceptions.value)

const greeting = computed(() => {
   const h = new Date().getHours()
   if (h < 6) return '凌晨好'
   if (h < 12) return '上午好'
   if (h < 14) return '中午好'
   if (h < 18) return '下午好'
   return '晚上好'
})

const statusMap = {
   drafted: '草稿', pending_approval: '待审批', approved: '已审批',
   confirmed: '已确认', in_progress: '进行中', completed: '已完成',
   rejected: '已驳回',
}
const statusTagMap = {
   drafted: 'info', pending_approval: 'warning', approved: 'success',
   confirmed: '', in_progress: '', completed: 'success', rejected: 'danger',
}
function statusLabel(s) { return statusMap[s] || s }
function statusTagType(s) { return statusTagMap[s] || 'info' }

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
   router.push({ path: '/entrust/our-exception', query: { highlight_id: ex.id } })
}

function goTo(page, query) {
   const routeMap = {
      project: '/entrust/project',
      inquiry: '/entrust/inquiry',
      chat: ENTRUST_CHAT_PATH,
      exception: '/entrust/our-exception',
   }
   const q = query ? { status: query } : {}
   router.push({ path: routeMap[page], query: q })
}

function goToProject(id) {
   router.push({ path: '/entrust/project', query: { id } })
}

function pickRows(res) {
   if (!res) return { rows: [], total: 0 }
   if (res.code !== undefined && res.code !== 200) return { rows: [], total: 0 }
   return { rows: res.rows || [], total: res.total ?? res.rows?.length ?? 0 }
}

function pickData(res) {
   if (!res) return []
   if (res.code !== undefined && res.code !== 200) return []
   return res.data ?? res.rows ?? res ?? []
}

async function loadWorkbench() {
   try {
      const mpRes = await listProject({ page_num: 1, page_size: 10 })
      const { rows, total } = pickRows(mpRes)
      myProjects.value = total
      myProjectList.value = rows.slice(0, 5)
   } catch (e) { /* ignore */ }

   try {
      const iRes = await listInquiry({ status: 'sent', page_num: 1, page_size: 10 })
      const { rows, total } = pickRows(iRes)
      newQuotes.value = total
      quotedInquiries.value = rows.slice(0, 5)
   } catch (e) { /* ignore */ }

   try {
      const aiRes = await listInquiry({ page_num: 1, page_size: 1 })
      myInquiries.value = pickRows(aiRes).total
   } catch (e) { /* ignore */ }

   try {
      const sRes = await getChatSessions()
      const all = pickData(sRes)
      chatSessionCount.value = all.length
      recentSessions.value = all.slice(0, 5)
   } catch (e) { /* ignore */ }

   try {
      const [openRes, procRes, listRes] = await Promise.all([
         listExceptions({ status: 'open', page_num: 1, page_size: 1 }),
         listExceptions({ status: 'processing', page_num: 1, page_size: 1 }),
         listExceptions({ page_num: 1, page_size: 5 }),
      ])
      pendingExceptions.value = pickRows(openRes).total + pickRows(procRes).total
      recentExceptions.value = pickRows(listRes).rows.slice(0, 5)
   } catch (e) { /* ignore */ }
}

onMounted(loadWorkbench)
onActivated(loadWorkbench)
</script>

<style scoped>
.mb16 { margin-bottom: 16px; }
.welcome-bar {
   display: flex; justify-content: space-between; align-items: center;
   padding: 16px 20px; background: #fff; border-radius: 4px; margin-bottom: 16px;
}
.stat-card { text-align: center; padding: 16px 0; cursor: pointer; transition: transform 0.2s; }
.stat-card:hover { transform: translateY(-2px); }
.stat-card .stat-num { font-size: 32px; font-weight: bold; }
.stat-card .stat-label { font-size: 13px; color: #909399; margin-top: 6px; }
.task-item {
   padding: 10px 0; border-bottom: 1px solid #f2f3f5; cursor: pointer;
   transition: background 0.2s;
}
.task-item:hover { background: #f5f7fa; margin: 0 -20px; padding: 10px 20px; }
.task-item:last-child { border-bottom: none; }
.task-title { font-size: 14px; font-weight: 500; color: #303133; }
.task-meta { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; font-size: 12px; color: #909399; }
.preview-text { max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.empty-tip { text-align: center; color: #c0c4cc; padding: 30px 0; }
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

<template>
   <div v-if="visible" class="todo-bell right-menu-item hover-effect" @click="goTodoPage">
      <el-badge :value="pendingCount" :hidden="pendingCount === 0" :max="99" type="danger">
         <el-icon :size="20"><Bell /></el-icon>
      </el-badge>
      <el-popover
         v-if="recentTodos.length > 0"
         placement="bottom"
         :width="360"
         trigger="hover"
         :show-after="300"
      >
         <template #reference>
            <span class="todo-bell-dot"></span>
         </template>
         <div class="todo-popover">
            <div class="todo-popover-header">待办事项 ({{ pendingCount }})</div>
            <div
               v-for="item in recentTodos"
               :key="item.id"
               class="todo-popover-item"
               @click="goTodoPage"
            >
               <el-tag :type="todoTypeTag(item.todoType)" size="small" effect="plain">
                  {{ item.todoTypeLabel }}
               </el-tag>
               <span class="todo-popover-title">{{ item.title }}</span>
               <el-tag size="small" type="warning" effect="plain">{{ item.statusLabel || '待处理' }}</el-tag>
            </div>
            <div class="todo-popover-footer" @click="goTodoPage">查看全部 ></div>
         </div>
      </el-popover>
   </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { Bell } from '@element-plus/icons-vue'
import { getTodoList, getTodoStats, ackTodoBell } from '@/api/entrust/todo'
import { ENTRUST_PROCESSOR_TODO_PATH } from '@/utils/entrustRoutes'
import useUserStore from '@/store/modules/user'

const router = useRouter()
const userStore = useUserStore()

const visible = ref(false)
const pendingCount = ref(0)
const recentTodos = ref([])
let timer = null

function todoTypeTag(type) {
   return {
      inquiry_response: 'primary',
      order_accept: 'success',
      followup_response: 'warning',
      progress_report: '',
      material_receipt_confirm: 'info',
   }[type] || ''
}

async function loadStats() {
   if (!visible.value) return
   try {
      const res = await getTodoStats()
      if (res.code === 200) {
         pendingCount.value = res.data?.bellPending ?? res.data?.bell_pending ?? res.data?.pending ?? 0
      }
   } catch (e) {
      // 非加工商用户会失败，静默关闭
      visible.value = false
      stopTimer()
   }
}

async function loadRecent() {
   if (!visible.value) return
   try {
      const res = await getTodoList({ status: 'pending', page_num: 1, page_size: 5 })
      if (res.code === 200) {
         recentTodos.value = res.rows || []
      }
   } catch (e) {}
}

function startTimer() {
   loadStats()
   loadRecent()
   timer = setInterval(() => {
      loadStats()
      loadRecent()
   }, 30000)
}

function stopTimer() {
   if (timer) {
      clearInterval(timer)
      timer = null
   }
}

async function goTodoPage() {
   try {
      await ackTodoBell()
   } catch (e) {}
   pendingCount.value = 0
   router.push(ENTRUST_PROCESSOR_TODO_PATH)
}

onMounted(() => {
   const roles = userStore.roles || []
   if (roles.includes('processor')) {
      visible.value = true
      startTimer()
   }
})

onBeforeUnmount(() => stopTimer())
</script>

<style scoped>
.todo-bell {
   cursor: pointer;
   display: flex;
   align-items: center;
   position: relative;
}

.todo-popover {
   max-height: 400px;
   overflow-y: auto;
}

.todo-popover-header {
   font-size: 14px;
   font-weight: bold;
   padding: 4px 0 8px;
   border-bottom: 1px solid var(--el-border-color-lighter);
   margin-bottom: 8px;
}

.todo-popover-item {
   display: flex;
   align-items: center;
   gap: 8px;
   padding: 8px 4px;
   cursor: pointer;
   border-radius: 4px;
   transition: background 0.2s;
}

.todo-popover-item:hover {
   background: var(--el-fill-color-light);
}

.todo-popover-title {
   font-size: 13px;
   color: var(--el-text-color-primary);
   overflow: hidden;
   text-overflow: ellipsis;
   white-space: nowrap;
   flex: 1;
}

.todo-popover-footer {
   text-align: center;
   padding: 8px 0 4px;
   font-size: 13px;
   color: var(--el-color-primary);
   cursor: pointer;
   border-top: 1px solid var(--el-border-color-lighter);
   margin-top: 4px;
}
</style>

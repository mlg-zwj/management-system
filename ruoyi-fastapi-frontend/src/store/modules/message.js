import { listMessage } from '@/api/system/message'
import { getMyApplicationList, getMyTodoList } from '@/api/workflow'

let _pollTimer = null

const useMessageStore = defineStore('message', {
  state: () => ({
    approvalUnread: 0,
    messageUnread: 0,
    todoPending: 0,
    applicationPending: 0
  }),
  getters: {
    managementTotal: state => (
      Math.max(0, Number(state.todoPending || 0)) +
      Math.max(0, Number(state.applicationPending || 0)) +
      Math.max(0, Number(state.messageUnread || 0))
    )
  },
  actions: {
    setApprovalUnread(count) {
      this.approvalUnread = Math.max(0, Number(count || 0))
    },
    setMessageUnread(count) {
      this.messageUnread = Math.max(0, Number(count || 0))
    },
    setTodoPending(count) {
      this.todoPending = Math.max(0, Number(count || 0))
    },
    setApplicationPending(count) {
      this.applicationPending = Math.max(0, Number(count || 0))
    },
    resetCounts() {
      this.approvalUnread = 0
      this.messageUnread = 0
      this.todoPending = 0
      this.applicationPending = 0
    },
    applySettledTotal(result, setter) {
      if (result.status !== 'fulfilled') return
      setter(Number(result.value?.total || result.value?.rows?.length || 0))
    },
    async fetchManagementCounts() {
      const [todoRes, applicationRes, messageRes, approvalRes] = await Promise.allSettled([
        getMyTodoList({ pageNum: 1, pageSize: 1 }),
        getMyApplicationList({ pageNum: 1, pageSize: 1, status: 'pending' }),
        listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread' }),
        listMessage({ pageNum: 1, pageSize: 1, readStatus: 'unread', messageType: 'approval' })
      ])

      this.applySettledTotal(todoRes, count => this.setTodoPending(count))
      this.applySettledTotal(applicationRes, count => this.setApplicationPending(count))
      this.applySettledTotal(messageRes, count => this.setMessageUnread(count))
      this.applySettledTotal(approvalRes, count => this.setApprovalUnread(count))
    },
    async fetchApprovalUnreadCount() {
      try {
        const res = await listMessage({
          pageNum: 1,
          pageSize: 1,
          readStatus: 'unread',
          messageType: 'approval'
        })
        this.setApprovalUnread(res?.total)
      } catch (e) {
        // Keep the current badge value when the message endpoint is temporarily unavailable.
      }
    },
    startPolling(interval = 30000) {
      this.stopPolling()
      this.fetchManagementCounts()
      _pollTimer = setInterval(() => this.fetchManagementCounts(), interval)
    },
    stopPolling() {
      if (_pollTimer) {
        clearInterval(_pollTimer)
        _pollTimer = null
      }
    }
  }
})

export default useMessageStore

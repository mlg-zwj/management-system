import { listMessage } from '@/api/system/message'

let _pollTimer = null

const useMessageStore = defineStore('message', {
  state: () => ({
    approvalUnread: 0
  }),
  actions: {
    setApprovalUnread(count) {
      this.approvalUnread = Math.max(0, Number(count || 0))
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
      this.fetchApprovalUnreadCount()
      _pollTimer = setInterval(() => this.fetchApprovalUnreadCount(), interval)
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

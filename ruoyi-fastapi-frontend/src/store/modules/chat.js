/**
 * Chat global store — manages total unread count for sidebar badge & browser notification
 */
import request from '@/utils/request'

let _pollTimer = null

const useChatStore = defineStore('chat', {
  state: () => ({
    totalUnread: 0,
  }),
  actions: {
    setTotalUnread(count) {
      this.totalUnread = count
    },
    decrement(n) {
      this.totalUnread = Math.max(0, this.totalUnread - n)
    },
    /**
     * 从后端拉取未读总数，更新 sidebar badge
     */
    async fetchTotalUnread() {
      try {
        const res = await request({ url: '/entrust/chat/sessions', method: 'get' })
        if (res.code === 200 && res.data) {
          const total = res.data.reduce((sum, s) => sum + (s.unread || 0), 0)
          this.totalUnread = total
        }
      } catch (e) { /* ignore */ }
    },
    /**
     * 启动定时轮询（登录后调用）
     */
    startPolling(interval = 30000) {
      this.stopPolling()
      this.fetchTotalUnread()
      _pollTimer = setInterval(() => this.fetchTotalUnread(), interval)
    },
    stopPolling() {
      if (_pollTimer) {
        clearInterval(_pollTimer)
        _pollTimer = null
      }
    },
  },
})

export default useChatStore

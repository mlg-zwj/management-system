import { onMounted, onUnmounted, ref } from 'vue'
import { useSchedulingLinkStore } from '@/stores/schedulingLink'

export function useSchedulingAutoRefresh({
  moduleName,
  refresh,
  intervalMs = 15000,
  onError = null,
} = {}) {
  const linkStore = useSchedulingLinkStore()
  const localVersion = ref('')
  let timerId = null

  function markSchedulingVersion() {
    if (linkStore.scheduleVersion) {
      localVersion.value = linkStore.scheduleVersion
    }
  }

  function ingestSchedulingLink(linkPayload = {}) {
    const changed = linkStore.ingestLinkPayload(linkPayload)
    if (changed) {
      markSchedulingVersion()
    }
    return changed
  }

  async function checkSchedulingRefresh({ refreshIfChanged = true } = {}) {
    await linkStore.fetchLinkState({ silent: true })
    const nextVersion = String(linkStore.scheduleVersion || '').trim()
    if (!nextVersion) return false
    if (!localVersion.value) {
      localVersion.value = nextVersion
      return false
    }

    const versionChanged = nextVersion !== localVersion.value
    localVersion.value = nextVersion

    if (versionChanged && refreshIfChanged && linkStore.isModuleDirty(moduleName) && typeof refresh === 'function') {
      await refresh()
      markSchedulingVersion()
      return true
    }
    return false
  }

  onMounted(async () => {
    await checkSchedulingRefresh({ refreshIfChanged: false })
    timerId = window.setInterval(() => {
      checkSchedulingRefresh({ refreshIfChanged: true }).catch((error) => {
        if (typeof onError === 'function') {
          onError(error)
        }
      })
    }, intervalMs)
  })

  onUnmounted(() => {
    if (timerId) {
      window.clearInterval(timerId)
      timerId = null
    }
  })

  return {
    checkSchedulingRefresh,
    markSchedulingVersion,
    ingestSchedulingLink,
  }
}

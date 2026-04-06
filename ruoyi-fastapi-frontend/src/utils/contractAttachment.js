import { getToken } from '@/utils/auth'

export function parseAttachmentList(value) {
  if (!value) {
    return []
  }
  const items = Array.isArray(value) ? value : String(value).split(',')
  return items
    .map((item) => {
      if (!item) {
        return null
      }
      if (typeof item === 'object') {
        const url = item.url || item.fileUrl || item.file_url || ''
        const name = item.name || item.fileName || item.file_name || extractFileName(url)
        return url || name ? { name: name || extractFileName(url), url } : null
      }
      const url = String(item).trim()
      return url ? { name: extractFileName(url), url } : null
    })
    .filter(Boolean)
}

export function extractFileName(value) {
  if (!value) {
    return ''
  }
  const normalized = String(value).split('?')[0].replace(/\\/g, '/')
  const rawName = normalized.substring(normalized.lastIndexOf('/') + 1)
  try {
    return decodeURIComponent(rawName)
  } catch (_error) {
    return rawName
  }
}

export function resolveAttachmentUrl(url) {
  if (!url) {
    return ''
  }
  if (/^https?:\/\//i.test(url)) {
    return url
  }
  const baseUrl = import.meta.env.VITE_APP_BASE_API || ''
  if (!baseUrl) {
    return url
  }
  return url.startsWith('/') ? `${baseUrl}${url}` : `${baseUrl}/${url}`
}

function isHttpUrl(url) {
  return /^https?:\/\//i.test(String(url || ''))
}

function shouldUseAuthenticatedFetch(url) {
  if (!url) {
    return false
  }
  if (!isHttpUrl(url)) {
    return true
  }
  const baseUrl = import.meta.env.VITE_APP_BASE_API || ''
  return !!baseUrl && String(url).startsWith(baseUrl)
}

export async function fetchAttachmentObjectUrl(url) {
  const targetUrl = resolveAttachmentUrl(url)
  if (!targetUrl) {
    return ''
  }
  if (!shouldUseAuthenticatedFetch(targetUrl)) {
    return targetUrl
  }

  const token = getToken()
  const response = await fetch(targetUrl, {
    method: 'GET',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: 'include',
  })
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    let payload = null
    try {
      payload = await response.json()
    } catch (_error) {
      payload = null
    }
    if (!response.ok || (payload && payload.success === false) || (payload && Number(payload.code) !== 200)) {
      throw new Error(payload?.msg || payload?.message || `附件访问失败(${response.status})`)
    }
  }
  if (!response.ok) {
    let errorText = `附件访问失败(${response.status})`
    try {
      errorText = await response.text()
    } catch (_error) {
      // ignore
    }
    throw new Error(errorText || `附件访问失败(${response.status})`)
  }
  const blob = await response.blob()
  return URL.createObjectURL(blob)
}

export function revokeAttachmentObjectUrl(url) {
  if (String(url || '').startsWith('blob:')) {
    URL.revokeObjectURL(url)
  }
}

export function getAttachmentExtension(attachment) {
  const fileName = extractFileName(attachment?.name || attachment?.url || '')
  const dotIndex = fileName.lastIndexOf('.')
  return dotIndex >= 0 ? fileName.substring(dotIndex + 1).toLowerCase() : ''
}

export function canPreviewAttachment(attachment) {
  return ['xls', 'xlsx', 'csv', 'txt', 'log', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg'].includes(
    getAttachmentExtension(attachment)
  )
}

export function isImageAttachment(attachment) {
  return ['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg'].includes(getAttachmentExtension(attachment))
}

export function isPdfAttachment(attachment) {
  return getAttachmentExtension(attachment) === 'pdf'
}

export async function openAttachment(attachment) {
  const targetUrl = await fetchAttachmentObjectUrl(attachment?.url)
  if (!targetUrl) {
    return false
  }
  const link = document.createElement('a')
  link.href = targetUrl
  link.target = '_blank'
  link.rel = 'noopener noreferrer'
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  if (String(targetUrl).startsWith('blob:')) {
    window.setTimeout(() => revokeAttachmentObjectUrl(targetUrl), 60 * 1000)
  }
  return true
}

export async function downloadAttachmentWithAuth(attachment) {
  const targetUrl = await fetchAttachmentObjectUrl(attachment?.url)
  if (!targetUrl) {
    return false
  }
  const link = document.createElement('a')
  link.href = targetUrl
  link.download = attachment?.name || extractFileName(attachment?.url) || 'attachment'
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  if (String(targetUrl).startsWith('blob:')) {
    window.setTimeout(() => revokeAttachmentObjectUrl(targetUrl), 60 * 1000)
  }
  return true
}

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

export function openAttachment(attachment) {
  const targetUrl = resolveAttachmentUrl(attachment?.url)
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
  return true
}

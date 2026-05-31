function escapeHtml(text) {
  return String(text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function renderRichText(text) {
  const safe = escapeHtml(text)
  return safe
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/`(.*?)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br>')
}

export function splitReasoningSteps(text) {
  const normalized = String(text || '').trim()
  if (!normalized) return []

  const paragraphs = normalized
    .split(/\n{2,}/)
    .map((item) => item.trim())
    .filter(Boolean)

  if (paragraphs.length > 1) return paragraphs

  const sentences = normalized
    .replace(/\n+/g, ' ')
    .split(/(?<=[。！？；])/)
    .map((item) => item.trim())
    .filter(Boolean)

  if (sentences.length <= 1) return [normalized]

  const steps = []
  let current = ''
  for (const sentence of sentences) {
    if (current.length >= 72) {
      steps.push(current.trim())
      current = sentence
      continue
    }
    current = current ? `${current} ${sentence}` : sentence
  }
  if (current) steps.push(current.trim())
  return steps
}

export function formatPreviewValue(value) {
  if (value === undefined || value === null || value === '') return '-'
  if (typeof value === 'boolean') return value ? '是' : '否'
  return String(value)
}


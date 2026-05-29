/**
 * 零件生产进度：状态与百分比需一致
 * pending → 0%；in_progress → 1–99%；completed → 100%
 */
export function normalizePartProgress(status, progressPct) {
  let s = status || 'pending'
  let p = Math.max(0, Math.min(100, Number(progressPct) || 0))

  if (s === 'pending') {
    if (p >= 100) return { status: 'completed', progress_pct: 100 }
    if (p > 0) return { status: 'in_progress', progress_pct: p }
    return { status: 'pending', progress_pct: 0 }
  }
  if (s === 'completed') {
    return { status: 'completed', progress_pct: 100 }
  }
  // in_progress
  if (p >= 100) return { status: 'completed', progress_pct: 100 }
  if (p <= 0) return { status: 'in_progress', progress_pct: 1 }
  return { status: 'in_progress', progress_pct: p }
}

export function onProgressStatusChange(status, currentPct) {
  if (status === 'pending') return { status: 'pending', progress_pct: 0 }
  if (status === 'completed') return { status: 'completed', progress_pct: 100 }
  const p = Number(currentPct) || 0
  if (p <= 0 || p >= 100) return { status: 'in_progress', progress_pct: p <= 0 ? 5 : 95 }
  return { status: 'in_progress', progress_pct: p }
}

export function onProgressPctChange(progressPct) {
  const p = Math.max(0, Math.min(100, Number(progressPct) || 0))
  if (p >= 100) return { status: 'completed', progress_pct: 100 }
  if (p <= 0) return { status: 'pending', progress_pct: 0 }
  return { status: 'in_progress', progress_pct: p }
}

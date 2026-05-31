function normalizeValue(value) {
  return String(value || '').trim()
}

export function normalizeExceptionPartLinks(rows = []) {
  return rows
    .map((row) => ({
      work_id: normalizeValue(row.work_id),
      part_id: normalizeValue(row.part_id),
      part_description: normalizeValue(row.part_description),
      mold_code: normalizeValue(row.mold_code),
      project_code: normalizeValue(row.project_code),
    }))
    .filter((row) => row.work_id && row.part_id)
}

export function buildWorkOrderOptions(rows = []) {
  const seen = new Set()
  return rows
    .filter((row) => {
      if (seen.has(row.work_id)) return false
      seen.add(row.work_id)
      return true
    })
    .map((row) => ({
      value: row.work_id,
      label: [row.work_id, row.mold_code, row.project_code].filter(Boolean).join(' / '),
    }))
}

export function buildPartOptions(rows = []) {
  const seen = new Set()
  return rows
    .filter((row) => {
      if (seen.has(row.part_id)) return false
      seen.add(row.part_id)
      return true
    })
    .map((row) => ({
      value: row.part_id,
      label:
        row.part_description && row.part_description !== row.part_id
          ? `${row.part_id} / ${row.part_description}`
          : row.part_id,
    }))
}

export function buildWorkOrderLinkQuery(search = '') {
  const query = {}
  const normalizedSearch = normalizeValue(search)
  if (normalizedSearch) {
    query.q = normalizedSearch
  }
  return query
}

export function buildPartLinkQuery({ search = '', workId = '', partId = '' } = {}) {
  const query = {}
  const normalizedSearch = normalizeValue(search)
  const normalizedWorkId = normalizeValue(workId)
  const normalizedPartId = normalizeValue(partId)

  if (normalizedSearch) {
    query.q = normalizedSearch
  }
  if (normalizedWorkId) {
    query.workId = normalizedWorkId
  }
  if (normalizedPartId) {
    query.partId = normalizedPartId
  }
  return query
}

export function reconcileSelectedPart(rows = [], workId = '', partId = '') {
  const normalizedWorkId = normalizeValue(workId)
  const normalizedPartId = normalizeValue(partId)
  if (!normalizedPartId) {
    return {
      workId: normalizedWorkId,
      partId: '',
    }
  }

  const scopedRows = normalizedWorkId
    ? rows.filter((row) => normalizeValue(row.work_id) === normalizedWorkId)
    : rows
  const validPartIds = new Set(scopedRows.map((row) => normalizeValue(row.part_id)).filter(Boolean))

  return {
    workId: normalizedWorkId,
    partId: validPartIds.has(normalizedPartId) ? normalizedPartId : '',
  }
}

export function deriveWorkOrderFromPart(rows = [], partId = '') {
  const normalizedPartId = normalizeValue(partId)
  if (!normalizedPartId) {
    return ''
  }
  const matched = rows.find((row) => normalizeValue(row.part_id) === normalizedPartId)
  return normalizeValue(matched?.work_id)
}


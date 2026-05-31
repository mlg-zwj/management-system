function normalizeValue(value) {
  if (value == null) return ''
  return String(value).trim()
}

export function buildOutsourceContextSnapshot(source = {}, overrides = {}) {
  const reference = normalizeValue(overrides.reference ?? source.reference)
  const order = normalizeValue(
    overrides.order
    ?? overrides.gongdan_id
    ?? source.order
    ?? source.gongdan_id
    ?? reference
  )
  const process = normalizeValue(
    overrides.process
    ?? overrides.process_label
    ?? source.process
    ?? source.process_label
  )
  const partCode = normalizeValue(
    overrides.part_code
    ?? overrides.part
    ?? overrides.item
    ?? source.part_code
    ?? source.part
    ?? source.item
  )
  const moldCode = normalizeValue(
    overrides.mold_code
    ?? overrides.mold
    ?? source.mold_code
    ?? source.mold
  )
  const projectCode = normalizeValue(
    overrides.project_code
    ?? overrides.project
    ?? source.project_code
    ?? source.project
  )

  return {
    ...source,
    ...overrides,
    reference,
    order,
    process,
    part_code: partCode,
    mold_code: moldCode,
    project_code: projectCode,
  }
}

export function buildOutsourceRequestPayload(context = {}, options = {}) {
  const snapshot = buildOutsourceContextSnapshot(context)
  const payload = {
    reference: snapshot.reference,
    confirm: true,
    create_outsource_order: Boolean(options.create_outsource_order),
    outsource_scope: normalizeValue(options.outsource_scope) || 'operation',
    process: snapshot.process || undefined,
    part_code: snapshot.part_code || undefined,
    mold_code: snapshot.mold_code || undefined,
    project_code: snapshot.project_code || undefined,
  }

  const reason = normalizeValue(options.reason)
  if (reason) {
    payload.reason = reason
  }

  if (options.supplier_id != null) {
    payload.supplier_id = options.supplier_id
  }

  const supplierName = normalizeValue(options.supplier_name)
  if (supplierName) {
    payload.supplier_name = supplierName
  }

  return payload
}

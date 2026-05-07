import { enrichProcurementCategory } from '@/utils/procurementMeta'

function safeText(value, fallback = '-') {
  const text = String(value ?? '').trim()
  return text || fallback
}

function safeNumber(value, fallback = 0) {
  const next = Number(value)
  return Number.isFinite(next) ? next : fallback
}

export function getMaterialDemandTypeLabel(row = {}) {
  if ((row.sourceType || '').startsWith('steel') || row.materialCategory === 'steel_plate') {
    return row.scopeType === 'shared_group' ? '共料板' : '独占料'
  }
  return '标准需求'
}

export function getMaterialDemandRowKey(row = {}) {
  return `${row.sourceType || 'unknown'}:${row.sourceId ?? row.id ?? ''}`
}

export function mapBomToMaterialDemandRow(row = {}, options = {}) {
  const enriched = enrichProcurementCategory(row, 'hardware_standard')
  const partId = row.partId ?? row.part_id
  const moldId = row.moldId ?? row.mold_id
  const partMeta = options.partMap?.[String(partId ?? '')] || {}
  const moldMeta = options.moldMap?.[String(moldId ?? '')] || {}
  const partNo = row.partNo ?? row.part_no ?? partMeta.partNo ?? options.partNo
  const partName = row.partName ?? row.part_name ?? partMeta.partName ?? options.partName
  return {
    ...enriched,
    sourceType: 'bom',
    sourceId: row.id ?? row.bomId ?? row.bom_id,
    rowKey: getMaterialDemandRowKey({ sourceType: 'bom', sourceId: row.id ?? row.bomId ?? row.bom_id }),
    demandTypeLabel: getMaterialDemandTypeLabel({ ...enriched, sourceType: 'bom' }),
    moldId: moldId ?? options.moldId,
    moldNo: row.moldNo ?? row.mold_no ?? moldMeta.moldNo ?? options.moldNo,
    moldName: row.moldName ?? row.mold_name ?? moldMeta.moldName ?? options.moldName,
    partId,
    partNo: safeText(partNo, row.partId ?? row.part_id ? '-' : '模具公共'),
    partName: safeText(partName, row.partId ?? row.part_id ? '-' : '模具公共物料'),
    materialDisplay: row.materialName ?? row.material_name ?? '-',
    specificationText: row.specification || '-',
    dimensionText: '-',
    quantity: safeNumber(row.quantity, 0),
    quantityText: row.quantity ?? '-',
    unit: row.unit || '-',
    stockQuantity: safeNumber(row.stockQuantity ?? row.stock_quantity, 0),
    shortageQuantity: safeNumber(row.shortageQuantity ?? row.shortage_quantity, 0),
    purchaseStatus: row.purchaseStatus ?? row.purchase_status ?? (Number(row.isPurchased ?? row.is_purchased ?? 0) === 1 ? '已请购' : '待采购'),
    expectedDate: row.expectedDate ?? row.expected_date,
    weight: undefined,
    linkedPartCount: 1,
    sharedGroupCode: '-',
    sourceLabel: 'BOM',
  }
}

export function mapRequirementToMaterialDemandRow(row = {}, options = {}) {
  const enriched = enrichProcurementCategory(
    {
      ...row,
      category: row.materialCategory ?? row.material_category ?? 'steel_plate',
    },
    'steel_plate'
  )
  const linkedParts = Array.isArray(row.linkedParts) ? row.linkedParts : Array.isArray(row.linked_parts) ? row.linked_parts : []
  const firstLinkedPart = linkedParts[0] || {}
  const moldId = row.moldId ?? row.mold_id
  const moldMeta = options.moldMap?.[String(moldId ?? '')] || {}
  const displayPartId = row.displayPartId ?? row.display_part_id
  const displayPartNo = row.displayPartCode ?? row.display_part_code
  const displayPartName = row.displayPartName ?? row.display_part_name
  return {
    ...enriched,
    sourceType: 'steel_requirement',
    sourceId: row.id,
    rowKey: getMaterialDemandRowKey({ sourceType: 'steel_requirement', sourceId: row.id }),
    demandTypeLabel: getMaterialDemandTypeLabel({ ...enriched, sourceType: 'steel_requirement', scopeType: row.scopeType }),
    moldId: moldId ?? options.moldId,
    moldNo: row.moldNo ?? row.mold_no ?? moldMeta.moldNo ?? options.moldNo,
    moldName: row.moldName ?? row.mold_name ?? moldMeta.moldName ?? options.moldName,
    partId: displayPartId ?? row.partId ?? row.part_id ?? firstLinkedPart.partId,
    materialId: row.materialId ?? row.material_id,
    materialNo: row.materialNo ?? row.material_no,
    materialName: row.materialName ?? row.material_name,
    partNo: safeText(displayPartNo ?? row.partNo ?? row.part_no ?? firstLinkedPart.partNo ?? firstLinkedPart.sourcePartCode ?? row.boardPartCode),
    partName: safeText(displayPartName ?? row.partName ?? row.part_name ?? firstLinkedPart.partName ?? firstLinkedPart.sourcePartName ?? row.boardPartName),
    materialDisplay: row.materialName || '-',
    specificationText: row.materialSpecification ?? row.material_specification ?? '-',
    dimensionText: [row.length, row.width, row.height].filter((item) => item !== undefined && item !== null && item !== '').join(' × ') || '-',
    quantity: safeNumber(row.quantity ?? row.requiredQuantity ?? row.required_quantity, 0),
    quantityText: row.quantity ?? row.requiredQuantity ?? row.required_quantity ?? '-',
    unit: row.unit || '张',
    stockQuantity: safeNumber(row.stockQuantity ?? row.stock_quantity ?? row.assignedQuantity ?? row.assigned_quantity, 0),
    shortageQuantity: safeNumber(row.shortageQuantity ?? row.shortage_quantity, 0),
    assignedQuantity: safeNumber(row.assignedQuantity ?? row.assigned_quantity, 0),
    allocatedQuantity: safeNumber(row.allocatedQuantity ?? row.allocated_quantity ?? row.assignedQuantity ?? row.assigned_quantity, 0),
    availableQuantity: safeNumber(row.availableQuantity ?? row.available_quantity, 0),
    unassignedQuantity: safeNumber(row.unassignedQuantity ?? row.unassigned_quantity, 0),
    reservedQuantity: safeNumber(row.reservedQuantity ?? row.reserved_quantity, 0),
    requestedQuantity: safeNumber(row.requestedQuantity ?? row.requested_quantity, 0),
    orderedQuantity: safeNumber(row.orderedQuantity ?? row.ordered_quantity, 0),
    inboundQuantity: safeNumber(row.inboundQuantity ?? row.inbound_quantity, 0),
    openPurchaseQuantity: safeNumber(row.openPurchaseQuantity ?? row.open_purchase_quantity, 0),
    pendingPurchaseQuantity: safeNumber(row.pendingPurchaseQuantity ?? row.pending_purchase_quantity, 0),
    purchaseStatus: row.purchaseStatus ?? row.purchase_status ?? '-',
    expectedDate: row.expectedDate ?? row.expected_date,
    weight: row.weight,
    linkedPartCount: linkedParts.length || 1,
    sharedGroupCode: row.sharedGroupCode || '-',
    sourceLabel: '钢料需求',
    scopeType: row.scopeType,
    linkedParts,
    boardPartCode: row.boardPartCode,
    boardPartName: row.boardPartName,
    displayPartId,
    displayPartCode: displayPartNo,
    displayPartName,
    isBoardRow: row.isBoardRow,
  }
}

export function mergeMaterialDemandRows({ bomRows = [], requirementRows = [], options = {} } = {}) {
  return [
    ...bomRows.map((row) => mapBomToMaterialDemandRow(row, options)),
    ...requirementRows.map((row) => mapRequirementToMaterialDemandRow(row, options)),
  ]
}

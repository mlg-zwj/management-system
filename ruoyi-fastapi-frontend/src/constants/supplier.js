/** 分类存储分隔符（与历史数据「快丝/中丝/慢丝」一致） */
export const CATEGORY_SEPARATOR = '/'

/** 加工方分类选项 */
export const SUPPLIER_CATEGORY_OPTIONS = [
  { label: '钢料', value: '钢料' },
  { label: '全工序', value: '全工序' },
  { label: '五金', value: '五金' },
  { label: '塑料', value: '塑料' },
  { label: '快丝', value: '快丝' },
  { label: '中丝', value: '中丝' },
  { label: '慢丝', value: '慢丝' },
  { label: '钣金', value: '钣金' },
  { label: '全加工零件', value: '全加工零件' },
  { label: '模架', value: '模架' },
]

const LEGACY_WIRE_COMBO = '快丝/中丝/慢丝'
const WIRE_ITEMS = ['快丝', '中丝', '慢丝']

/** 库表字符串 → 多选数组 */
export function parseCategoryList(categoryStr) {
  if (!categoryStr) return []
  const raw = String(categoryStr).trim()
  if (raw === LEGACY_WIRE_COMBO) return [...WIRE_ITEMS]
  const parts = raw.split(/[/、,，]/).map((s) => s.trim()).filter(Boolean)
  return [...new Set(parts)]
}

/** 多选数组 → 库表字符串 */
export function formatCategoryList(list) {
  if (!list?.length) return undefined
  const uniq = [...new Set(list.map((s) => String(s).trim()).filter(Boolean))]
  return uniq.join(CATEGORY_SEPARATOR)
}

/** 合并已选但不在标准列表中的项（兼容旧数据） */
export function buildCategoryOptions(selected = []) {
  const opts = [...SUPPLIER_CATEGORY_OPTIONS]
  const known = new Set(opts.map((o) => o.value))
  for (const item of selected) {
    if (item && !known.has(item)) {
      opts.push({ label: item, value: item })
      known.add(item)
    }
  }
  return opts
}

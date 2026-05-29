import { pcaTextArr } from 'element-china-area-data'

/** 省市区级联选项（文本值，与库表 province/city/district 一致） */
export const regionOptions = pcaTextArr

export const regionCascaderProps = {
  value: 'value',
  label: 'label',
  children: 'children',
  expandTrigger: 'hover',
}

/** 去掉行政区划后缀，便于与历史数据匹配 */
export function normalizeRegionName(name) {
  return (name || '')
    .replace(/(省|市|自治区|壮族|回族|维吾尔|特别行政区|地区|盟|自治州|县|区)$/g, '')
    .trim()
}

function matchNode(node, target) {
  if (!target) return false
  const a = normalizeRegionName(node.label || node.value)
  const b = normalizeRegionName(target)
  return a === b || (node.label || node.value) === target
}

/** 根据省/市/区文本还原级联选中路径 */
export function regionPathFromFields(province, city, district) {
  if (!province) return []
  const path = []
  const prov = regionOptions.find((p) => matchNode(p, province))
  if (!prov) return [province, city, district].filter(Boolean)
  path.push(prov.value)
  if (!city) return path
  const cityNode = (prov.children || []).find((c) => matchNode(c, city))
  if (!cityNode) return [...path, city, district].filter(Boolean)
  path.push(cityNode.value)
  if (!district) return path
  const distNode = (cityNode.children || []).find((d) => matchNode(d, district))
  path.push(distNode ? distNode.value : district)
  return path
}

/** 级联路径拆分为省、市、区 */
export function fieldsFromRegionPath(path) {
  if (!path || !path.length) {
    return { province: undefined, city: undefined, district: undefined }
  }
  return {
    province: path[0],
    city: path[1],
    district: path[2],
  }
}

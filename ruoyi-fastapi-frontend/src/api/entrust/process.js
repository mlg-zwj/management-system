import request from '@/utils/request'

/** 工序代码字典（来自 Excel 常规工序） */
export function listProcessCodes() {
  return request({ url: '/entrust/process/codes', method: 'get' })
}

/** 常用工艺路线（来自 Excel 工艺历史） */
export function listProcessRoutes(params) {
  return request({ url: '/entrust/process/routes', method: 'get', params })
}

/** 解析路线字符串，如 M-WC-QC */
export function explainProcessRoute(route) {
  return request({ url: '/entrust/process/explain', method: 'get', params: { route } })
}

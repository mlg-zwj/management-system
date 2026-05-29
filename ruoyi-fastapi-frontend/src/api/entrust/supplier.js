import request from '@/utils/request'

// 查询加工方列表
export function listSupplier(query) {
  return request({
    url: '/entrust/supplier/list',
    method: 'get',
    params: query
  })
}

// 查询加工方详情
export function getSupplier(supplierId) {
  return request({
    url: '/entrust/supplier/' + supplierId,
    method: 'get'
  })
}

// 新增加工方
export function addSupplier(data) {
  return request({
    url: '/entrust/supplier',
    method: 'post',
    data: data
  })
}

// 修改加工方
export function updateSupplier(supplierId, data) {
  return request({
    url: '/entrust/supplier/' + supplierId,
    method: 'put',
    data: data
  })
}

// 删除加工方
export function delSupplier(supplierId) {
  return request({
    url: '/entrust/supplier/' + supplierId,
    method: 'delete'
  })
}

// 获取加工方能力标签
export function getCapabilities(supplierId) {
  return request({
    url: '/entrust/supplier/' + supplierId + '/capabilities',
    method: 'get'
  })
}

// 设置加工方能力标签（传入 process_code_ids 数字数组）
export function setCapabilities(supplierId, processCodeIds) {
  return request({
    url: '/entrust/supplier/' + supplierId + '/capabilities',
    method: 'put',
    data: processCodeIds
  })
}

// 获取当前登录加工方的信息
export function getCurrentSupplierProfile() {
  return request({
    url: '/entrust/supplier/current/profile',
    method: 'get'
  })
}

// 关联加工方登录账号
export function linkSupplierUser(supplierId, userId) {
  return request({
    url: '/entrust/supplier/' + supplierId + '/link-user',
    method: 'post',
    data: { user_id: userId }
  })
}

// ===== 分类→工序映射表 =====

// 获取映射列表
export function listCategoryMapping() {
  return request({
    url: '/entrust/category-mapping/list',
    method: 'get'
  })
}

// 新增映射
export function addCategoryMapping(data) {
  return request({
    url: '/entrust/category-mapping',
    method: 'post',
    data: data
  })
}

// 修改映射
export function updateCategoryMapping(id, data) {
  return request({
    url: '/entrust/category-mapping/' + id,
    method: 'put',
    data: data
  })
}

// 删除映射
export function delCategoryMapping(id) {
  return request({
    url: '/entrust/category-mapping/' + id,
    method: 'delete'
  })
}

// 全量同步所有供应商能力
export function syncAllCapabilities() {
  return request({
    url: '/entrust/category-mapping/sync-all',
    method: 'post'
  })
}

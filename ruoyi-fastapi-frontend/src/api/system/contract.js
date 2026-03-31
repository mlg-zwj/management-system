import request from '@/utils/request'
import { parseStrEmpty } from "@/utils/ruoyi";
import { download } from '@/utils/request'

// 查询合同列表
export function listContract(query) {
  return request({
    url: '/system/contract/list',
    method: 'get',
    params: query
  })
}

// 查询合同详细
export function getContract(contractId) {
  return request({
    url: '/system/contract/' + parseStrEmpty(contractId),
    method: 'get'
  })
}

// 根据合同编号查询合同详细
export function getContractByNo(contractNo) {
  return request({
    url: '/system/contract/detail/no/' + parseStrEmpty(contractNo),
    method: 'get'
  })
}

// 新增合同
export function addContract(data) {
  return request({
    url: '/system/contract',
    method: 'post',
    data: data
  })
}

// 修改合同
export function updateContract(data) {
  return request({
    url: '/system/contract',
    method: 'put',
    data: data
  })
}

// 删除合同
export function delContract(contractId) {
  return request({
    url: '/system/contract/' + contractId,
    method: 'delete'
  })
}

// 导出合同
export function exportContract(data, filename) {
  return download('/system/contract/export', data, filename)
}
// 查询合同变更记录列表
export function listContractChange(contractId) {
  return request({
    url: '/system/contract/change/list/' + contractId,
    method: 'get'
  })
}

// 新增合同变更记录
export function addContractChange(data) {
  return request({
    url: '/system/contract/change',
    method: 'post',
    data: data
  })
}

// 修改合同变更记录
export function updateContractChange(data) {
  return request({
    url: '/system/contract/change',
    method: 'put',
    data: data
  })
}

// 删除合同变更记录
export function delContractChange(changeId) {
  return request({
    url: '/system/contract/change/' + changeId,
    method: 'delete'
  })
}

// 查询合同变更记录详细
export function getContractChange(changeId) {
  return request({
    url: '/system/contract/change/' + changeId,
    method: 'get'
  })
}

// 预览合同附件
export function previewContractAttachment(resource) {
  return request({
    url: '/system/contract/attachment/preview',
    method: 'get',
    params: { resource }
  })
}

// 查询付款计划列表
export function listPaymentPlan(contractId) {
  return request({
    url: '/system/contract/paymentPlan/list/' + contractId,
    method: 'get'
  })
}

// 新增付款计划
export function addPaymentPlan(data) {
  return request({
    url: '/system/contract/paymentPlan',
    method: 'post',
    data: data
  })
}

// 修改付款计划
export function updatePaymentPlan(data) {
  return request({
    url: '/system/contract/paymentPlan',
    method: 'put',
    data: data
  })
}

// 删除付款计划
export function delPaymentPlan(planId) {
  return request({
    url: '/system/contract/paymentPlan/' + planId,
    method: 'delete'
  })
}

// 查询付款记录列表
export function listPaymentRecord(contractId) {
  return request({
    url: '/system/contract/paymentRecord/list/' + contractId,
    method: 'get'
  })
}

// 新增付款记录
export function addPaymentRecord(data) {
  return request({
    url: '/system/contract/paymentRecord',
    method: 'post',
    data: data
  })
}

// 修改付款记录
export function updatePaymentRecord(data) {
  return request({
    url: '/system/contract/paymentRecord',
    method: 'put',
    data: data
  })
}

// 删除付款记录
export function delPaymentRecord(recordId) {
  return request({
    url: '/system/contract/paymentRecord/' + recordId,
    method: 'delete'
  })
}

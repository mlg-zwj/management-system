import request from '@/utils/request'

export function listProcessDefinition(query) {
  return request({
    url: '/workflow/process/list',
    method: 'get',
    params: query
  })
}

export function getProcessDefinition(processId) {
  return request({
    url: '/workflow/process/' + processId,
    method: 'get'
  })
}

export function getProcessLaunchConfig(processCode) {
  return request({
    url: '/workflow/process/' + processCode + '/launchConfig',
    method: 'get'
  })
}

export function addProcessDefinition(data) {
  return request({
    url: '/workflow/process',
    method: 'post',
    data: data
  })
}

export function updateProcessDefinition(data) {
  return request({
    url: '/workflow/process',
    method: 'put',
    data: data
  })
}

export function delProcessDefinition(ids) {
  return request({
    url: '/workflow/process',
    method: 'delete',
    data: { ids: ids }
  })
}

export function startProcess(data) {
  return request({
    url: '/workflow/start',
    method: 'post',
    data: data
  })
}

export function approve(data) {
  return request({
    url: '/workflow/approve',
    method: 'post',
    data: data
  })
}

export function cancelProcess(instanceId) {
  return request({
    url: '/workflow/cancel/' + instanceId,
    method: 'post'
  })
}

export function getMyTodoList(query) {
  return request({
    url: '/workflow/myTodo',
    method: 'get',
    params: query
  })
}

export function getWorkbenchReminderAck(signature, itemKeys = []) {
  return request({
    url: '/workflow/workbenchReminder/ack',
    method: 'get',
    params: { signature, itemKeys: itemKeys.join(',') }
  })
}

export function acknowledgeWorkbenchReminderAck(signature, itemKeys = []) {
  return request({
    url: '/workflow/workbenchReminder/ack',
    method: 'post',
    data: { signature, itemKeys },
    headers: { repeatSubmit: false },
    showError: false
  })
}

export function getMyApplicationList(query) {
  return request({
    url: '/workflow/myApplication',
    method: 'get',
    params: query
  })
}

export function getMyCcList(query) {
  return request({
    url: '/workflow/myCc',
    method: 'get',
    params: query
  })
}

export function getRoleUsers(roleId) {
  return request({
    url: '/workflow/roles/' + roleId + '/users',
    method: 'get'
  })
}

export function getApprovalRecords(instanceId) {
  return request({
    url: '/workflow/records/' + instanceId,
    method: 'get'
  })
}

export function getProcessInstanceDetail(instanceId) {
  return request({
    url: '/workflow/instance/' + instanceId,
    method: 'get'
  })
}

export function getBusinessProcessProgress(businessType, businessId) {
  return request({
    url: `/workflow/business/${businessType}/${businessId}/progress`,
    method: 'get',
    showError: false
  })
}

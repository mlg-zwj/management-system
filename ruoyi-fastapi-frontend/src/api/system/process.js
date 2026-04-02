import request from "@/utils/request";

export function listProcess(query) {
  return request({
    url: "/system/process/list",
    method: "get",
    params: query,
  });
}

export function getProcess(processId) {
  return request({
    url: `/system/process/${processId}`,
    method: "get",
  });
}

export function addProcess(data) {
  return request({
    url: "/system/process",
    method: "post",
    data,
  });
}

export function updateProcess(data) {
  return request({
    url: "/system/process",
    method: "put",
    data,
  });
}

export function delProcess(processId) {
  return request({
    url: `/system/process/${processId}`,
    method: "delete",
  });
}

export function getProcessOperations(processId) {
  return request({
    url: `/system/process/${processId}/operations`,
    method: "get",
  });
}

export function updateProcessOperations(processId, data) {
  return request({
    url: `/system/process/${processId}/operations`,
    method: "put",
    data,
  });
}

export function getAllProcessNumbers() {
  return request({
    url: "/system/process/numbers/all",
    method: "get",
  });
}

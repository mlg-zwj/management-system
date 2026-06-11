import request from "@/utils/request";

export function listProcurementConversation(params, config = {}) {
  return request({
    url: "/ai/procurement-conversation/list",
    method: "get",
    params,
    ...config,
  });
}

export function getProcurementConversation(id, config = {}) {
export function createProcurementConversationHandoff() {
  return request({
    url: "/ai/procurement-conversation/handoff",
    method: "post",
    headers: { repeatSubmit: false },
  });
}

export function getProcurementConversation(id) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id),
    method: "get",
    ...config,
  });
}

export function updateProcurementConversationStatus(id, data, config = {}) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/status",
    method: "put",
    data,
    ...config,
  });
}

export function listProcurementConversationMessages(id, config = {}) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
    ...config,
  });
}

export function sendProcurementConversationMessage(id, data, config = {}) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
    ...config,
  });
}

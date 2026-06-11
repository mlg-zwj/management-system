import request from "@/utils/request";

export function listProcurementConversation(params) {
  return request({
    url: "/ai/procurement-conversation/list",
    method: "get",
    params,
  });
}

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
  });
}

export function updateProcurementConversationStatus(id, data) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/status",
    method: "put",
    data,
  });
}

export function listProcurementConversationMessages(id) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
  });
}

export function sendProcurementConversationMessage(id, data) {
  return request({
    url: "/ai/procurement-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
  });
}

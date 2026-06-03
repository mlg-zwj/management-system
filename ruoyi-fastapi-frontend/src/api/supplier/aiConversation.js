import request from "@/utils/request";

export function resolveSupplierAiConversation(data) {
  return request({
    url: "/supplier/ai-conversation/resolve",
    method: "post",
    data,
  });
}

export function listSupplierAiConversation(params) {
  return request({
    url: "/supplier/ai-conversation/list",
    method: "get",
    params,
  });
}

export function getSupplierAiConversation(id) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id),
    method: "get",
  });
}

export function listSupplierAiConversationMessages(id) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
  });
}

export function sendSupplierAiConversationMessage(id, data) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
  });
}

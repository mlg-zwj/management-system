import request from "@/utils/request";

export function resolvePurchaseAiConversation(data) {
  return request({
    url: "/purchase/ai-conversation/resolve",
    method: "post",
    data,
  });
}

export function listPurchaseAiConversation(params) {
  return request({
    url: "/purchase/ai-conversation/list",
    method: "get",
    params,
  });
}

export function getPurchaseAiConversation(id) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id),
    method: "get",
  });
}

export function listPurchaseAiConversationMessages(id) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
  });
}

export function sendPurchaseAiConversationMessage(id, data) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
  });
}

export function awardPurchaseAiConversation(id) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/award",
    method: "post",
  });
}

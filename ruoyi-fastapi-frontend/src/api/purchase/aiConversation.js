import request from "@/utils/request";

export function resolvePurchaseAiConversation(data, config = {}) {
  return request({
    url: "/purchase/ai-conversation/resolve",
    method: "post",
    data,
    ...config,
  });
}

export function listPurchaseAiConversation(params, config = {}) {
  return request({
    url: "/purchase/ai-conversation/list",
    method: "get",
    params,
    ...config,
  });
}

export function getPurchaseAiConversation(id, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id),
    method: "get",
    ...config,
  });
}

export function listPurchaseAiConversationMessages(id, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
    ...config,
  });
}

export function sendPurchaseAiConversationMessage(id, data, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
    ...config,
  });
}

export function awardPurchaseAiConversation(id, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/award",
    method: "post",
    ...config,
  });
}

export function confirmPurchaseAiConversationOrder(id, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/confirm-order",
    method: "post",
    ...config,
  });
}

export function rejectPurchaseAiConversationOrder(id, data, config = {}) {
  return request({
    url: "/purchase/ai-conversation/" + encodeURIComponent(id) + "/reject-order",
    method: "post",
    data,
    ...config,
  });
}

export function purchaseAiConversationDocumentUrl(documentId) {
  const baseUrl = import.meta.env.VITE_APP_BASE_API || "";
  return baseUrl + "/purchase/ai-conversation/documents/" + encodeURIComponent(documentId) + "/download";
}

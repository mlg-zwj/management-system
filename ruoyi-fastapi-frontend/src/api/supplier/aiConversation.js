import request from "@/utils/request";

export function resolveSupplierAiConversation(data, config = {}) {
  return request({
    url: "/supplier/ai-conversation/resolve",
    method: "post",
    data,
    ...config,
  });
}

export function listSupplierAiConversation(params, config = {}) {
  return request({
    url: "/supplier/ai-conversation/list",
    method: "get",
    params,
    ...config,
  });
}

export function getSupplierAiConversation(id, config = {}) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id),
    method: "get",
    ...config,
  });
}

export function listSupplierAiConversationMessages(id, config = {}) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "get",
    ...config,
  });
}

export function sendSupplierAiConversationMessage(id, data, config = {}) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/messages",
    method: "post",
    data,
    ...config,
  });
}

export function syncSupplierAiConversationActiveOrders(config = {}) {
  return request({
    url: "/supplier/ai-conversation/sync-active-orders",
    method: "post",
    ...config,
  });
}

export function uploadSupplierAiConversationFile(id, file, config = {}) {
  const data = new FormData();
  data.append("file", file);
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/files",
    method: "post",
    data,
    headers: { "Content-Type": "multipart/form-data" },
    ...config,
  });
}

export function confirmSupplierAiConversationQuoteDraft(id, data, config = {}) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/quote-draft/confirm",
    method: "post",
    data,
    ...config,
  });
}

export function confirmSupplierAiConversationOrder(id, data, config = {}) {
  return request({
    url: "/supplier/ai-conversation/" + encodeURIComponent(id) + "/order-confirm",
    method: "post",
    data,
    timeout: 60000,
    ...config,
  });
}

export function supplierAiConversationDocumentUrl(documentId) {
  const baseUrl = import.meta.env.VITE_APP_BASE_API || "";
  return baseUrl + "/supplier/ai-conversation/documents/" + encodeURIComponent(documentId) + "/download";
}

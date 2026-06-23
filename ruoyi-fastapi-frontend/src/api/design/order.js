import request from "@/utils/request";

export function listDesignOrder(query) {
  return request({
    url: "/design/order/list",
    method: "get",
    params: query,
  });
}

export function getDesignOrderDetail(requestId) {
  return request({
    url: `/design/order/${requestId}`,
    method: "get",
  });
}

export function approveDesignOrder(requestId) {
  return request({
    url: `/design/order/${requestId}/approve`,
    method: "post",
  });
}

export function resubmitDesignOrder(requestId) {
  return request({
    url: `/design/order/${requestId}/resubmit`,
    method: "post",
  });
}

export function deleteDesignOrder(requestId) {
  return request({
    url: `/design/order/${requestId}`,
    method: "delete",
  });
}

export function updateDesignOrderItem(detailId, data) {
  return request({
    url: `/design/order/item/${detailId}`,
    method: "put",
    data,
  });
}

export function saveDesignOrderItemScrapDecision(detailId, data) {
  return request({
    url: `/design/order/item/${detailId}/scrap-decision`,
    method: "post",
    data,
  });
}

export function saveDesignOrderDraftItemScrapDecision(draftId, seq, data) {
  return request({
    url: `/design/order/draft/${draftId}/item/${seq}/scrap-decision`,
    method: "post",
    data,
  });
}

export function releaseDesignOrderItemScrapDecision(detailId) {
  return request({
    url: `/design/order/item/${detailId}/scrap-release`,
    method: "post",
  });
}

export function releaseDesignOrderDraftItemScrapDecision(draftId, seq) {
  return request({
    url: `/design/order/draft/${draftId}/item/${seq}/scrap-release`,
    method: "post",
  });
}

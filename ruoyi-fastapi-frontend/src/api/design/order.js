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

export function updateDesignOrderItem(detailId, data) {
  return request({
    url: `/design/order/item/${detailId}`,
    method: "put",
    data,
  });
}

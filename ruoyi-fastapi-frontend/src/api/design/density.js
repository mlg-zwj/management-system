import request from "@/utils/request";

export function listDesignDensity(query) {
  return request({
    url: "/design/density/list",
    method: "get",
    params: query,
  });
}

export function getDesignDensity(id) {
  return request({
    url: `/design/density/${id}`,
    method: "get",
  });
}

export function addDesignDensity(data) {
  return request({
    url: "/design/density",
    method: "post",
    data,
  });
}

export function updateDesignDensity(id, data) {
  return request({
    url: `/design/density/${id}`,
    method: "put",
    data,
  });
}

export function delDesignDensity(id) {
  return request({
    url: `/design/density/${id}`,
    method: "delete",
  });
}

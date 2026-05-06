import request from "@/utils/request";

export function parseDesignUpload(formData) {
  return request({
    url: "/design/upload/parse",
    method: "post",
    data: formData,
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function validateDesignUpload(data) {
  return request({
    url: "/design/upload/ai-check",
    method: "post",
    data,
  });
}

export function confirmDesignUploadImport(data) {
  return request({
    url: "/design/upload/confirm-import",
    method: "post",
    data,
  });
}

export function submitDesignUploadChange(data) {
  return request({
    url: "/design/upload/change-submit",
    method: "post",
    data,
  });
}

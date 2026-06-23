import request from "@/utils/request";

export function parseDesignUpload(formData) {
  return request({
    url: "/design/upload/parse",
    method: "post",
    data: formData,
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 15 * 60 * 1000,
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

export function previewStandardDrawing(fileName) {
  return request({
    url: "/design/upload/standard-drawing-preview",
    method: "get",
    params: { fileName },
    responseType: "blob",
  });
}

export function previewMisumiDrawing(category, fileName) {
  return request({
    url: "/design/upload/misumi-drawing-preview",
    method: "get",
    params: { category, fileName },
    responseType: "blob",
  });
}

export function uploadMoldRepairDrawing(formData) {
  return request({
    url: "/design/upload/mold-repair",
    method: "post",
    data: formData,
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 600000,
  });
}

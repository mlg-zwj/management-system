import request from '@/utils/request'

// 图纸列表
export function listDrawings(params) {
  return request({
    url: '/entrust/drawing/list',
    method: 'get',
    params,
  })
}

/** 图纸库中所有模具编号（下拉选项） */
export function listDrawingMoldCodes(params) {
  return request({
    url: '/entrust/drawing/mold-codes',
    method: 'get',
    params,
  })
}

/** 委外项目下拉（图纸查看） */
export function listDrawingProjectOptions() {
  return request({
    url: '/entrust/drawing/project-options',
    method: 'get',
  })
}

/** 图纸库零件编号（下拉选项，可按模具筛选） */
export function listDrawingPartCodes(params) {
  return request({
    url: '/entrust/drawing/part-codes',
    method: 'get',
    params,
  })
}

/** 加工方图纸列表（默认仅展示收到的询价相关模具） */
export function listProcessorDrawings(params) {
  return request({
    url: '/entrust/drawing/list',
    method: 'get',
    params: { ...params, for_processor: true },
  })
}

// 批量查找图纸
export function lookupDrawings(data) {
  return request({
    url: '/entrust/drawing/lookup',
    method: 'post',
    data,
  })
}

// 手动拆图
export function manualSplit(data) {
  return request({
    url: '/entrust/drawing/split',
    method: 'post',
    data,
  })
}

// 预览原图零件列表
export function previewAssembly(moldCode) {
  return request({
    url: `/entrust/drawing/preview/${moldCode}`,
    method: 'get',
  })
}

// 下载图纸
export function downloadDrawing(drawingId) {
  return `/entrust/drawing/download/${drawingId}`
}

/** 预览图纸（后端返回 DXF，DWG 自动转换） */
export function previewDrawingFileUrl(drawingId) {
  return `/entrust/drawing/preview-file/${drawingId}`
}

/** 批量打包下载图纸（返回相对 API 路径，需自行 fetch） */
export function downloadDrawingsBatchUrl(drawingIds, zipName) {
  const ids = Array.isArray(drawingIds) ? drawingIds.join(',') : drawingIds
  const params = new URLSearchParams({ ids })
  if (zipName) params.set('name', zipName)
  return `/entrust/drawing/download-batch?${params.toString()}`
}

// 删除图纸
export function deleteDrawing(drawingId) {
  return request({
    url: `/entrust/drawing/${drawingId}`,
    method: 'delete',
  })
}

/** 下载询价单合并图纸 */
export function downloadMergedDrawingUrl(inquiryId) {
  return `/entrust/inquiry/${inquiryId}/merged-drawing`
}

/** 下载3D图纸（PRT） */
export function download3dDrawingUrl(drawingId) {
  return `/entrust/drawing/download-3d/${drawingId}`
}

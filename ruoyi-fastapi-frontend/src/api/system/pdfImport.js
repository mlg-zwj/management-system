import request from '@/utils/request'

// 上传PDF文件
export function uploadPdf(file, onProgress) {
  const formData = new FormData()
  formData.append('file', file)
  
  return request({
    url: '/system/contract/pdf/upload',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: onProgress
  })
}

// 获取已上传的PDF文件列表
export function listPdfFiles() {
  return request({
    url: '/system/contract/pdf/files',
    method: 'get'
  })
}

// OCR提取PDF内容
export function extractPdf(filename) {
  const formData = new FormData()
  formData.append('filename', filename)
  
  return request({
    url: '/system/contract/pdf/extract',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// LLM分析PDF内容
export function analyzePdf(ocrResult) {
  return request({
    url: '/system/contract/pdf/analyze',
    method: 'post',
    data: ocrResult
  })
}

// 完整处理PDF（OCR+LLM+Excel）
export function processPdf(filename) {
  const formData = new FormData()
  formData.append('filename', filename)
  
  return request({
    url: '/system/contract/pdf/process',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 2400000  // 2400秒超时，OCR和LLM处理需要较长时间
  })
}

// 获取Excel文件列表
export function listExcelFiles() {
  return request({
    url: '/system/contract/pdf/excel/list',
    method: 'get'
  })
}

// 上传Excel文件
export function uploadExcel(file, onProgress) {
  const formData = new FormData()
  formData.append('file', file)

  return request({
    url: '/system/contract/pdf/excel/upload',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: onProgress
  })
}

// 将聊天附件中的Excel文件准备到导入目录
export function prepareChatExcelAttachment(attachmentPath) {
  const formData = new FormData()
  formData.append('attachment_path', attachmentPath)

  return request({
    url: '/system/contract/pdf/excel/prepare-chat-attachment',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 预览Excel文件内容
export function previewExcel(filename) {
  return request({
    url: '/system/contract/pdf/excel/preview/' + filename,
    method: 'get'
  })
}

// 导入解析后的Excel数据
export function importExcelData(filename, extra = {}) {
  const formData = new FormData()
  formData.append('filename', filename)
  if (extra.pdfFilename) {
    formData.append('pdf_filename', extra.pdfFilename)
  }
  if (extra.excelFilename) {
    formData.append('excel_filename', extra.excelFilename)
  }

  return request({
    url: '/system/contract/pdf/excel/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 120000
  })
}

// 下载Excel文件
export function downloadExcel(filename) {
  return request({
    url: '/system/contract/pdf/excel/' + filename,
    method: 'get',
    responseType: 'blob'
  })
}

// 删除PDF文件
export function deletePdfFile(filename) {
  return request({
    url: '/system/contract/pdf/file/' + filename,
    method: 'delete'
  })
}

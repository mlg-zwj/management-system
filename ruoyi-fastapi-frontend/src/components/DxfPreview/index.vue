<template>
  <el-dialog
    v-model="dialogVisible"
    :title="title"
    width="92%"
    top="4vh"
    destroy-on-close
    class="dxf-preview-dialog"
    @closed="handleClosed"
  >
    <div v-loading="loading" :element-loading-text="progressText" class="dxf-preview-body">
      <div ref="containerRef" class="dxf-preview-canvas" />
      <el-alert v-if="errorMsg" type="error" :title="errorMsg" show-icon :closable="false" class="dxf-preview-error" />
    </div>
    <template #footer>
      <el-button @click="dialogVisible = false">关闭</el-button>
      <el-button type="primary" :disabled="!canFit" @click="fitView">适应窗口</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { DxfViewer } from 'dxf-viewer'
import * as THREE from 'three'
import { getToken } from '@/utils/auth'
// 拉丁数字/符号优先等宽字体（公差表列对齐），再拉丁比例字体，最后中文
import notoSansMono from '@fontsource/noto-sans-mono/files/noto-sans-mono-latin-400-normal.woff?url'
import notoSansLatin from '@fontsource/noto-sans/files/noto-sans-latin-400-normal.woff?url'
import notoSansSc from '@fontsource/noto-sans-sc/files/noto-sans-sc-chinese-simplified-400-normal.woff?url'

function publicFontUrl(name) {
  const base = import.meta.env.BASE_URL || '/'
  return new URL(`fonts/${name}`, new URL(base, window.location.origin)).href
}

/** dxf-viewer 按顺序查找字形：等宽数字 → 拉丁 → CAD 符号 → 简体中文 */
const PREVIEW_FONTS = [
  notoSansMono,
  notoSansLatin,
  publicFontUrl('seguisym.ttf'),
  notoSansSc,
]

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  drawingId: { type: [Number, String], default: null },
  fileName: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const title = computed(() => {
  const name = props.fileName || '图纸'
  return `预览 — ${name}`
})

const containerRef = ref(null)
const loading = ref(false)
const progressText = ref('正在加载…')
const errorMsg = ref('')
const canFit = ref(false)

let viewer = null
let objectUrl = null

function destroyViewer() {
  if (viewer) {
    try {
      viewer.Destroy()
    } catch (_) { /* ignore */ }
    viewer = null
  }
  if (objectUrl) {
    URL.revokeObjectURL(objectUrl)
    objectUrl = null
  }
  canFit.value = false
}

function fitView() {
  if (!viewer) return
  const bounds = viewer.GetBounds()
  if (!bounds) return
  const origin = viewer.GetOrigin()
  viewer.FitView(
    bounds.minX - origin.x,
    bounds.maxX - origin.x,
    bounds.minY - origin.y,
    bounds.maxY - origin.y,
    0.05,
  )
  viewer.Render()
}

async function fetchPreviewBlob(drawingId) {
  const token = getToken()
  if (!token) throw new Error('请先登录')
  const baseURL = import.meta.env.VITE_APP_BASE_API
  const res = await fetch(`${baseURL}/entrust/drawing/preview-file/${drawingId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  const contentType = res.headers.get('content-type') || ''
  if (!res.ok) {
    let msg = '预览加载失败'
    try {
      const json = await res.json()
      msg = json.msg || json.detail || json.message || msg
      if (Array.isArray(msg)) msg = msg.join('; ')
    } catch (_) { /* non-json */ }
    throw new Error(msg)
  }
  const blob = await res.blob()
  if (contentType.includes('application/json')) {
    try {
      const json = JSON.parse(await blob.text())
      throw new Error(json.msg || json.detail || '预览失败')
    } catch (e) {
      if (e instanceof Error && e.message !== '预览失败') throw e
      throw new Error('预览失败')
    }
  }
  if (blob.size < 64) {
    throw new Error('预览文件为空，可能 DWG 转 DXF 失败，请下载原文件查看')
  }
  return blob
}

function onProgress(phase, processed, total) {
  const labels = { font: '加载字体', fetch: '下载图纸', parse: '解析 DXF', prepare: '准备渲染' }
  const label = labels[phase] || phase
  if (total) {
    progressText.value = `${label} ${Math.round((processed / total) * 100)}%`
  } else {
    progressText.value = label
  }
}

async function loadPreview() {
  if (!props.drawingId) return
  destroyViewer()
  loading.value = true
  errorMsg.value = ''
  progressText.value = '正在获取图纸…'

  await nextTick()
  const container = containerRef.value
  if (!container) {
    loading.value = false
    return
  }

  try {
    const blob = await fetchPreviewBlob(props.drawingId)
    const dxfText = await blob.text()
    if (!dxfText || !dxfText.includes('SECTION')) {
      throw new Error('预览文件不是有效的 DXF（DWG 转 DXF 可能失败）')
    }
    objectUrl = URL.createObjectURL(new Blob([dxfText], { type: 'application/dxf' }))

    viewer = new DxfViewer(container, {
      autoResize: true,
      antialias: true,
      clearColor: new THREE.Color(0xf5f5f5),
    })

    if (!viewer.HasRenderer()) {
      throw new Error('无法创建 WebGL 渲染器，请检查浏览器设置')
    }

    viewer.Subscribe('message', (ev) => {
      const { level, message } = ev?.detail || {}
      if (level === 'warn' && message) {
        errorMsg.value = message
      }
    })

    await viewer.Load({
      url: objectUrl,
      fonts: PREVIEW_FONTS,
      progressCbk: onProgress,
    })
    canFit.value = Boolean(viewer.GetBounds())
    if (viewer.hasMissingChars) {
      errorMsg.value = '部分文字无法显示（已加载字体，但图纸使用了未包含的字形）'
    }
  } catch (e) {
    const raw = e?.message || '预览失败'
    errorMsg.value = raw === 'Empty file'
      ? 'DXF 内容无效（多为 DWG 转 DXF 失败或生成了空文件），请重启后端后重试，或先删除同目录下空的 .dxf/.preview.v*.dxf 缓存'
      : raw
    destroyViewer()
  } finally {
    loading.value = false
    progressText.value = ''
  }
}

function handleClosed() {
  destroyViewer()
  errorMsg.value = ''
}

watch(
  () => [props.modelValue, props.drawingId],
  ([visible, id]) => {
    if (visible && id) {
      loadPreview()
    } else if (!visible) {
      destroyViewer()
    }
  },
)
</script>

<style scoped>
.dxf-preview-body {
  position: relative;
  min-height: 68vh;
}
.dxf-preview-canvas {
  width: 100%;
  height: 68vh;
  min-height: 420px;
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  background: #f5f5f5;
  overflow: hidden;
}
.dxf-preview-error {
  margin-top: 8px;
}
:deep(.dxf-preview-dialog .el-dialog__body) {
  padding-top: 8px;
}
</style>

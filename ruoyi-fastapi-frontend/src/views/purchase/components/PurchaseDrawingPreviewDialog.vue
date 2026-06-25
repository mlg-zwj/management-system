<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="82%"
    destroy-on-close
    append-to-body
    class="purchase-drawing-preview-dialog"
    @closed="handleClosed"
  >
    <div class="purchase-drawing-preview">
      <div class="purchase-drawing-preview__summary">
        <el-tag :type="drawingStatusTagType(status)" size="small">{{ statusLabel }}</el-tag>
        <span v-if="source">{{ source }}</span>
        <span v-if="fileName">{{ fileName }}</span>
      </div>
      <el-alert
        v-if="!previewUrl"
        title="当前明细没有可预览的图纸地址"
        type="warning"
        show-icon
        :closable="false"
      />
      <el-alert
        v-else-if="errorMsg"
        :title="errorMsg"
        type="error"
        show-icon
        :closable="false"
      />
      <div
        v-else
        v-loading="loading"
        element-loading-text="正在加载图纸"
        class="purchase-drawing-preview__body"
      >
        <img
          v-if="previewMode === 'image' && objectUrl"
          :src="objectUrl"
          class="purchase-drawing-preview__image"
          alt="采购图纸预览"
        />
        <iframe
          v-else-if="previewMode === 'frame' && objectUrl"
          :src="objectUrl"
          class="purchase-drawing-preview__frame"
          title="采购图纸预览"
        />
        <el-empty v-else-if="!loading" description="暂无可预览内容" :image-size="80" />
      </div>
    </div>
  </el-dialog>
  <DxfPreview v-model="dxfPreviewOpen" :drawing-id="dxfPreviewId" :file-name="dxfPreviewName" />
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from "vue";
import DxfPreview from "@/components/DxfPreview/index.vue";
import { getToken } from "@/utils/auth";
import {
  extractEntrustDrawingId,
  isDxfContentType,
  isDxfDrawingFile,
  isImageContentType,
  isImageDrawingFile,
  normalizeDrawingPreviewUrl,
} from "./purchaseDrawingPreview";

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  drawing: {
    type: Object,
    default: () => ({}),
  },
});

const emit = defineEmits(["update:modelValue"]);

const visible = computed({
  get: () => props.modelValue,
  set: value => emit("update:modelValue", value),
});

const previewUrl = computed(() => props.drawing?.drawingPreviewUrl || props.drawing?.drawing_preview_url || "");
const source = computed(() => props.drawing?.drawingSource || props.drawing?.drawing_source || "");
const fileName = computed(() => props.drawing?.drawingFileName || props.drawing?.drawing_file_name || "");
const status = computed(() => props.drawing?.drawingStatus || props.drawing?.drawing_status || "");
const statusLabel = computed(() => props.drawing?.drawingStatusLabel || props.drawing?.drawing_status_label || "未标记");
const materialName = computed(() => props.drawing?.materialName || props.drawing?.material_name || props.drawing?.partName || props.drawing?.part_name || "");
const dialogTitle = computed(() => (materialName.value ? `图纸预览：${materialName.value}` : "图纸预览"));
const objectUrl = ref("");
const previewMode = ref("");
const loading = ref(false);
const errorMsg = ref("");
const dxfPreviewOpen = ref(false);
const dxfPreviewId = ref(null);
const dxfPreviewName = ref("");
let loadSequence = 0;

function drawingStatusTagType(value) {
  if (value === "has_drawing") return "success";
  if (value === "no_drawing") return "info";
  return "warning";
}

function clearObjectUrl() {
  if (objectUrl.value) {
    URL.revokeObjectURL(objectUrl.value);
    objectUrl.value = "";
  }
}

function resetPreviewState() {
  clearObjectUrl();
  previewMode.value = "";
  loading.value = false;
  errorMsg.value = "";
}

async function responseMessage(response) {
  try {
    const text = await response.text();
    if (!text) return "图纸预览加载失败";
    try {
      const payload = JSON.parse(text);
      const detail = Array.isArray(payload.detail) ? payload.detail.join("; ") : payload.detail;
      return payload.msg || payload.message || detail || text;
    } catch (_) {
      const normalizedText = text.trim().toLowerCase();
      return normalizedText.startsWith("<!doctype") || normalizedText.startsWith("<html")
        ? "图纸预览加载失败，请检查预览地址或权限"
        : text;
    }
  } catch (_) {
    return "图纸预览加载失败";
  }
}

async function assertBlobIsFile(blob, contentType) {
  const normalizedType = String(contentType || blob?.type || "").toLowerCase();
  const shouldInspectText =
    normalizedType.includes("application/json") ||
    normalizedType.startsWith("text/") ||
    (!normalizedType.startsWith("image/") &&
      !normalizedType.includes("pdf") &&
      blob?.size > 0 &&
      blob.size < 16 * 1024);
  if (!shouldInspectText) {
    return;
  }
  const text = await blob.text();
  const normalizedText = text.trim().toLowerCase();
  if (
    normalizedType.includes("text/html") ||
    normalizedText.startsWith("<!doctype") ||
    normalizedText.startsWith("<html")
  ) {
    throw new Error("图纸预览加载失败，请检查预览地址或权限");
  }
  try {
    const payload = JSON.parse(text);
    const detail = Array.isArray(payload.detail) ? payload.detail.join("; ") : payload.detail;
    if (payload.success === false || payload.code || payload.msg || payload.message || detail) {
      throw new Error(payload.msg || payload.message || detail || "图纸预览失败");
    }
  } catch (error) {
    if (!(error instanceof SyntaxError)) {
      throw error;
    }
    if (normalizedType.includes("application/json")) {
      throw new Error("图纸预览加载失败，请检查预览地址或权限");
    }
  }
}

async function fetchPreviewBlob(fetchUrl) {
  const token = getToken();
  const response = await fetch(fetchUrl, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    credentials: "include",
  });
  const contentType = response.headers.get("content-type") || "";
  if (!response.ok) {
    throw new Error(await responseMessage(response));
  }
  const blob = await response.blob();
  await assertBlobIsFile(blob, contentType);
  return { blob, contentType: contentType || blob.type || "" };
}

function openDxfPreview(drawingId) {
  dxfPreviewId.value = drawingId;
  dxfPreviewName.value = fileName.value || materialName.value || "图纸";
  dxfPreviewOpen.value = true;
  emit("update:modelValue", false);
}

async function loadPreview() {
  const rawUrl = previewUrl.value;
  loadSequence += 1;
  const currentLoad = loadSequence;
  resetPreviewState();
  if (!props.modelValue || !rawUrl) {
    return;
  }

  const drawingId = extractEntrustDrawingId(rawUrl);
  const nameOrUrl = fileName.value || rawUrl;
  if (drawingId && isDxfDrawingFile(nameOrUrl)) {
    openDxfPreview(drawingId);
    return;
  }

  loading.value = true;
  try {
    const fetchUrl = normalizeDrawingPreviewUrl(rawUrl, import.meta.env.VITE_APP_BASE_API || "");
    const { blob, contentType } = await fetchPreviewBlob(fetchUrl);
    if (currentLoad !== loadSequence) return;
    if (drawingId && isDxfContentType(contentType)) {
      openDxfPreview(drawingId);
      return;
    }
    objectUrl.value = URL.createObjectURL(blob);
    previewMode.value = isImageContentType(contentType) || isImageDrawingFile(nameOrUrl) ? "image" : "frame";
  } catch (error) {
    if (currentLoad !== loadSequence) return;
    errorMsg.value = error?.message || "图纸预览加载失败";
  } finally {
    if (currentLoad === loadSequence) {
      loading.value = false;
    }
  }
}

function handleClosed() {
  loadSequence += 1;
  resetPreviewState();
}

watch(
  () => [props.modelValue, previewUrl.value, fileName.value],
  ([opened]) => {
    if (opened) {
      loadPreview();
    } else {
      handleClosed();
    }
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  handleClosed();
});
</script>

<style scoped>
.purchase-drawing-preview {
  display: grid;
  gap: 12px;
}

.purchase-drawing-preview__summary {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.purchase-drawing-preview__body {
  min-height: 420px;
}

.purchase-drawing-preview__image,
.purchase-drawing-preview__frame {
  width: 100%;
  height: min(70vh, 720px);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  background: #fff;
}

.purchase-drawing-preview__image {
  object-fit: contain;
}
</style>

<template>
  <el-table :data="rows" size="small" border :height="previewHeight">
    <template v-if="sheetType === 'hardware'">
      <el-table-column prop="item_name" label="名称" min-width="140" />
      <el-table-column prop="item_code_full" label="编号" min-width="140" />
      <el-table-column prop="spec_raw" label="规格" min-width="180" />
      <el-table-column prop="qty" label="数量" width="90" />
      <el-table-column prop="brand" label="品牌" min-width="120" />
      <el-table-column prop="material_type" label="类型" min-width="110" />
      <el-table-column label="图纸" min-width="120">
        <template #default="{ row }">
          <span v-if="row.drawing_flag === '有图'" class="drawing-flag drawing-flag--has">
            <el-link
              v-if="canPreviewDrawing(row)"
              type="success"
              :underline="false"
              class="drawing-flag__link"
              @click="openDrawingPreview(row)"
            >
              <el-icon class="drawing-flag__icon"><Check /></el-icon>
              <span>{{ row.drawing_flag }}</span>
            </el-link>
            <template v-else>
              <el-icon class="drawing-flag__icon"><Check /></el-icon>
              <span>{{ row.drawing_flag }}</span>
            </template>
          </span>
          <span v-else>{{ row.drawing_flag || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="180" />
    </template>
    <template v-else>
      <el-table-column prop="item_code_full" label="编码" min-width="120" />
      <el-table-column prop="item_name" label="名称" min-width="140" />
      <el-table-column prop="material_mark" label="材质" min-width="110" />
      <el-table-column prop="spec_raw" label="规格" min-width="180" />
      <el-table-column prop="qty" label="数量" width="90" />
      <el-table-column prop="material_type" label="材料类型" width="120" />
      <el-table-column prop="brand" label="品牌" width="100" />
      <el-table-column prop="post_treatment" label="时效处理" width="110" />
      <el-table-column prop="milling_surface" label="铣面" width="100" />
      <el-table-column prop="grinding" label="研磨" width="100" />
      <el-table-column prop="chamfer_c" label="倒角C" width="100" />
      <el-table-column prop="angle_degree" label="度数" width="100" />
      <el-table-column prop="deep_cooling" label="深冷" width="100" />
      <el-table-column label="品牌" width="120">
        <template #default="{ row }">
          <el-select v-model="row.brand" size="small" style="width: 100%;">
            <el-option v-for="item in brandOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="时效处理" width="120">
        <template #default="{ row }">
          <el-select v-model="row.post_treatment" size="small" style="width: 100%;">
            <el-option v-for="item in postTreatmentOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column prop="weight" label="重量(kg)" width="110" />
    </template>
  </el-table>

  <el-dialog v-model="previewDialogOpen" :title="previewName" width="860px" append-to-body destroy-on-close @closed="clearPreviewUrl">
    <div class="drawing-preview">
      <img v-if="previewKind === 'image'" :src="previewUrl" class="drawing-preview__image" />
      <iframe v-else-if="previewUrl" :src="previewUrl" class="drawing-preview__frame"></iframe>
    </div>
  </el-dialog>

  <DxfPreview v-model="dxfPreviewOpen" :drawing-id="dxfPreviewId" :file-name="previewName" />
</template>

<script setup name="UploadPreviewTable">
import { computed, onBeforeUnmount, ref } from "vue";
import { ElMessage, ElNotification } from "element-plus";
import { Check } from "@element-plus/icons-vue";
import DxfPreview from "@/components/DxfPreview/index.vue";
import { previewMisumiDrawing, previewStandardDrawing } from "@/api/design/upload";

defineProps({
  rows: {
    type: Array,
    default: () => [],
  },
  sheetType: {
    type: String,
    default: "hardware",
  },
});

const brandOptions = [
  { label: "国产", value: "国产" },
  { label: "进口", value: "进口" },
];

const postTreatmentOptions = [
  { label: "是", value: "是" },
  { label: "否", value: "否" },
];

const rowHeight = 40;
const headerHeight = 40;
const previewHeight = computed(() => headerHeight + rowHeight * 15);

const previewDialogOpen = ref(false);
const previewUrl = ref("");
const previewName = ref("图纸预览");
const previewKind = ref("image");
const dxfPreviewOpen = ref(false);
const dxfPreviewId = ref(null);

function canPreviewDrawing(row) {
  const fileName = row?.drawing_file_name || row?.drawingFileName;
  const source = row?.drawing_source || row?.drawingSource;
  if (source === "附图订购") {
    return Boolean(row?.drawing_id || row?.drawingId);
  }
  if (source === "米思米") {
    return Boolean(fileName && (row?.drawing_part_category || row?.drawingPartCategory));
  }
  return Boolean(fileName);
}

function clearPreviewUrl() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value);
    previewUrl.value = "";
  }
}

async function openDrawingPreview(row) {
  const fileName = row?.drawing_file_name || row?.drawingFileName;
  const source = row?.drawing_source || row?.drawingSource;
  if (source === "附图订购") {
    const drawingId = row?.drawing_id || row?.drawingId;
    if (!drawingId) {
      return;
    }
    previewName.value = row?.drawing_name || row?.drawingName || fileName || "图纸预览";
    showDrawingPathInfo(row);
    if (isImageDrawing(row)) {
      clearPreviewUrl();
      previewKind.value = "image";
      previewUrl.value = buildPreviewUrl(row);
      previewDialogOpen.value = true;
      return;
    }
    dxfPreviewId.value = drawingId;
    dxfPreviewOpen.value = true;
    return;
  }
  if (!fileName) {
    return;
  }
  try {
    clearPreviewUrl();
    const blob =
      source === "米思米"
        ? await previewMisumiDrawing(row?.drawing_part_category || row?.drawingPartCategory, fileName)
        : await previewStandardDrawing(fileName);
    previewKind.value = blob.type?.startsWith("image/") ? "image" : "file";
    previewUrl.value = URL.createObjectURL(blob);
    previewName.value = row?.drawing_name || row?.drawingName || fileName || "图纸预览";
    previewDialogOpen.value = true;
  } catch (error) {
    ElMessage.error(error?.message || "图纸预览失败");
  }
}

function isImageDrawing(row) {
  const fileName = row?.drawing_file_name || row?.drawingFileName || "";
  const filePath = row?.drawing_file_path || row?.drawingFilePath || row?.drawing_pdf || row?.drawingPdf || "";
  return /\.(png|jpe?g)$/i.test(fileName) || /\.(png|jpe?g)$/i.test(filePath);
}

function buildPreviewUrl(row) {
  const url = row?.drawing_preview_url || row?.drawingPreviewUrl;
  if (!url) {
    return "";
  }
  if (/^https?:\/\//i.test(url)) {
    return url;
  }
  const baseURL = String(import.meta.env.VITE_APP_BASE_API || "").replace(/\/$/, "");
  return `${baseURL}${url.startsWith("/") ? url : `/${url}`}`;
}

function showDrawingPathInfo(row) {
  const drawingId = row?.drawing_id || row?.drawingId || "-";
  const filePath = row?.drawing_file_path || row?.drawingFilePath || row?.drawing_pdf || row?.drawingPdf || "-";
  const previewUrl = row?.drawing_preview_url || row?.drawingPreviewUrl || "-";
  ElNotification({
    title: "当前图纸路径",
    message: `drawing_id: ${drawingId}\nfile_path: ${filePath}\npreview: ${previewUrl}`,
    type: "info",
    position: "bottom-right",
    duration: 12000,
    showClose: true,
    customClass: "drawing-path-notification",
  });
}

onBeforeUnmount(() => {
  clearPreviewUrl();
});
</script>

<style scoped>
.drawing-flag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  line-height: 1;
}

.drawing-flag--has {
  color: #22c55e;
  font-weight: 500;
}

.drawing-flag__icon {
  font-size: 14px;
}

.drawing-flag__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  line-height: 1;
}

.drawing-preview {
  min-height: 360px;
}

.drawing-preview__image {
  display: block;
  max-width: 100%;
  max-height: 70vh;
  margin: 0 auto;
  object-fit: contain;
}

.drawing-preview__frame {
  display: block;
  width: 100%;
  height: 70vh;
  border: 0;
}

:global(.drawing-path-notification .el-notification__content) {
  white-space: pre-wrap;
  word-break: break-all;
  text-align: left;
}
</style>

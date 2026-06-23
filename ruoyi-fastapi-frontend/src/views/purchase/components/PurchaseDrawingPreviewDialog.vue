<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="82%"
    destroy-on-close
    append-to-body
    class="purchase-drawing-preview-dialog"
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
      <iframe
        v-else
        :src="previewUrl"
        class="purchase-drawing-preview__frame"
        title="采购图纸预览"
      />
    </div>
  </el-dialog>
</template>

<script setup>
import { computed } from "vue";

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

function drawingStatusTagType(value) {
  if (value === "has_drawing") return "success";
  if (value === "no_drawing") return "info";
  return "warning";
}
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

.purchase-drawing-preview__frame {
  width: 100%;
  height: min(70vh, 720px);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  background: #fff;
}
</style>

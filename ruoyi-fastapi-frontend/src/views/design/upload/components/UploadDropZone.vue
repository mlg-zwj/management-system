<template>
  <div class="upload-drop-zone">
    <input
      ref="fileInputRef"
      type="file"
      class="upload-drop-zone__input"
      :accept="acceptTypes"
      :multiple="allowMultiple"
      @change="handleFileChange"
    />
    <div
      class="upload-drop-zone__panel"
      :class="{ 'is-dragover': dragover, 'is-mold-repair': isMoldRepair }"
      @click="openFileSelector"
      @dragover.prevent="dragover = true"
      @dragleave.prevent="dragover = false"
      @drop.prevent="handleDrop"
    >
      <div class="upload-drop-zone__icon">上传</div>
      <div class="upload-drop-zone__title">{{ panelTitle }}</div>
      <div class="upload-drop-zone__hint">{{ panelHint }}</div>

      <div class="upload-drop-zone__types">
        <button
          v-for="item in typeOptions"
          :key="item.value"
          type="button"
          class="upload-drop-zone__type-btn"
          :class="{ 'is-active': sheetType === item.value }"
          @click.stop="$emit('change-type', item.value)"
        >
          {{ item.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup name="UploadDropZone">
import { computed, ref } from "vue";

const props = defineProps({
  sheetType: {
    type: String,
    required: true,
  },
});

const emit = defineEmits(["change-type", "files-selected"]);

const fileInputRef = ref();
const dragover = ref(false);

const typeOptions = [
  { label: "钢料清单", value: "steel" },
  { label: "五金清单", value: "hardware" },
  { label: "其他文件", value: "other" },
  { label: "修模改模", value: "mold_repair" },
];

const isMoldRepair = computed(() => props.sheetType === "mold_repair");

const acceptTypes = computed(() =>
  isMoldRepair.value ? ".dxf" : ".xlsx,.xls,.csv"
);

const allowMultiple = computed(() => !isMoldRepair.value);

const panelTitle = computed(() =>
  isMoldRepair.value ? "拖拽或点击上传改模图纸" : "拖拽或点击上传采购清单"
);

const panelHint = computed(() =>
  isMoldRepair.value
    ? "支持 .dxf 格式，上传后自动在异常上报创建修模改模异常"
    : "支持 .xlsx / .xls / .csv 格式"
);

function openFileSelector() {
  fileInputRef.value?.click();
}

function filterFiles(files) {
  if (!files.length) {
    return [];
  }
  if (isMoldRepair.value) {
    return files.filter((file) => file.name?.toLowerCase().endsWith(".dxf")).slice(0, 1);
  }
  return files;
}

function handleFileChange(event) {
  const files = filterFiles(Array.from(event.target.files || []));
  if (files.length) {
    emit("files-selected", files);
  }
  event.target.value = "";
}

function handleDrop(event) {
  dragover.value = false;
  const files = filterFiles(Array.from(event.dataTransfer?.files || []));
  if (files.length) {
    emit("files-selected", files);
  }
}
</script>

<style scoped>
.upload-drop-zone__input {
  display: none;
}

.upload-drop-zone__panel {
  border: 2px dashed #d37b34;
  border-radius: 18px;
  padding: 48px 24px;
  text-align: center;
  background: linear-gradient(180deg, #171b3b 0%, #11152f 100%);
  color: #fff;
  cursor: pointer;
  transition: border-color 0.2s ease, transform 0.2s ease;
}

.upload-drop-zone__panel.is-mold-repair {
  border-color: #3b82f6;
}

.upload-drop-zone__panel.is-dragover,
.upload-drop-zone__panel:hover {
  border-color: #f59c4a;
  transform: translateY(-1px);
}

.upload-drop-zone__panel.is-mold-repair.is-dragover,
.upload-drop-zone__panel.is-mold-repair:hover {
  border-color: #60a5fa;
}

.upload-drop-zone__icon {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 12px;
}

.upload-drop-zone__title {
  font-size: 28px;
  font-weight: 600;
  margin-bottom: 8px;
}

.upload-drop-zone__hint {
  font-size: 14px;
  color: #aab4d0;
}

.upload-drop-zone__types {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-top: 24px;
  flex-wrap: wrap;
}

.upload-drop-zone__type-btn {
  border: 1px solid #38425e;
  border-radius: 10px;
  padding: 10px 16px;
  background: #202748;
  color: #fff;
  cursor: pointer;
}

.upload-drop-zone__type-btn.is-active {
  border-color: #f59c4a;
  color: #f59c4a;
}
</style>

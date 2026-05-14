<template>
  <el-table :data="rows" size="small" border :height="previewHeight">
    <template v-if="sheetType === 'hardware'">
      <el-table-column prop="item_name" label="名称" min-width="140" />
      <el-table-column prop="spec_raw" label="规格" min-width="180" />
      <el-table-column prop="qty" label="数量" width="90" />
      <el-table-column prop="brand" label="品牌" min-width="120" />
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
      <el-table-column prop="weight" label="重量(kg)" width="110" />
    </template>
  </el-table>
</template>

<script setup name="UploadPreviewTable">
import { computed } from "vue";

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

const rowHeight = 40;
const headerHeight = 40;
const previewHeight = computed(() => headerHeight + rowHeight * 15);
</script>

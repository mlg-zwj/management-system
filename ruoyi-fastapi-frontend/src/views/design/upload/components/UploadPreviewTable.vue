<template>
  <el-table :data="rows" size="small" border :height="previewHeight">
    <el-table-column prop="item_code_full" label="编码" min-width="120" />
    <el-table-column prop="item_name" label="名称" min-width="140" />
    <el-table-column prop="material_mark" label="材质" min-width="110" />
    <el-table-column prop="spec_raw" label="规格" min-width="180" />
    <el-table-column prop="qty" label="数量" width="90" />
    <el-table-column prop="material_type" label="材料类型" width="120">
      <template #default="{ row }">
        <el-select v-model="row.material_type" size="small" class="cell-select">
          <el-option
            v-for="item in materialTypeOptions"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column prop="brand" label="品牌" width="100">
      <template #default="{ row }">
        <el-select v-model="row.brand" size="small" class="cell-select">
          <el-option
            v-for="item in brandOptions"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column prop="post_treatment" label="后处理" width="100">
      <template #default="{ row }">
        <el-select v-model="row.post_treatment" size="small" class="cell-select">
          <el-option
            v-for="item in postTreatmentOptions"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column prop="weight" label="重量(kg)" width="110" />
  </el-table>
</template>

<script setup name="UploadPreviewTable">
import { computed } from "vue";

defineProps({
  rows: {
    type: Array,
    default: () => [],
  },
});

const rowHeight = 40;
const headerHeight = 40;
const previewHeight = computed(() => headerHeight + rowHeight * 15);
const materialTypeOptions = ["方料", "圆料", "圆环"];
const brandOptions = ["国产", "进口"];
const postTreatmentOptions = ["否", "是"];
</script>

<style scoped>
.cell-select {
  width: 100%;
}
</style>

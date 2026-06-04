<template>
  <div class="app-container">
    <el-alert
      v-if="route.query.project_no || route.query.mold_code || route.query.part_code"
      type="info"
      :closable="false"
      class="mb8"
      title="已根据带入条件筛选图纸"
    />
    <EntrustDrawingBrowse
      :key="route.fullPath"
      :initial-project-no="initialProjectNo"
      :initial-mold-code="initialMoldCode"
      :initial-part-code="initialPartCode"
      :show-project-select="true"
    />
  </div>
</template>

<script setup name="ProcessorDrawing">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import EntrustDrawingBrowse from '@/components/EntrustDrawingBrowse/index.vue'

const route = useRoute()

const initialProjectNo = computed(() => String(route.query.project_no || ''))
const initialMoldCode = computed(() => String(route.query.mold_code || ''))
const initialPartCode = computed(() => String(route.query.part_code || ''))
</script>

<style scoped>
.mb8 { margin-bottom: 8px; }
</style>

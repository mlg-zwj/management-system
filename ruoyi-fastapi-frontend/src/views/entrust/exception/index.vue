<template>
  <AbnormalReport
    page-title="异常管理"
    page-subtitle="委外异常统一上报，提交后写入异常中心并由我方跟进处理。"
    default-source-type="outsourcing"
    fixed-source-type="outsourcing"
    lock-source-type
    default-related-doc-type="outsourcing_order"
    outsourcing-mode
  />
</template>

<script setup name="OurException">
import AbnormalReport from '@/views/abnormal/report/index.vue'
</script>

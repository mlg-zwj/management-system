<template>
  <AbnormalReport
    page-title="异常上报"
    page-subtitle="发现委外加工异常可通过此页面上报，提交后由采购人员跟进处理。"
    default-source-type="outsourcing"
    fixed-source-type="outsourcing"
    lock-source-type
    default-related-doc-type="outsourcing_order"
    outsourcing-mode
    processor-mode
  />
</template>

<script setup name="ProcessorException">
import AbnormalReport from '@/views/abnormal/report/index.vue'
</script>

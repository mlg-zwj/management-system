<template>
  <el-card class="mold-repair-result-card" shadow="never">
    <template #header>
      <div class="mold-repair-result-card__header">
        <div>
          <div class="mold-repair-result-card__title">{{ card.fileName }}</div>
          <div class="mold-repair-result-card__subtitle">模号：{{ card.factoryModel || "-" }}</div>
        </div>
        <el-tag type="success">{{ card.statusText || "已上报异常" }}</el-tag>
      </div>
    </template>

    <div class="mold-repair-result-card__stats">
      <div class="stat-item">
        <span class="stat-label">修改</span>
        <span class="stat-value">{{ card.summaryModify ?? 0 }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">新增</span>
        <span class="stat-value">{{ card.summaryAdd ?? 0 }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">删除</span>
        <span class="stat-value">{{ card.summaryDelete ?? 0 }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">异常数</span>
        <span class="stat-value highlight">{{ card.totalExceptions ?? 0 }}</span>
      </div>
    </div>

    <el-alert
      v-for="(warning, index) in card.warnings || []"
      :key="`warning-${index}`"
      :title="warning"
      type="warning"
      show-icon
      :closable="false"
      class="mold-repair-result-card__alert"
    />

    <el-table v-if="card.exceptions?.length" :data="card.exceptions" size="small" border>
      <el-table-column label="零件号" prop="partNo" min-width="160" />
      <el-table-column label="变更类型" prop="changeType" width="100" align="center" />
      <el-table-column label="异常ID" prop="exceptionId" width="90" align="center" />
      <el-table-column label="变更摘要" prop="summary" min-width="280" show-overflow-tooltip />
      <el-table-column label="操作" width="110" align="center" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="$emit('view-exceptions', card, row)">追踪进度</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="mold-repair-result-card__footer">
      <el-button @click="$emit('remove', card)">关闭</el-button>
      <el-button type="primary" @click="$emit('view-exceptions', card)">查看异常中心</el-button>
    </div>
  </el-card>
</template>

<script setup name="MoldRepairResultCard">
defineProps({
  card: {
    type: Object,
    required: true,
  },
});

defineEmits(["remove", "view-exceptions"]);
</script>

<style scoped>
.mold-repair-result-card {
  margin-top: 20px;
}

.mold-repair-result-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.mold-repair-result-card__title {
  font-size: 16px;
  font-weight: 600;
}

.mold-repair-result-card__subtitle {
  margin-top: 4px;
  color: #64748b;
  font-size: 13px;
}

.mold-repair-result-card__stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.stat-item {
  padding: 12px;
  border-radius: 10px;
  background: #f8fafc;
  text-align: center;
}

.stat-label {
  display: block;
  color: #64748b;
  font-size: 12px;
}

.stat-value {
  display: block;
  margin-top: 6px;
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
}

.stat-value.highlight {
  color: #2563eb;
}

.mold-repair-result-card__alert {
  margin-bottom: 12px;
}

.mold-repair-result-card__footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 16px;
}
</style>

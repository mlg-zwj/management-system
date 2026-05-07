<template>
  <div class="change-reason-panel">
    <el-form label-width="92px" size="small">
      <el-form-item label="变更类型">
        <el-select v-model="form.changeType" placeholder="请选择">
          <el-option label="客户设变" value="CUSTOMER_ECN" />
          <el-option label="过程异常" value="PROCESS_ABNORMAL" />
          <el-option label="制程改善" value="PROCESS_IMPROVE" />
        </el-select>
      </el-form-item>
      <el-form-item v-if="showSubType" label="子类型">
        <el-select v-model="form.changeSubType" placeholder="可选">
          <el-option label="设计异常" value="design" />
          <el-option label="加工异常" value="machining" />
          <el-option label="外协异常" value="outsource" />
          <el-option label="组立异常" value="assembly" />
          <el-option label="试模异常" value="trial" />
          <el-option label="其他异常" value="other" />
        </el-select>
      </el-form-item>
      <el-form-item label="紧急程度">
        <el-radio-group v-model="form.urgency">
          <el-radio-button label="普通" />
          <el-radio-button label="加急" />
          <el-radio-button label="特急" />
        </el-radio-group>
      </el-form-item>
      <el-form-item label="变更原因">
        <el-input v-model="form.reason" type="textarea" :rows="3" placeholder="请填写变更原因" />
      </el-form-item>
    </el-form>
    <div class="change-reason-panel__actions">
      <el-button @click="$emit('cancel')">取消</el-button>
      <el-button type="warning" @click="$emit('submit', { ...form })">提交变更</el-button>
    </div>
  </div>
</template>

<script setup name="ChangeReasonPanel">
import { computed, reactive, watch } from "vue";

defineEmits(["submit", "cancel"]);

const form = reactive({
  changeType: "CUSTOMER_ECN",
  changeSubType: "",
  urgency: "普通",
  reason: "",
});

const showSubType = computed(() => form.changeType === "PROCESS_ABNORMAL");

watch(
  () => form.changeType,
  (value) => {
    if (value !== "PROCESS_ABNORMAL") {
      form.changeSubType = "";
    }
  },
);
</script>

<style scoped>
.change-reason-panel {
  margin-top: 16px;
  padding: 16px;
  border-radius: 12px;
  background: #faf6ef;
  border: 1px solid #f3d5ac;
}

.change-reason-panel__actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>

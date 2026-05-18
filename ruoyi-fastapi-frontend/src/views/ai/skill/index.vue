<template>
  <div class="app-container">
    <el-form
      ref="queryRef"
      :model="queryParams"
      :inline="true"
      v-show="showSearch"
    >
      <el-form-item label="技能名称" prop="skillName">
        <el-input
          v-model="queryParams.skillName"
          placeholder="请输入技能名称"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="技能编码" prop="skillCode">
        <el-input
          v-model="queryParams.skillCode"
          placeholder="请输入技能编码"
          clearable
          style="width: 220px"
          @keyup.enter="handleQuery"
        />
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select
          v-model="queryParams.status"
          placeholder="请选择状态"
          clearable
          style="width: 180px"
        >
          <el-option
            v-for="dict in sys_normal_disable"
            :key="dict.value"
            :label="dict.label"
            :value="dict.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleQuery">搜索</el-button>
        <el-button @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table
      v-loading="loading"
      :data="skillList"
      class="skill-table"
      @row-click="handleOpenTools"
    >
      <el-table-column label="技能ID" align="center" width="90">
        <template #default="scope">
          <span>{{ scope.$index + 1 }}</span>
        </template>
      </el-table-column>
      <el-table-column label="技能名称" align="center" prop="skillName" min-width="140" />
      <el-table-column label="技能编码" align="center" min-width="220">
        <template #default="scope">
          <span class="code-text">{{ scope.row.skillCode || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="技能类型" align="center" prop="skillType" width="120" />
      <el-table-column label="内置" align="center" prop="builtinFlag" width="90">
        <template #default="scope">
          <dict-tag :options="sys_yes_no" :value="scope.row.builtinFlag" />
        </template>
      </el-table-column>
      <el-table-column label="确认写入" align="center" prop="confirmRequired" width="100">
        <template #default="scope">
          <dict-tag :options="sys_yes_no" :value="scope.row.confirmRequired" />
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status" width="90">
        <template #default="scope">
          <dict-tag :options="sys_normal_disable" :value="scope.row.status" />
        </template>
      </el-table-column>
      <el-table-column label="技能说明" align="center" min-width="360">
        <template #default="scope">
          <span class="multiline-text">{{ scope.row.description || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" prop="updateTime" width="180">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.updateTime) }}</span>
        </template>
      </el-table-column>
    </el-table>

    <pagination
      v-show="total > 0"
      :total="total"
      v-model:page="queryParams.pageNum"
      v-model:limit="queryParams.pageSize"
      @pagination="getList"
    />

    <el-dialog :title="title" v-model="open" width="780px" append-to-body>
      <el-form ref="skillRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="技能名称" prop="skillName">
              <el-input v-model="form.skillName" placeholder="请输入技能名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="技能编码" prop="skillCode">
              <el-input
                v-model="form.skillCode"
                placeholder="请输入技能编码，例如 db_assistant"
                :disabled="form.builtinFlag === 'Y' && form.skillId !== undefined"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="技能类型" prop="skillType">
              <el-input v-model="form.skillType" placeholder="请输入技能类型" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="显示顺序" prop="skillSort">
              <el-input-number v-model="form.skillSort" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否内置" prop="builtinFlag">
              <el-radio-group v-model="form.builtinFlag">
                <el-radio
                  v-for="dict in sys_yes_no"
                  :key="dict.value"
                  :value="dict.value"
                >
                  {{ dict.label }}
                </el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="写入确认" prop="confirmRequired">
              <el-radio-group v-model="form.confirmRequired">
                <el-radio
                  v-for="dict in sys_yes_no"
                  :key="dict.value"
                  :value="dict.value"
                >
                  {{ dict.label }}
                </el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-radio-group v-model="form.status">
                <el-radio
                  v-for="dict in sys_normal_disable"
                  :key="dict.value"
                  :value="dict.value"
                >
                  {{ dict.label }}
                </el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="触发提示" prop="triggerHint">
              <el-input v-model="form.triggerHint" placeholder="请输入触发提示" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="允许表" prop="allowedTables">
              <el-input
                v-model="form.allowedTables"
                type="textarea"
                :rows="4"
                placeholder='请输入 JSON 数组或逗号分隔表名，例如 ["mold","part"]'
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="技能描述" prop="description">
              <el-input
                v-model="form.description"
                type="textarea"
                :rows="3"
                placeholder="请输入技能描述"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注" prop="remark">
              <el-input
                v-model="form.remark"
                type="textarea"
                :rows="3"
                placeholder="请输入备注"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="submitForm">确 定</el-button>
          <el-button @click="cancel">取 消</el-button>
        </div>
      </template>
    </el-dialog>

    <el-drawer
      v-model="toolDrawerOpen"
      :title="toolDrawerTitle"
      size="680px"
      append-to-body
      destroy-on-close
    >
      <div v-if="selectedSkill.skillCode" class="tool-drawer">
        <div class="tool-skill-meta">
          <div class="tool-skill-name">{{ selectedSkill.skillName || "-" }}</div>
          <div class="tool-skill-code">{{ selectedSkill.skillCode }}</div>
          <div class="tool-skill-desc">{{ selectedSkill.description || "暂无技能说明" }}</div>
        </div>

        <el-table
          v-loading="toolLoading"
          :data="toolList"
          border
          size="small"
          empty-text="当前技能暂无可管理工具"
        >
          <el-table-column label="工具" min-width="180">
            <template #default="scope">
              <div class="tool-code">{{ scope.row.toolCode }}</div>
            </template>
          </el-table-column>
          <el-table-column label="中文注解" min-width="150">
            <template #default="scope">
              <div class="tool-name">{{ scope.row.displayName || scope.row.toolName || "-" }}</div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90" align="center">
            <template #default="scope">
              <el-tag :type="scope.row.status === '0' ? 'success' : 'info'">
                {{ scope.row.status === "0" ? "启用" : "关闭" }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="启停" width="90" align="center">
            <template #default="scope">
              <el-switch
                :model-value="scope.row.status === '0'"
                :loading="scope.row.updating"
                @change="(value) => handleToolStatusChange(scope.row, value)"
              />
            </template>
          </el-table-column>
        </el-table>

        <div class="tool-detail-list">
          <div
            v-for="tool in toolList"
            :key="tool.toolCode"
            class="tool-detail-item"
          >
            <div class="tool-detail-title">
              {{ tool.displayName || tool.toolCode }}
              <span class="tool-detail-code">{{ tool.toolCode }}</span>
            </div>
            <div class="tool-detail-desc">{{ tool.description || "暂无工具说明" }}</div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup name="AiSkill">
import { computed, getCurrentInstance, reactive, ref, toRefs } from "vue";
import { parseTime } from "@/utils/ruoyi";
import {
  listSkill,
  addSkill,
  delSkill,
  getSkill,
  updateSkill,
  listSkillTools,
  updateSkillToolStatus,
} from "@/api/ai/skill";

const { proxy } = getCurrentInstance();
const { sys_normal_disable, sys_yes_no } = proxy.useDict("sys_normal_disable", "sys_yes_no");

const skillList = ref([]);
const open = ref(false);
const loading = ref(true);
const showSearch = ref(true);
const ids = ref([]);
const single = ref(true);
const multiple = ref(true);
const total = ref(0);
const title = ref("");
const toolDrawerOpen = ref(false);
const toolLoading = ref(false);
const toolList = ref([]);
const selectedSkill = ref({});
const toolDrawerTitle = computed(() => {
  return selectedSkill.value.skillName ? `${selectedSkill.value.skillName} - 工具管理` : "工具管理";
});

const data = reactive({
  form: {},
  queryParams: {
    pageNum: 1,
    pageSize: 10,
    skillName: undefined,
    skillCode: undefined,
    status: undefined,
  },
  rules: {
    skillName: [{ required: true, message: "技能名称不能为空", trigger: "blur" }],
    skillCode: [{ required: true, message: "技能编码不能为空", trigger: "blur" }],
    skillType: [{ required: true, message: "技能类型不能为空", trigger: "blur" }],
  },
});

const { queryParams, form, rules } = toRefs(data);

function formatDateTime(value) {
  if (!value) {
    return "-";
  }
  if (typeof value === "string") {
    return value.replace("T", " ").replace(/\.\d+$/, "");
  }
  return parseTime(value, "{y}-{m}-{d} {h}:{i}:{s}") || "-";
}

function getList() {
  loading.value = true;
  listSkill(queryParams.value)
    .then((response) => {
      skillList.value = response.rows;
      total.value = response.total;
    })
    .finally(() => {
      loading.value = false;
    });
}

function cancel() {
  open.value = false;
  reset();
}

function reset() {
  form.value = {
    skillId: undefined,
    skillName: undefined,
    skillCode: undefined,
    skillType: "builtin",
    skillSort: 0,
    description: undefined,
    triggerHint: undefined,
    confirmRequired: "Y",
    builtinFlag: "N",
    allowedTables: undefined,
    status: "0",
    remark: undefined,
  };
  proxy.resetForm("skillRef");
}

function handleQuery() {
  queryParams.value.pageNum = 1;
  getList();
}

function resetQuery() {
  proxy.resetForm("queryRef");
  handleQuery();
}

function handleSelectionChange(selection) {
  ids.value = selection.map((item) => item.skillId);
  single.value = selection.length !== 1;
  multiple.value = !selection.length;
}

function handleAdd() {
  reset();
  open.value = true;
  title.value = "新增技能";
}

function handleUpdate(row) {
  reset();
  const skillId = row.skillId || ids.value[0];
  getSkill(skillId).then((response) => {
    form.value = response.data;
    open.value = true;
    title.value = "修改技能";
  });
}

function submitForm() {
  proxy.$refs.skillRef.validate((valid) => {
    if (!valid) return;
    const request = form.value.skillId !== undefined ? updateSkill(form.value) : addSkill(form.value);
    request.then(() => {
      proxy.$modal.msgSuccess(form.value.skillId !== undefined ? "修改成功" : "新增成功");
      open.value = false;
      getList();
    });
  });
}

function handleDelete(row) {
  const skillIds = row.skillId || ids.value;
  proxy.$modal
    .confirm(`是否确认删除技能编号为"${skillIds}"的数据项？`)
    .then(() => delSkill(skillIds))
    .then(() => {
      getList();
      proxy.$modal.msgSuccess("删除成功");
    })
    .catch(() => {});
}

function handleOpenTools(row) {
  if (!row || !row.skillCode) {
    return;
  }
  selectedSkill.value = row;
  toolDrawerOpen.value = true;
  toolLoading.value = true;
  listSkillTools(row.skillCode)
    .then((response) => {
      toolList.value = (response.data || []).map((item) => ({ ...item, updating: false }));
    })
    .finally(() => {
      toolLoading.value = false;
    });
}

function handleToolStatusChange(row, enabled) {
  if (!selectedSkill.value.skillCode || !row.toolCode) {
    return;
  }
  const oldStatus = row.status;
  const nextStatus = enabled ? "0" : "1";
  row.updating = true;
  updateSkillToolStatus(selectedSkill.value.skillCode, row.toolCode, nextStatus)
    .then(() => {
      row.status = nextStatus;
      row.enabled = enabled;
      proxy.$modal.msgSuccess(enabled ? "工具已启用" : "工具已关闭");
    })
    .catch(() => {
      row.status = oldStatus;
    })
    .finally(() => {
      row.updating = false;
    });
}

getList();
</script>

<style scoped>
.multiline-text {
  display: inline-block;
  max-width: 100%;
  line-height: 1.6;
  white-space: normal;
  word-break: break-all;
}

.code-text {
  display: inline-block;
  white-space: nowrap;
  word-break: normal;
  overflow-wrap: normal;
}

.skill-table :deep(.el-table__row) {
  cursor: pointer;
}

.tool-drawer {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tool-skill-meta {
  padding: 12px 14px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #fafafa;
}

.tool-skill-name {
  font-size: 15px;
  font-weight: 600;
  color: #1f2937;
}

.tool-skill-code,
.tool-code {
  margin-top: 4px;
  font-family: Consolas, Monaco, monospace;
  font-size: 12px;
  color: #6b7280;
}

.tool-code {
  white-space: normal;
  word-break: break-all;
  line-height: 1.5;
}

.tool-skill-desc {
  margin-top: 8px;
  font-size: 13px;
  line-height: 1.55;
  color: #4b5563;
}

.tool-name {
  font-size: 13px;
  font-weight: 600;
  color: #1f2937;
}

.tool-detail-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tool-detail-item {
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
}

.tool-detail-title {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #1f2937;
}

.tool-detail-code {
  font-family: Consolas, Monaco, monospace;
  font-size: 11px;
  font-weight: 400;
  color: #6b7280;
  word-break: break-all;
}

.tool-detail-desc {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.55;
  color: #4b5563;
  word-break: break-word;
}
</style>

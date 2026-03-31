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
        <el-button type="primary" icon="Search" @click="handleQuery">搜索</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button
          type="primary"
          plain
          icon="Plus"
          @click="handleAdd"
          v-hasPermi="['ai:skill:add']"
        >
          新增
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="success"
          plain
          icon="Edit"
          :disabled="single"
          @click="handleUpdate"
          v-hasPermi="['ai:skill:edit']"
        >
          修改
        </el-button>
      </el-col>
      <el-col :span="1.5">
        <el-button
          type="danger"
          plain
          icon="Delete"
          :disabled="multiple"
          @click="handleDelete"
          v-hasPermi="['ai:skill:remove']"
        >
          删除
        </el-button>
      </el-col>
      <right-toolbar
        v-model:showSearch="showSearch"
        @queryTable="getList"
      />
    </el-row>

    <el-table
      v-loading="loading"
      :data="skillList"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" align="center" />
      <el-table-column label="技能ID" align="center" prop="skillId" width="90" />
      <el-table-column label="技能名称" align="center" prop="skillName" min-width="140" />
      <el-table-column label="技能编码" align="center" prop="skillCode" min-width="160" />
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
      <el-table-column label="允许表" align="center" min-width="260">
        <template #default="scope">
          <span class="ellipsis-text">{{ scope.row.allowedTables || "-" }}</span>
        </template>
      </el-table-column>
      <el-table-column label="更新时间" align="center" prop="updateTime" width="180">
        <template #default="scope">
          <span>{{ formatDateTime(scope.row.updateTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="180" class-name="small-padding fixed-width">
        <template #default="scope">
          <el-button
            link
            type="primary"
            icon="Edit"
            @click="handleUpdate(scope.row)"
            v-hasPermi="['ai:skill:edit']"
          >
            修改
          </el-button>
          <el-button
            link
            type="primary"
            icon="Delete"
            :disabled="scope.row.builtinFlag === 'Y'"
            @click="handleDelete(scope.row)"
            v-hasPermi="['ai:skill:remove']"
          >
            删除
          </el-button>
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
  </div>
</template>

<script setup name="AiSkill">
import { getCurrentInstance, reactive, ref, toRefs } from "vue";
import { parseTime } from "@/utils/ruoyi";
import { listSkill, addSkill, delSkill, getSkill, updateSkill } from "@/api/ai/skill";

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

getList();
</script>

<style scoped>
.ellipsis-text {
  display: inline-block;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>

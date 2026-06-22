<template>
  <div class="app-container design-upload-page">
    <upload-drop-zone
      :sheet-type="sheetType"
      @change-type="handleSheetTypeChange"
      @files-selected="handleFilesSelected"
    />

    <mold-repair-result-card
      v-for="card in moldRepairCards"
      :key="card.id"
      :card="card"
      @remove="removeMoldRepairCard"
      @view-exceptions="goExceptionReport"
    />

    <upload-result-card
      v-for="card in cards"
      :key="card.sessionId"
      :card="card"
      @confirm-import="handleConfirmImport"
      @cancel="handleCancelCard"
    />

    <el-dialog
      v-model="approvalPickerOpen"
      title="选择审批人员"
      width="620px"
      append-to-body
      destroy-on-close
      class="approval-picker-dialog"
    >
      <div v-loading="approvalPickerLoading" class="approval-picker">
        <div class="approval-picker__summary">
          <div class="approval-picker__title">{{ pendingConfirmCard?.moldCode || "-" }} 设计审批</div>
          <div class="approval-picker__meta">
            {{ designApprovalProcessLabel }} · 请按流程节点选择具体审批人员
          </div>
        </div>

        <div v-if="selectableApprovalNodes.length" class="approval-picker__nodes">
          <div v-for="node in selectableApprovalNodes" :key="launchNodeCode(node)" class="approval-picker__node">
            <div class="approval-picker__node-head">
              <div>
                <div class="approval-picker__node-name">{{ node.nodeName || "审批节点" }}</div>
                <div class="approval-picker__node-rule">{{ launchNodeRuleText(node) }}</div>
              </div>
              <el-tag type="warning" effect="plain">必选</el-tag>
            </div>
            <el-select
              v-model="approvalOverrideForm[launchNodeCode(node)]"
              multiple
              filterable
              collapse-tags
              collapse-tags-tooltip
              placeholder="请选择审批人员"
              style="width: 100%"
            >
              <el-option
                v-for="user in launchNodeCandidateUsers(node)"
                :key="`${launchNodeCode(node)}-${user.userId ?? user.user_id}`"
                :label="launchUserLabel(user)"
                :value="Number(user.userId)"
              />
            </el-select>
          </div>
        </div>
        <el-empty v-else description="当前流程不需要发起时选人" />
      </div>
      <template #footer>
        <el-button @click="approvalPickerOpen = false">取消</el-button>
        <el-button type="primary" :loading="approvalSubmitting" @click="submitApprovalPicker">
          确认并提交审批
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="DesignUpload">
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElLoading, ElMessage, ElNotification } from "element-plus";

import { confirmDesignUploadImport, parseDesignUpload, uploadMoldRepairDrawing } from "@/api/design/upload";
import { getProcessLaunchConfig } from "@/api/workflow";
import UploadDropZone from "./components/UploadDropZone.vue";
import UploadResultCard from "./components/UploadResultCard.vue";
import MoldRepairResultCard from "./components/MoldRepairResultCard.vue";

const route = useRoute();
const router = useRouter();
const allowedSheetTypes = new Set(["steel", "hardware", "mold_repair"]);
const sheetType = ref(normalizeSheetType(route.query.sheetType));
const cards = ref([]);
const moldRepairCards = ref([]);
const approvalPickerOpen = ref(false);
const approvalPickerLoading = ref(false);
const approvalSubmitting = ref(false);
const pendingConfirmCard = ref(null);
const approvalLaunchConfig = ref(null);
const approvalOverrideForm = reactive({});

const selectableApprovalNodes = computed(() => {
  const nodes = approvalLaunchConfig.value?.nodes || [];
  return nodes.filter((node) => {
    if (nodeTypeValue(node) !== "approval") return false;
    return (node.selectionMode || node.selection_mode) === "role_user_select";
  });
});

const designApprovalProcessLabel = computed(() => {
  const type = pendingConfirmCard.value?.designOrderType || "new_model";
  return type === "new_model" ? "设计新模审批" : "修改模审批";
});

function normalizeCard(source = {}) {
  return {
    sessionId: Number(source.sessionId ?? source.session_id ?? 0),
    fileName: source.fileName ?? source.file_name ?? "",
    sheetType: source.sheetType ?? source.sheet_type ?? "",
    moldCode: source.moldCode ?? source.mold_code ?? "",
    moldCodeMatched: Boolean(source.moldCodeMatched ?? source.mold_code_matched),
    warnings: Array.isArray(source.warnings) ? source.warnings : [],
    errors: Array.isArray(source.errors) ? source.errors : [],
    techRequirements: source.techRequirements ?? source.tech_requirements ?? null,
    previewRows: Array.isArray(source.previewRows) ? source.previewRows : [],
    canImport: Boolean(source.canImport ?? source.can_import),
    duplicateUpload: Boolean(source.duplicateUpload ?? source.duplicate_upload),
    duplicateRequestNo: source.duplicateRequestNo ?? source.duplicate_request_no ?? "",
    totalQuantity: Number(source.totalQuantity ?? source.total_quantity ?? 0),
    expectedDate: source.expectedDate ?? source.expected_date ?? "",
    designOrderType: source.designOrderType ?? source.design_order_type ?? "new_model",
    designOrderSubType: source.designOrderSubType ?? source.design_order_sub_type ?? "",
    urgencyLevel: source.urgencyLevel ?? source.urgency_level ?? "normal",
    requestNo: source.requestNo ?? source.request_no ?? "",
    statusText: source.statusText ?? source.status_text ?? "",
  };
}

function normalizeMoldRepairCard(source = {}, fileName = "") {
  return {
    id: `${Date.now()}-${fileName}`,
    fileName: source.fileName ?? source.file_name ?? fileName,
    factoryModel: source.factoryModel ?? source.factory_model ?? "",
    oldDxf: source.oldDxf ?? source.old_dxf ?? "",
    summaryModify: Number(source.summaryModify ?? source.summary_modify ?? 0),
    summaryAdd: Number(source.summaryAdd ?? source.summary_add ?? 0),
    summaryDelete: Number(source.summaryDelete ?? source.summary_delete ?? 0),
    totalExceptions: Number(source.totalExceptions ?? source.total_exceptions ?? 0),
    exceptions: Array.isArray(source.exceptions) ? source.exceptions : [],
    warnings: Array.isArray(source.warnings) ? source.warnings : [],
    statusText: source.message ?? "已上报异常",
  };
}

function updateCard(sessionId, patch) {
  cards.value = cards.value.map((item) => (item.sessionId === sessionId ? { ...item, ...patch } : item));
}

function showOnlyLatestUploadCard(card) {
  cards.value = [card];
  moldRepairCards.value = [];
}

function showOnlyLatestMoldRepairCard(card) {
  moldRepairCards.value = [card];
  cards.value = [];
}

function handleCancelCard(card) {
  cards.value = cards.value.filter((item) => item.sessionId !== card.sessionId);
}

function removeMoldRepairCard(card) {
  moldRepairCards.value = moldRepairCards.value.filter((item) => item.id !== card.id);
}

function normalizeSheetType(value) {
  const raw = Array.isArray(value) ? value[0] : value;
  const normalized = String(raw || "").trim();
  return allowedSheetTypes.has(normalized) ? normalized : "hardware";
}

function goExceptionReport(card = {}, exceptionRow = null) {
  const firstException = exceptionRow || (Array.isArray(card.exceptions) ? card.exceptions[0] : null);
  router.push({
    path: "/scheduling/planning/exception-center",
    query: {
      sourceType: "design",
      type: "mold_repair_modify",
      moldNo: card.factoryModel || undefined,
      partNo: firstException?.partNo || firstException?.partKey || undefined,
      exceptionId: firstException?.exceptionId || undefined,
    },
  });
}

function isValidDesignUploadFileName(fileName) {
  return DESIGN_UPLOAD_FILENAME_PATTERN.test(String(fileName || "").trim());
}

function getInvalidDesignUploadFiles(files = []) {
  return files.filter((file) => !isValidDesignUploadFileName(file?.name));
}

function handleSheetTypeChange(value) {
  const nextType = normalizeSheetType(value);
  sheetType.value = nextType;
  if (normalizeSheetType(route.query.sheetType) === nextType) {
    return;
  }
  router.replace({
    query: {
      ...route.query,
      sheetType: nextType,
    },
  });
}

async function handleMoldRepairUpload(file) {
  const formData = new FormData();
  formData.append("file", file);
  const loading = ElLoading.service({
    lock: true,
    text: "正在解析改模图纸并创建异常，请稍候...",
    background: "rgba(0, 0, 0, 0.35)",
  });
  try {
    const response = await uploadMoldRepairDrawing(formData);
    const data = response.data || response;
    showOnlyLatestMoldRepairCard(normalizeMoldRepairCard(data, file.name));
    ElMessage.success(data.message || `已创建 ${data.totalExceptions ?? 0} 条修模改模异常`);
  } catch (error) {
    ElMessage.error(error?.message || `修模改模处理失败：${file.name}`);
  } finally {
    loading.close();
  }
}

async function handleFilesSelected(files) {
  const invalidFiles = getInvalidDesignUploadFiles(files);
  if (invalidFiles.length) {
    invalidFiles.forEach((file) => {
      ElMessage.error(`文件名错误：${file.name}，${DESIGN_UPLOAD_FILENAME_HINT}`);
    });
  }

  const validFiles = files.filter((file) => isValidDesignUploadFileName(file?.name));
  if (!validFiles.length) {
    return;
  }

  if (sheetType.value === "mold_repair") {
    for (const file of validFiles) {
      await handleMoldRepairUpload(file);
    }
    return;
  }

  for (const file of validFiles) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("sheetType", sheetType.value);
    try {
      const response = await parseDesignUpload(formData);
      showOnlyLatestUploadCard(normalizeCard(response.data || response));
      ElMessage.success(`已解析文件：${file.name}`);
    } catch (error) {
      ElMessage.error(error?.message || `解析失败：${file.name}`);
    }
  }
}

async function handleConfirmImport(card) {
  const processCode = resolveDesignApprovalProcessCode(card.designOrderType);
  approvalPickerLoading.value = true;
  pendingConfirmCard.value = card;
  try {
    const response = await getProcessLaunchConfig(processCode);
    approvalLaunchConfig.value = response.data || response || null;
    resetApprovalOverrideForm();
    if (selectableApprovalNodes.value.length) {
      approvalPickerOpen.value = true;
      return;
    }
  } catch (error) {
    approvalLaunchConfig.value = null;
    console.warn("审批模板配置读取失败，按默认审批流程提交", error);
  } finally {
    approvalPickerLoading.value = false;
  }
  await submitConfirmImport(card, []);
}

async function submitApprovalPicker() {
  if (!pendingConfirmCard.value) return;
  const missingNode = selectableApprovalNodes.value.find((node) => {
    return isLaunchNodeRequired(node) && !(approvalOverrideForm[launchNodeCode(node)] || []).length;
  });
  if (missingNode) {
    ElMessage.warning(`请选择“${missingNode.nodeName || "审批节点"}”的审批人员`);
    return;
  }
  const approverOverrides = selectableApprovalNodes.value
    .map((node) => ({
      nodeCode: launchNodeCode(node),
      roleIds: launchNodeRoleIds(node),
      userIds: (approvalOverrideForm[launchNodeCode(node)] || []).map(Number).filter(Boolean),
    }))
    .filter((item) => item.userIds.length || item.roleIds.length);

  approvalSubmitting.value = true;
  try {
    await submitConfirmImport(pendingConfirmCard.value, approverOverrides);
    approvalPickerOpen.value = false;
  } finally {
    approvalSubmitting.value = false;
  }
}

async function submitConfirmImport(card, approverOverrides = []) {
  try {
    const response = await confirmDesignUploadImport({
      sessionId: card.sessionId,
      sheetType: card.sheetType,
      moldCode: card.moldCode,
      designOrderType: card.designOrderType || "new_model",
      designOrderSubType: card.designOrderSubType || "",
      urgencyLevel: card.urgencyLevel || "normal",
      expectedDate: card.expectedDate || "",
      approverOverrides,
      previewRows: card.previewRows,
    });
    const data = response.data || response;
    const processName = data.processName ?? data.process_name ?? designApprovalProcessLabel.value;
    const currentNodeName = data.currentNodeName ?? data.current_node_name ?? "下一审批节点";
    const submitMessage = data.message || `已提交${processName}`;
    updateCard(card.sessionId, {
      requestNo: data.draftNo ?? data.draft_no ?? data.requestNo ?? data.request_no ?? "",
      statusText: `已提交${processName}`,
    });
    ElMessage.success(submitMessage);
    ElNotification({
      title: "有一条设计上传待审批",
      message: `${processName}已进入“${currentNodeName}”，请审批人到“我的待办”处理。`,
      type: "success",
      position: "bottom-right",
      duration: 6000,
      customClass: "design-upload-approval-notification",
    });
  } catch {
    // request interceptor shows the backend business error.
  }
}

function resolveDesignApprovalProcessCode(designOrderType) {
  return String(designOrderType || "new_model") === "new_model"
    ? "design_new_model_approval"
    : "design_modify_model_approval";
}

function resetApprovalOverrideForm() {
  Object.keys(approvalOverrideForm).forEach((key) => delete approvalOverrideForm[key]);
  selectableApprovalNodes.value.forEach((node) => {
    approvalOverrideForm[launchNodeCode(node)] = Array.isArray(node.approverUserIds || node.approver_user_ids)
      ? (node.approverUserIds || node.approver_user_ids).map(Number).filter(Boolean)
      : [];
  });
}

function launchNodeCode(node = {}) {
  return node.nodeCode || node.node_code || "";
}

function launchNodeRoleIds(node = {}) {
  const value = node.roleIds || node.role_ids || [];
  return Array.isArray(value) ? value.map(Number).filter(Boolean) : [];
}

function nodeTypeValue(node = {}) {
  return node.nodeType || node.node_type || "";
}

function isLaunchNodeRequired(node = {}) {
  return (node.selectionMode || node.selection_mode) === "role_user_select";
}

function launchNodeCandidateUsers(node = {}) {
  const users = Array.isArray(node.candidateUsers || node.candidate_users) ? (node.candidateUsers || node.candidate_users) : [];
  const seen = new Set();
  return users.filter((user) => {
    const id = Number(user.userId ?? user.user_id);
    if (!id || seen.has(id)) return false;
    seen.add(id);
    return true;
  });
}

function launchUserLabel(user = {}) {
  const name = user.nickName || user.nick_name || user.userName || user.user_name || user.userId || user.user_id;
  const roleName = user.roleName || user.role_name;
  return roleName ? `${name} / ${roleName}` : String(name || "");
}

function launchNodeRuleText(node = {}) {
  const selectionMode = node.selectionMode || node.selection_mode;
  if (selectionMode === "role_user_select") {
    return "发起时必须从该角色人员中选择";
  }
  return "按流程模板自动处理";
}
</script>

<style scoped>
.design-upload-page {
  padding-bottom: 40px;
}

.approval-picker {
  min-height: 180px;
}

.approval-picker__summary {
  padding: 14px 16px;
  margin-bottom: 16px;
  border: 1px solid #e5eaf3;
  border-radius: 8px;
  background: #f8fbff;
}

.approval-picker__title {
  color: #17233d;
  font-size: 16px;
  font-weight: 700;
}

.approval-picker__meta {
  margin-top: 4px;
  color: #6b778c;
  font-size: 13px;
}

.approval-picker__nodes {
  display: grid;
  gap: 12px;
}

.approval-picker__node {
  padding: 14px;
  border: 1px solid #e5eaf3;
  border-radius: 8px;
  background: #fff;
}

.approval-picker__node-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.approval-picker__node-name {
  color: #17233d;
  font-weight: 700;
}

.approval-picker__node-rule {
  margin-top: 3px;
  color: #8b97aa;
  font-size: 12px;
}

:global(.design-upload-approval-notification) {
  width: 380px;
  padding: 12px 14px;
  border: 1px solid #d7ecd9;
  border-radius: 10px;
  background: linear-gradient(180deg, #f8fff9 0%, #ffffff 100%);
  box-shadow: 0 10px 28px rgba(23, 35, 61, 0.12);
}

:global(.design-upload-approval-notification .el-notification__group) {
  margin-left: 10px;
  padding-right: 8px;
}

:global(.design-upload-approval-notification .el-notification__title) {
  color: #17233d;
  font-size: 14px;
  font-weight: 700;
  line-height: 20px;
}

:global(.design-upload-approval-notification .el-notification__content) {
  margin-top: 5px;
  color: #5c6b82;
  font-size: 13px;
  line-height: 1.45;
}

:global(.design-upload-approval-notification .el-notification__icon) {
  width: 20px;
  height: 20px;
  margin-top: 1px;
  font-size: 20px;
}

:global(.design-upload-approval-notification .el-notification__closeBtn) {
  top: 12px;
  right: 12px;
  color: #8b97aa;
}
</style>

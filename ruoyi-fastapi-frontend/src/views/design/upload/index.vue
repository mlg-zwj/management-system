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

    <el-drawer
      v-model="approvalPickerOpen"
      direction="rtl"
      size="min(560px, 92vw)"
      append-to-body
      destroy-on-close
      class="approval-detail-drawer approval-launch-drawer"
      title="提交设计审批"
    >
      <div v-loading="approvalPickerLoading" class="approval-page approval-launch">
        <section class="approval-hero">
          <div>
            <div class="approval-hero__eyebrow">设计订单</div>
            <h2>{{ pendingConfirmCard?.moldCode || "-" }} {{ designApprovalProcessLabel }}</h2>
            <p>按业务类型确认审批流，再为角色审批节点添加人员。</p>
          </div>
          <el-tag size="large" type="success" effect="plain">{{ designOrderTypeLabel(pendingConfirmCard?.designOrderType) }}</el-tag>
        </section>

        <section class="approval-summary">
          <div class="approval-summary__item">
            <span>流程名称</span>
            <strong>{{ launchProcessName }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>当前状态</span>
            <strong>{{ approvalPickerLoading ? "读取审批节点" : "提交前配置" }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>业务类型</span>
            <strong>{{ designOrderTypeLabel(pendingConfirmCard?.designOrderType) }}</strong>
          </div>
          <div class="approval-summary__item">
            <span>审批路径</span>
            <strong>{{ designApprovalProcessPath }}</strong>
          </div>
        </section>

        <section class="approval-section">
          <div class="approval-section__title">审批流程</div>
          <div v-if="approvalRenderNodes.length" class="approval-flow approval-launch-flow">
            <div
              v-for="item in approvalRenderNodes"
              :key="item.terminal ? 'END' : launchNodeCode(item.node)"
              :class="[
                'approval-flow__item',
                item.terminal ? 'is-waiting is-end' : nodeLaunchClassName(item.node),
              ]"
            >
              <div class="approval-flow__rail">
                <span class="approval-flow__dot"></span>
              </div>
              <div class="approval-flow__content">
                <div class="approval-flow__head">
                  <div>
                    <h3>{{ item.terminal ? "结束" : launchNodeName(item.node) }}</h3>
                    <p>{{ item.terminal ? "待流转" : launchNodeRuleText(item.node) }}</p>
                  </div>
                  <span class="approval-flow__time">{{ item.terminal ? "-" : nodeLaunchStateLabel(item.node) }}</span>
                </div>
                <template v-if="!item.terminal">
                  <div v-if="nodeCanSelectUser(item.node)" class="approval-launch__picker approval-flow__people">
                    <div v-if="selectedApprovalUser(item.node)" class="approval-flow__person approval-launch__selected-person">
                      <span class="approval-flow__avatar">{{ personInitial(selectedApprovalUser(item.node).label) }}</span>
                      <span class="approval-flow__person-main">
                        <strong>{{ selectedApprovalUser(item.node).label }}</strong>
                        <em>{{ userMetaText(selectedApprovalUser(item.node)) || launchNodeName(item.node) }}</em>
                      </span>
                      <el-button size="small" type="primary" plain @click="toggleNodePicker(item.node)">
                        更换
                      </el-button>
                    </div>
                    <el-button
                      v-else
                      class="approval-launch__add"
                      plain
                      :disabled="!launchNodeCandidateUsers(item.node).length"
                      @click="toggleNodePicker(item.node)"
                    >
                      + 添加人员
                    </el-button>

                    <div v-if="openPickerNodeCode === launchNodeCode(item.node)" class="approval-launch__people-menu">
                      <div class="approval-launch__filters">
                        <el-select
                          v-model="approvalPickerFilters[launchNodeCode(item.node)].deptName"
                          placeholder="全部部门"
                          clearable
                          size="small"
                        >
                          <el-option
                            v-for="deptName in launchNodeDeptOptions(item.node)"
                            :key="deptName"
                            :label="deptName"
                            :value="deptName"
                          />
                        </el-select>
                        <el-select
                          v-model="approvalPickerFilters[launchNodeCode(item.node)].postName"
                          placeholder="全部岗位"
                          clearable
                          size="small"
                        >
                          <el-option
                            v-for="postName in launchNodePostOptions(item.node)"
                            :key="postName"
                            :label="postName"
                            :value="postName"
                          />
                        </el-select>
                      </div>
                      <button
                        v-for="user in filteredLaunchNodeUsers(item.node)"
                        :key="`${launchNodeCode(item.node)}-${user.value}`"
                        class="approval-flow__person approval-launch__person"
                        :class="{ 'is-active': approvalOverrideForm[launchNodeCode(item.node)] === user.value }"
                        type="button"
                        @click="selectLaunchNodeUser(item.node, user)"
                      >
                        <span class="approval-flow__avatar">{{ personInitial(user.label) }}</span>
                        <span class="approval-flow__person-main">
                          <strong>{{ user.label }}</strong>
                          <em>{{ userMetaText(user) || launchNodeName(item.node) }}</em>
                        </span>
                      </button>
                      <el-empty
                        v-if="!filteredLaunchNodeUsers(item.node).length"
                        description="当前筛选下暂无人员"
                        :image-size="48"
                      />
                    </div>
                    <div v-if="!launchNodeCandidateUsers(item.node).length" class="approval-flow__comment">
                      <span>提示</span>暂无可选人员，请检查流程角色配置。
                    </div>
                  </div>
                  <div v-else class="approval-flow__people">
                    <div class="approval-flow__person">
                      <span class="approval-flow__avatar">系统</span>
                      <span class="approval-flow__person-main">
                        <strong>自动匹配</strong>
                        <em>按流程模板处理</em>
                      </span>
                    </div>
                  </div>
                </template>
                <div v-else class="approval-flow__people">
                  <div class="approval-flow__person">
                    <span class="approval-flow__avatar">系统</span>
                    <span class="approval-flow__person-main">
                      <strong>系统</strong>
                      <em>待流转</em>
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <el-empty v-else :description="approvalPickerLoading ? '正在读取审批节点...' : '暂未读取到审批节点，请检查流程定义。'" />
        </section>
      </div>
      <template #footer>
        <el-button @click="approvalPickerOpen = false">取消</el-button>
        <el-button
          type="primary"
          :loading="approvalSubmitting"
          :disabled="approvalPickerLoading || !approvalNodes.length"
          @click="submitApprovalPicker"
        >
          提交设计审批
        </el-button>
      </template>
    </el-drawer>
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
const approvalPickerFilters = reactive({});
const openPickerNodeCode = ref("");
const DESIGN_UPLOAD_FILENAME_PATTERN = /^M\d{6}-P/i;
const DESIGN_UPLOAD_FILENAME_HINT = "需以 M + 6 位数字 + -P 开头，例如 M250238-P5料单.xlsx";

const approvalNodes = computed(() => {
  const nodes = approvalLaunchConfig.value?.nodes || [];
  return nodes.filter((node) => nodeTypeValue(node) === "approval");
});

const selectableApprovalNodes = computed(() => {
  return approvalNodes.value.filter((node) => nodeCanSelectUser(node));
});

const approvalRenderNodes = computed(() => {
  if (!approvalNodes.value.length) return [];
  return [
    ...approvalNodes.value.map((node) => ({ node, terminal: false })),
    { terminal: true, node: { nodeCode: "END", nodeName: "结束", nodeType: "end" } },
  ];
});

const designApprovalProcessLabel = computed(() => {
  const type = pendingConfirmCard.value?.designOrderType || "new_model";
  return type === "new_model" ? "设计新模审批" : "修改模审批";
});

const launchProcessName = computed(() => {
  const process = approvalLaunchConfig.value?.process || {};
  return process.processName || process.process_name || designApprovalProcessLabel.value;
});

const designApprovalProcessPath = computed(() => {
  return approvalNodes.value.map((node) => launchNodeName(node).replace(/审批$/, "")).join(" -> ") || "-";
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
    const loading = ElLoading.service({
      lock: true,
      text: "正在解析采购清单并匹配图纸，首次附图订购拆图可能需要数分钟，请稍候...",
      background: "rgba(0, 0, 0, 0.35)",
    });
    try {
      const response = await parseDesignUpload(formData);
      showOnlyLatestUploadCard(normalizeCard(response.data || response));
      ElMessage.success(`已解析文件：${file.name}`);
    } catch (error) {
      ElMessage.error(error?.message || `解析失败：${file.name}`);
    } finally {
      loading.close();
    }
  }
}

async function handleConfirmImport(card) {
  const processCode = resolveDesignApprovalProcessCode(card.designOrderType);
  approvalPickerLoading.value = true;
  pendingConfirmCard.value = card;
  approvalPickerOpen.value = true;
  approvalLaunchConfig.value = null;
  openPickerNodeCode.value = "";
  resetApprovalOverrideForm();
  try {
    const response = await getProcessLaunchConfig(processCode);
    approvalLaunchConfig.value = response.data || response || null;
    resetApprovalOverrideForm();
  } catch (error) {
    approvalLaunchConfig.value = null;
    console.warn("审批模板配置读取失败，按默认审批流程提交", error);
    ElMessage.warning("审批流程配置读取失败，请检查流程定义后再提交");
  } finally {
    approvalPickerLoading.value = false;
  }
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
      userIds: [Number(approvalOverrideForm[launchNodeCode(node)])].filter(Boolean),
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
  Object.keys(approvalPickerFilters).forEach((key) => delete approvalPickerFilters[key]);
  selectableApprovalNodes.value.forEach((node) => {
    const code = launchNodeCode(node);
    const defaultUserIds = Array.isArray(node.approverUserIds || node.approver_user_ids)
      ? (node.approverUserIds || node.approver_user_ids).map(Number).filter(Boolean)
      : [];
    approvalOverrideForm[code] = defaultUserIds[0] ? String(defaultUserIds[0]) : "";
    approvalPickerFilters[code] = { deptName: "", postName: "" };
  });
}

function launchNodeCode(node = {}) {
  return node.nodeCode || node.node_code || "";
}

function launchNodeName(node = {}) {
  return node.nodeName || node.node_name || "审批节点";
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
  const users = [];
  const seen = new Set();
  const addUser = (source = {}, roleName = "") => {
    const id = Number(source.userId ?? source.user_id);
    if (!id || seen.has(id)) return;
    seen.add(id);
    users.push({
      ...source,
      value: String(id),
      label: String(source.nickName || source.nick_name || source.userName || source.user_name || id),
      roleName: roleName || source.roleName || source.role_name || "",
      deptName: source.deptName || source.dept_name || "",
      postNames: normalizeTextList(source.postNames || source.post_names),
    });
  };
  const directUsers = Array.isArray(node.candidateUsers || node.candidate_users) ? (node.candidateUsers || node.candidate_users) : [];
  directUsers.forEach((user) => addUser(user));
  const roles = Array.isArray(node.roles) ? node.roles : [];
  roles.forEach((role) => {
    const roleName = role.roleName || role.role_name || "";
    const roleUsers = Array.isArray(role.candidateUsers || role.candidate_users)
      ? (role.candidateUsers || role.candidate_users)
      : [];
    roleUsers.forEach((user) => addUser(user, roleName));
  });
  return users;
}

function nodeCanSelectUser(node = {}) {
  const selectionMode = node.selectionMode || node.selection_mode || "role_auto";
  const approverType = node.approverType || node.approver_type || "";
  const allowOverride = node.allowSubmitterOverride === true || node.allow_submitter_override === true;
  return (
    launchNodeCandidateUsers(node).length > 0 &&
    (selectionMode === "role_user_select" || allowOverride || approverType === "role")
  );
}

function selectedApprovalUser(node = {}) {
  const selectedId = approvalOverrideForm[launchNodeCode(node)];
  if (!selectedId) return null;
  return launchNodeCandidateUsers(node).find((user) => user.value === String(selectedId)) || null;
}

function ensureNodePickerFilter(node = {}) {
  const code = launchNodeCode(node);
  if (!approvalPickerFilters[code]) {
    approvalPickerFilters[code] = { deptName: "", postName: "" };
  }
  return approvalPickerFilters[code];
}

function toggleNodePicker(node = {}) {
  const code = launchNodeCode(node);
  ensureNodePickerFilter(node);
  openPickerNodeCode.value = openPickerNodeCode.value === code ? "" : code;
}

function selectLaunchNodeUser(node = {}, user = {}) {
  approvalOverrideForm[launchNodeCode(node)] = user.value;
  openPickerNodeCode.value = "";
}

function filteredLaunchNodeUsers(node = {}) {
  const filters = ensureNodePickerFilter(node);
  return launchNodeCandidateUsers(node).filter((user) => {
    const deptMatched = !filters.deptName || user.deptName === filters.deptName;
    const postMatched = !filters.postName || user.postNames.includes(filters.postName);
    return deptMatched && postMatched;
  });
}

function launchNodeDeptOptions(node = {}) {
  return uniqueTexts(launchNodeCandidateUsers(node).map((user) => user.deptName));
}

function launchNodePostOptions(node = {}) {
  return uniqueTexts(launchNodeCandidateUsers(node).flatMap((user) => user.postNames));
}

function launchUserLabel(user = {}) {
  const name = user.label || user.nickName || user.nick_name || user.userName || user.user_name || user.userId || user.user_id;
  const roleName = user.roleName || user.role_name;
  return roleName ? `${name} / ${roleName}` : String(name || "");
}

function userMetaText(user = {}) {
  return uniqueTexts([user.deptName || "", ...(user.postNames || []), user.roleName || ""]).join(" / ");
}

function normalizeTextList(value) {
  if (Array.isArray(value)) {
    return value.map((item) => String(item || "").trim()).filter(Boolean);
  }
  const text = String(value || "").trim();
  return text ? [text] : [];
}

function uniqueTexts(values = []) {
  return Array.from(new Set(values.map((item) => String(item || "").trim()).filter(Boolean)));
}

function launchNodeRuleText(node = {}) {
  const selectionMode = node.selectionMode || node.selection_mode;
  const approverType = node.approverType || node.approver_type;
  if (approverType === "dept_head") {
    return "不选则自动匹配部门主管，也可以指定本节点审批人";
  }
  if (selectionMode === "role_user_select") {
    return "发起时必须从该角色人员中选择";
  }
  return "按流程模板自动处理";
}

function designOrderTypeLabel(value) {
  return String(value || "new_model") === "repair_other" ? "修改模" : "新模";
}

function nodeLaunchClassName(node = {}) {
  if (selectedApprovalUser(node)) {
    return "is-approved";
  }
  return nodeCanSelectUser(node) ? "is-current" : "is-waiting";
}

function nodeLaunchStateLabel(node = {}) {
  if (selectedApprovalUser(node)) {
    return "已选择";
  }
  return nodeCanSelectUser(node) ? "待选择" : "自动";
}

function personInitial(name = "") {
  const text = String(name || "").trim();
  if (!text) return "-";
  if (/^[A-Za-z0-9_ -]+$/.test(text)) {
    return text.replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase();
  }
  return text.slice(-2);
}
</script>

<style scoped>
.design-upload-page {
  padding-bottom: 40px;
}

.approval-detail-drawer :deep(.el-drawer__header) {
  margin-bottom: 0;
  padding: 10px 18px 8px;
  border-bottom: 1px solid #edf0f5;
  color: #111827;
  font-size: 16px;
  font-weight: 700;
}

.approval-detail-drawer :deep(.el-drawer__body) {
  padding: 8px 18px 12px;
  overflow-y: auto;
}

.approval-detail-drawer :deep(.el-drawer__footer) {
  padding: 8px 18px 10px;
  border-top: 1px solid #edf0f5;
}

.approval-page {
  display: grid;
  gap: 9px;
  color: #1f2937;
}

.approval-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 14px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #fbfcff;
}

.approval-hero__eyebrow {
  margin-bottom: 5px;
  color: #16a34a;
  font-size: 13px;
  font-weight: 700;
}

.approval-hero h2 {
  margin: 0;
  color: #111827;
  font-size: 19px;
  font-weight: 700;
  line-height: 1.3;
}

.approval-hero p {
  margin: 5px 0 0;
  color: #6b7280;
  font-size: 13px;
}

.approval-summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
}

.approval-summary__item {
  display: grid;
  gap: 3px;
  min-width: 0;
  padding: 7px 10px;
  border-right: 1px solid #e5e7eb;
  background: #ffffff;
}

.approval-summary__item:nth-child(2n) {
  border-right: 0;
}

.approval-summary__item span {
  color: #8a95a8;
  font-size: 12px;
}

.approval-summary__item strong {
  overflow: hidden;
  color: #1f2937;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.approval-section {
  display: grid;
  gap: 8px;
}

.approval-section__title {
  color: #111827;
  font-size: 15px;
  font-weight: 700;
}

.approval-flow {
  display: grid;
  gap: 0;
  padding-top: 2px;
}

.approval-flow__item {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr);
  min-height: 60px;
}

.approval-flow__rail {
  position: relative;
  display: flex;
  justify-content: center;
}

.approval-flow__rail::after {
  position: absolute;
  top: 15px;
  bottom: -10px;
  width: 2px;
  background: #dfe4ec;
  content: "";
}

.approval-flow__item:last-child .approval-flow__rail::after {
  display: none;
}

.approval-flow__dot {
  position: relative;
  z-index: 1;
  width: 11px;
  height: 11px;
  margin-top: 5px;
  border: 2px solid #bfc7d5;
  border-radius: 50%;
  background: #ffffff;
}

.approval-flow__content {
  min-width: 0;
  margin-bottom: 7px;
  padding: 0 0 7px 0;
  border-bottom: 1px solid #f1f3f6;
  background: #ffffff;
}

.approval-flow__head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  min-height: 24px;
}

.approval-flow__head h3 {
  margin: 0;
  color: #111827;
  font-size: 14px;
  font-weight: 700;
}

.approval-flow__head p {
  margin: 2px 0 0;
  color: #7c8599;
  font-size: 12px;
}

.approval-flow__time {
  flex: 0 0 auto;
  color: #9aa3b2;
  font-size: 12px;
}

.approval-flow__people {
  display: grid;
  gap: 6px;
  margin-top: 5px;
}

.approval-flow__person {
  display: flex;
  align-items: center;
  gap: 10px;
}

.approval-flow__avatar {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #eef3ff;
  color: #2563eb;
  font-size: 13px;
  font-weight: 700;
  flex: 0 0 auto;
}

.approval-flow__item.is-approved .approval-flow__avatar::after,
.approval-flow__item.is-current .approval-flow__avatar::after {
  position: absolute;
  right: -1px;
  bottom: -1px;
  width: 14px;
  height: 14px;
  border: 2px solid #ffffff;
  border-radius: 50%;
  background: #22c55e;
  color: #ffffff;
  font-size: 10px;
  line-height: 10px;
  text-align: center;
  content: "✓";
}

.approval-flow__item.is-current .approval-flow__avatar::after {
  background: #f97316;
  content: "";
}

.approval-flow__person-main {
  display: grid;
  gap: 2px;
  min-width: 0;
}

.approval-flow__person-main strong {
  overflow: hidden;
  color: #111827;
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.approval-flow__person-main em {
  overflow: hidden;
  color: #22a354;
  font-size: 12px;
  font-style: normal;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.approval-flow__item.is-current .approval-flow__person-main em {
  color: #f97316;
}

.approval-flow__item.is-waiting .approval-flow__person-main em {
  color: #9aa3b2;
}

.approval-flow__comment {
  display: inline-flex;
  gap: 6px;
  margin-top: 6px;
  padding: 5px 8px;
  border-radius: 6px;
  background: #f7f8fa;
  color: #4b5563;
  font-size: 12px;
}

.approval-flow__comment span {
  color: #8a95a8;
}

.approval-flow__item.is-approved .approval-flow__dot {
  border-color: #22c55e;
  background: #ffffff;
}

.approval-flow__item.is-current .approval-flow__dot {
  border-color: #f97316;
  background: #f97316;
  box-shadow: 0 0 0 4px rgba(249, 115, 22, 0.14);
}

.approval-flow__item.is-rejected .approval-flow__dot {
  border-color: #ef4444;
  background: #ef4444;
}

.approval-launch__picker {
  position: relative;
}

.approval-launch__selected-person {
  padding-right: 4px;
}

.approval-launch__selected-person .el-button {
  margin-left: auto;
}

.approval-launch__add {
  width: 160px;
  border-color: #cfd8e6;
  color: #2563eb;
  font-weight: 600;
}

.approval-launch__people-menu {
  margin-top: 2px;
  padding: 10px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #ffffff;
  box-shadow: 0 12px 28px rgba(23, 35, 61, 0.12);
}

.approval-launch__filters {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 8px;
}

.approval-launch__person {
  width: 100%;
  padding: 8px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
}

.approval-launch__person:hover,
.approval-launch__person.is-active {
  background: #f3f6fb;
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

<template>
  <div :class="{ 'is-dark-mode': isDarkMode }" class="app-container chat-container">
    <el-container ref="chatLayoutRef" class="chat-layout">
      <!-- 侧边栏：会话历史 -->
      <div
        :class="['session-sidebar-shell', { 'is-collapsed': sidebarCollapsed }]"
        :style="sidebarShellStyle"
      >
        <el-aside class="session-sidebar">
          <div class="sidebar-header">
            <div class="sidebar-brand-row">
              <button
                type="button"
                class="sidebar-brand"
                :class="{ 'is-collapsed': sidebarCollapsed }"
                @click="sidebarCollapsed && toggleSidebarCollapse()"
              >
                <span class="sidebar-brand-mark">AI</span>
                <div v-if="!sidebarCollapsed" class="sidebar-brand-copy">
                  <div class="sidebar-brand-title">Ai Chat</div>
                  <div class="sidebar-brand-subtitle">智能会话工作台</div>
                </div>
              </button>
              <button
                v-if="!sidebarCollapsed"
                type="button"
                class="sidebar-toggle-btn"
                @click="toggleSidebarCollapse"
                title="折叠侧边栏"
              >
                <el-icon><Fold /></el-icon>
              </button>
            </div>
            <div class="sidebar-control-bar" :class="{ 'is-collapsed': sidebarCollapsed }">
              <button
                v-if="sidebarCollapsed"
                type="button"
                class="sidebar-control-btn is-ghost"
                title="展开侧边栏"
                @click="toggleSidebarCollapse"
              >
                <el-icon><Expand /></el-icon>
              </button>
              <button
                type="button"
                class="sidebar-control-btn is-primary"
                title="开启新对话"
                @click="clearChat"
              >
                <el-icon><Plus /></el-icon>
                <span v-if="!sidebarCollapsed">开启新对话</span>
              </button>
            </div>
          </div>
          <div class="session-list" v-loading="sessionLoading">
            <template v-if="!sidebarCollapsed">
              <div
                v-for="group in sessionGroups"
                :key="group.label"
                class="session-group"
              >
                <div class="session-group-label">{{ group.label }}</div>
                <div
                  v-for="session in group.items"
                  :key="session.sessionId"
                  :class="[
                    'session-item',
                    currentSessionId === session.sessionId ? 'active' : '',
                  ]"
                  @click="loadSession(session.sessionId)"
                >
                  <div class="session-info">
                    <div class="session-title">
                      {{ session.sessionTitle || "新对话" }}
                    </div>
                  </div>
                  <el-button
                    class="delete-btn"
                    type="danger"
                    link
                    icon="Delete"
                    @click.stop="handleDeleteSession(session.sessionId)"
                  ></el-button>
                </div>
              </div>
            </template>
            <div
              v-if="!sessionList.length && !sessionLoading && !sidebarCollapsed"
              class="empty-session"
            >
              暂无历史对话
            </div>
          </div>
        </el-aside>
        <div
          v-if="!sidebarCollapsed"
          class="sidebar-resizer"
          @mousedown="startSidebarResize"
        ></div>
      </div>

      <!-- 主区域：对话窗口 -->
      <el-main class="chat-main">
        <div class="chat-header">
          <div class="header-left">
            <span class="header-title">{{ currentSessionTitle }}</span>
            <span class="header-subtitle">内容由 AI 智能助手生成</span>
          </div>
          <div class="header-right">
            <el-tooltip content="全局参数配置" placement="bottom">
              <el-button
                class="header-icon-btn"
                icon="Setting"
                circle
                @click="openConfigDialog"
              ></el-button>
            </el-tooltip>
            <el-select
              class="model-select"
              v-model="currentModelId"
              placeholder="选择模型"
              size="large"
            >
              <el-option
                v-for="item in modelOptions"
                :key="item.modelId"
                :label="`${item.provider}/${item.modelCode}`"
                :value="item.modelId"
              />
            </el-select>
          </div>
        </div>

        <div class="chat-history" ref="chatHistoryRef" @scroll="handleScroll">
          <div
            class="chat-content"
            ref="chatContentRef"
            :class="{ 'is-empty': messageList.length === 0 }"
          >
            <div v-if="messageList.length === 0" class="welcome-screen">
              <div class="welcome-copy">
                <h2>有什么我能帮你的吗？</h2>
                <p class="welcome-desc">
                  可以直接输入问题，也可以点击下面的推荐语句快速填入输入框。
                </p>
              </div>
              <div class="prompt-grid">
                <button
                  v-for="prompt in quickPrompts"
                  :key="prompt"
                  type="button"
                  class="prompt-chip"
                  @click="applyPrompt(prompt)"
                >
                  {{ prompt }}
                </button>
              </div>
            </div>

            <div
              v-for="(msg, index) in messageList"
              :key="index"
              :class="[
                'message-row',
                msg.role === 'user' ? 'message-user' : 'message-ai',
              ]"
            >
              <div class="message-avatar">
                <el-avatar
                  v-if="msg.role === 'user' && currentUserAvatar"
                  :src="currentUserAvatar"
                  :size="40"
                  :class="['avatar-user', 'avatar-image']"
                ></el-avatar>
                <el-avatar
                  v-else-if="msg.role === 'assistant'"
                  :size="40"
                  class="avatar-ai avatar-ai-icon"
                >
                  <svg-icon icon-class="ai-chat" class-name="message-ai-avatar-icon" />
                </el-avatar>
                <el-avatar
                  v-else
                  :icon="'UserFilled'"
                  :size="40"
                  class="avatar-user"
                ></el-avatar>
              </div>
              <div class="message-content-wrapper">
                <div class="message-sender">
                  {{ msg.role === "user" ? "我" : "AI 助手" }}
                  <span class="message-time" v-if="msg.createdAt">{{
                    formatTime(msg.createdAt)
                  }}</span>
                </div>
                <div class="message-bubble">
                  <div v-if="msg.role === 'user'" class="user-message-stack">
                    <div
                      v-if="msg.images && msg.images.length > 0"
                      class="user-images"
                    >
                      <el-image
                        v-for="(img, idx) in msg.images"
                        :key="idx"
                        :src="getImageUrl(img)"
                        :preview-src-list="msg.images.map(getImageUrl)"
                        fit="cover"
                        class="user-image-item"
                      />
                    </div>
                    <div
                      v-if="msg.attachments && msg.attachments.length > 0"
                      class="user-attachments"
                    >
                      <div
                        v-for="(file, idx) in msg.attachments"
                        :key="`user-attachment-${idx}`"
                        class="user-attachment-item"
                      >
                        <div class="user-attachment-icon">
                          <el-icon><Document /></el-icon>
                        </div>
                        <div class="user-attachment-meta">
                          <div class="user-attachment-name">{{ file.name }}</div>
                          <div class="user-attachment-desc">
                            {{ file.typeLabel || "文件" }}
                            <span v-if="file.sizeLabel"> · {{ file.sizeLabel }}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                    <div v-if="msg.content" class="user-text">{{ msg.content }}</div>
                  </div>
                  <AiMessage
                    v-else
                    :content="msg.content"
                    :reasoning-content="msg.reasoningContent"
                    :loading="loading && index === messageList.length - 1"
                    :interaction="getMessageInteraction(msg)"
                    :ui-actions="getDisplayUiActions(msg)"
                    @action="(payload) => handleMessageAction(payload, index)"
                    @interaction="(payload) => handleInteractionTrigger(payload, index)"
                  />
                </div>
                <div class="message-footer">
                  <div class="footer-actions">
                    <el-tooltip content="复制" placement="top">
                      <el-button
                        link
                        type="info"
                        :icon="DocumentCopy"
                        size="small"
                        @click="copyText(msg.content)"
                      ></el-button>
                    </el-tooltip>
                    <el-tooltip
                      v-if="canDeleteMessage(msg)"
                      :content="msg.runId ? '删除本轮对话' : '删除该消息'"
                      placement="top"
                    >
                      <el-button
                        link
                        type="danger"
                        :icon="Delete"
                        size="small"
                        :disabled="loading"
                        @click="handleDeleteMessage(msg)"
                      ></el-button>
                    </el-tooltip>
                    <div v-if="msg.role === 'assistant'" class="model-info">
                      <el-tag
                        size="small"
                        type="info"
                        effect="plain"
                        v-if="currentSessionAgentData?.model"
                      >
                        {{ currentSessionAgentData.model.provider }} /
                        {{ currentSessionAgentData.model.id }}
                      </el-tag>
                      <el-tag
                        size="small"
                        type="info"
                        effect="plain"
                        v-else-if="currentModelInfo"
                      >
                        {{ currentModelInfo.provider }} /
                        {{ currentModelInfo.modelCode }}
                      </el-tag>
                    </div>
                    <div
                      v-if="
                        userConfig.metricsDefaultVisible == '0' &&
                        hasMetrics(msg)
                      "
                      class="message-metrics"
                    >
                      <span
                        v-if="
                          msg.metrics?.duration !== null &&
                          msg.metrics?.duration !== undefined
                        "
                        >耗时 {{ msg.metrics.duration.toFixed(3) }} s</span
                      >
                      <span
                        v-if="
                          msg.metrics?.inputTokens !== null &&
                          msg.metrics?.inputTokens !== undefined
                        "
                        >输入 {{ msg.metrics.inputTokens }} tokens</span
                      >
                      <span
                        v-if="
                          msg.metrics?.outputTokens !== null &&
                          msg.metrics?.outputTokens !== undefined
                        "
                        >输出 {{ msg.metrics.outputTokens }} tokens</span
                      >
                      <span
                        v-if="
                          msg.metrics?.totalTokens !== null &&
                          msg.metrics?.totalTokens !== undefined
                        "
                        >总计 {{ msg.metrics.totalTokens }} tokens</span
                      >
                      <span
                        v-if="
                          msg.metrics?.reasoningTokens !== null &&
                          msg.metrics?.reasoningTokens !== undefined
                        "
                        >推理 {{ msg.metrics.reasoningTokens }} tokens</span
                      >
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="chat-input-area">
          <div class="input-wrapper">
            <div
              class="selected-images"
              v-if="inputImages.length || inputAttachments.length"
            >
              <div
                v-for="(img, idx) in inputImages"
                :key="idx"
                class="selected-image-card"
              >
                <el-image
                  :src="getImageUrl(img.url)"
                  :preview-src-list="inputImages.map((item) => getImageUrl(item.url))"
                  fit="cover"
                  class="selected-image-item"
                />
                <div class="selected-image-meta">
                  <div class="selected-image-name">{{ img.name }}</div>
                  <div class="selected-image-desc">
                    Image · {{ img.sizeLabel }}
                  </div>
                </div>
                <el-button
                  class="selected-image-remove"
                  circle
                  text
                  type="danger"
                  icon="Close"
                  size="small"
                  @click="removeInputImage(idx)"
                />
              </div>
              <div
                v-for="(file, idx) in inputAttachments"
                :key="`attachment-${idx}`"
                class="selected-image-card is-attachment"
              >
                <div class="selected-attachment-icon">
                  <el-icon><Document /></el-icon>
                </div>
                <div class="selected-image-meta">
                  <div class="selected-image-name">{{ file.name }}</div>
                  <div class="selected-image-desc">
                    {{ file.typeLabel }} · {{ file.sizeLabel }}
                  </div>
                </div>
                <el-button
                  class="selected-image-remove"
                  circle
                  text
                  type="danger"
                  icon="Close"
                  size="small"
                  @click="removeInputAttachment(idx)"
                />
              </div>
            </div>
            <el-input
              ref="inputMessageRef"
              v-model="inputMessage"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 6 }"
              resize="none"
              placeholder="发送消息，系统会自动判断调用哪个技能"
              @keydown.enter.exact.prevent="handleSend"
              :disabled="loading"
            />
            <div class="input-actions">
              <div class="left-actions">
                <el-popover
                  v-if="showToolMenu"
                  v-model:visible="toolMenuVisible"
                  trigger="click"
                  placement="top-start"
                  :width="184"
                  :show-arrow="false"
                  popper-class="chat-tool-popover"
                  :popper-style="toolPopoverStyle"
                >
                  <div
                    class="tool-menu-panel"
                    style="display: flex; flex-direction: column; align-items: stretch; gap: 2px;"
                  >
                    <button
                      v-if="showImageUploadAction"
                      type="button"
                      class="tool-menu-item"
                      :disabled="loading"
                      @click="handleToolImageUpload"
                      style="appearance: none; -webkit-appearance: none; display: flex; align-items: center; justify-content: flex-start; gap: 8px; width: 100%; border: none; outline: none; background: transparent; box-shadow: none; border-radius: 10px; padding: 8px 10px; font-size: 14px; line-height: 1.25; color: #111827; font-weight: 400; cursor: pointer;"
                      @mouseenter="handleToolItemHover"
                      @mouseleave="handleToolItemLeave"
                    >
                      <el-icon><Picture /></el-icon>
                      <span>上传图片</span>
                    </button>
                    <button
                      type="button"
                      class="tool-menu-item"
                      :disabled="loading"
                      @click="handleToolAttachmentUpload"
                      style="appearance: none; -webkit-appearance: none; display: flex; align-items: center; justify-content: flex-start; gap: 8px; width: 100%; border: none; outline: none; background: transparent; box-shadow: none; border-radius: 10px; padding: 8px 10px; font-size: 14px; line-height: 1.25; color: #111827; font-weight: 400; cursor: pointer;"
                      @mouseenter="handleToolItemHover"
                      @mouseleave="handleToolItemLeave"
                    >
                      <el-icon><FolderOpened /></el-icon>
                      <span>上传附件</span>
                    </button>
                  </div>
                  <template #reference>
                    <el-button
                      class="tool-trigger-btn"
                      circle
                      :icon="Paperclip"
                      :disabled="loading"
                    />
                  </template>
                </el-popover>
                <span
                  v-if="showReasoningAction"
                  class="left-actions-divider"
                ></span>
                <button
                  v-if="showReasoningAction"
                  type="button"
                  class="toggle-text-btn"
                  :class="{ active: chatConfig.isReasoning }"
                  @click="toggleReasoning"
                >
                  <svg-icon icon-class="deepthink" />
                  {{ chatConfig.isReasoning ? "关闭推理" : "开启推理" }}
                </button>
              </div>
              <el-button
                class="send-btn"
                :type="loading ? 'danger' : 'primary'"
                :icon="loading ? 'VideoPause' : 'Promotion'"
                @click="handleMainAction"
                :disabled="
                  !loading &&
                  !inputMessage.trim() &&
                  !inputImages.length &&
                  !inputAttachments.length
                "
              >
                {{ loading ? "停止" : "发送" }}
              </el-button>
            </div>
          </div>
        </div>
      </el-main>
    </el-container>

    <!-- 全局配置弹窗 -->
    <el-dialog
      v-model="showConfigDialog"
      title="用户全局配置"
      width="700px"
      append-to-body
      class="chat-config-dialog"
    >
      <el-form :model="editingUserConfig" label-width="150px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="默认温度">
              <el-input-number
                v-model="editingUserConfig.temperature"
                :min="0"
                :max="2"
                :step="0.1"
                :precision="1"
                placeholder="默认温度"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="附带历史消息">
              <el-switch
                active-value="0"
                inactive-value="1"
                v-model="editingUserConfig.addHistoryToContext"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="历史消息轮数"
              v-if="editingUserConfig.addHistoryToContext == '0'"
            >
              <el-input-number
                v-model="editingUserConfig.numHistoryRuns"
                :min="1"
                :max="20"
                placeholder="历史消息轮数"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="默认显示指标">
              <el-switch
                active-value="0"
                inactive-value="1"
                v-model="editingUserConfig.metricsDefaultVisible"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="开启视觉功能">
              <el-switch
                active-value="0"
                inactive-value="1"
                v-model="editingUserConfig.visionEnabled"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="图片最大大小"
              v-if="editingUserConfig.visionEnabled == '0'"
            >
              <el-input-number
                v-model="editingUserConfig.imageMaxSizeMb"
                :min="1"
                :max="50"
                placeholder="图片大小"
                style="width: 100%"
              >
                <template #suffix>
                  <span>MB</span>
                </template>
              </el-input-number>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="系统提示词">
              <el-input
                v-model="editingUserConfig.systemPrompt"
                type="textarea"
                :rows="4"
                placeholder="设置全局系统提示词"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showConfigDialog = false">取消</el-button>
          <el-button type="primary" @click="handleSaveConfig">保存</el-button>
        </span>
      </template>
    </el-dialog>
    <el-dialog
      v-model="entityResultDialogVisible"
      width="920px"
      class="entity-result-dialog"
      :show-close="false"
      append-to-body
    >
      <div class="project-result-dialog">
        <div class="entity-result-dialog__header">
          <span>{{ entityResultDialogTitle }}</span>
          <el-button
            link
            class="entity-result-dialog__close"
            @click="entityResultDialogVisible = false"
          >
            x
          </el-button>
        </div>
        <div v-if="entityResultSummary" class="project-result-summary">
          {{ entityResultSummary }}
        </div>
        <div v-if="isContractEntityResult" class="contract-result-dialog-body">
          <div
            v-if="contractResultRowsNormalized.length > 1"
            class="contract-result-filter-bar"
          >
            <span class="contract-result-filter-bar__label">字段筛选</span>
            <el-select
              v-model="contractResultFilterField"
              class="contract-result-filter-bar__field"
              placeholder="选择字段"
              @change="handleContractResultFilterFieldChange"
            >
              <el-option
                v-for="field in contractResultFilterFieldOptions"
                :key="field.value"
                :label="field.label"
                :value="field.value"
              />
            </el-select>
            <el-select
              v-if="contractResultFilterFieldMeta?.options?.length"
              v-model="contractResultFilterValue"
              class="contract-result-filter-bar__value"
              :placeholder="`请选择${contractResultFilterFieldMeta?.label || '筛选值'}`"
              clearable
            >
              <el-option
                v-for="option in contractResultFilterFieldMeta?.options || []"
                :key="`${contractResultFilterFieldMeta?.value}-${option.value}`"
                :label="option.label"
                :value="option.value"
              />
            </el-select>
            <el-input
              v-else
              v-model="contractResultFilterValue"
              class="contract-result-filter-bar__value"
              :placeholder="`请输入${contractResultFilterFieldMeta?.label || '筛选值'}`"
              clearable
              @keyup.enter="applyContractResultFilter"
            />
            <el-button type="primary" :loading="entityResultLoading" @click="applyContractResultFilter">
              筛选查看
            </el-button>
            <el-button text :disabled="entityResultLoading" @click="resetContractResultFilter">
              查看全部
            </el-button>
          </div>
          <div
            :class="[
              'contract-result-workspace',
              { 'is-single': contractResultRowsNormalized.length <= 1 },
            ]"
          >
          <div v-if="contractResultRowsNormalized.length > 1" class="contract-result-list">
            <div
              v-for="item in contractResultRowsNormalized"
              :key="item.key"
              :class="['contract-result-card', { 'is-active': item.key === contractPreviewSelectionKey }]"
              @click="loadContractPreview(item)"
            >
              <div class="contract-result-card__top">
                <div class="contract-result-card__no">{{ item.contractNo || "未命名合同" }}</div>
                <el-tag size="small" effect="light" :type="contractStatusTag(item.status)">
                  {{ contractStatusLabel(item.status) }}
                </el-tag>
              </div>
              <div class="contract-result-card__name">{{ item.contractName || "未命名合同" }}</div>
            </div>
          </div>

          <div v-loading="contractPreviewLoading" class="contract-preview-panel">
            <el-empty
              v-if="!selectedContractResult"
              description="当前没有可预览的合同结果"
            />
            <template v-else>
              <el-alert
                v-if="contractPreviewError"
                :title="contractPreviewError"
                type="warning"
                :closable="false"
                class="contract-preview-alert"
              />
              <div class="contract-preview-hero">
                <div class="contract-preview-hero__main">
                  <div class="contract-preview-hero__eyebrow">CONTRACT PREVIEW</div>
                  <div class="contract-preview-hero__title">
                    {{ contractPreviewDetail.contractNo || selectedContractResult.contractNo || "-" }}
                  </div>
                  <div class="contract-preview-hero__subtitle">
                    {{ contractPreviewDetail.contractName || selectedContractResult.contractName || "未命名合同" }}
                  </div>
                </div>
                <div class="contract-preview-hero__side">
                  <el-tag size="large" effect="dark" :type="contractStatusTag(contractPreviewDetail.status)">
                    {{ contractStatusLabel(contractPreviewDetail.status) }}
                  </el-tag>
                </div>
                <div class="contract-preview-hero__meta">
                  <span class="contract-preview-hero__meta-item is-supplier">
                    <span class="contract-preview-hero__meta-value">
                      {{ contractPreviewDetail.supplierName || selectedContractResult.supplierName || "-" }}
                    </span>
                  </span>
                </div>
              </div>

              <div class="contract-preview-stats">
                <div class="contract-preview-stat">
                  <span class="contract-preview-stat__label">合同金额</span>
                  <span class="contract-preview-stat__value">{{ formatMoney(contractPreviewDetail.contractAmount) }}</span>
                </div>
                <div class="contract-preview-stat">
                  <span class="contract-preview-stat__label">关联项目</span>
                  <span class="contract-preview-stat__value">{{ contractPreviewStats.projectCount }}</span>
                </div>
                <div class="contract-preview-stat">
                  <span class="contract-preview-stat__label">变更记录</span>
                  <span class="contract-preview-stat__value">{{ contractPreviewStats.changeCount }}</span>
                </div>
                <div class="contract-preview-stat">
                  <span class="contract-preview-stat__label">实付金额</span>
                  <span class="contract-preview-stat__value">{{ formatMoney(contractPreviewStats.paidAmount) }}</span>
                </div>
              </div>

              <el-tabs v-model="contractPreviewActiveTab" class="contract-preview-tabs">
                <el-tab-pane label="基本信息" name="overview">
                  <el-descriptions :column="2" border class="contract-preview-descriptions">
                    <el-descriptions-item label="合同编号">{{ contractPreviewDetail.contractNo || "-" }}</el-descriptions-item>
                    <el-descriptions-item label="合同名称">{{ contractPreviewDetail.contractName || "-" }}</el-descriptions-item>
                    <el-descriptions-item label="供应商ID">{{ contractPreviewDetail.supplierId ?? "-" }}</el-descriptions-item>
                    <el-descriptions-item label="供应商名称">{{ contractPreviewDetail.supplierName || "-" }}</el-descriptions-item>
                    <el-descriptions-item label="合同类型">{{ contractTypeLabel(contractPreviewDetail.contractType) }}</el-descriptions-item>
                    <el-descriptions-item label="签署日期">{{ formatDate(contractPreviewDetail.signDate) }}</el-descriptions-item>
                    <el-descriptions-item label="创建时间">{{ formatDateTime(contractPreviewDetail.createdAt) }}</el-descriptions-item>
                    <el-descriptions-item label="更新时间">{{ formatDateTime(contractPreviewDetail.updatedAt) }}</el-descriptions-item>
                    <el-descriptions-item label="附件" :span="2">
                      <div v-if="contractPreviewAttachments.length" class="contract-preview-attachments">
                        <button
                          v-for="(attachment, index) in contractPreviewAttachments"
                          :key="`${attachment.url || attachment.name || 'attachment'}-${index}`"
                          type="button"
                          class="contract-preview-attachment"
                          @click="openContractPreviewAttachment(attachment)"
                        >
                          <el-icon><Paperclip /></el-icon>
                          <span>{{ attachment.name || "未命名附件" }}</span>
                        </button>
                      </div>
                      <span v-else>-</span>
                    </el-descriptions-item>
                    <el-descriptions-item label="备注" :span="2">{{ contractPreviewDetail.remark || "-" }}</el-descriptions-item>
                  </el-descriptions>
                </el-tab-pane>
                <el-tab-pane label="关联项目" name="projects">
                  <el-table :data="contractPreviewProjects" border stripe max-height="360" empty-text="暂无关联项目">
                    <el-table-column label="项目编号" prop="projectNo" min-width="140" />
                    <el-table-column label="项目名称" prop="projectName" min-width="180" show-overflow-tooltip />
                    <el-table-column label="状态" min-width="100">
                      <template #default="scope">
                        <el-tag size="small" :type="projectStatusTag(scope.row.status)">
                          {{ projectStatusLabel(scope.row.status) }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column label="计划完成" min-width="120">
                      <template #default="scope">{{ formatDate(scope.row.endDate) }}</template>
                    </el-table-column>
                  </el-table>
                </el-tab-pane>
                <el-tab-pane label="变更记录" name="changes">
                  <el-table :data="contractPreviewChanges" border stripe max-height="360" empty-text="暂无变更记录">
                    <el-table-column label="变更类型" prop="changeType" min-width="100" />
                    <el-table-column label="变更原因" prop="changeReason" min-width="220" show-overflow-tooltip />
                    <el-table-column label="变更金额" min-width="120">
                      <template #default="scope">{{ formatMoney(scope.row.changeAmount) }}</template>
                    </el-table-column>
                    <el-table-column label="变更日期" min-width="120">
                      <template #default="scope">{{ formatDate(scope.row.changeDate) }}</template>
                    </el-table-column>
                  </el-table>
                </el-tab-pane>
                <el-tab-pane label="付款明细" name="payments">
                  <div class="contract-preview-payment-grid">
                    <div class="contract-preview-payment-card">
                      <div class="contract-preview-payment-card__title">付款计划</div>
                      <el-table :data="contractPreviewPaymentPlans" border stripe max-height="320" empty-text="暂无付款计划">
                        <el-table-column label="阶段" prop="paymentStage" min-width="120" />
                        <el-table-column label="比例" min-width="90">
                          <template #default="scope">{{ scope.row.paymentRatio ? `${scope.row.paymentRatio}%` : "-" }}</template>
                        </el-table-column>
                        <el-table-column label="金额" min-width="110">
                          <template #default="scope">{{ formatMoney(scope.row.paymentAmount) }}</template>
                        </el-table-column>
                      </el-table>
                    </div>
                    <div class="contract-preview-payment-card">
                      <div class="contract-preview-payment-card__title">实际付款</div>
                      <el-table :data="contractPreviewPaymentRecords" border stripe max-height="320" empty-text="暂无付款记录">
                        <el-table-column label="付款单号" prop="paymentNo" min-width="140" />
                        <el-table-column label="金额" min-width="110">
                          <template #default="scope">{{ formatMoney(scope.row.paymentAmount) }}</template>
                        </el-table-column>
                        <el-table-column label="付款日期" min-width="120">
                          <template #default="scope">{{ formatDate(scope.row.paymentDate) }}</template>
                        </el-table-column>
                      </el-table>
                    </div>
                  </div>
                </el-tab-pane>
              </el-tabs>
            </template>
          </div>
          </div>
        </div>
        <el-table
          v-else
          v-loading="entityResultLoading"
          :data="entityResultRows"
          border
          stripe
          max-height="520"
          empty-text="暂无结果"
        >
          <el-table-column
            v-for="column in entityResultColumns"
            :key="column.prop || column.name"
            :label="column.label"
            :prop="column.prop"
            :width="column.tableWidth"
            :min-width="column.tableMinWidth"
            :show-overflow-tooltip="column.showOverflowTooltip"
          >
            <template #default="scope">
              <el-tag
                v-if="shouldRenderEntityTag(column)"
                :type="entityOptionTagType(column, scope.row[column.prop])"
                size="small"
              >
                {{ formatEntityCellValue(column, scope.row[column.prop]) }}
              </el-tag>
              <span v-else>{{ formatEntityCellValue(column, scope.row[column.prop]) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button
            v-if="entityResultAction?.routePath"
            type="primary"
            @click="openEntityManager(entityResultAction)"
          >
            {{ entityResultAction?.openPageLabel || "打开管理页" }}
          </el-button>
          <el-button
            v-if="entityResultAction?.actionKind === 'delete' && entityResultAction?.directSubmitLabel"
            type="danger"
            @click="handleEntityResultPrimaryAction"
          >
            {{ entityResultAction?.directSubmitLabel }}
          </el-button>
          <el-button @click="entityResultDialogVisible = false">关闭</el-button>
        </span>
      </template>
    </el-dialog>
    <el-dialog
      v-model="entityFormDialogVisible"
      :title="entityFormDialogTitle"
      width="760px"
      append-to-body
    >
      <el-form
        ref="entityFormRef"
        :model="entityFormModel"
        :rules="entityFormRules"
        label-width="120px"
      >
        <el-row :gutter="20">
          <el-col
            v-for="field in entityFormSchema"
            :key="field.prop || field.name"
            :span="field.formSpan || 24"
          >
            <el-form-item :label="field.label" :prop="field.prop">
              <el-input
                v-if="field.component === 'input'"
                v-model="entityFormModel[field.prop]"
                :placeholder="field.placeholder || `请输入${field.label}`"
              />
              <el-input
                v-else-if="field.component === 'textarea'"
                v-model="entityFormModel[field.prop]"
                type="textarea"
                :rows="field.rows || 3"
                :placeholder="field.placeholder || `请输入${field.label}`"
              />
              <el-select
                v-else-if="field.component === 'select'"
                v-model="entityFormModel[field.prop]"
                :placeholder="field.placeholder || `请选择${field.label}`"
                style="width: 100%"
                clearable
              >
                <el-option
                  v-for="option in field.options || []"
                  :key="`${field.prop}-${option.value}`"
                  :label="option.label"
                  :value="option.value"
                />
              </el-select>
              <el-input-number
                v-else-if="field.component === 'number'"
                v-model="entityFormModel[field.prop]"
                :min="field.min"
                :max="field.max"
                :step="field.step || 1"
                :precision="field.precision"
                style="width: 100%"
                controls-position="right"
                :placeholder="field.placeholder || `请输入${field.label}`"
              />
              <el-date-picker
                v-else-if="field.component === 'date'"
                v-model="entityFormModel[field.prop]"
                type="date"
                :value-format="field.valueFormat || 'YYYY-MM-DD'"
                :placeholder="field.placeholder || `请选择${field.label}`"
                style="width: 100%"
                clearable
              />
              <el-input
                v-else
                v-model="entityFormModel[field.prop]"
                :placeholder="field.placeholder || `请输入${field.label}`"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="entityFormDialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="entityFormSubmitting" @click="submitEntityFormDialog">
            保存
          </el-button>
        </span>
      </template>
    </el-dialog>
    <input
      v-if="canUseVisionUpload"
      ref="imageInputRef"
      type="file"
      accept="image/*"
      multiple
      class="chat-image-input"
      @change="handleImageInputChange"
    />
    <input
      ref="attachmentInputRef"
      type="file"
      multiple
      class="chat-image-input"
      @change="handleAttachmentInputChange"
    />
    <PdfImportDialog
      v-model="contractPdfImportDialogVisible"
      :attachment="contractWorkflowAttachment"
      :auto-start="true"
      @success="handleContractPdfImportSuccess"
    />
    <ExcelImportDialog
      v-model="contractExcelImportDialogVisible"
      :attachment="contractWorkflowAttachment"
      :auto-prepare="true"
      @success="handleContractExcelImportSuccess"
    />
  </div>
</template>

<script setup name="AiChat">
import { listModelAll } from "@/api/ai/model";
import {
  listChatSession,
  delChatSession,
  delChatMessage,
  getChatSession,
  completeChatInteraction,
  getUserChatConfig,
  saveUserChatConfig,
  cancelChatRun,
} from "@/api/ai/chat";
import { getToken } from "@/utils/auth";
import request from "@/utils/request";
import {
  getContract,
  getContractByNo,
  exportContract,
  listContractChange,
  listPaymentPlan,
  listPaymentRecord,
} from "@/api/system/contract";
import { listProject } from "@/api/system/project";
import { openAttachment, parseAttachmentList } from "@/utils/contractAttachment";
import { parseTime } from "@/utils/ruoyi";
import useTagsViewStore from "@/store/modules/tagsView";
import useUserStore from "@/store/modules/user";
import AiMessage from "./components/AiMessage.vue";
import PdfImportDialog from "@/views/system/contract/components/PdfImportDialog.vue";
import ExcelImportDialog from "@/views/system/contract/components/ExcelImportDialog.vue";
import {
  Picture,
  DocumentCopy,
  Delete,
  Paperclip,
  Document,
  FolderOpened,
  Fold,
  Expand,
  Plus,
} from "@element-plus/icons-vue";
import { v4 as uuidv4 } from "uuid";
import { useDark, useResizeObserver } from "@vueuse/core";
import { getUseMonaco } from "markstream-vue";
import { useRouter } from "vue-router";

getUseMonaco();

const { proxy } = getCurrentInstance();
const isDarkMode = useDark();
const tagsViewStore = useTagsViewStore();
const userStore = useUserStore();
const SIDEBAR_WIDTH_STORAGE_KEY = "ai-chat-sidebar-width";
const SIDEBAR_COLLAPSED_STORAGE_KEY = "ai-chat-sidebar-collapsed";
const MODEL_ID_STORAGE_KEY = "ai-chat-current-model-id";
const SIDEBAR_MIN_WIDTH = 190;
const SIDEBAR_MAX_WIDTH = 340;
const SIDEBAR_DEFAULT_WIDTH = 262;

function clampSidebarWidth(width) {
  return Math.min(Math.max(width, SIDEBAR_MIN_WIDTH), SIDEBAR_MAX_WIDTH);
}

function getInitialSidebarWidth() {
  const savedWidth = Number(localStorage.getItem(SIDEBAR_WIDTH_STORAGE_KEY));
  return Number.isFinite(savedWidth) && savedWidth > 0
    ? clampSidebarWidth(savedWidth)
    : SIDEBAR_DEFAULT_WIDTH;
}

function getInitialSidebarCollapsed() {
  return localStorage.getItem(SIDEBAR_COLLAPSED_STORAGE_KEY) === "1";
}

const modelOptions = ref([]);
const currentModelId = ref(undefined);
const messageList = ref([]);
const inputMessage = ref("");
const inputImages = ref([]);
const inputAttachments = ref([]);
const attachmentInputRef = ref(null);
const loading = ref(false);
const inputMessageRef = ref(null);
const chatLayoutRef = ref(null);
const chatHistoryRef = ref(null);
const chatContentRef = ref(null);
const currentSessionId = ref(null);
const showConfigDialog = ref(false);
const toolMenuVisible = ref(false);
const imageInputRef = ref(null);
const sessionList = ref([]);
const sessionLoading = ref(false);
const abortController = ref(null);
const currentRunId = ref(null);
const isAutoScroll = ref(true);
const currentSessionAgentData = ref(null);
const isProgrammaticScroll = ref(false);
const entityResultDialogVisible = ref(false);
const entityResultDialogTitle = ref("AI 查询结果");
const entityResultSummary = ref("");
const entityResultRows = ref([]);
const entityResultColumns = ref([]);
const entityResultAction = ref(null);
const entityResultBaseAction = ref(null);
const entityResultLoading = ref(false);
const contractResultFilterField = ref("");
const contractResultFilterValue = ref("");
const contractPreviewLoading = ref(false);
const contractPreviewError = ref("");
const contractPreviewSelectionKey = ref("");
const contractPreviewActiveTab = ref("overview");
const contractPreviewDetail = ref(newContractPreview());
const contractPreviewProjects = ref([]);
const contractPreviewChanges = ref([]);
const contractPreviewPaymentPlans = ref([]);
const contractPreviewPaymentRecords = ref([]);
const entityFormRef = ref(null);
const entityFormDialogVisible = ref(false);
const entityFormDialogTitle = ref("AI 表单");
const entityFormSubmitting = ref(false);
const entityFormAction = ref(null);
const entityFormSchema = ref([]);
const entityFormRules = ref({});
const entityFormModel = reactive({});
const contractPdfImportDialogVisible = ref(false);
const contractExcelImportDialogVisible = ref(false);
const contractWorkflowAttachment = ref(null);
const sidebarWidth = ref(getInitialSidebarWidth());
const sidebarCollapsed = ref(getInitialSidebarCollapsed());
let scrollTimeout = null;
let isResizingSidebar = false;
const router = useRouter();

const quickPrompts = [
  "帮我梳理这个模块的实现思路",
  "请根据当前项目写一份开发计划",
  "查看项目的前10条数据",
  "给我一版适合管理系统的 SQL 设计建议",
  "把这段需求整理成接口文档",
  "分析一下这个功能后续如何拆成多个智能体",
  "帮我生成一段可直接运行的示例代码",
  "把这段内容润色成正式汇报材料",
];

function generateSessionId() {
  return uuidv4();
}

const chatConfig = reactive({
  temperature: undefined,
  isReasoning: true,
});

const userConfig = reactive({
  chatConfigId: undefined,
  userId: undefined,
  temperature: undefined,
  addHistoryToContext: "0",
  numHistoryRuns: 3,
  systemPrompt: "",
  metricsDefaultVisible: "1",
  visionEnabled: "0",
  imageMaxSizeMb: 5,
  createTime: undefined,
  updateTime: undefined,
});

const editingUserConfig = reactive({
  chatConfigId: undefined,
  userId: undefined,
  temperature: undefined,
  addHistoryToContext: "0",
  numHistoryRuns: 3,
  systemPrompt: "",
  metricsDefaultVisible: "1",
  visionEnabled: "0",
  imageMaxSizeMb: 5,
  createTime: undefined,
  updateTime: undefined,
});

const currentModelInfo = computed(() => {
  if (!currentModelId.value) return null;
  return modelOptions.value.find((m) => m.modelId === currentModelId.value);
});

const currentUserAvatar = computed(() => userStore.avatar || "");
const contractTypeOptions = [
  { label: "采购合同", value: 1 },
  { label: "销售合同", value: 2 },
  { label: "加工承揽合同", value: 3 },
  { label: "其他合同", value: 4 },
];
const contractStatusOptions = [
  { label: "草稿", value: 1, tag: "info" },
  { label: "审批中", value: 2, tag: "warning" },
  { label: "执行中", value: 3, tag: "primary" },
  { label: "已完成", value: 4, tag: "success" },
  { label: "已作废", value: 5, tag: "danger" },
];
const projectStatusOptions = [
  { label: "未开始", value: 1, tag: "info" },
  { label: "进行中", value: 2, tag: "warning" },
  { label: "已暂停", value: 3, tag: "" },
  { label: "已取消", value: 4, tag: "danger" },
  { label: "已完成", value: 5, tag: "success" },
];
const contractResultRowsNormalized = computed(() =>
  entityResultRows.value.map((row) => normalizeContractResultRow(row)).filter((item) => item.key),
);
const isContractEntityResult = computed(() => isContractEntityAction(entityResultAction.value));
const contractResultFilterFieldOptions = computed(() =>
  buildContractResultFilterFieldOptions(entityResultBaseAction.value || entityResultAction.value),
);
const contractResultFilterFieldMeta = computed(
  () =>
    contractResultFilterFieldOptions.value.find(
      (item) => item.value === contractResultFilterField.value,
    ) || null,
);
const selectedContractResult = computed(() => {
  if (!isContractEntityResult.value) {
    return null;
  }
  return (
    contractResultRowsNormalized.value.find((item) => item.key === contractPreviewSelectionKey.value) ||
    contractResultRowsNormalized.value[0] ||
    null
  );
});
const contractPreviewStats = computed(() => {
  const projects = contractPreviewProjects.value || [];
  const completedProjects = projects.filter((item) => Number(item?.status) === 5).length;
  const paymentPlans = contractPreviewPaymentPlans.value || [];
  const paymentRecords = contractPreviewPaymentRecords.value || [];
  return {
    projectCount: projects.length,
    completedProjects,
    changeCount: contractPreviewChanges.value.length,
    paymentPlanCount: paymentPlans.length,
    paymentRecordCount: paymentRecords.length,
    paidAmount: paymentRecords.reduce((sum, item) => sum + Number(item?.paymentAmount || 0), 0),
  };
});
const contractPreviewAttachments = computed(() => parseAttachmentList(contractPreviewDetail.value.fileUrl));

function supportsImageInput(model) {
  if (!model) return false;

  const capabilityText = [model.modelType, model.modelCode, model.modelName]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();

  const looksMultimodal =
    /(vision|image|multi[\s-]?modal|multimodal|omni|vl|4v|多模态|视觉|图像|图片|gpt-4o|gpt-4\.1|claude-3|claude-4|gemini|glm-4v|minicpm-v|llama-3\.2-vision|qwen.*vl)/.test(
      capabilityText,
    );

  return model.supportImages === "Y" || looksMultimodal;
}

const canUseVisionUpload = computed(() =>
  supportsImageInput(currentModelInfo.value),
);

const showImageUploadAction = computed(() => canUseVisionUpload.value);
const showReasoningAction = computed(
  () =>
    Boolean(
      currentModelInfo.value &&
        currentModelInfo.value.supportReasoning === "Y",
    ),
);
const showToolMenu = computed(() => true);
const toolPopoverStyle = computed(() => ({
  padding: "8px",
  borderRadius: "12px",
  background: "#ffffff",
  border: "1px solid rgba(15, 23, 42, 0.08)",
  boxShadow: "0 12px 30px rgba(15, 23, 42, 0.12)",
}));

const currentSessionTitle = computed(() => {
  if (!currentSessionId.value) return "新对话";
  return (
    sessionList.value.find((item) => item.sessionId === currentSessionId.value)
      ?.sessionTitle || "新对话"
  );
});
const resolvedSidebarWidth = computed(() =>
  sidebarCollapsed.value ? 0 : sidebarWidth.value,
);
const sidebarShellStyle = computed(() => ({
  width: `${resolvedSidebarWidth.value}px`,
}));
const sessionGroups = computed(() => buildSessionGroups(sessionList.value));

function loadUserConfig() {
  getUserChatConfig().then((res) => {
    if (res.data) {
      Object.assign(userConfig, res.data);
      Object.assign(editingUserConfig, res.data);
    }
  });
}

function openConfigDialog() {
  Object.assign(editingUserConfig, userConfig);
  showConfigDialog.value = true;
}

function handleSaveConfig() {
  const payload = { ...editingUserConfig };
  saveUserChatConfig(payload).then(() => {
    proxy.$modal.msgSuccess("配置保存成功");
    showConfigDialog.value = false;
    loadUserConfig();
  });
}

function hasMetrics(msg) {
  const m = msg?.metrics;
  if (!m) return false;
  return (
    (m.inputTokens !== null && m.inputTokens !== undefined) ||
    (m.outputTokens !== null && m.outputTokens !== undefined) ||
    (m.totalTokens !== null && m.totalTokens !== undefined) ||
    (m.reasoningTokens !== null && m.reasoningTokens !== undefined) ||
    (m.duration !== null && m.duration !== undefined)
  );
}

function getImageUrl(url) {
  if (!url) return "";
  if (
    url.startsWith("http") ||
    url.startsWith("https") ||
    url.startsWith("blob:")
  ) {
    return url;
  }
  return import.meta.env.VITE_APP_BASE_API + url;
}

function formatTime(timeStr) {
  if (!timeStr) return "";
  try {
    const date = new Date(timeStr);
    return date.toLocaleString();
  } catch (e) {
    return timeStr;
  }
}

function formatSessionGroupLabel(dateLike) {
  const date = new Date(dateLike);
  if (Number.isNaN(date.getTime())) {
    return "更早";
  }
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = diffMs / (1000 * 60 * 60 * 24);
  if (diffDays <= 30) {
    return "";
  }
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  return `${year}-${month}`;
}

function buildSessionGroups(list = []) {
  const groups = [];
  const groupMap = new Map();

  list.forEach((session) => {
    const label = formatSessionGroupLabel(session.updatedAt || session.createdAt);
    if (!groupMap.has(label)) {
      const group = { label, items: [] };
      groupMap.set(label, group);
      groups.push(group);
    }
    groupMap.get(label).items.push(session);
  });

  return groups;
}

function newContractPreview() {
  return {
    id: undefined,
    contractNo: "",
    contractName: "",
    supplierId: undefined,
    supplierName: "",
    contractType: undefined,
    contractAmount: undefined,
    signDate: "",
    status: undefined,
    createdAt: "",
    updatedAt: "",
    fileUrl: "",
    remark: "",
  };
}

function unwrapResponseData(response) {
  if (!response || typeof response !== "object") {
    return response;
  }
  if ("data" in response) {
    return response.data;
  }
  return response;
}

function isContractEntityAction(action) {
  const text = [
    action?.entityTitle,
    action?.title,
    action?.routeTitle,
    action?.routePath,
    action?.fetchConfig?.url,
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
  return text.includes("合同") || text.includes("/system/contract");
}

function normalizeContractResultRow(row = {}) {
  const contractNo = row.contractNo ?? row.contract_no ?? row.no ?? "";
  const key = String(row.id ?? row.contractId ?? row.contract_id ?? contractNo ?? "");
  return {
    ...row,
    id: row.id ?? row.contractId ?? row.contract_id,
    key,
    contractNo,
    contractName: row.contractName ?? row.contract_name ?? row.name ?? "",
    supplierName: row.supplierName ?? row.supplier_name ?? "",
    contractType: row.contractType ?? row.contract_type,
    contractAmount: row.contractAmount ?? row.contract_amount,
    signDate: row.signDate ?? row.sign_date,
    status: row.status,
    fileUrl: row.fileUrl ?? row.file_url ?? "",
    remark: row.remark ?? "",
  };
}

function buildContractResultFilterFieldOptions(action) {
  const columns = Array.isArray(action?.tableColumns) ? action.tableColumns : [];
  const supportedProps = new Set(["contractNo", "contractName", "supplierName", "status"]);
  return columns
    .filter((column) => supportedProps.has(column?.prop))
    .map((column) => ({
      value: column.prop,
      label: column.label || column.prop,
      options: Array.isArray(column.options) ? column.options.map((item) => cloneEntityValue(item)) : [],
    }));
}

function resetContractResultFilterState(action = entityResultBaseAction.value || entityResultAction.value) {
  const fields = buildContractResultFilterFieldOptions(action);
  contractResultFilterField.value = fields[0]?.value || "";
  contractResultFilterValue.value = "";
}

function handleContractResultFilterFieldChange() {
  contractResultFilterValue.value = "";
}

function buildContractResultFilterParams(baseParams = {}, field, rawValue) {
  const nextParams = {
    ...cloneEntityValue(baseParams || {}),
    pageNum: 1,
    pageSize: 10,
  };
  ["contractNo", "contractName", "supplierName", "status"].forEach((key) => {
    delete nextParams[key];
  });
  if (field && rawValue !== undefined && rawValue !== null && rawValue !== "") {
    nextParams[field] = rawValue;
  }
  return nextParams;
}

function resolveContractQueryInteractionField(interaction, option) {
  const fields = Array.isArray(interaction?.queryFields) ? interaction.queryFields : [];
  const overrideField = option?.actionOverrides?.selectedQueryField;
  if (overrideField?.prop) {
    return cloneEntityValue(overrideField);
  }
  const selectedValue = option?.value;
  return cloneEntityValue(fields.find((item) => item?.prop === selectedValue) || null);
}

function getContractQueryFieldDisplayValue(field, rawValue) {
  if (rawValue === undefined || rawValue === null || rawValue === "") {
    return "";
  }
  const option = Array.isArray(field?.options)
    ? field.options.find((item) => String(item?.value) === String(rawValue))
    : null;
  return option?.label || String(rawValue);
}

function buildContractQueryValueInteraction(interaction, option) {
  const field = resolveContractQueryInteractionField(interaction, option);
  if (!field?.prop) {
    return null;
  }
  const fieldLabel = field.label || field.prop;
  return {
    type: "form",
    title: `按${fieldLabel}查询合同`,
    message: `请输入${fieldLabel}并确认，系统会自动展示合同查询结果。`,
    riskLevel: "low",
    schema: [
      {
        ...cloneEntityValue(field),
        required: true,
      },
    ],
    values: {
      [field.prop]: "",
    },
    submitLabel: "确认查询",
    submitActionMode: "contract-query-submit",
    submitSourceActionId: option?.sourceActionId || interaction?.querySourceActionId,
    selectedQueryField: cloneEntityValue(field),
  };
}

function buildContractQueryCompletedInteraction(field, rawValue) {
  const fieldLabel = field?.label || field?.prop || "查询字段";
  return {
    type: "preview",
    title: "已确认查询条件",
    message: `已按${fieldLabel}生成查询条件，结果已为你准备好。`,
    riskLevel: "low",
    schema: [
      {
        prop: field?.prop || "value",
        label: fieldLabel,
      },
    ],
    draftData: {
      [field?.prop || "value"]: getContractQueryFieldDisplayValue(field, rawValue),
    },
    summaryFields: [field?.prop || "value"],
    options: [],
  };
}

function buildContractPromptQueryAction(sourceAction, field, rawValue) {
  if (!sourceAction?.fetchConfig?.url || !field?.prop) {
    return null;
  }
  const params = buildContractResultFilterParams(
    sourceAction.fetchConfig?.params,
    field.prop,
    rawValue,
  );
  return {
    ...cloneEntityValue(sourceAction),
    type: "contract_domain_query_result",
    actionKind: "query",
    title: "合同管理查询结果",
    summaryText: `已按${field.label || field.prop}“${getContractQueryFieldDisplayValue(field, rawValue)}”筛选合同数据，可在弹窗查看结果。`,
    previewRows: [],
    fetchConfig: {
      ...(cloneEntityValue(sourceAction.fetchConfig) || {}),
      params,
    },
    routeQuery: {
      ...(cloneEntityValue(sourceAction.routeQuery) || {}),
      ...params,
    },
    openDialogLabel: sourceAction?.openDialogLabel || "弹窗查看结果",
    openPageLabel: undefined,
  };
}

function appendContractQueryResultMessage(action, field, rawValue) {
  const fieldLabel = field?.label || field?.prop || "条件";
  const displayValue = getContractQueryFieldDisplayValue(field, rawValue);
  messageList.value.push({
    role: "assistant",
    content: `已按${fieldLabel}“${displayValue}”为你查询合同数据，下面可直接弹窗查看结果。`,
    reasoningContent: "",
    uiActions: [cloneEntityValue(action)],
    interaction: null,
  });
}

async function persistContractQueryInteractionCompletion(messageIndex, interaction, action, assistantContent) {
  if (!currentSessionId.value) {
    return null;
  }
  const sourceMessage = messageList.value[messageIndex];
  const payload = {
    sourceMessageId: sourceMessage?.id,
    sourceRunId: sourceMessage?.runId,
    interaction,
    assistantContent:
      assistantContent || action?.summaryText || "已确认查询条件，结果已为你准备好。",
    assistantUiActions: [cloneEntityValue(action)],
  };
  const res = await completeChatInteraction(currentSessionId.value, payload);
  return res?.data || null;
}

async function applyContractResultFilter() {
  const baseAction = cloneEntityValue(entityResultBaseAction.value || entityResultAction.value);
  const fieldMeta = contractResultFilterFieldMeta.value;
  const filterField = contractResultFilterField.value;
  const filterValue = contractResultFilterValue.value;
  if (!baseAction?.fetchConfig?.url || !filterField || !fieldMeta) {
    proxy.$modal.msgWarning("当前结果暂不支持字段筛选");
    return;
  }
  if (filterValue === undefined || filterValue === null || filterValue === "") {
    proxy.$modal.msgWarning(`请选择或输入${fieldMeta.label}`);
    return;
  }

  baseAction.fetchConfig = {
    ...(baseAction.fetchConfig || {}),
    params: buildContractResultFilterParams(baseAction.fetchConfig?.params, filterField, filterValue),
  };
  baseAction.routeQuery = {
    ...(cloneEntityValue(baseAction.routeQuery) || {}),
    ...baseAction.fetchConfig.params,
  };
  baseAction.previewRows = [];
  baseAction.summaryText = `已按${fieldMeta.label}筛选合同数据，正在为你加载结果。`;
  await openEntityResultDialog(baseAction, {
    preserveBaseAction: true,
    preserveFilter: true,
  });
}

async function resetContractResultFilter() {
  if (!entityResultBaseAction.value) {
    return;
  }
  await openEntityResultDialog(cloneEntityValue(entityResultBaseAction.value), {
    preserveBaseAction: true,
    preserveFilter: false,
  });
}

function normalizeContractPreview(source = {}) {
  return {
    ...newContractPreview(),
    id: source.id,
    contractNo: source.contractNo ?? source.contract_no ?? "",
    contractName: source.contractName ?? source.contract_name ?? "",
    supplierId: source.supplierId ?? source.supplier_id,
    supplierName: source.supplierName ?? source.supplier_name ?? "",
    contractType: source.contractType ?? source.contract_type,
    contractAmount: source.contractAmount ?? source.contract_amount,
    signDate: source.signDate ?? source.sign_date ?? "",
    status: source.status,
    createdAt: source.createdAt ?? source.created_at ?? "",
    updatedAt: source.updatedAt ?? source.updated_at ?? "",
    fileUrl: source.fileUrl ?? source.file_url ?? "",
    remark: source.remark ?? "",
  };
}

async function openContractPreviewAttachment(attachment) {
  try {
    if (!(await openAttachment(attachment))) {
      proxy.$modal.msgWarning("附件打开失败");
    }
  } catch (error) {
    proxy.$modal.msgWarning(error?.message || "附件打开失败");
  }
}

function contractTypeLabel(value) {
  return contractTypeOptions.find((item) => item.value === Number(value))?.label || "-";
}

function contractStatusLabel(value) {
  return contractStatusOptions.find((item) => item.value === Number(value))?.label || "-";
}

function contractStatusTag(value) {
  return contractStatusOptions.find((item) => item.value === Number(value))?.tag || "info";
}

function projectStatusLabel(value) {
  return projectStatusOptions.find((item) => item.value === Number(value))?.label || "-";
}

function projectStatusTag(value) {
  return projectStatusOptions.find((item) => item.value === Number(value))?.tag || "info";
}

function formatDate(value) {
  return value ? parseTime(value, "{y}-{m}-{d}") || "-" : "-";
}

function formatDateTime(value) {
  return value ? parseTime(value, "{y}-{m}-{d} {h}:{i}:{s}") || "-" : "-";
}

function formatMoney(value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : String(value);
}

function getMessageUiActions(msg) {
  const actions = msg?.uiActions || msg?.metrics?.uiActions || msg?.metrics?.ui_actions || [];
  return actions.map((action) => {
    if (!isContractEntityAction(action)) {
      return action;
    }
    return {
      ...action,
      openDialogLabel: action?.openDialogLabel || "弹窗查看合同",
      openPageLabel: undefined,
    };
  });
}

function getMessageInteraction(msg) {
  return msg?.interaction || msg?.metrics?.interaction || null;
}

function getDisplayUiActions(msg) {
  return getMessageInteraction(msg) ? [] : getMessageUiActions(msg);
}

function buildContractExportFilename(scope) {
  const scopeText = { page: "按页", selected: "选中", all: "全部" }[scope] || "全部";
  return `合同列表_${scopeText}_${Date.now()}.xlsx`;
}

function cloneEntityValue(value) {
  if (Array.isArray(value)) {
    return value.map((item) => cloneEntityValue(item));
  }
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [key, cloneEntityValue(item)]),
    );
  }
  return value;
}

function normalizeEntityFieldValue(field, value) {
  if (value === undefined || value === null || value === "") {
    return value ?? "";
  }
  if (field?.component === "select") {
    const matchedOption = (field.options || []).find(
      (option) => String(option.value) === String(value),
    );
    if (matchedOption) {
      return matchedOption.value;
    }
    const matchedLabelOption = (field.options || []).find(
      (option) => String(option.label) === String(value),
    );
    return matchedLabelOption ? matchedLabelOption.value : value;
  }
  return value;
}

function normalizeEntitySubmitValue(field, value) {
  if (value === undefined || value === null || value === "") {
    return undefined;
  }
  if (field?.component === "select") {
    return normalizeEntityFieldValue(field, value);
  }
  if (field?.component === "number") {
    const parsed = Number(value);
    return Number.isNaN(parsed) ? value : parsed;
  }
  if (field?.component === "date") {
    return value || undefined;
  }
  return value;
}

function compactEntityPayload(payload) {
  return Object.fromEntries(
    Object.entries(payload || {}).filter(([, value]) => value !== undefined),
  );
}

function buildEntitySubmitPayload(action, source = {}) {
  const basePayload = cloneEntityValue(action?.draftData || {});
  const mergedPayload = { ...basePayload, ...cloneEntityValue(source || {}) };
  const fieldMap = new Map(
    (action?.formSchema || []).map((field) => [field.prop || field.name, field]),
  );

  Object.entries(mergedPayload).forEach(([key, value]) => {
    const field = fieldMap.get(key);
    if (field) {
      mergedPayload[key] = normalizeEntitySubmitValue(field, value);
      return;
    }
    if (value === "") {
      mergedPayload[key] = undefined;
    }
  });

  return compactEntityPayload(mergedPayload);
}

function resetEntityFormState(action = {}) {
  entityFormAction.value = action;
  entityFormDialogTitle.value =
    action?.title || `${action?.entityTitle || "数据"}表单`;
  entityFormSchema.value = Array.isArray(action?.formSchema)
    ? action.formSchema.map((field) => cloneEntityValue(field))
    : [];
  entityFormRules.value = Object.fromEntries(
    entityFormSchema.value
      .filter((field) => field.required)
      .map((field) => [
        field.prop,
        [
          {
            required: true,
            message:
              field.component === "select" || field.component === "date"
                ? `请选择${field.label}`
                : `请输入${field.label}`,
            trigger:
              field.component === "select" || field.component === "date"
                ? "change"
                : "blur",
          },
        ],
      ]),
  );

  Object.keys(entityFormModel).forEach((key) => {
    delete entityFormModel[key];
  });

  const draftData = action?.draftData || {};
  entityFormSchema.value.forEach((field) => {
    const rawValue =
      draftData[field.prop] ?? draftData[field.name] ?? field.default ?? "";
    entityFormModel[field.prop] = normalizeEntityFieldValue(field, rawValue);
  });

  entityFormRef.value?.clearValidate?.();
}

function getEntityOption(column, value) {
  return (column?.options || []).find(
    (option) => String(option.value) === String(value),
  );
}

function shouldRenderEntityTag(column) {
  return !!(column?.displayAsTag && (column?.options || []).length);
}

function entityOptionTagType(column, value) {
  return getEntityOption(column, value)?.tagType || "info";
}

function formatEntityDateValue(value) {
  if (!value) return "";
  return typeof value === "string" ? value.slice(0, 10) : formatTime(value);
}

function formatEntityCellValue(column, value) {
  if (value === undefined || value === null || value === "") {
    return "-";
  }
  const option = getEntityOption(column, value);
  if (option) {
    return option.label;
  }
  if (column?.component === "date") {
    return formatEntityDateValue(value);
  }
  return value;
}

function buildEntityRecordTitle(action, payload) {
  const summaryFields = Array.isArray(action?.summaryFields)
    ? action.summaryFields
    : [];
  const fromSummary = summaryFields
    .map((field) => payload?.[field])
    .filter((item) => item !== undefined && item !== null && item !== "");
  if (fromSummary.length) {
    return fromSummary.join(" / ");
  }

  const fallback = (action?.formSchema || [])
    .map((field) => payload?.[field.prop])
    .filter((item) => item !== undefined && item !== null && item !== "")
    .slice(0, 2);
  return fallback.join(" / ") || action?.entityTitle || "记录";
}

function appendEntitySubmitSuccessMessage(action, payload) {
  const entityTitle = action?.entityTitle || "数据";
  const actionName =
    action?.actionKind === "update"
      ? "更新"
      : action?.actionKind === "delete"
        ? "删除"
        : "新增";
  const summary = buildEntityRecordTitle(action, payload);
  messageList.value.push({
    role: "assistant",
    content: `${entityTitle}${actionName}成功：${summary}`,
    reasoningContent: "",
    uiActions: [],
  });
}

function getStoredModelId() {
  const storedValue = Number(localStorage.getItem(MODEL_ID_STORAGE_KEY));
  return Number.isFinite(storedValue) && storedValue > 0 ? storedValue : undefined;
}

function resolveChatModelFromSession(sessionData) {
  const sessionModelCode =
    sessionData?.agentData?.model?.id ||
    sessionData?.agentData?.model?.modelCode;
  const sessionProvider = sessionData?.agentData?.model?.provider;
  if (!sessionModelCode) return null;

  return (
    modelOptions.value.find(
      (item) =>
        item.modelCode === sessionModelCode &&
        (!sessionProvider || item.provider === sessionProvider),
    ) || null
  );
}

function getModels() {
  listModelAll().then((res) => {
    modelOptions.value = res.data || [];
    if (modelOptions.value.length > 0) {
      const storedModelId = getStoredModelId();
      const matchedModel =
        modelOptions.value.find((item) => item.modelId === currentModelId.value) ||
        modelOptions.value.find((item) => item.modelId === storedModelId) ||
        modelOptions.value[0];
      currentModelId.value = matchedModel.modelId;
      const model = matchedModel;
      chatConfig.temperature = model.temperature;
    }
  });
}

// 监听模型切换，更新默认配置
watch(currentModelId, (newVal, oldVal) => {
  const model = modelOptions.value.find((m) => m.modelId === newVal);
  if (model) {
    chatConfig.temperature = model.temperature;
    localStorage.setItem(MODEL_ID_STORAGE_KEY, String(model.modelId));
  }

  if (
    oldVal !== undefined &&
    inputImages.value.length &&
    !supportsImageInput(model)
  ) {
    inputImages.value = [];
    proxy.$modal.msgWarning("当前模型未启用图片输入，已清空待发送图片");
  }
});

watch(sidebarWidth, (newWidth) => {
  localStorage.setItem(
    SIDEBAR_WIDTH_STORAGE_KEY,
    String(clampSidebarWidth(newWidth)),
  );
});

watch(sidebarCollapsed, (collapsed) => {
  localStorage.setItem(
    SIDEBAR_COLLAPSED_STORAGE_KEY,
    collapsed ? "1" : "0",
  );
});

/* function legacyGetSessions() {
  sessionLoading.value = true;
  listChatSession().then((res) => {
    sessionList.value = res.data;
    // 按创建时间倒序排序
    if (sessionList.value && sessionList.value.length > 0) {
      sessionList.value.sort((a, b) => {
        const dateA = new Date(a.createdAt).getTime();
        const dateB = new Date(b.createdAt).getTime();
        return dateB - dateA;
      });
    }
    sessionLoading.value = false;
  });
}

function legacyLoadSession(sessionId) {
  if (currentSessionId.value === sessionId) return;
  currentSessionId.value = sessionId;
  messageList.value = [];
  loading.value = true;
  getChatSession(sessionId).then((res) => {
    messageList.value = res.data.messages;
    currentSessionAgentData.value = res.data.agentData;
    loading.value = false;
    isAutoScroll.value = true;
    scrollToBottom();
  });
}

*/

function applyPrompt(prompt) {
  inputMessage.value = prompt;
  setTimeout(() => {
    inputMessageRef.value?.focus?.();
  }, 0);
}

function startSidebarResize() {
  if (sidebarCollapsed.value) return;
  isResizingSidebar = true;
  document.body.classList.add("chat-resizing");
}

function stopSidebarResize() {
  isResizingSidebar = false;
  document.body.classList.remove("chat-resizing");
}

function handleSidebarResize(event) {
  if (!isResizingSidebar || sidebarCollapsed.value) return;
  const container = chatLayoutRef.value?.$el ?? chatLayoutRef.value;
  if (!container) return;

  const rect = container.getBoundingClientRect();
  const nextWidth = event.clientX - rect.left;
  sidebarWidth.value = clampSidebarWidth(nextWidth);
}

function toggleSidebarCollapse() {
  sidebarCollapsed.value = !sidebarCollapsed.value;
  if (!sidebarCollapsed.value) {
    sidebarWidth.value = clampSidebarWidth(sidebarWidth.value || SIDEBAR_DEFAULT_WIDTH);
  } else {
    stopSidebarResize();
  }
}

/* function legacyHandleDeleteSessionInitial(sessionId) {
  proxy.$modal
    .confirm("是否确认删除该会话？")
    .then(function () {
      return delChatSession(sessionId);
    })
    .then(() => {
      getSessions();
      if (currentSessionId.value === sessionId) {
        clearChat();
      }
      proxy.$modal.msgSuccess("删除成功");
    })
    .catch(() => {});
}

*/

function sortSessions(list = []) {
  return [...list].sort((a, b) => {
    const dateA = new Date(a.updatedAt || a.createdAt || 0).getTime();
    const dateB = new Date(b.updatedAt || b.createdAt || 0).getTime();
    return dateB - dateA;
  });
}

async function getSessions() {
  sessionLoading.value = true;
  try {
    const res = await listChatSession();
    sessionList.value = sortSessions(res.data || []);
  } finally {
    sessionLoading.value = false;
  }
}

function applySessionDetail(sessionData) {
  messageList.value = sessionData?.messages || [];
  currentSessionAgentData.value = sessionData?.agentData || null;
  const sessionModel = resolveChatModelFromSession(sessionData);
  if (sessionModel?.modelId) {
    currentModelId.value = sessionModel.modelId;
  }
}

async function fetchSessionDetail(sessionId) {
  const res = await getChatSession(sessionId);
  return res.data || {};
}

async function loadSession(sessionId, options = {}) {
  const { force = false, showLoading = true } = options;
  if (!force && currentSessionId.value === sessionId) return;
  currentSessionId.value = sessionId;
  if (showLoading) {
    messageList.value = [];
    loading.value = true;
  }

  try {
    const sessionData = await fetchSessionDetail(sessionId);
    applySessionDetail(sessionData);
    isAutoScroll.value = true;
    scrollToBottom();
  } finally {
    if (showLoading) {
      loading.value = false;
    }
  }
}

async function refreshCurrentSession(sessionId = currentSessionId.value) {
  if (!sessionId) return false;
  try {
    const sessionData = await fetchSessionDetail(sessionId);
    if (currentSessionId.value === sessionId) {
      applySessionDetail(sessionData);
    }
    return true;
  } catch (error) {
    return false;
  }
}

function canDeleteMessage(msg) {
  return Boolean(currentSessionId.value && msg?.id);
}

function handleDeleteSession(sessionId) {
  proxy.$modal
    .confirm("是否确认删除该会话？")
    .then(function () {
      return delChatSession(sessionId);
    })
    .then(async () => {
      await getSessions();
      if (currentSessionId.value === sessionId) {
        clearChat();
      }
      proxy.$modal.msgSuccess("删除成功");
    })
    .catch(() => {});
}

async function handleDeleteMessage(msg) {
  if (!currentSessionId.value || !msg?.id) return;

  const sessionId = currentSessionId.value;
  const confirmText = msg.runId
    ? "是否确认删除该轮对话记录？"
    : "是否确认删除该条消息记录？";

  try {
    await proxy.$modal.confirm(confirmText);
    await delChatMessage(sessionId, msg.id);

    if (msg.runId) {
      messageList.value = messageList.value.filter((item) => item.runId !== msg.runId);
    } else {
      messageList.value = messageList.value.filter((item) => item.id !== msg.id);
    }

    if (!messageList.value.length) {
      clearChat();
    } else {
      await refreshCurrentSession(sessionId);
    }

    await getSessions();
    proxy.$modal.msgSuccess("删除成功");
  } catch (error) {
    if (error) {
      const maybeMessage = error?.msg || error?.message;
      if (maybeMessage && maybeMessage !== "cancel") {
        proxy.$modal.msgError(maybeMessage);
      }
    }
  }
}

async function sendRequest(text, images, attachmentPaths = []) {
  if (!currentModelId.value) {
    proxy.$modal.msgError("请先选择模型");
    return;
  }

  loading.value = true;
  const imageList = images ? images.slice() : [];

  const aiMsgIndex =
    messageList.value.push({
      role: "assistant",
      content: "",
      reasoningContent: "",
    }) - 1;
  scrollToBottom();
  isAutoScroll.value = true;

  abortController.value = new AbortController();

  try {
    const response = await fetch(
      import.meta.env.VITE_APP_BASE_API + "/ai/chat/send",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + getToken(),
        },
        signal: abortController.value.signal,
        body: JSON.stringify({
          modelId: currentModelId.value,
          message: text,
          images: imageList,
          attachmentPaths,
          sessionId: currentSessionId.value,
          stream: true,
          temperature: chatConfig.temperature,
          isReasoning: chatConfig.isReasoning,
        }),
      },
    );

    if (!response.ok) {
      let errorText = `请求失败(${response.status})`;
      try {
        const contentType = response.headers.get("content-type") || "";
        if (contentType.includes("application/json")) {
          const errData = await response.json();
          errorText =
            errData?.msg ||
            errData?.message ||
            errData?.detail ||
            JSON.stringify(errData);
        } else {
          const text = await response.text();
          if (text) {
            errorText = text;
          }
        }
      } catch (e) {
        // 保留默认错误信息
      }
      throw new Error(errorText);
    }

    if (!response.body) {
      throw new Error("服务端未返回对话流");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let aiContent = "";
    let aiReasoning = "";
    let buffer = "";
    let needRefreshSessions = false;
    let responseSessionId = null;

    while (true) {
      if (!abortController.value) break;
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop(); // 保留最后一条可能不完整的消息

      for (const line of lines) {
        if (!line.trim()) continue;
        try {
          const data = JSON.parse(line);
          if (data.type === "content") {
            aiContent += data.content;
            messageList.value[aiMsgIndex].content = aiContent;
          } else if (data.type === "reasoning") {
            aiReasoning += data.content;
            messageList.value[aiMsgIndex].reasoningContent = aiReasoning;
          } else if (data.type === "meta") {
            currentSessionId.value = data.session_id;
            responseSessionId = data.session_id;
            // 如果是新会话，标记需要刷新列表
            if (
              !sessionList.value.find((s) => s.sessionId === data.session_id)
            ) {
              needRefreshSessions = true;
            }
          } else if (data.type === "run_info") {
            currentRunId.value = data.run_id;
          } else if (data.type === "interaction") {
            messageList.value[aiMsgIndex].interaction = data.interaction || null;
          } else if (data.type === "metrics") {
            messageList.value[aiMsgIndex].metrics = data.metrics;
            if (data.metrics?.uiActions || data.metrics?.ui_actions) {
              messageList.value[aiMsgIndex].uiActions =
                data.metrics.uiActions || data.metrics.ui_actions || [];
              await maybeAutoOpenWorkflowAction(aiMsgIndex);
            }
            if (data.metrics?.interaction) {
              messageList.value[aiMsgIndex].interaction = data.metrics.interaction;
            }
          } else if (data.type === "ui_actions") {
            messageList.value[aiMsgIndex].uiActions = data.uiActions || [];
            await maybeAutoOpenWorkflowAction(aiMsgIndex);
          } else if (data.type === "error") {
            const errorText =
              data?.error ||
              data?.message ||
              (typeof data === "string" ? data : JSON.stringify(data)) ||
              "请求失败";
            messageList.value[aiMsgIndex].content = errorText;
            proxy.$modal.msgError(errorText);
          }
        } catch (e) {
          console.error("Parse error", e);
        }
      }
    }

    // 整个响应结束后，如有需要则刷新会话列表
    if (needRefreshSessions) {
      await getSessions();
    }
    if (responseSessionId) {
      await refreshCurrentSession(responseSessionId);
    }
  } catch (err) {
    if (err.name === "AbortError") {
      // 用户中止
    } else {
      const errorText =
        err?.message ||
        err?.msg ||
        (typeof err === "string" ? err : JSON.stringify(err)) ||
        "请求失败";
      messageList.value[aiMsgIndex].content = `请求失败: ${errorText}`;
      proxy.$modal.msgError("请求失败: " + errorText);
    }
  } finally {
    loading.value = false;
    abortController.value = null;
  }
}

function clearChat() {
  messageList.value = [];
  currentSessionId.value = generateSessionId();
  currentSessionAgentData.value = null;
  inputMessage.value = "";
  inputImages.value = [];
  inputAttachments.value = [];
  contractWorkflowAttachment.value = null;
  contractPdfImportDialogVisible.value = false;
  contractExcelImportDialogVisible.value = false;
}

async function handleMessageAction(payload, messageIndex) {
  const { action, mode } = payload || {};
  if (!action) return;

  if (mode === "direct-submit" || mode === "direct-create") {
    await handleDirectEntitySubmit(action);
    return;
  }

  if (mode === "edit-submit" || mode === "edit-create") {
    await openEntityFormDialog(action);
    return;
  }

  if (mode === "page") {
    await openEntityManager(action);
    return;
  }

  if (mode === "dialog") {
    if (await openWorkflowDialog(action, { messageIndex })) {
      return;
    }
    await openEntityResultDialog(action);
  }
}

function resolveInteractionSourceAction(messageIndex, option = {}) {
  const message = messageList.value[messageIndex];
  const actions = getMessageUiActions(message);
  const sourceActionId = option?.sourceActionId;
  const sourceAction = sourceActionId
    ? actions.find((item) => item?.id === sourceActionId)
    : actions[0];
  if (!sourceAction) {
    return null;
  }
  if (!option?.actionOverrides) {
    return sourceAction;
  }
  return {
    ...sourceAction,
    ...cloneEntityValue(option.actionOverrides || {}),
    routeQuery: {
      ...(sourceAction?.routeQuery || {}),
      ...cloneEntityValue(option?.actionOverrides?.routeQuery || {}),
    },
    submitConfig: option?.actionOverrides?.submitConfig
      ? {
          ...(sourceAction?.submitConfig || {}),
          ...cloneEntityValue(option.actionOverrides.submitConfig),
        }
      : sourceAction?.submitConfig,
  };
}

async function handleInteractionTrigger(payload, messageIndex) {
  const { interaction, option, values } = payload || {};
  if (!interaction || !option) {
    return;
  }

  const actionMode = option?.actionMode || interaction?.submitActionMode;
  if (actionMode === "contract-query-field-select") {
    const nextInteraction = buildContractQueryValueInteraction(interaction, option);
    if (!nextInteraction) {
      proxy.$modal.msgWarning("当前查询字段暂不支持自动输入");
      return;
    }
    messageList.value[messageIndex].interaction = nextInteraction;
    return;
  }

  if (actionMode === "contract-query-submit") {
    const field = cloneEntityValue(interaction?.selectedQueryField || {});
    const rawValue = field?.prop ? values?.[field.prop] : undefined;
    if (!field?.prop || rawValue === undefined || rawValue === null || rawValue === "") {
      proxy.$modal.msgWarning(`请输入${field?.label || "查询值"}`);
      return;
    }
    const sourceAction = resolveInteractionSourceAction(messageIndex, {
      sourceActionId: interaction?.submitSourceActionId || option?.sourceActionId,
    });
    if (!sourceAction) {
      proxy.$modal.msgWarning("当前没有可执行的合同查询配置");
      return;
    }
    const queryAction = buildContractPromptQueryAction(sourceAction, field, rawValue);
    if (!queryAction) {
      proxy.$modal.msgWarning("合同查询动作生成失败，请稍后重试");
      return;
    }
    const completedInteraction = buildContractQueryCompletedInteraction(field, rawValue);
    messageList.value[messageIndex].interaction = completedInteraction;
    const pendingMessageIndex = messageList.value.length;
    appendContractQueryResultMessage(queryAction, field, rawValue);
    const persistedAssistantContent = `已按${field.label || field.prop}“${getContractQueryFieldDisplayValue(field, rawValue)}”为你查询合同数据，下面可直接弹窗查看结果。`;
    try {
      const persisted = await persistContractQueryInteractionCompletion(
        messageIndex,
        completedInteraction,
        queryAction,
        persistedAssistantContent,
      );
      if (persisted?.sourceMessage) {
        messageList.value[messageIndex] = {
          ...messageList.value[messageIndex],
          ...persisted.sourceMessage,
        };
      }
      if (persisted?.appendedMessage) {
        messageList.value[pendingMessageIndex] = {
          ...messageList.value[pendingMessageIndex],
          ...persisted.appendedMessage,
        };
      }
    } catch (error) {
      proxy.$modal.msgWarning("查询结果已展示，但历史状态保存失败，刷新后可能需要重新筛选一次");
    }
    await openEntityResultDialog(queryAction);
    return;
  }

  if (actionMode === "dismiss") {
    proxy.$modal.msgSuccess("已取消本次导出");
    return;
  }

  if (actionMode === "contract-export") {
    const exportPayload = cloneEntityValue(option?.actionOverrides?.exportPayload || {});
    const exportScope = exportPayload.exportScope || option?.value || "all";
    await exportContract(exportPayload, buildContractExportFilename(exportScope));
    proxy.$modal.msgSuccess("导出任务已开始，请留意浏览器下载");
    return;
  }

  const sourceAction = resolveInteractionSourceAction(messageIndex, option);
  if (!sourceAction) {
    proxy.$modal.msgWarning("当前交互没有可执行的动作配置");
    return;
  }

  if (interaction?.type === "form" && actionMode === "direct-submit") {
    await handleDirectEntitySubmit(sourceAction, values || {});
    return;
  }

  await handleMessageAction(
    {
      action: sourceAction,
      mode: actionMode,
    },
    messageIndex,
  );
}

async function submitEntityAction(action, payload) {
  const submitConfig = action?.submitConfig || {};
  const method = (submitConfig.method || "post").toLowerCase();
  const url = resolveActionSubmitUrl(action, payload);
  if (!url) {
    throw new Error("缺少可提交的接口配置");
  }

  const requestConfig = {
    url,
    method,
  };
  if (submitConfig.payloadMode === "none") {
    return request(requestConfig);
  }
  if (method === "get" || method === "delete") {
    requestConfig.params = payload;
  } else {
    requestConfig.data = payload;
  }
  return request(requestConfig);
}

function resolveActionSubmitUrl(action, payload) {
  const submitConfig = action?.submitConfig || {};
  if (submitConfig.urlTemplate) {
    return submitConfig.urlTemplate.replace(
      /\{([^}]+)\}/g,
      (_, key) => payload?.[key] ?? "",
    );
  }
  return submitConfig.url || action?.apiBase || "";
}

function resolveActionVerb(actionKind) {
  if (actionKind === "update") return "修改";
  if (actionKind === "delete") return "删除";
  return "新增";
}

async function handleDirectEntitySubmit(action, source = action?.draftData || {}) {
  const payload = buildEntitySubmitPayload(action, source);
  const entityTitle = action?.entityTitle || "数据";
  const actionVerb = resolveActionVerb(action?.actionKind);
  const summary = buildEntityRecordTitle(action, payload);
  try {
    await proxy.$modal.confirm(
      `是否直接${actionVerb}${entityTitle}“${summary}”？`,
    );
    await submitEntityAction(action, payload);
    proxy.$modal.msgSuccess(`${entityTitle}${actionVerb}成功`);
    appendEntitySubmitSuccessMessage(action, payload);
  } catch (error) {
    if (error !== "cancel" && error !== "close") {
      proxy.$modal.msgError(error?.message || `${entityTitle}${actionVerb}失败`);
    }
  }
}

function normalizeRouteQuery(query = {}) {
  return Object.fromEntries(
    Object.entries(query).filter(
      ([, value]) => value !== undefined && value !== null && value !== "",
    ),
  );
}

async function navigateToAppPage(routePath, routeTitle, routeQuery = {}) {
  const targetRoute = router.resolve({
    path: routePath,
    query: normalizeRouteQuery(routeQuery),
  });
  const isNotFoundRoute = (targetRoute.matched || []).some(
    (record) => record.path === "/:pathMatch(.*)*",
  );
  if (!targetRoute.matched?.length || isNotFoundRoute) {
    proxy.$modal.msgWarning(`未找到页面路由：${routePath}`);
    return;
  }

  if (proxy?.$tab?.openPage) {
    await proxy.$tab.openPage(routeTitle, targetRoute.path, targetRoute.query);
    return;
  }

  await router.push({
    path: targetRoute.path,
    query: targetRoute.query,
    hash: targetRoute.hash,
  });

  const currentRoute = router.currentRoute.value;
  const currentView = {
    ...currentRoute,
    meta: {
      ...(currentRoute.meta || {}),
      title: routeTitle || currentRoute.meta?.title || "页面",
    },
  };
  tagsViewStore.addView(currentView);
  tagsViewStore.updateVisitedView(currentView);
}

async function openEntityFormDialog(action) {
  entityFormDialogVisible.value = false;
  resetEntityFormState(action);
  await nextTick();
  if (!entityFormSchema.value.length) {
    proxy.$modal.msgWarning("当前动作未提供表单结构，已为你打开管理页面");
    await openEntityManager(action);
    return;
  }
  entityFormDialogVisible.value = true;
}

async function openEntityManager(action) {
  const routePath = action?.routePath;
  if (!routePath) {
    proxy.$modal.msgWarning("当前动作未配置跳转页面");
    return;
  }

  const routeTitle = action?.routeTitle || `${action?.entityTitle || "数据"}管理`;
  const routeQuery = { ...(action?.routeQuery || {}), t: Date.now() };
  await navigateToAppPage(routePath, routeTitle, routeQuery);
}

function getFileExtension(fileName = "") {
  const normalizedName = String(fileName || "").trim().toLowerCase();
  const dotIndex = normalizedName.lastIndexOf(".");
  return dotIndex === -1 ? "" : normalizedName.slice(dotIndex);
}

function findWorkflowAttachment(messageIndex, action) {
  const expectedExtensions =
    action?.type === "workflow_contract_pdf_import"
      ? [".pdf"]
      : action?.type === "workflow_contract_excel_import"
        ? [".xlsx", ".xls"]
        : [];

  for (let index = messageIndex; index >= 0; index -= 1) {
    const message = messageList.value[index];
    if (!message || message.role !== "user" || !Array.isArray(message.attachments)) {
      continue;
    }

    if (!expectedExtensions.length) {
      return message.attachments[0] || null;
    }

    const matchedAttachment = message.attachments.find((item) =>
      expectedExtensions.includes(getFileExtension(item?.name)),
    );
    if (matchedAttachment) {
      return matchedAttachment;
    }
  }

  return null;
}

async function openWorkflowDialog(action, options = {}) {
  const attachment =
    options.attachment || findWorkflowAttachment(options.messageIndex ?? messageList.value.length - 1, action);
  contractWorkflowAttachment.value = attachment ? { ...attachment } : null;

  if (action?.type === "workflow_contract_pdf_import") {
    contractPdfImportDialogVisible.value = true;
    return true;
  }
  if (action?.type === "workflow_contract_excel_import") {
    contractExcelImportDialogVisible.value = true;
    return true;
  }
  return false;
}

async function maybeAutoOpenWorkflowAction(messageIndex) {
  const message = messageList.value[messageIndex];
  if (!message || message.workflowAutoOpened) {
    return;
  }

  const workflowAction = getMessageUiActions(message).find((item) =>
    ["workflow_contract_pdf_import", "workflow_contract_excel_import"].includes(item?.type),
  );
  if (!workflowAction) {
    return;
  }

  const attachment = findWorkflowAttachment(messageIndex, workflowAction);
  if (!attachment) {
    return;
  }

  message.workflowAutoOpened = true;
  await openWorkflowDialog(workflowAction, { messageIndex, attachment });
}

async function handleEntityResultPrimaryAction() {
  if (!entityResultAction.value) {
    return;
  }
  if (
    entityResultAction.value.actionKind === "delete" &&
    entityResultAction.value.directSubmitLabel
  ) {
    await handleDirectEntitySubmit(entityResultAction.value);
    entityResultDialogVisible.value = false;
    return;
  }
  await openEntityManager(entityResultAction.value);
}

async function loadEntityResultRows(action, options = {}) {
  const fetchConfig = action?.fetchConfig;
  if (!fetchConfig?.url) {
    return { rows: [], total: 0 };
  }
  const { fetchAll = false } = options;

  const method = (fetchConfig.method || "get").toLowerCase();
  const requestConfig = {
    url: fetchConfig.url,
    method,
  };
  if (method === "get" || method === "delete") {
    requestConfig.params = fetchConfig.params || {};
  } else {
    requestConfig.data = fetchConfig.data || {};
  }

  const rowsPath = fetchConfig.rowsPath || "rows";
  const totalPath = fetchConfig.totalPath || "total";
  const response = await request(requestConfig);
  let rows = Array.isArray(response?.[rowsPath]) ? response[rowsPath] : [];
  let total = response?.[totalPath] ?? rows.length;

  if (fetchAll && method === "get" && total > rows.length) {
    const pageNum = Number(requestConfig.params?.pageNum || 1);
    const pageSize = Number(requestConfig.params?.pageSize || 0);
    if (pageNum === 1 && pageSize > 0) {
      const fullResponse = await request({
        ...requestConfig,
        params: {
          ...requestConfig.params,
          pageSize: total,
        },
      });
      rows = Array.isArray(fullResponse?.[rowsPath]) ? fullResponse[rowsPath] : rows;
      total = fullResponse?.[totalPath] ?? total;
    }
  }

  return {
    rows,
    total,
  };
}

function resetContractPreviewState() {
  contractPreviewError.value = "";
  contractPreviewSelectionKey.value = "";
  contractPreviewActiveTab.value = "overview";
  contractPreviewDetail.value = newContractPreview();
  contractPreviewProjects.value = [];
  contractPreviewChanges.value = [];
  contractPreviewPaymentPlans.value = [];
  contractPreviewPaymentRecords.value = [];
}

async function loadContractPreview(row) {
  const normalizedRow = normalizeContractResultRow(row);
  if (!normalizedRow.key) {
    resetContractPreviewState();
    contractPreviewError.value = "缺少合同标识，无法加载详情";
    return;
  }

  contractPreviewSelectionKey.value = normalizedRow.key;
  contractPreviewDetail.value = normalizeContractPreview(normalizedRow);
  contractPreviewLoading.value = true;
  contractPreviewError.value = "";
  try {
    const detailRes = normalizedRow.id
      ? await getContract(normalizedRow.id)
      : await getContractByNo(normalizedRow.contractNo);
    const detail = normalizeContractPreview(unwrapResponseData(detailRes) || normalizedRow);
    contractPreviewDetail.value = detail;

    const [projectRes, changeRes, paymentPlanRes, paymentRecordRes] = await Promise.all([
      detail.contractNo
        ? listProject({ pageNum: 1, pageSize: 100, contractNo: detail.contractNo })
        : Promise.resolve({ rows: [] }),
      detail.id ? listContractChange(detail.id) : Promise.resolve({ data: [] }),
      detail.id ? listPaymentPlan(detail.id) : Promise.resolve({ data: [] }),
      detail.id ? listPaymentRecord(detail.id) : Promise.resolve({ data: [] }),
    ]);

    contractPreviewProjects.value = Array.isArray(projectRes?.rows) ? projectRes.rows : [];
    contractPreviewChanges.value = Array.isArray(changeRes)
      ? changeRes
      : Array.isArray(changeRes?.data)
        ? changeRes.data
        : [];
    contractPreviewPaymentPlans.value = Array.isArray(paymentPlanRes?.data)
      ? paymentPlanRes.data
      : Array.isArray(paymentPlanRes)
        ? paymentPlanRes
        : [];
    contractPreviewPaymentRecords.value = Array.isArray(paymentRecordRes?.data)
      ? paymentRecordRes.data
      : Array.isArray(paymentRecordRes)
        ? paymentRecordRes
        : [];
  } catch (error) {
    contractPreviewError.value = error?.message || "合同详情加载失败";
  } finally {
    contractPreviewLoading.value = false;
  }
}

async function ensureContractPreviewLoaded() {
  if (!isContractEntityResult.value) {
    resetContractPreviewState();
    return;
  }
  const target = selectedContractResult.value || contractResultRowsNormalized.value[0];
  if (!target) {
    resetContractPreviewState();
    return;
  }
  await loadContractPreview(target);
}

async function openEntityResultDialog(action, options = {}) {
  const { preserveBaseAction = false, preserveFilter = false } = options;
  if (!preserveBaseAction) {
    entityResultBaseAction.value = cloneEntityValue(action);
  }
  if (!preserveFilter) {
    resetContractResultFilterState(action);
  }
  entityResultAction.value = action;
  entityResultDialogTitle.value = action?.title || "AI 查询结果";
  entityResultColumns.value = Array.isArray(action?.tableColumns)
    ? action.tableColumns.map((column) => cloneEntityValue(column))
    : [];
  entityResultRows.value = Array.isArray(action?.previewRows)
    ? action.previewRows.map((row) => cloneEntityValue(row))
    : [];
  entityResultSummary.value =
    action?.summaryText ||
    (entityResultRows.value.length
      ? `本次 AI 查询返回 ${entityResultRows.value.length} 条记录。`
      : "本次 AI 查询未返回记录。");
  resetContractPreviewState();

  entityResultLoading.value = false;
  const shouldFetchDialogRows =
    Boolean(action?.fetchConfig?.url) &&
    (isContractEntityAction(action) || !entityResultRows.value.length);
  if (shouldFetchDialogRows) {
    entityResultLoading.value = true;
    try {
      const res = await loadEntityResultRows(action, {
        fetchAll: isContractEntityAction(action),
      });
      const fetchedRows = Array.isArray(res.rows)
        ? res.rows.map((row) => cloneEntityValue(row))
        : [];
      if (fetchedRows.length || !entityResultRows.value.length) {
        entityResultRows.value = fetchedRows;
      }
      const total = res.total ?? entityResultRows.value.length;
      if (action?.actionKind === "delete") {
        entityResultAction.value = {
          ...entityResultAction.value,
          draftData: entityResultRows.value.length === 1 ? cloneEntityValue(entityResultRows.value[0]) : {},
          directSubmitLabel:
            entityResultRows.value.length === 1 && entityResultRows.value[0]?.id !== undefined
              ? "直接删除"
              : null,
        };
      }
      if (isContractEntityAction(action)) {
        const filterLabel = contractResultFilterFieldMeta.value?.label;
        const filterValue = contractResultFilterValue.value;
        const filterSummary =
          filterLabel && filterValue !== undefined && filterValue !== null && filterValue !== ""
            ? `当前已按${filterLabel}“${filterValue}”筛选，`
            : "";
        entityResultSummary.value = `${filterSummary}${action?.entityTitle || "合同"}管理列表当前匹配 ${total} 条记录，弹窗内展示 ${entityResultRows.value.length} 条。可在弹窗顶部继续按合同编号、合同名称、供应商名称或状态筛选。`;
      } else {
        entityResultSummary.value = `${action?.entityTitle || "数据"}管理列表当前匹配 ${total} 条记录，弹窗内展示 ${entityResultRows.value.length} 条。`;
      }
    } catch (error) {
      entityResultSummary.value = `${action?.entityTitle || "数据"}结果加载失败，请稍后重试。`;
    } finally {
      entityResultLoading.value = false;
    }
  }

  if (isContractEntityAction(action) && entityResultRows.value.length) {
    await ensureContractPreviewLoaded();
  }

  entityResultDialogVisible.value = true;
}

function submitEntityFormDialog() {
  entityFormRef.value?.validate(async (valid) => {
    if (!valid) return;
    entityFormSubmitting.value = true;
    try {
      const payload = buildEntitySubmitPayload(
        entityFormAction.value,
        entityFormModel,
      );
      await submitEntityAction(entityFormAction.value, payload);
      entityFormDialogVisible.value = false;
      proxy.$modal.msgSuccess(`${entityFormAction.value?.entityTitle || "数据"}保存成功`);
      appendEntitySubmitSuccessMessage(entityFormAction.value, payload);
    } catch (error) {
      proxy.$modal.msgError(error?.message || "提交失败");
    } finally {
      entityFormSubmitting.value = false;
    }
  });
}

function copyText(text) {
  if (!text) {
    proxy.$modal.msgWarning("内容为空，无法复制");
    return;
  }
  navigator.clipboard
    .writeText(text)
    .then(() => {
      proxy.$modal.msgSuccess("复制成功");
    })
    .catch(() => {
      proxy.$modal.msgError("复制失败");
    });
}

function appendWorkflowSuccessMessage(title, result = {}) {
  const summary = `合同 ${result.contractNo || "-"} 已导入完成，项目 ${result.projectCount || 0} 条，模具 ${result.moldCount || 0} 条，零件 ${result.partCount || 0} 条。`;
  messageList.value.push({
    role: "assistant",
    content: `${title}\n\n${summary}`,
    reasoningContent: "",
    uiActions: [],
  });
  scrollToBottom();
}

function handleContractPdfImportSuccess(result) {
  proxy.$modal.msgSuccess("合同导入完成");
  contractWorkflowAttachment.value = null;
  appendWorkflowSuccessMessage("已完成合同 PDF 导入。", result || {});
}

function handleContractExcelImportSuccess(result) {
  proxy.$modal.msgSuccess("合同Excel导入完成");
  contractWorkflowAttachment.value = null;
  appendWorkflowSuccessMessage("已完成合同 Excel 导入。", result || {});
}

function formatFileSize(size = 0) {
  if (!size) return "0KB";
  if (size < 1024 * 1024) {
    return `${Math.max(1, Math.round(size / 1024))}KB`;
  }
  return `${(size / (1024 * 1024)).toFixed(1)}MB`;
}

function getAttachmentTypeLabel(file) {
  const extension = file?.name?.split(".").pop()?.toUpperCase();
  return extension || "文件";
}

function removeInputImage(index) {
  inputImages.value.splice(index, 1);
}

function removeInputAttachment(index) {
  inputAttachments.value.splice(index, 1);
}

function toggleReasoning() {
  chatConfig.isReasoning = !chatConfig.isReasoning;
}

function handleToolImageUpload() {
  toolMenuVisible.value = false;
  triggerImageUpload();
}

function handleToolAttachmentUpload() {
  toolMenuVisible.value = false;
  triggerAttachmentUpload();
}

function handleToolItemHover(event) {
  event.currentTarget.style.background = "#f3f4f6";
}

function handleToolItemLeave(event) {
  event.currentTarget.style.background = "transparent";
}

function triggerImageUpload() {
  if (!showImageUploadAction.value) return;
  const input = imageInputRef.value;
  if (input) {
    input.value = "";
    input.click();
  }
}

function triggerAttachmentUpload() {
  const input = attachmentInputRef.value;
  if (input) {
    input.value = "";
    input.click();
  }
}

async function uploadChatFile(file, kind = "image") {
  const form = new FormData();
  form.append("file", file);
  const uploadUrl =
    kind === "attachment" ? "/ai/chat/attachment/upload" : "/common/upload";
  const resp = await fetch(import.meta.env.VITE_APP_BASE_API + uploadUrl, {
    method: "POST",
    headers: {
      Authorization: "Bearer " + getToken(),
    },
    body: form,
  });
  const data = await resp.json();
  const payload = data.data || data;
  if (data.code !== 200) {
    throw new Error(data.msg || "上传失败");
  }
  if (kind === "attachment") {
    if (!payload.localPath) {
      throw new Error(data.msg || "上传附件失败");
    }
    return {
      localPath: payload.localPath,
      relativePath: payload.relativePath,
      name: payload.originalFilename || file.name || payload.newFileName || "文件",
      sizeLabel: formatFileSize(payload.fileSize || file.size),
      typeLabel: getAttachmentTypeLabel({
        name: payload.originalFilename || file.name || payload.newFileName || "文件",
      }),
    };
  }
  if (!payload.fileName) {
    throw new Error(data.msg || "上传失败");
  }
  return {
    url: payload.fileName,
    publicUrl:
      payload.url ||
      `${window.location.origin}${import.meta.env.VITE_APP_BASE_API}${payload.fileName}`,
    name: payload.originalFilename || file.name || payload.newFileName || "文件",
    sizeLabel: formatFileSize(file.size),
    typeLabel: getAttachmentTypeLabel(file),
  };
}

async function handleImageInputChange(event) {
  const files = Array.from(event.target.files || []);
  if (!files.length) return;
  if (!canUseVisionUpload.value) {
    proxy.$modal.msgError("当前模型未启用图片上传");
    return;
  }
  if (files.length + inputImages.value.length > 10) {
    proxy.$modal.msgError("最多只能上传 10 张图片");
    return;
  }
  const maxSize = (userConfig.imageMaxSizeMb || 5) * 1024 * 1024;
  for (const file of files) {
    if (file.size > maxSize) {
      proxy.$modal.msgError(
        `单张图片大小不能超过 ${userConfig.imageMaxSizeMb} MB`,
      );
      return;
    }
  }
  try {
    proxy.$modal.loading("正在上传图片，请稍候...");
    for (const file of files) {
      const uploadedFile = await uploadChatFile(file);
      inputImages.value.push(uploadedFile);
    }
  } catch (e) {
    proxy.$modal.msgError(e?.message || "上传图片失败");
  } finally {
    proxy.$modal.closeLoading();
  }
}

async function handleAttachmentInputChange(event) {
  const files = Array.from(event.target.files || []);
  if (!files.length) return;

  try {
    proxy.$modal.loading("正在上传附件，请稍候...");
    for (const file of files) {
      const uploadedFile = await uploadChatFile(file, "attachment");
      inputAttachments.value.push(uploadedFile);
    }
  } catch (e) {
    proxy.$modal.msgError(e?.message || "上传附件失败");
  } finally {
    proxy.$modal.closeLoading();
  }
}

async function handleSend() {
  const text = inputMessage.value.trim();
  const images = inputImages.value;
  const attachments = inputAttachments.value;
  if (!text && !images.length && !attachments.length) return;
  if (!currentModelId.value) {
    proxy.$modal.msgError("请先选择模型");
    return;
  }

  if (images.length && !canUseVisionUpload.value) {
    proxy.$modal.msgError("当前模型未启用图片输入");
    return;
  }

  const imageList = images.map((item) => item.url);
  const attachmentPaths = attachments
    .map((item) => item.localPath)
    .filter((item) => !!item);
  messageList.value.push({
    role: "user",
    content: text,
    images: imageList,
    attachments: attachments.map((item) => ({ ...item })),
  });
  inputMessage.value = "";
  inputImages.value = [];
  inputAttachments.value = [];
  currentRunId.value = null;

  await sendRequest(text, imageList, attachmentPaths);
}

function stopGeneration() {
  if (abortController.value) {
    const controller = abortController.value;
    abortController.value = null;
    loading.value = false;

    // Send cancellation signal to backend first
    if (currentRunId.value) {
      cancelChatRun(currentRunId.value)
        .then(() => {})
        .catch((err) => {
          console.error("Failed to cancel run:", err);
        })
        .finally(() => {
          // Abort the connection after attempting to cancel on server
          // This ensures the server has time to handle the cancellation and save data
          controller.abort();
        });
    } else {
      controller.abort();
    }
  }
}

function handleScroll(e) {
  if (isProgrammaticScroll.value) return;

  const { scrollTop, scrollHeight, clientHeight } = e.target;
  const distanceToBottom = scrollHeight - scrollTop - clientHeight;

  // If user scrolls up (distance from bottom > 100px), disable auto-scroll
  if (distanceToBottom > 100) {
    isAutoScroll.value = false;
  } else if (distanceToBottom < 20) {
    // If user scrolls back to bottom, re-enable auto-scroll
    isAutoScroll.value = true;
  }
}

function scrollToBottom() {
  if (isAutoScroll.value && chatHistoryRef.value) {
    isProgrammaticScroll.value = true;

    // Force scroll to bottom immediately
    chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight;

    // Double check in next frames to catch layout shifts (like Mermaid rendering)
    requestAnimationFrame(() => {
      if (chatHistoryRef.value && isAutoScroll.value) {
        chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight;
      }
    });

    // Reset flag after a short delay, clearing any previous timer
    if (scrollTimeout) clearTimeout(scrollTimeout);

    scrollTimeout = setTimeout(() => {
      isProgrammaticScroll.value = false;
      scrollTimeout = null;
    }, 100);
  }
}

function handleMainAction() {
  if (loading.value) {
    stopGeneration();
  } else {
    handleSend();
  }
}

// 监听内容变化，自动滚动到底部
useResizeObserver(chatContentRef, () => {
  if (isAutoScroll.value) {
    scrollToBottom();
  }
});

onMounted(() => {
  getModels();
  getSessions();
  loadUserConfig();
  window.addEventListener("mousemove", handleSidebarResize);
  window.addEventListener("mouseup", stopSidebarResize);
});

onBeforeUnmount(() => {
  window.removeEventListener("mousemove", handleSidebarResize);
  window.removeEventListener("mouseup", stopSidebarResize);
  stopSidebarResize();
});
</script>

<style scoped lang="scss">
.chat-container {
  --chat-page-bg-start: #ffffff;
  --chat-page-bg-end: #ffffff;
  --chat-sidebar-bg: transparent;
  --chat-sidebar-border: rgba(119, 144, 167, 0.18);
  --chat-sidebar-hover: rgba(70, 120, 255, 0.08);
  --chat-sidebar-active: rgba(70, 120, 255, 0.14);
  --chat-sidebar-pill: rgba(255, 255, 255, 0.76);
  --chat-header-border: rgba(15, 23, 42, 0.06);
  --chat-title-color: #111827;
  --chat-muted-color: #94a3b8;
  --chat-desc-color: #64748b;
  --chat-surface-bg: rgba(255, 255, 255, 0.92);
  --chat-surface-strong: rgba(255, 255, 255, 0.96);
  --chat-surface-soft: rgba(248, 250, 252, 0.96);
  --chat-chip-text: #111827;
  --chat-shadow-soft: 0 1px 0 rgba(15, 23, 42, 0.03);
  --chat-shadow-pop: 0 10px 24px rgba(15, 23, 42, 0.08);
  --chat-input-shadow: 0 14px 34px rgba(37, 99, 235, 0.08);
  --chat-input-shadow-focus: 0 16px 40px rgba(37, 99, 235, 0.12);
  --chat-brand-title: #2a4ea6;
  --chat-brand-subtitle: #8090a4;
  --chat-control-text: #5a6e87;
  --chat-control-active: #3556b8;
  --chat-control-soft-bg: rgba(255, 255, 255, 0.92);
  --chat-control-soft-hover: rgba(88, 117, 187, 0.08);
  --chat-primary-btn-bg: linear-gradient(135deg, #eff4ff 0%, #e6f0ff 100%);
  --chat-primary-btn-border: rgba(122, 148, 204, 0.1);
  --chat-floating-bg: rgba(255, 255, 255, 0.92);
  --chat-floating-border: rgba(125, 144, 166, 0.22);
  --chat-session-item-bg: rgba(255, 255, 255, 0.72);
  --chat-session-separator: rgba(136, 156, 182, 0.18);
  height: calc(100vh - 64px);
  height: calc(100dvh - 64px);
  min-height: calc(100vh - 64px);
  min-height: calc(100dvh - 64px);
  padding: 0;
  background: linear-gradient(
    180deg,
    var(--chat-page-bg-start) 0%,
    var(--chat-page-bg-end) 100%
  );
  overflow: hidden;
}

.chat-container.is-dark-mode {
  --chat-page-bg-start: #10141c;
  --chat-page-bg-end: #161b24;
  --chat-sidebar-bg: transparent;
  --chat-sidebar-border: rgba(255, 255, 255, 0.08);
  --chat-sidebar-hover: rgba(124, 157, 255, 0.12);
  --chat-sidebar-active: rgba(124, 157, 255, 0.18);
  --chat-sidebar-pill: rgba(24, 29, 38, 0.92);
  --chat-header-border: rgba(255, 255, 255, 0.08);
  --chat-title-color: #f3f6fb;
  --chat-muted-color: #8f9cb3;
  --chat-desc-color: #b2bfd5;
  --chat-surface-bg: rgba(31, 37, 49, 0.92);
  --chat-surface-strong: rgba(24, 29, 38, 0.96);
  --chat-surface-soft: rgba(36, 43, 56, 0.96);
  --chat-chip-text: #f3f6fb;
  --chat-shadow-soft: 0 1px 0 rgba(255, 255, 255, 0.03);
  --chat-shadow-pop: 0 10px 24px rgba(0, 0, 0, 0.3);
  --chat-input-shadow: 0 14px 34px rgba(0, 0, 0, 0.28);
  --chat-input-shadow-focus: 0 16px 40px rgba(0, 0, 0, 0.34);
  --chat-brand-title: #dce6ff;
  --chat-brand-subtitle: #8ea0c2;
  --chat-control-text: #bcc8dd;
  --chat-control-active: #a9beff;
  --chat-control-soft-bg: rgba(255, 255, 255, 0.04);
  --chat-control-soft-hover: rgba(124, 157, 255, 0.14);
  --chat-primary-btn-bg: linear-gradient(135deg, rgba(83, 110, 182, 0.3) 0%, rgba(72, 98, 166, 0.24) 100%);
  --chat-primary-btn-border: rgba(151, 177, 255, 0.14);
  --chat-floating-bg: rgba(24, 29, 38, 0.94);
  --chat-floating-border: rgba(255, 255, 255, 0.1);
  --chat-session-item-bg: rgba(255, 255, 255, 0.04);
  --chat-session-separator: rgba(255, 255, 255, 0.08);
}

.chat-layout {
  height: 100%;
  width: 100%;
  min-width: 0;
}

.project-result-dialog {
  display: flex;
  flex-direction: column;
  gap: 4px;
  height: min(680px, calc(100vh - 220px));

  .project-result-summary {
    padding: 8px 14px;
    border-radius: 12px;
    background: var(--chat-surface-soft);
    color: var(--chat-desc-color);
    font-size: 13px;
    line-height: 1.5;
  }

  .contract-result-dialog-body {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: 1;
    min-height: 0;
  }

  .contract-result-filter-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 14px;
    background: rgba(248, 250, 252, 0.9);
    border: 1px solid rgba(148, 163, 184, 0.16);
  }

  .contract-result-filter-bar__label {
    flex: 0 0 auto;
    font-size: 12px;
    font-weight: 700;
    color: #475569;
  }

  .contract-result-filter-bar__field {
    width: 160px;
  }

  .contract-result-filter-bar__value {
    width: min(320px, 100%);
  }

  .contract-result-workspace {
    display: grid;
    grid-template-columns: 232px minmax(0, 1fr);
    gap: 8px;
    flex: 1;
    height: 100%;
    min-height: 0;

    &.is-single {
      grid-template-columns: minmax(0, 1fr);
    }
  }

  .contract-result-list {
    padding: 6px;
    border-radius: 16px;
    background: linear-gradient(180deg, rgba(245, 247, 250, 0.92) 0%, rgba(236, 242, 248, 0.88) 100%);
    border: 1px solid rgba(30, 64, 96, 0.08);
    height: 100%;
    min-height: 0;
    overflow: auto;
    scrollbar-gutter: stable;
  }

  .contract-result-card {
    padding: 8px 10px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.9);
    border: 1px solid transparent;
    cursor: pointer;
    transition: all 0.2s ease;

    & + .contract-result-card {
      margin-top: 6px;
    }

    &:hover {
      transform: translateY(-1px);
      border-color: rgba(64, 158, 255, 0.25);
      box-shadow: 0 10px 22px rgba(15, 23, 42, 0.08);
    }

    &.is-active {
      border-color: rgba(64, 158, 255, 0.45);
      box-shadow: 0 14px 24px rgba(64, 158, 255, 0.12);
    }
  }

  .contract-result-card__top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
  }

  .contract-result-card__no {
    font-size: 13px;
    font-weight: 700;
    line-height: 1.25;
    color: var(--el-text-color-primary);
    word-break: break-all;
  }

  .contract-result-card__name {
    margin-top: 4px;
    font-size: 12px;
    color: var(--el-text-color-primary);
    line-height: 1.35;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .contract-preview-panel {
    min-width: 0;
    height: 100%;
    min-height: 0;
    padding: 2px 0 0;
    overflow: auto;
  }

  .contract-preview-alert {
    margin-bottom: 14px;
  }

  .contract-preview-hero {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas:
      "main side"
      "meta side";
    align-items: start;
    gap: 10px;
    padding: 14px 16px;
    border-radius: 20px;
    background:
      radial-gradient(circle at top left, rgba(64, 158, 255, 0.16), transparent 44%),
      linear-gradient(135deg, #f7fbff 0%, #edf5ff 100%);
    border: 1px solid rgba(64, 158, 255, 0.18);
  }

  .contract-preview-hero__main {
    grid-area: main;
    min-width: 0;
  }

  .contract-preview-hero__side {
    grid-area: side;
    display: flex;
    justify-content: flex-end;
  }

  .contract-preview-hero__eyebrow {
    font-size: 11px;
    letter-spacing: 0.16em;
    color: #7c8ea4;
  }

  .contract-preview-hero__title {
    margin-top: 4px;
    font-size: 24px;
    font-weight: 700;
    line-height: 1.15;
    color: #18324c;
  }

  .contract-preview-hero__subtitle {
    margin-top: 4px;
    font-size: 14px;
    color: #5f7287;
    line-height: 1.35;
  }

  .contract-preview-hero__meta {
    grid-area: meta;
    display: block;
    align-items: center;
    margin-top: 2px;
    width: 100%;
  }

  .contract-preview-hero__meta-item {
    display: block;
    min-width: 0;
  }

  .contract-preview-hero__meta-item.is-supplier {
    text-align: left;
  }

  .contract-preview-hero__meta-value {
    min-width: 0;
    font-size: 14px;
    font-weight: 700;
    color: #274261;
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .contract-preview-stats {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-top: 10px;
  }

  .contract-preview-stat {
    padding: 14px 16px;
    border-radius: 16px;
    background: rgba(248, 250, 252, 0.96);
    border: 1px solid rgba(15, 23, 42, 0.06);
  }

  .contract-preview-stat__label {
    display: block;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  .contract-preview-stat__value {
    display: block;
    margin-top: 6px;
    font-size: 18px;
    font-weight: 700;
    color: var(--el-text-color-primary);
  }

  .contract-preview-tabs {
    margin-top: 8px;

    :deep(.el-tabs__content) {
      min-height: 0;
    }

    :deep(.el-table) {
      font-size: 12px;
    }

    :deep(.el-table th.el-table__cell),
    :deep(.el-table td.el-table__cell) {
      padding: 7px 0;
    }

    :deep(.el-table .cell) {
      line-height: 1.35;
    }
  }

  .contract-preview-descriptions {
    :deep(.el-descriptions__body) {
      overflow: hidden;
      border-radius: 18px;
      background: var(--chat-surface-strong);
      border: 1px solid rgba(120, 139, 165, 0.18);
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
    }

    :deep(.el-descriptions__table) {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
    }

    :deep(.el-descriptions__cell) {
      padding: 0 !important;
      border-color: rgba(120, 139, 165, 0.16) !important;
    }

    :deep(.el-descriptions__label) {
      width: 112px;
      padding: 12px 14px !important;
      background: rgba(109, 142, 199, 0.08) !important;
      color: var(--chat-desc-color) !important;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.02em;
    }

    :deep(.el-descriptions__content) {
      padding: 12px 16px !important;
      background: var(--chat-surface-strong) !important;
      color: var(--chat-title-color) !important;
      font-size: 13px;
      line-height: 1.45;
    }
  }

  .contract-preview-attachments {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 10px;
  }

  .contract-preview-attachment {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    padding: 0;
    border: none;
    background: transparent;
    color: var(--el-color-primary);
    font-size: 13px;
    font-weight: 600;
    line-height: 1.3;
    cursor: pointer;
    transition: color 0.2s ease, opacity 0.2s ease;

    span {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    &:hover {
      color: var(--el-color-primary-dark-2);
    }
  }

  .contract-preview-payment-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }

  .contract-preview-payment-card {
    min-width: 0;
    padding: 14px;
    border-radius: 18px;
    background: rgba(248, 250, 252, 0.94);
    border: 1px solid rgba(15, 23, 42, 0.06);
  }

  .contract-preview-payment-card__title {
    margin-bottom: 10px;
    font-size: 14px;
    font-weight: 700;
    color: var(--el-text-color-primary);
  }
}

.session-sidebar-shell {
  position: relative;
  flex: 0 0 auto;
  height: 100%;
  min-width: 0;
  overflow: visible;
  transition: width 0.28s ease;

  &.is-collapsed {
    flex-basis: 0;

    .session-sidebar {
      position: absolute;
      left: 18px;
      top: 14px;
      width: auto;
      height: auto;
      padding: 0;
      background: transparent;
      border-right: none;
      overflow: visible;
      z-index: 30;
    }

    .sidebar-header {
      position: static;
      display: flex;
      align-items: center;
      gap: 12px;
      padding-bottom: 0;
    }

    .sidebar-brand-row {
      justify-content: flex-start;
      gap: 0;
    }

    .sidebar-brand {
      width: auto;
      justify-content: center;
    }

    .sidebar-control-bar {
      margin-top: 0;
      padding: 4px;
      border-radius: 999px;
      background: var(--chat-floating-bg);
      border: 1px solid var(--chat-floating-border);
      box-shadow: 0 10px 22px rgba(113, 133, 160, 0.14);
      gap: 4px;
    }

    .sidebar-control-btn {
      height: 32px;
      min-width: 32px;
      padding: 0 10px;
    }

    .sidebar-control-btn.is-ghost {
      background: rgba(88, 117, 187, 0.06);
    }

    .sidebar-control-btn.is-primary {
      width: 32px;
      padding: 0;
      justify-content: center;
      box-shadow: none;
    }

    .session-list {
      display: none;
    }
  }
}

.session-sidebar {
  width: 100%;
  height: 100%;
  padding: 18px 14px;
  background: var(--chat-sidebar-bg);
  border-right: none;
  display: block;
  box-shadow: none;
  z-index: 10;
  margin-bottom: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: var(--el-border-color) transparent;

  &::-webkit-scrollbar {
    width: 4px;
  }

  &::-webkit-scrollbar-thumb {
    background: var(--el-border-color);
    border-radius: 999px;
  }

  .sidebar-header {
    position: sticky;
    top: 0;
    z-index: 2;
    padding-bottom: 14px;
    background: transparent;
  }

  .sidebar-brand-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }

  .sidebar-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    min-width: 0;
    padding: 0;
    border: none;
    background: transparent;
    cursor: pointer;
    text-align: left;
  }

  .sidebar-brand-mark {
    width: 32px;
    height: 32px;
    border-radius: 11px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, #5f88ff 0%, #7ab0ff 100%);
    color: #fff;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 0.08em;
    box-shadow: 0 10px 20px rgba(95, 136, 255, 0.2);
    flex: 0 0 auto;
  }

  .sidebar-brand-copy {
    min-width: 0;
  }

  .sidebar-brand-title {
    font-size: 14px;
    font-weight: 800;
    color: var(--chat-brand-title);
    letter-spacing: 0.01em;
  }

  .sidebar-brand-subtitle {
    margin-top: 1px;
    font-size: 10px;
    color: var(--chat-brand-subtitle);
  }

  .sidebar-toggle-btn {
    width: 34px;
    height: 34px;
    border-radius: 12px;
    border: 1px solid rgba(125, 144, 166, 0.24);
    background: var(--chat-control-soft-bg);
    color: var(--chat-control-text);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition:
      transform 0.2s ease,
      background-color 0.2s ease,
      color 0.2s ease,
      box-shadow 0.2s ease;

    &:hover {
      transform: translateY(-1px);
      background: var(--chat-surface-strong);
      color: var(--chat-control-active);
      box-shadow: 0 10px 24px rgba(78, 104, 166, 0.12);
    }
  }

  .sidebar-control-bar {
    display: flex;
    align-items: center;
    margin-top: 10px;
    padding: 0;
    border-radius: 0;
    background: transparent;
    border: none;
    box-shadow: none;
    gap: 0;

    &.is-collapsed {
      flex-direction: row;
    }
  }

  .sidebar-control-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    height: 38px;
    min-width: 38px;
    padding: 0 12px;
    border-radius: 999px;
    border: none;
    background: transparent;
    color: var(--chat-control-text);
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition:
      background-color 0.2s ease,
      color 0.2s ease,
      transform 0.2s ease;

    &:hover {
      transform: translateY(-1px);
      background: var(--chat-control-soft-hover);
      color: var(--chat-control-active);
    }

    &.is-ghost {
      color: var(--chat-control-text);
    }

    &.is-primary {
      width: 100%;
      justify-content: center;
      background: var(--chat-primary-btn-bg);
      color: var(--chat-control-active);
      box-shadow: inset 0 0 0 1px var(--chat-primary-btn-border);
    }
  }

  .session-list {
    margin-top: 8px;
    padding: 10px 0 14px;
    border-top: 1px solid var(--chat-session-separator);

    .session-group + .session-group {
      margin-top: 18px;
    }

    .session-group-label {
      padding: 0 12px;
      margin-bottom: 8px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.06em;
      color: var(--chat-brand-subtitle);
    }

    .session-item {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 38px 10px 14px;
      margin-bottom: 5px;
      width: 100%;
      box-sizing: border-box;
      background: var(--chat-session-item-bg);
      border-radius: 14px;
      cursor: pointer;
      transition:
        transform 0.2s ease,
        background-color 0.2s ease,
        box-shadow 0.2s ease;
      position: relative;
      border: 1px solid transparent;

      &:hover {
        transform: translateY(-1px);
        background-color: var(--chat-sidebar-hover);
        box-shadow: 0 14px 24px rgba(129, 146, 173, 0.12);
      }

      &.active {
        background-color: var(--chat-sidebar-active);
        border-color: rgba(79, 118, 219, 0.18);
        box-shadow: 0 16px 28px rgba(79, 118, 219, 0.14);

        .session-title {
          color: var(--chat-control-active);
        }
      }

      .session-info {
        flex: 1;
        overflow: hidden;

        .session-title {
          font-size: 13px;
          line-height: 1.35;
          color: var(--el-text-color-primary);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }

      .delete-btn {
        position: absolute;
        top: 50%;
        right: 12px;
        transform: translateY(-50%);
        opacity: 0;
        transition: opacity 0.2s;
        padding: 0;
        pointer-events: none;
      }

      &:hover .delete-btn {
        opacity: 1;
        pointer-events: auto;
      }
    }

    .empty-session {
      text-align: center;
      color: var(--el-text-color-secondary);
      font-size: 13px;
      margin-top: 40px;
    }
  }
}

.sidebar-resizer {
  width: 8px;
  position: absolute;
  top: 0;
  right: -4px;
  bottom: 0;
  cursor: col-resize;
  background: transparent;
  z-index: 20;

  &::before {
    content: "";
    position: absolute;
    top: 0;
    bottom: 0;
    left: 0;
    width: 1px;
    background-color: transparent;
    transition:
      background-color 0.2s ease,
      box-shadow 0.2s ease;
  }

  &:hover::before {
    background-color: #8ba8ff;
    box-shadow: 0 0 0 1px rgba(64, 158, 255, 0.16);
  }

  &:hover {
    background: transparent;
  }
}

.chat-main {
  padding: 0;
  height: 100%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: transparent;
  position: relative;
  overflow: hidden;

  .chat-header {
    height: 58px;
    background: transparent;
    border-bottom: none;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 0 24px;
    position: relative;

    .header-left {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-width: 0;
    }

    .header-title {
      font-size: 15px;
      font-weight: 600;
      color: var(--chat-title-color);
      max-width: 320px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .header-subtitle {
      margin-top: 2px;
      font-size: 11px;
      color: var(--chat-muted-color);
    }

    .header-right {
      position: absolute;
      right: 24px;
      top: 50%;
      transform: translateY(-50%);
      display: flex;
      align-items: center;
      gap: 10px;

      .header-icon-btn {
        background: var(--chat-surface-bg);
        border: 1px solid var(--chat-header-border);
      }

      .model-select {
        width: 210px;
      }

      :deep(.el-select__wrapper) {
        border-radius: 16px;
        box-shadow: none;
        background: var(--chat-surface-bg);
      }
    }
  }

  .chat-history {
    flex: 1;
    overflow-y: auto;
    padding: 0 20px 2px;

    .chat-content {
      min-height: 100%;
      width: 100%;
      max-width: 1760px;
      margin: 0 auto;
      padding-top: 12px;
      padding-bottom: 12px;

      &.is-empty {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 100%;
      }
    }

    .welcome-screen {
      width: min(100%, 980px);
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      gap: 28px;
      text-align: center;
      padding: 40px 16px 84px;

      .welcome-copy {
        .welcome-kicker {
          margin: 0 0 10px;
          font-size: 14px;
          color: var(--chat-muted-color);
        }

        h2 {
          margin: 0;
          font-size: clamp(34px, 4vw, 52px);
          line-height: 1.18;
          font-weight: 700;
          color: var(--chat-title-color);
        }

        .welcome-desc {
          margin: 14px 0 0;
          font-size: 15px;
          color: var(--chat-desc-color);
        }
      }

      .prompt-grid {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        justify-content: center;
        max-width: 860px;
      }

      .prompt-chip {
        border: none;
        background: var(--chat-surface-soft);
        color: var(--chat-chip-text);
        border-radius: 18px;
        padding: 12px 18px;
        font-size: 14px;
        line-height: 1.2;
        cursor: pointer;
        box-shadow: var(--chat-shadow-soft);
        transition:
          transform 0.2s ease,
          box-shadow 0.2s ease,
          background-color 0.2s ease;

        &:hover {
          transform: translateY(-1px);
          background: var(--chat-surface-strong);
          box-shadow: var(--chat-shadow-pop);
        }
      }
    }

    .message-row {
      display: flex;
      width: min(100%, 1520px);
      margin-bottom: 24px;
      margin-left: auto;
      margin-right: auto;

      .message-avatar {
        flex-shrink: 0;
        margin-right: 12px;
        margin-top: 2px;

        .avatar-image {
          overflow: hidden;
        }

        .avatar-image :deep(img) {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }

        .avatar-user {
          background-color: var(--el-color-primary);
        }

        .avatar-ai {
          background: linear-gradient(135deg, #5f88ff 0%, #7ab0ff 100%);
          box-shadow: 0 10px 20px rgba(95, 136, 255, 0.2);
        }

        .avatar-ai-icon {
          color: #fff;
        }

        .avatar-ai-icon :deep(.message-ai-avatar-icon) {
          width: 20px;
          height: 20px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
        }
      }

      .message-content-wrapper {
        flex: 1;
        display: flex;
        flex-direction: column;
        max-width: calc(100% - 52px);

        .message-sender {
          font-size: 12px;
          color: var(--el-text-color-secondary);
          margin-bottom: 4px;
          display: flex;
          align-items: center;
          gap: 10px;
        }

        .message-time {
          font-size: 11px;
          opacity: 0.8;
        }

        .message-bubble {
          padding: 12px 16px;
          border-radius: 12px;
          font-size: 14px;
          line-height: 1.6;
          max-width: 100%;
          min-width: 60px;
        }

        .message-footer {
          margin-top: 6px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          width: 100%;

          .message-metrics {
            font-size: 12px;
            color: var(--el-text-color-secondary);
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
          }

          .footer-actions {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            column-gap: 12px;
            row-gap: 6px;

            > * {
              display: inline-flex;
              align-items: center;
              margin: 0;
            }

            :deep(.el-button) {
              margin: 0;
              padding: 0 2px;
            }
          }

          .model-info {
            display: inline-flex;
            align-items: center;

            :deep(.el-tag) {
              margin: 0;
            }
          }
        }
      }

      &.message-user {
        flex-direction: row-reverse;
        padding-left: clamp(20px, 3vw, 42px);

        .message-avatar {
          margin-left: 12px;
          margin-right: 0;
        }

        .message-content-wrapper {
          align-items: flex-end;

          .message-sender {
            flex-direction: row-reverse;
          }

          .message-bubble {
            padding: 0;
            background: transparent;
            color: var(--el-text-color-primary);
            border-radius: 0;
            box-shadow: none;
            min-width: 0;
            width: fit-content;
            max-width: 100%;
            display: flex;
            flex-direction: column;
            align-items: flex-end;

            .user-message-stack {
              display: flex;
              flex-direction: column;
              align-items: flex-end;
              width: fit-content;
              max-width: 100%;
            }

            .user-text {
              width: fit-content;
              max-width: 100%;
              text-align: right;
              white-space: pre-wrap;
              word-break: break-word;
            }

            .user-images {
              display: flex;
              flex-wrap: wrap;
              gap: 8px;
              margin-bottom: 8px;
              justify-content: flex-end;

              .user-image-item {
                width: 100px;
                height: 100px;
                border-radius: 10px;
                cursor: pointer;
                background-color: rgba(15, 23, 42, 0.06);
              }
            }

            .user-attachments {
              display: flex;
              flex-direction: column;
              gap: 8px;
              margin-bottom: 8px;
              align-items: flex-end;

              .user-attachment-item {
                display: flex;
                align-items: center;
                gap: 10px;
                min-width: 180px;
                max-width: min(100%, 320px);
                padding: 10px 12px;
                border-radius: 12px;
                background: rgba(15, 23, 42, 0.05);
              }

              .user-attachment-icon {
                width: 34px;
                height: 34px;
                border-radius: 10px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                background: rgba(15, 23, 42, 0.08);
                color: var(--el-text-color-regular);
                flex: 0 0 auto;
              }

              .user-attachment-meta {
                min-width: 0;
                text-align: left;
              }

              .user-attachment-name {
                font-size: 13px;
                line-height: 1.35;
                color: var(--el-text-color-primary);
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
              }

              .user-attachment-desc {
                margin-top: 2px;
                font-size: 12px;
                line-height: 1.35;
                color: var(--el-text-color-secondary);
              }
            }
          }

          .message-footer {
            justify-content: flex-end;

            .footer-actions {
              flex-direction: row-reverse;
            }
          }
        }
      }

      &.message-ai {
        padding-right: clamp(20px, 3vw, 42px);

        .message-content-wrapper {
          align-items: stretch;

          .message-bubble {
            padding: 0;
            background: transparent;
            border: none;
            border-radius: 0;
            box-shadow: none;
            min-width: 0;
          }
        }
      }
    }
  }

  .chat-input-area {
    background: transparent;
    padding: 8px 20px 8px;
    border-top: none;

    .input-wrapper {
      max-width: 860px;
      margin: 0 auto;
      border: 1px solid rgba(64, 158, 255, 0.45);
      border-radius: 26px;
      padding: 14px 18px 12px;
      background: var(--chat-surface-strong);
      box-shadow: var(--chat-input-shadow);
      transition: all 0.3s;

      &:focus-within {
        border-color: rgba(64, 158, 255, 0.75);
        box-shadow: var(--chat-input-shadow-focus);
      }

      .selected-images {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin-bottom: 14px;

        .selected-image-card {
          position: relative;
          display: flex;
          align-items: center;
          gap: 12px;
          width: 200px;
          min-height: 56px;
          padding: 10px 14px;
          border-radius: 14px;
          background: rgba(15, 23, 42, 0.05);
        }

        .selected-image-item {
          width: 40px;
          height: 40px;
          border-radius: 8px;
          cursor: pointer;
          border: 1px solid var(--el-border-color);
          background-color: var(--el-fill-color-light);
          overflow: hidden;
          flex: 0 0 auto;
        }

        .selected-attachment-icon {
          width: 40px;
          height: 40px;
          border-radius: 10px;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          background: rgba(15, 23, 42, 0.08);
          color: var(--el-text-color-primary);
          font-size: 18px;
          flex: 0 0 auto;
        }

        .selected-image-meta {
          min-width: 0;
          flex: 1;
        }

        .selected-image-name {
          font-size: 14px;
          line-height: 1.35;
          color: var(--el-text-color-primary);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          text-align: left;
        }

        .selected-image-desc {
          margin-top: 2px;
          font-size: 12px;
          line-height: 1.35;
          color: var(--el-text-color-secondary);
        }

        .selected-image-remove {
          position: absolute;
          top: -8px;
          right: -8px;
          width: 20px;
          height: 20px;
          min-height: 20px;
          background: var(--el-bg-color);
          border: 1px solid var(--el-border-color);
          box-shadow: 0 2px 8px rgba(15, 23, 42, 0.14);
        }
      }

      :deep(.el-textarea__inner) {
        border: none;
        box-shadow: none;
        padding: 0;
        resize: none;
        max-height: 200px;
        background-color: transparent;
        color: var(--el-text-color-primary);
        min-height: 32px;
        font-size: 16px;
        line-height: 1.7;

        &:focus {
          box-shadow: none;
        }
      }

      .input-actions {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 12px;
        padding-top: 0;
        border-top: none;

        .left-actions {
          display: flex;
          align-items: center;
          gap: 8px;

          .tool-trigger-btn {
            border-radius: 999px;
            width: 34px;
            height: 34px;
            border: 1px solid rgba(59, 130, 246, 0.32);
            box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.36);
          }

          .left-actions-divider {
            width: 1px;
            height: 18px;
            background: rgba(148, 163, 184, 0.32);
          }

          .toggle-text-btn {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            border: none;
            background: transparent;
            padding: 0;
            font-size: 14px;
            color: var(--chat-chip-text);
            cursor: pointer;
          }

          .toggle-text-btn.active {
            color: var(--el-color-primary);
          }

          .toggle-text-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
          }
        }

        .send-btn {
          min-width: 88px;
          height: 34px;
          border-radius: 999px;
        }
      }
    }
  }
}

:deep(.chat-tool-popover) {
  border-radius: 12px;
  padding: 8px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.12);
}

:deep(.chat-tool-popover .tool-menu-panel) {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 2px;
}

:deep(.chat-tool-popover .tool-menu-item) {
  appearance: none;
  -webkit-appearance: none;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 8px;
  width: 100%;
  border: none;
  outline: none;
  background: transparent;
  box-shadow: none;
  border-radius: 10px;
  padding: 8px 10px;
  font-size: 14px;
  line-height: 1.25;
  color: #111827;
  font-weight: 400;
  cursor: pointer;
  transition:
    color 0.2s ease,
    background-color 0.2s ease;
}

:deep(.chat-tool-popover .tool-menu-item:hover) {
  color: #111827;
  background: #f3f4f6;
}

:deep(.chat-tool-popover .tool-menu-item:disabled) {
  opacity: 0.55;
  cursor: not-allowed;
}

:deep(.chat-tool-popover .tool-menu-item .el-icon),
:deep(.chat-tool-popover .tool-menu-item .svg-icon) {
  font-size: 14px;
  flex: 0 0 auto;
}

.chat-image-input {
  position: fixed;
  width: 0;
  height: 0;
  opacity: 0;
  pointer-events: none;
  overflow: hidden;
}

.chat-config-dialog {
  :deep(.el-dialog__body) {
    padding-top: 10px;
    padding-bottom: 10px;
  }

  :deep(.el-form-item) {
    margin-bottom: 16px;
  }

  :deep(.el-form-item__label) {
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }
}

:global(.entity-result-dialog .el-dialog) {
  width: min(920px, calc(100vw - 32px));
  max-width: calc(100vw - 32px);
}

:global(.entity-result-dialog .el-dialog__header) {
  display: none !important;
  padding: 0 !important;
  margin: 0 !important;
  min-height: 0 !important;
}

.entity-result-dialog__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 0;
  font-size: 16px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--el-text-color-primary);
}

.entity-result-dialog__close {
  flex: 0 0 auto;
  min-height: auto;
  padding: 0;
  font-size: 18px;
  line-height: 1;
  color: var(--el-text-color-secondary);
}

:global(.entity-result-dialog .el-dialog__body) {
  padding: 0 8px 8px !important;
  overflow: hidden;
}

:global(.entity-result-dialog .el-dialog__footer) {
  padding-top: 4px !important;
}

:global(body.chat-resizing) {
  user-select: none;
  cursor: col-resize;
}

@media (max-width: 1200px) {
  .project-result-dialog {
    height: auto;

    .contract-result-filter-bar__field,
    .contract-result-filter-bar__value {
      width: 100%;
    }

    .contract-result-workspace {
      grid-template-columns: 1fr;
      height: auto;
    }

    .contract-result-list {
      height: auto;
      max-height: 220px;
    }

    .contract-preview-panel {
      height: auto;
      overflow: visible;
    }

    .contract-preview-stats,
    .contract-preview-payment-grid {
      grid-template-columns: 1fr 1fr;
    }
  }

  .chat-main {
    .chat-header {
      padding: 0 16px;

      .header-left {
        align-items: flex-start;
      }

      .header-subtitle {
        display: none;
      }

      .header-right {
        right: 16px;

        .model-select {
          width: 144px;
        }
      }
    }

    .chat-history {
      padding: 0 18px 2px;

      .message-row {
        width: 100%;
      }

      .message-row.message-user {
        padding-left: 56px;
      }

      .message-row.message-ai {
        padding-right: 56px;
      }
    }

    .chat-input-area {
      padding: 8px 16px 8px;

      .input-wrapper {
        max-width: 100%;
      }
    }
  }
}

@media (max-width: 768px) {
  .project-result-dialog {
    .contract-result-filter-bar {
      align-items: stretch;
    }

    .contract-preview-hero {
      grid-template-columns: 1fr;
      grid-template-areas:
        "main"
        "side"
        "meta";
    }

    .contract-preview-stats,
    .contract-preview-payment-grid {
      grid-template-columns: 1fr;
    }
  }
}
</style>

<template>
  <div class="ai-message-container">
    <div v-if="reasoningContent" class="reasoning-section">
      <div class="reasoning-header" @click="toggleReasoning">
        <el-icon :class="{ 'is-expanded': isReasoningExpanded }"
          ><ArrowRight
        /></el-icon>
        <span>{{ isThinkingComplete ? "已完成思考" : "思考中" }}</span>
      </div>
      <div v-if="isReasoningExpanded" class="reasoning-content">
        <div v-if="useReasoningSteps" class="reasoning-steps">
          <div
            v-for="(step, index) in reasoningSteps"
            :key="`reasoning-step-${index}`"
            class="reasoning-step"
          >
            <div class="reasoning-step-marker">
              <span class="reasoning-step-dot"></span>
            </div>
            <div class="reasoning-step-body">
              <MarkdownRender
                :content="step"
                :is-dark="isDark"
                :max-live-nodes="0"
                :final="!loading"
                :batch-rendering="false"
                :defer-nodes-until-visible="false"
                :viewport-priority="false"
                :typewriter="false"
              />
            </div>
          </div>
        </div>
        <MarkdownRender
          v-else
          :content="normalizedReasoningContent"
          :is-dark="isDark"
          :max-live-nodes="0"
          :final="!loading"
          :batch-rendering="false"
          :defer-nodes-until-visible="false"
          :viewport-priority="false"
          :typewriter="false"
        />
      </div>
    </div>
    <div v-if="normalizedContent" class="ai-message-content">
      <MarkdownRender
        :content="normalizedContent"
        :is-dark="isDark"
        :max-live-nodes="0"
        :final="!loading"
        :batch-rendering="false"
        :defer-nodes-until-visible="false"
        :viewport-priority="false"
        :typewriter="false"
      />
    </div>
    <InteractionCard
      v-if="interaction && Object.keys(interaction).length"
      :interaction="interaction"
      @trigger="emitInteraction"
    />
    <div v-if="uiActions.length" class="ai-message-actions">
      <div
        v-for="(action, index) in uiActions"
        :key="action.id || action.type || index"
        class="action-card"
      >
        <div class="action-title">{{ action.title || "结果操作" }}</div>
        <div class="action-buttons">
          <el-button
            v-if="action.directSubmitLabel || action.directCreateLabel"
            size="small"
            type="danger"
            plain
            @click.stop="emitAction(action, 'direct-submit')"
          >
            {{ action.directSubmitLabel || action.directCreateLabel }}
          </el-button>
          <el-button
            v-if="action.editDialogLabel || action.editCreateLabel"
            size="small"
            type="warning"
            plain
            @click.stop="emitAction(action, 'edit-submit')"
          >
            {{ action.editDialogLabel || action.editCreateLabel }}
          </el-button>
          <el-button
            v-if="action.openPageLabel && action.routePath"
            size="small"
            type="primary"
            plain
            @click.stop="emitAction(action, 'page')"
          >
            {{ action.openPageLabel }}
          </el-button>
          <el-button
            v-if="action.openDialogLabel"
            size="small"
            type="success"
            plain
            @click.stop="emitAction(action, 'dialog')"
          >
            {{ action.openDialogLabel }}
          </el-button>
        </div>
      </div>
    </div>
    <div
      v-if="loading && !content && !reasoningContent"
      class="typing-indicator"
    >
      <span></span>
      <span></span>
      <span></span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { MarkdownRender } from "markstream-vue";
import { useDark } from "@vueuse/core";
import { enableKatex, enableMermaid } from "markstream-vue";
import InteractionCard from "./InteractionCard.vue";
import "markstream-vue/index.css";
import "katex/dist/katex.min.css";

enableMermaid();
enableKatex();

const isDark = useDark();

const props = defineProps({
  content: {
    type: String,
    default: "",
  },
  reasoningContent: {
    type: String,
    default: "",
  },
  loading: {
    type: Boolean,
    default: false,
  },
  uiActions: {
    type: Array,
    default: () => [],
  },
  interaction: {
    type: Object,
    default: () => null,
  },
});

const emit = defineEmits(["action", "interaction"]);

const isReasoningExpanded = ref(true);

const isThinkingComplete = computed(() => {
  return !!props.content;
});

const normalizedReasoningContent = computed(() =>
  normalizeMarkdownBoundary(props.reasoningContent, {
    trimLeadingBlankLines: true,
    trimTrailingBlankLines: true,
  }),
);

const reasoningSteps = computed(() =>
  splitReasoningSteps(normalizedReasoningContent.value),
);

const useReasoningSteps = computed(() => {
  if (!normalizedReasoningContent.value) {
    return false;
  }
  if (looksLikeStructuredMarkdown(normalizedReasoningContent.value)) {
    return false;
  }
  return reasoningSteps.value.length > 1;
});

const normalizedContent = computed(() =>
  normalizeMarkdownBoundary(props.content, {
    trimLeadingBlankLines: true,
    trimTrailingBlankLines: true,
  }),
);

watch(
  () => [props.reasoningContent, isThinkingComplete.value],
  ([reasoningContent, thinkingComplete]) => {
    if (!reasoningContent) return;
    isReasoningExpanded.value = !thinkingComplete;
  },
  { immediate: true },
);

function toggleReasoning() {
  isReasoningExpanded.value = !isReasoningExpanded.value;
}

function emitAction(action, mode) {
  emit("action", { action, mode });
}

function emitInteraction(payload) {
  emit("interaction", payload);
}

function normalizeMarkdownBoundary(
  value,
  { trimLeadingBlankLines = false, trimTrailingBlankLines = false } = {},
) {
  if (!value) return "";
  let normalized = String(value).replace(/\r\n/g, "\n");
  if (trimLeadingBlankLines) {
    normalized = normalized.replace(/^(?:[ \t]*\n)+/, "");
  }
  if (trimTrailingBlankLines) {
    normalized = normalized.replace(/(?:\n[ \t]*)+$/, "");
  }
  return normalized;
}

function looksLikeStructuredMarkdown(value) {
  const text = String(value || "").trim();
  if (!text) return false;
  return /(^|\n)\s*(#{1,6}\s|[-*+]\s|\d+\.\s|>\s|```|\|.+\|)/m.test(text);
}

function splitReasoningSteps(value) {
  const text = String(value || "").trim();
  if (!text) return [];

  const paragraphBlocks = text
    .split(/\n{2,}/)
    .map((item) => item.trim())
    .filter(Boolean);

  if (paragraphBlocks.length > 1) {
    return paragraphBlocks;
  }

  const sentences = text
    .replace(/\n+/g, " ")
    .split(/(?<=[。！？；])/)
    .map((item) => item.trim())
    .filter(Boolean);

  if (sentences.length <= 1) {
    return [text];
  }

  const cueWords = [
    "首先",
    "第一",
    "其次",
    "然后",
    "接下来",
    "接着",
    "同时",
    "另外",
    "此外",
    "再者",
    "需要注意的是",
    "最后",
    "综上",
    "总体来说",
  ];

  const result = [];
  let current = "";

  for (const sentence of sentences) {
    const shouldBreak =
      current &&
      (cueWords.some((word) => sentence.startsWith(word)) || current.length >= 72);

    if (shouldBreak) {
      result.push(current.trim());
      current = sentence;
      continue;
    }

    current = current ? `${current} ${sentence}` : sentence;
  }

  if (current) {
    result.push(current.trim());
  }

  return result.filter(Boolean);
}
</script>

<style lang="scss">
@mixin compact-markdown($paragraph-gap, $list-gap) {
  .markstream-vue,
  .markdown-renderer {
    display: block;
    min-height: 0 !important;
    font-size: inherit;
    line-height: inherit;
    content-visibility: visible !important;
    contain: content !important;
    contain-intrinsic-size: 0 0 !important;
  }

  .node-slot,
  .node-content {
    width: 100%;
    min-height: 0 !important;
  }

  .node-spacer,
  .node-space,
  .node-placeholder {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    display: none !important;
    overflow: hidden !important;
  }

  .paragraph-node {
    margin: 0 0 $paragraph-gap !important;
  }

  .paragraph-node:first-child,
  .heading-node:first-child,
  .blockquote:first-child,
  .list-node:first-child {
    margin-top: 0 !important;
  }

  .paragraph-node:last-child,
  .heading-node:last-child,
  .blockquote:last-child,
  .list-node:last-child,
  .hr-node:last-child {
    margin-bottom: 0 !important;
  }

  .list-node {
    margin: 0 0 $list-gap !important;
    padding-left: 18px !important;
  }

  .list-item {
    margin: 0 !important;
  }

  .heading-node {
    margin: 8px 0 4px !important;
  }

  .heading-1,
  .heading-2,
  .heading-3,
  .heading-4,
  .heading-5,
  .heading-6 {
    margin-top: 8px !important;
    margin-bottom: 4px !important;
  }

  .blockquote {
    margin: 6px 0 !important;
    padding-left: 10px;
  }

  .hr-node {
    margin: 8px 0 !important;
  }

  .table-node-wrapper {
    margin: 6px 0 !important;
  }

  .table-node {
    margin: 0 !important;
    border-collapse: collapse !important;
    border: 1px solid var(--el-border-color) !important;
    border-radius: 10px;
    overflow: hidden;
  }

  .table-node th,
  .table-node td {
    padding: 8px 12px !important;
    line-height: 1.6 !important;
    vertical-align: top;
    border: 1px solid var(--el-border-color-light) !important;
  }

  .table-node th {
    background: var(--el-fill-color-light);
    font-weight: 600;
  }

  p,
  ul,
  ol,
  li {
    margin-top: 0;
    margin-bottom: 0;
  }
}

.ai-message-container {
  width: 100%;

  .ai-message-content {
    font-size: 14px;
    line-height: 1.8;
    color: var(--el-text-color-primary);
    overflow-wrap: break-word;
    word-break: break-word;
    @include compact-markdown(6px, 5px);
  }

  .reasoning-section + .ai-message-content {
    margin-top: 10px;
  }

  .ai-message-actions {
    margin-top: 14px;

    .action-card {
      display: flex;
      align-items: center;
      justify-content: space-between;
      width: min(100%, 42vw);
      max-width: 560px;
      gap: 12px;
      padding: 10px 12px;
      background: var(--chat-surface-strong, #ffffff);
      border: 1px solid var(--chat-header-border, rgba(148, 163, 184, 0.2));
      border-radius: 14px;
      box-sizing: border-box;
      box-shadow: var(--chat-shadow-soft, 0 1px 0 rgba(15, 23, 42, 0.03));
    }

    .action-title {
      font-size: 12px;
      color: var(--chat-desc-color, var(--el-text-color-regular));
    }

    .action-buttons {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;

      :deep(.el-button) {
        min-height: 30px;
        padding: 0 12px;
        border-radius: 999px;
        font-weight: 600;
      }

      :deep(.el-button--success.is-plain) {
        color: #3f8f49;
        background: rgba(236, 253, 240, 0.92);
        border-color: rgba(134, 239, 172, 0.95);
        box-shadow: 0 4px 12px rgba(34, 197, 94, 0.1);
      }

      :deep(.el-button--success.is-plain:hover),
      :deep(.el-button--success.is-plain:focus) {
        color: #2f7a3b;
        background: rgba(220, 252, 231, 0.98);
        border-color: rgba(74, 222, 128, 0.95);
      }
    }
  }

  @media (max-width: 960px) {
    .ai-message-actions {
      .action-card {
        width: 100%;
      }
    }
  }
}

  .reasoning-section {
    margin-bottom: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;

    .reasoning-header {
      display: flex;
      align-items: center;
      gap: 4px;
      cursor: pointer;
      color: var(--el-text-color-secondary);
      font-size: 14px;
      line-height: 1.3;
      font-weight: 500;
      user-select: none;
      margin-bottom: 0;

      .el-icon {
        font-size: 13px;
        transition: transform 0.2s ease;
        &.is-expanded {
          transform: rotate(90deg);
        }
      }
    }

    .reasoning-content {
      font-size: 13px;
      color: var(--el-text-color-regular);
      line-height: 1.6;
      padding: 0;
      background: transparent;
      border: none;
      border-radius: 0;
      overflow-wrap: break-word;
      word-break: break-word;
      @include compact-markdown(3px, 3px);

      .reasoning-steps {
        display: flex;
        flex-direction: column;
        gap: 10px;
      }

      .reasoning-step {
        display: grid;
        grid-template-columns: 14px minmax(0, 1fr);
        gap: 10px;
        align-items: flex-start;
      }

      .reasoning-step-marker {
        position: relative;
        display: flex;
        justify-content: center;
        min-height: 100%;

        &::before {
          content: "";
          position: absolute;
          top: 11px;
          bottom: -10px;
          width: 1.5px;
          background: color-mix(
            in srgb,
            var(--el-text-color-secondary) 24%,
            transparent
          );
        }
      }

      .reasoning-step:last-child .reasoning-step-marker::before {
        display: none;
      }

      .reasoning-step-dot {
        position: relative;
        z-index: 1;
        width: 6px;
        height: 6px;
        margin-top: 7px;
        border-radius: 50%;
        background: var(--el-text-color-secondary);
      }

      .reasoning-step-body {
        min-width: 0;
        line-height: 1.7;
        color: var(--el-text-color-regular);
        @include compact-markdown(4px, 4px);
      }
    }
  }

.typing-indicator {
  display: flex;
  align-items: center;
  padding: 8px 0;

  span {
    display: inline-block;
    width: 6px;
    height: 6px;
    background-color: var(--el-text-color-secondary);
    border-radius: 50%;
    animation: typing 1.4s infinite ease-in-out both;
    margin-right: 4px;

    &:nth-child(1) {
      animation-delay: -0.32s;
    }

    &:nth-child(2) {
      animation-delay: -0.16s;
    }
  }
}

@keyframes typing {
  0%,
  80%,
  100% {
    transform: scale(0);
  }
  40% {
    transform: scale(1);
  }
}
</style>

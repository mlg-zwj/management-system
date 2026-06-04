<template>
  <div class="ai-message-container">
    <div v-if="message.reasoningContent" class="reasoning-section">
      <div class="reasoning-header" @click="reasoningExpanded = !reasoningExpanded">
        <CaretRightOutlined :class="{ expanded: reasoningExpanded }" />
        <span>{{ message.content ? '已完成思考' : '思考中' }}</span>
      </div>
      <div v-if="reasoningExpanded" class="reasoning-content">
        <div v-if="reasoningSteps.length > 1" class="reasoning-steps">
          <div v-for="(step, index) in reasoningSteps" :key="`reason-${index}`" class="reasoning-step">
            <div class="reasoning-step-marker">
              <span class="reasoning-step-dot"></span>
            </div>
            <div class="reasoning-step-body" v-html="renderRichText(step)"></div>
          </div>
        </div>
        <div v-else v-html="renderRichText(message.reasoningContent)"></div>
      </div>
    </div>

    <div v-if="message.content" class="message-content" v-html="renderRichText(message.content)"></div>

    <InteractionCard
      v-for="(block, index) in blocks"
      :key="`${message.id || 'msg'}-block-${index}`"
      :payload="block"
      @trigger="(payload) => emit('interaction', payload)"
    />

    <InteractionCard
      v-if="message.interaction"
      :payload="message.interaction"
      @trigger="(payload) => emit('interaction', payload)"
    />

    <div v-if="uiActions.length" class="message-actions">
      <div
        v-for="action in uiActions"
        :key="action.id"
        class="action-card"
      >
        <div class="action-title">{{ action.title || '操作' }}</div>
        <div v-if="action.description" class="action-desc">{{ action.description }}</div>
        <div class="action-buttons">
          <a-button
            v-if="action.openPageLabel && action.routePath"
            size="small"
            type="primary"
            ghost
            @click="emit('action', { action, mode: 'page' })"
          >
            {{ action.openPageLabel }}
          </a-button>
          <a-button
            v-if="action.openDialogLabel"
            size="small"
            @click="emit('action', { action, mode: 'dialog' })"
          >
            {{ action.openDialogLabel }}
          </a-button>
          <a-button
            v-if="action.directSubmitLabel"
            size="small"
            danger
            @click="emit('action', { action, mode: 'direct-submit' })"
          >
            {{ action.directSubmitLabel }}
          </a-button>
          <a-button
            v-if="action.editDialogLabel"
            size="small"
            @click="emit('action', { action, mode: 'edit-submit' })"
          >
            {{ action.editDialogLabel }}
          </a-button>
        </div>
      </div>
    </div>

    <div v-if="loading && !message.content && !message.reasoningContent" class="typing-indicator">
      <span></span><span></span><span></span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { CaretRightOutlined } from '@ant-design/icons-vue'
import InteractionCard from './InteractionCard.vue'
import { renderRichText, splitReasoningSteps } from '../utils'

const props = defineProps({
  message: {
    type: Object,
    default: () => ({}),
  },
  loading: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['action', 'interaction'])

const reasoningExpanded = ref(true)

const reasoningSteps = computed(() => splitReasoningSteps(props.message?.reasoningContent))
const uiActions = computed(() => (Array.isArray(props.message?.uiActions) ? props.message.uiActions : []))
const blocks = computed(() => (Array.isArray(props.message?.blocks) ? props.message.blocks : []))

watch(
  () => [props.message?.reasoningContent, props.message?.content],
  ([reasoningContent, content]) => {
    if (!reasoningContent) return
    reasoningExpanded.value = !content
  },
  { immediate: true }
)
</script>

<style lang="scss" scoped>
.ai-message-container {
  width: 100%;
}

.message-content {
  font-size: 14px;
  line-height: 1.8;
  color: #0f172a;
  overflow-wrap: break-word;
  word-break: break-word;

  :deep(code) {
    background: rgba(15, 23, 42, 0.06);
    padding: 1px 6px;
    border-radius: 6px;
    font-size: 12px;
    color: #2563eb;
  }

  :deep(strong) {
    color: #111827;
  }
}

.reasoning-section {
  margin-bottom: 10px;
}

.reasoning-header {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #64748b;
  font-size: 13px;
  font-weight: 500;

  :deep(.expanded) {
    transform: rotate(90deg);
  }
}

.reasoning-content {
  margin-top: 8px;
  font-size: 13px;
  line-height: 1.7;
  color: #475569;
}

.reasoning-steps {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.reasoning-step {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr);
  gap: 10px;
}

.reasoning-step-marker {
  position: relative;
  display: flex;
  justify-content: center;

  &::before {
    content: '';
    position: absolute;
    top: 11px;
    bottom: -10px;
    width: 1.5px;
    background: color-mix(in srgb, var(--el-text-color-secondary) 24%, transparent);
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
  background: #94a3b8;
}

.reasoning-step-body {
  min-width: 0;
  line-height: 1.7;
}

.message-actions {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.action-card {
  padding: 12px 14px;
  border-radius: 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
}

.action-title {
  font-size: 13px;
  font-weight: 600;
  color: #0f172a;
}

.action-desc {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: #475569;
}

.action-buttons {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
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

    &:nth-child(1) { animation-delay: -0.32s; }
    &:nth-child(2) { animation-delay: -0.16s; }
  }
}

@keyframes typing {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}
</style>


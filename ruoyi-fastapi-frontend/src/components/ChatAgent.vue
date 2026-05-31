<template>
  <div class="chat-agent" :style="agentStyle">
    <!-- 悬浮按钮 -->
    <div
      class="chat-fab"
      :class="{ active: visible, dragging: dragActive }"
      @pointerdown.prevent="handlePointerDown"
    >
      <MessageOutlined v-if="!visible" style="font-size: 22px" />
      <CloseOutlined v-else style="font-size: 18px" />
    </div>

    <!-- 聊天窗口 -->
    <transition name="chat-slide">
      <div v-if="visible" class="chat-window" :style="chatWindowStyle">
        <div class="chat-header">
          <RobotOutlined style="margin-right: 6px" />
          <span>排产助手</span>
          <span class="chat-header-hint">AI Agent</span>
          <a class="chat-workspace-link" @click.stop="openWorkspace">工作台</a>
        </div>

        <div class="chat-body" ref="chatBody">
          <div v-for="(msg, idx) in messages" :key="idx"
            :class="['chat-msg', msg.role === 'user' ? 'msg-user' : 'msg-bot']">
            <div class="msg-bubble">
              <div v-if="msg.data" class="msg-data">
                <div v-for="(val, key) in msg.data" :key="key" class="data-row">
                  <span class="data-key">{{ key }}</span>
                  <span class="data-val">{{ val }}</span>
                </div>
              </div>
              <div class="msg-text" v-html="formatMsg(msg.text)"></div>
              <a v-if="msg.navigate" class="msg-nav-link" @click="doNavigate(msg.navigate)">
                👉 点击跳转
              </a>
            </div>
          </div>
          <div v-if="loading" class="chat-msg msg-bot">
            <div class="msg-bubble typing">
              <span class="dot"></span><span class="dot"></span><span class="dot"></span>
            </div>
          </div>
        </div>

        <div class="chat-footer">
          <a-input
            ref="inputRef"
            :value="input"
            @update:value="handleInputChange"
            placeholder="输入指令，如「查看今日概况」「打开甘特图」"
            @pressEnter="sendMessage"
            :disabled="loading"
            autocomplete="off"
            size="middle"
          >
            <template #suffix>
              <SendOutlined
                :style="{ color: input.trim() ? '#1677ff' : '#bfbfbf', cursor: 'pointer' }"
                @click="sendMessage"
              />
            </template>
          </a-input>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, nextTick, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { sendChatMessage } from '@/api/scheduling/ai'
import {
  MessageOutlined,
  CloseOutlined,
  SendOutlined,
  RobotOutlined,
} from '@ant-design/icons-vue'

const router = useRouter()
const visible = ref(false)
const input = ref('')
const loading = ref(false)
const chatBody = ref(null)
const inputRef = ref(null)
const ignoredEcho = ref({ value: '', until: 0 })
const dragActive = ref(false)
const floatingPosition = ref({ x: 0, y: 0 })
const viewport = ref({ width: 0, height: 0 })

const FAB_SIZE = 52
const FAB_MARGIN = 24
const CHAT_WINDOW_WIDTH = 380
const CHAT_WINDOW_HEIGHT = 520
const CHAT_WINDOW_GAP = 12
const POSITION_STORAGE_KEY = 'frepple-chat-agent-position'
const BLOCKED_PAGE_PREFIXES = ['/sales/', '/inventory/', '/purchasing/']

let pointerState = null

const messages = ref([
  {
    role: 'bot',
    text: '👋 你好！我是排产助手，可以帮你查数据、跳页面、看报表。\n输入「帮助」查看完整功能。',
  },
])

function toggleChat() {
  visible.value = !visible.value
}

function clampPosition(position) {
  if (typeof window === 'undefined') return position
  const maxX = Math.max(window.innerWidth - FAB_SIZE - 8, 8)
  const maxY = Math.max(window.innerHeight - FAB_SIZE - 8, 8)
  return {
    x: Math.min(Math.max(position.x, 8), maxX),
    y: Math.min(Math.max(position.y, 8), maxY),
  }
}

function getDefaultPosition() {
  if (typeof window === 'undefined') return { x: 0, y: 0 }
  return {
    x: window.innerWidth - FAB_SIZE - FAB_MARGIN,
    y: window.innerHeight - FAB_SIZE - FAB_MARGIN,
  }
}

function loadFloatingPosition() {
  if (typeof window === 'undefined') return
  const fallback = getDefaultPosition()
  try {
    const raw = window.localStorage.getItem(POSITION_STORAGE_KEY)
    if (!raw) {
      floatingPosition.value = fallback
      return
    }
    const parsed = JSON.parse(raw)
    if (!Number.isFinite(parsed?.x) || !Number.isFinite(parsed?.y)) {
      floatingPosition.value = fallback
      return
    }
    floatingPosition.value = clampPosition({ x: parsed.x, y: parsed.y })
  } catch {
    floatingPosition.value = fallback
  }
}

function persistFloatingPosition() {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(POSITION_STORAGE_KEY, JSON.stringify(floatingPosition.value))
  } catch {
  }
}

function updateViewport() {
  if (typeof window === 'undefined') return
  viewport.value = {
    width: window.innerWidth,
    height: window.innerHeight,
  }
  floatingPosition.value = clampPosition(floatingPosition.value.x || floatingPosition.value.y ? floatingPosition.value : getDefaultPosition())
}

function removePointerListeners() {
  if (typeof document === 'undefined') return
  document.removeEventListener('pointermove', handlePointerMove)
  document.removeEventListener('pointerup', handlePointerUp)
  document.removeEventListener('pointercancel', handlePointerUp)
  document.body.style.userSelect = ''
}

function handlePointerDown(event) {
  if (event.button !== undefined && event.button !== 0) return
  pointerState = {
    startX: event.clientX,
    startY: event.clientY,
    originX: floatingPosition.value.x,
    originY: floatingPosition.value.y,
    moved: false,
  }
  dragActive.value = false
  if (typeof document !== 'undefined') {
    document.addEventListener('pointermove', handlePointerMove)
    document.addEventListener('pointerup', handlePointerUp)
    document.addEventListener('pointercancel', handlePointerUp)
    document.body.style.userSelect = 'none'
  }
}

function handlePointerMove(event) {
  if (!pointerState) return
  const dx = event.clientX - pointerState.startX
  const dy = event.clientY - pointerState.startY
  if (!pointerState.moved && (Math.abs(dx) > 3 || Math.abs(dy) > 3)) {
    pointerState.moved = true
    dragActive.value = true
  }
  if (!pointerState.moved) return
  floatingPosition.value = clampPosition({
    x: pointerState.originX + dx,
    y: pointerState.originY + dy,
  })
}

function handlePointerUp() {
  const wasDragging = !!pointerState?.moved
  pointerState = null
  dragActive.value = false
  removePointerListeners()
  persistFloatingPosition()
  if (!wasDragging) {
    toggleChat()
  }
}

const agentStyle = computed(() => ({
  left: `${floatingPosition.value.x}px`,
  top: `${floatingPosition.value.y}px`,
}))

const chatWindowStyle = computed(() => {
  const openToRight =
    floatingPosition.value.x <= viewport.value.width - CHAT_WINDOW_WIDTH - FAB_MARGIN
  const openDown =
    floatingPosition.value.y <= CHAT_WINDOW_HEIGHT + FAB_SIZE + CHAT_WINDOW_GAP

  return {
    left: openToRight ? '0' : 'auto',
    right: openToRight ? 'auto' : '0',
    top: openDown ? `${FAB_SIZE + CHAT_WINDOW_GAP}px` : 'auto',
    bottom: openDown ? 'auto' : `${FAB_SIZE + CHAT_WINDOW_GAP}px`,
  }
})

function formatMsg(text) {
  if (!text) return ''
  return text.replace(/\n/g, '<br>')
}

function sanitizeNavigatePath(path) {
  const normalized = String(path || '').trim()
  if (!normalized) return ''
  const basePath = normalized.split(/[?#]/)[0] || normalized
  return BLOCKED_PAGE_PREFIXES.some(prefix => basePath.startsWith(prefix)) ? '' : normalized
}

function doNavigate(path) {
  const targetPath = sanitizeNavigatePath(path)
  if (!targetPath) return
  router.push(targetPath)
  visible.value = false
}

function openWorkspace() {
  visible.value = false
  router.push('/scheduling/ai/assistant')
}

async function scrollBottom() {
  await nextTick()
  if (chatBody.value) {
    chatBody.value.scrollTop = chatBody.value.scrollHeight
  }
}

function getNativeInput() {
  return (
    inputRef.value?.input ||
    inputRef.value?.$el?.querySelector?.('input') ||
    null
  )
}

function setInputValue(value) {
  input.value = value
  const nativeInput = getNativeInput()
  if (nativeInput && nativeInput.value !== value) nativeInput.value = value
}

function markIgnoredEcho(value) {
  ignoredEcho.value = {
    value,
    until: Date.now() + 500,
  }
}

function handleInputChange(value) {
  const guard = ignoredEcho.value
  if (guard.value && Date.now() < guard.until && value === guard.value) {
    setInputValue('')
    ignoredEcho.value = { value: '', until: 0 }
    return
  }

  ignoredEcho.value = { value: '', until: 0 }
  setInputValue(value)
}

async function clearInput(text) {
  markIgnoredEcho(text)
  setInputValue('')
  await nextTick()
  getNativeInput()?.focus()
}

async function sendMessage() {
  const text = input.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', text })
  loading.value = true
  await clearInput(text)
  await scrollBottom()

  try {
    const res = await sendChatMessage({
      message: text,
      history: messages.value
        .filter(m => m.role !== 'system')
        .slice(-10)
        .map(m => ({ role: m.role === 'bot' ? 'assistant' : m.role, content: m.text })),
    })
    const data = res.data

    const botMsg = { role: 'bot', text: data.message || '操作完成' }

    if (data.type === 'navigate' && data.path) {
      const targetPath = sanitizeNavigatePath(data.path)
      if (targetPath) {
        botMsg.navigate = targetPath
        router.push(targetPath)
      }
    }

    if (data.type === 'data' && data.data) {
      botMsg.data = data.data
    }

    messages.value.push(botMsg)
  } catch (e) {
    messages.value.push({
      role: 'bot',
      text: '❌ 请求失败，请检查后端服务是否正常运行。',
    })
  } finally {
    loading.value = false
    await scrollBottom()
  }
}

onMounted(() => {
  updateViewport()
  loadFloatingPosition()
  window.addEventListener('resize', updateViewport)
})

onUnmounted(() => {
  window.removeEventListener('resize', updateViewport)
  removePointerListeners()
})
</script>

<style lang="scss" scoped>
.chat-agent {
  position: fixed;
  z-index: 9999;
}

.chat-fab {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: linear-gradient(135deg, #1677ff, #4096ff);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(22, 119, 255, 0.4);
  transition: all 0.3s;
  touch-action: none;
  user-select: none;
  &:hover {
    transform: scale(1.08);
    box-shadow: 0 6px 20px rgba(22, 119, 255, 0.5);
  }
  &.active {
    background: #595959;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  }
  &.dragging {
    transform: scale(1.04);
    box-shadow: 0 10px 24px rgba(22, 119, 255, 0.35);
  }
}

.chat-window {
  position: absolute;
  width: 380px;
  height: 520px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-header {
  padding: 12px 16px;
  background: linear-gradient(135deg, #1677ff, #4096ff);
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}
.chat-header-hint {
  margin-left: auto;
  font-size: 11px;
  opacity: 0.7;
  font-weight: 400;
}

.chat-workspace-link {
  margin-left: 10px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.92);
  cursor: pointer;
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}

.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: #f7f8fa;
  &::-webkit-scrollbar { width: 4px; }
  &::-webkit-scrollbar-thumb { background: #d9d9d9; border-radius: 4px; }
}

.chat-msg {
  display: flex;
  &.msg-user { justify-content: flex-end; }
  &.msg-bot { justify-content: flex-start; }
}

.msg-bubble {
  max-width: 85%;
  padding: 8px 12px;
  border-radius: 12px;
  font-size: 13px;
  line-height: 1.6;
  word-break: break-word;

  .msg-user & {
    background: #1677ff;
    color: #fff;
    border-bottom-right-radius: 4px;
  }
  .msg-bot & {
    background: #fff;
    color: #262626;
    border-bottom-left-radius: 4px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  }
}

.msg-data {
  margin-bottom: 6px;
  .data-row {
    display: flex;
    justify-content: space-between;
    padding: 2px 0;
    border-bottom: 1px dashed #f0f0f0;
    &:last-child { border-bottom: none; }
  }
  .data-key { color: #8c8c8c; font-size: 12px; }
  .data-val { font-weight: 600; color: #1677ff; font-size: 13px; }
}

.msg-nav-link {
  display: inline-block;
  margin-top: 4px;
  color: #1677ff;
  font-size: 12px;
  cursor: pointer;
  &:hover { text-decoration: underline; }
}

.typing {
  display: flex;
  gap: 4px;
  padding: 10px 16px;
  .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #8c8c8c;
    animation: bounce 1.2s infinite;
    &:nth-child(2) { animation-delay: 0.2s; }
    &:nth-child(3) { animation-delay: 0.4s; }
  }
}

@keyframes bounce {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}

.chat-footer {
  padding: 10px 12px;
  border-top: 1px solid #f0f0f0;
  flex-shrink: 0;
  background: #fff;
}

.chat-slide-enter-active,
.chat-slide-leave-active {
  transition: all 0.3s ease;
}
.chat-slide-enter-from,
.chat-slide-leave-to {
  opacity: 0;
  transform: translateY(20px) scale(0.95);
}
</style>


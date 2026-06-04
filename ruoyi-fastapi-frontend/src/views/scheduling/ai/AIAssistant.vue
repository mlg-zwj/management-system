<template>
    <div class="ai-workspace">
        <aside
            :class="['workspace-sidebar', { collapsed: sidebarCollapsed }]"
            style="padding: 0"
        >
            <div class="sidebar-header">
                <div v-if="!sidebarCollapsed">
                    <div class="sidebar-title">AI 工作台</div>
                    <div class="sidebar-subtitle">结构化对话与业务联动</div>
                </div>
                <a-button
                    type="text"
                    size="small"
                    class="sidebar-toggle"
                    @click="sidebarCollapsed = !sidebarCollapsed"
                >
                    <template #icon>
                        <MenuFoldOutlined v-if="!sidebarCollapsed" />
                        <MenuUnfoldOutlined v-else />
                    </template>
                </a-button>
            </div>

            <div v-if="!sidebarCollapsed" class="sidebar-actions">
                <a-button
                    type="primary"
                    block
                    :disabled="loading"
                    @click="newSession"
                >
                    <template #icon><PlusOutlined /></template>
                    新建对话
                </a-button>
            </div>

            <div v-if="!sidebarCollapsed" class="session-list">
                <div
                    v-for="session in sessionList"
                    :key="session.id"
                    :class="[
                        'session-item',
                        { active: session.id === currentSessionId },
                    ]"
                    @click="switchSession(session.id)"
                >
                    <MessageOutlined class="session-icon" />
                    <div class="session-copy" style="line-height: normal">
                        <div class="session-title">
                            {{ session.title || "新对话" }}
                        </div>
                        <div class="session-time">
                            {{
                                formatTime(
                                    session.updated_at || session.created_at,
                                )
                            }}
                        </div>
                    </div>
                    <DeleteOutlined
                        class="session-delete"
                        :class="{ disabled: loading }"
                        @click.stop="deleteSession(session.id)"
                    />
                </div>
            </div>
        </aside>

        <main class="workspace-main">
            <div class="workspace-header">
                <div>
                    <div class="header-title">
                        {{ currentSessionMeta?.title || "新对话" }}
                    </div>
                    <div class="header-subtitle">
                        排产助手会根据当前页面上下文返回文本、卡片与页面动作
                    </div>
                </div>
                <div class="header-tags">
                    <a-tag color="blue">{{ currentModelLabel }}</a-tag>
                    <a-tag :color="llmOnline ? 'green' : 'red'">{{
                        llmOnline ? "模型在线" : "离线模式"
                    }}</a-tag>
                </div>
            </div>

            <div ref="chatHistoryRef" class="chat-history">
                <template v-if="currentMessages.length">
                    <div
                        v-for="(msg, idx) in currentMessages"
                        :key="msg.id || `msg-${idx}`"
                        :class="[
                            'message-row',
                            msg.role === 'user'
                                ? 'message-user'
                                : 'message-assistant',
                        ]"
                    >
                        <a-avatar
                            :size="36"
                            :class="
                                msg.role === 'user'
                                    ? 'avatar-user'
                                    : 'avatar-ai'
                            "
                        >
                            <template #icon>
                                <UserOutlined v-if="msg.role === 'user'" />
                                <RobotOutlined v-else />
                            </template>
                        </a-avatar>

                        <div class="message-main">
                            <div class="message-meta">
                                <span>{{
                                    msg.role === "user"
                                        ? currentUsername
                                        : "排产助手"
                                }}</span>
                                <span class="message-time">{{
                                    formatTime(msg.created_at)
                                }}</span>
                            </div>
                            <div
                                v-if="msg.role === 'user'"
                                class="user-message-card"
                            >
                                <div class="user-message-text">
                                    {{ msg.content }}
                                </div>
                            </div>
                            <AiMessage
                                v-else
                                :message="msg"
                                :loading="
                                    loading &&
                                    idx === currentMessages.length - 1 &&
                                    msg.role === 'assistant'
                                "
                                @action="handleMessageAction"
                                @interaction="handleMessageInteraction"
                            />
                        </div>
                    </div>
                </template>

                <div v-else class="welcome-state">
                    <div class="welcome-kicker">AI 工作台</div>
                    <h2>让 AI 不只是回答，而是引导你完成业务操作</h2>
                    <div class="welcome-desc">
                        支持查询、总结、跳转、确认、选择和表单提交等结构化交互。
                    </div>
                    <div class="prompt-grid">
                        <button
                            v-for="prompt in quickPrompts"
                            :key="prompt"
                            type="button"
                            class="prompt-chip"
                            @click="sendQuickPrompt(prompt)"
                        >
                            {{ prompt }}
                        </button>
                    </div>
                </div>
            </div>

            <div class="chat-input-area">
                <div class="input-wrapper">
                    <a-textarea
                        ref="inputRef"
                        :value="inputText"
                        :disabled="loading"
                        :auto-size="{ minRows: 1, maxRows: 6 }"
                        placeholder="请输入问题，例如：查看今天的生产概况、打开异常页、帮我总结当前异常。"
                        @update:value="inputText = $event"
                        @keydown.enter.exact="handleEnter"
                    />
                    <div class="input-actions">
                        <a-button
                            type="text"
                            size="small"
                            :disabled="loading"
                            @click="newSession"
                        >
                            <template #icon><PlusOutlined /></template>
                        </a-button>
                        <a-button
                            type="primary"
                            class="send-btn"
                            :disabled="!inputText.trim() || loading"
                            @click="sendMessage"
                        >
                            <template #icon><SendOutlined /></template>
                            发送
                        </a-button>
                    </div>
                </div>
            </div>
        </main>

        <a-drawer
            :open="Boolean(embedUrl)"
            :title="embedTitle || '详情面板'"
            placement="right"
            width="520"
            destroy-on-close
            @close="closeEmbed"
        >
            <template #extra>
                <div class="sidepanel-actions">
                    <a-button type="text" size="small" @click="refreshEmbed"
                        ><template #icon><ReloadOutlined /></template
                    ></a-button>
                    <a-button type="text" size="small" @click="openInNewTab"
                        ><template #icon><ExportOutlined /></template
                    ></a-button>
                    <a-button type="text" size="small" @click="closeEmbed"
                        ><template #icon><CloseOutlined /></template
                    ></a-button>
                </div>
            </template>
            <div class="drawer-body">
                <div class="drawer-toolbar">
                    <div class="sidepanel-title">
                        <AppstoreOutlined />
                        <span>{{ embedTitle }}</span>
                        <a-tag v-if="embedLoading" color="processing"
                            >加载中</a-tag
                        >
                    </div>
                </div>
                <iframe
                    ref="embedIframe"
                    :src="embedSrc"
                    class="sidepanel-iframe"
                    @load="embedLoading = false"
                ></iframe>
            </div>
        </a-drawer>
    </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from "vue";
import { message } from "ant-design-vue";
import dayjs from "dayjs";
import {
    createChatSession,
    deleteChatSession as deleteChatSessionRequest,
    fetchChatSession,
    fetchChatSessions,
    sendChatAction,
    sendChatMessage,
    streamChat,
} from "@/api/scheduling/ai";
import aiPageCatalog from "@/config/aiPageCatalog.json";
import {
    buildLoginUrl,
    buildVueRoutePath,
    getCurrentUsername,
    getVueBasePath,
} from "@/utils/schedulingAppPaths";
import AiMessage from "@/views/scheduling/ai/chat/components/AiMessage.vue";
import {
    AppstoreOutlined,
    CloseOutlined,
    DeleteOutlined,
    ExportOutlined,
    MenuFoldOutlined,
    MenuUnfoldOutlined,
    MessageOutlined,
    PlusOutlined,
    ReloadOutlined,
    RobotOutlined,
    SendOutlined,
    UserOutlined,
} from "@ant-design/icons-vue";

const BLOCKED_PAGE_PREFIXES = ["/sales/", "/inventory/", "/purchasing/"];

const inputText = ref("");
const loading = ref(false);
const sidebarCollapsed = ref(false);
const llmOnline = ref(true);
const currentModelLabel = ref("Qwen3-30B-A3B-Instruct");
const sessionList = ref([]);
const currentSessionId = ref("");
const currentMessages = ref([]);
const chatHistoryRef = ref(null);
const inputRef = ref(null);
const embedIframe = ref(null);
const embedUrl = ref("");
const embedSrc = ref("");
const embedTitle = ref("");
const embedLoading = ref(false);

const currentUsername = computed(() => getCurrentUsername("管理员"));
const currentSessionMeta = computed(
    () =>
        sessionList.value.find((item) => item.id === currentSessionId.value) ||
        null,
);

const quickPrompts = [
    "查看今日生产概况",
    "帮我总结当前待处理异常",
    "打开异常管理页面",
    "查看最近的报工情况",
    "列出高风险设备",
    "给我一个排产问题排查思路",
];

function formatTime(value) {
    const date = dayjs(value);
    return date.isValid() ? date.format("MM-DD HH:mm") : "";
}

function isBrokenTitle(text) {
    const normalized = String(text || "").trim();
    if (!normalized) return true;
    if (/^\?+$/.test(normalized)) return true;
    if (/^[�?？\s]+$/.test(normalized)) return true;
    return false;
}

function normalizeRelatedPages(pages) {
    return (pages || [])
        .filter((page) => page && page.path)
        .map((page) => ({
            path: String(page.path || "").trim(),
            name:
                String(page.name || "").trim() ||
                String(page.path || "").trim(),
        }))
        .filter(
            (page) =>
                page.path &&
                !BLOCKED_PAGE_PREFIXES.some((prefix) =>
                    page.path.startsWith(prefix),
                ),
        );
}

function buildDefaultUiActions(message) {
    const actions = [];
    if (message.navigate) {
        actions.push({
            id: "navigate-primary",
            title: "主操作",
            description: "打开当前回复关联页面",
            routePath: message.navigate,
            openPageLabel: "打开当前页面",
            actionMode: "page",
        });
    }
    for (const [index, page] of (message.relatedPages || []).entries()) {
        actions.push({
            id: `related-${index}`,
            title: page.name || "相关页面",
            description: "打开相关页面继续处理",
            routePath: page.path,
            openPageLabel: `打开${page.name || "页面"}`,
            actionMode: "page",
        });
    }
    return actions;
}

function normalizeEmbedPath(rawPath) {
    let text = String(rawPath || "").trim();
    if (!text) return "";
    if (/^https?:\/\//i.test(text)) {
        try {
            const parsed = new URL(text, window.location.origin);
            text = parsed.pathname + parsed.search + parsed.hash;
        } catch {
            return "";
        }
    }
    const vueBase = getVueBasePath();
    if (text.startsWith(vueBase)) text = text.slice(vueBase.length) || "/";
    else if (text.startsWith("/vue")) text = text.slice("/vue".length) || "/";
    if (!text.startsWith("/")) {
        const matched = aiPageCatalog.find((page) =>
            [page.id, page.path, page.name, ...(page.aliases || [])].some(
                (candidate) =>
                    String(candidate || "")
                        .trim()
                        .toLowerCase() === text.toLowerCase(),
            ),
        );
        text = matched?.path || `/${text}`;
    }
    const queryIndex = text.search(/[?#]/);
    const suffix = queryIndex >= 0 ? text.slice(queryIndex) : "";
    let pathname = queryIndex >= 0 ? text.slice(0, queryIndex) : text;
    if (pathname.length > 1) pathname = pathname.replace(/\/+$/, "");
    if (BLOCKED_PAGE_PREFIXES.some((prefix) => pathname.startsWith(prefix)))
        return "";
    if (!suffix) return pathname;
    const params = new URLSearchParams(suffix.replace(/^[?#]/, ""));
    params.delete("_embed");
    params.delete("_t");
    const cleaned = params.toString();
    return cleaned ? `${pathname}?${cleaned}` : pathname;
}

function resolvePageTitle(path) {
    const normalizedPath = String(path || "");
    const basePath = normalizedPath.split(/[?#]/)[0] || normalizedPath;
    return (
        aiPageCatalog.find((item) => item.path === basePath)?.name ||
        basePath ||
        "页面"
    );
}

function buildEmbedSrc(path) {
    const url = new URL(buildVueRoutePath(path), window.location.origin);
    url.searchParams.set("_embed", "1");
    url.searchParams.set("_t", `${Date.now()}`);
    return url.toString();
}

function openEmbed(path) {
    const normalizedPath = normalizeEmbedPath(path);
    if (!normalizedPath) {
        message.error(`无法打开页面：${path || "未提供路径"}`);
        return;
    }
    embedUrl.value = normalizedPath;
    embedTitle.value = resolvePageTitle(normalizedPath);
    embedLoading.value = true;
    embedSrc.value = buildEmbedSrc(normalizedPath);
}

function closeEmbed() {
    embedUrl.value = "";
    embedSrc.value = "";
    embedTitle.value = "";
    embedLoading.value = false;
}

function refreshEmbed() {
    if (!embedUrl.value) return;
    embedLoading.value = true;
    embedSrc.value = buildEmbedSrc(embedUrl.value);
}

function openInNewTab() {
    if (!embedUrl.value) return;
    window.open(buildVueRoutePath(embedUrl.value), "_blank");
}

function getCurrentPageContext() {
    let rawPath = "";
    try {
        const location = embedIframe.value?.contentWindow?.location;
        if (location?.origin === window.location.origin) {
            rawPath = `${location.pathname || ""}${location.search || ""}${location.hash || ""}`;
        }
    } catch {}
    if (!rawPath && embedUrl.value) rawPath = embedUrl.value;
    const normalizedPath = normalizeEmbedPath(rawPath);
    return normalizedPath
        ? { path: normalizedPath, title: resolvePageTitle(normalizedPath) }
        : null;
}

function normalizeMessage(message) {
    const normalized = {
        id:
            message?.id ||
            `msg-${Date.now()}-${Math.random().toString(16).slice(2)}`,
        role: message?.role === "user" ? "user" : "assistant",
        type: message?.type || "text",
        content: message?.content || message?.message || "",
        reasoningContent:
            message?.reasoningContent || message?.reasoning_content || "",
        navigate:
            normalizeEmbedPath(message?.navigate || message?.path) || null,
        relatedPages: normalizeRelatedPages(
            message?.relatedPages || message?.related_pages || [],
        ),
        blocks: Array.isArray(message?.blocks) ? message.blocks : [],
        uiActions: Array.isArray(message?.uiActions || message?.ui_actions)
            ? message?.uiActions || message?.ui_actions
            : [],
        interaction: message?.interaction || null,
        status: message?.status || null,
        metadata: message?.metadata || null,
        created_at: message?.created_at || new Date().toISOString(),
    };
    if (!normalized.uiActions.length)
        normalized.uiActions = buildDefaultUiActions(normalized);
    return normalized;
}

function normalizeSessionMeta(session) {
    return {
        id: session?.id || "",
        title: isBrokenTitle(session?.title) ? "新对话" : session?.title,
        created_at: session?.created_at || null,
        updated_at: session?.updated_at || null,
    };
}

function replaceSessionMeta(meta) {
    if (!meta?.id) return;
    const normalized = normalizeSessionMeta(meta);
    const index = sessionList.value.findIndex(
        (item) => item.id === normalized.id,
    );
    if (index >= 0) sessionList.value[index] = normalized;
    else sessionList.value.unshift(normalized);
}

function getNativeTextarea() {
    return (
        inputRef.value?.resizableTextArea?.textArea ||
        inputRef.value?.$el?.querySelector?.("textarea") ||
        null
    );
}

function setInputValue(value) {
    inputText.value = value;
    const textarea = getNativeTextarea();
    if (textarea && textarea.value !== value) {
        textarea.value = value;
    }
}

async function scrollBottom() {
    await nextTick();
    if (chatHistoryRef.value)
        chatHistoryRef.value.scrollTop = chatHistoryRef.value.scrollHeight;
}

async function fetchSessionList(preferredId = currentSessionId.value) {
    const { data } = await fetchChatSessions();
    sessionList.value = (data.rows || []).map(normalizeSessionMeta);
    if (!sessionList.value.length) {
        currentSessionId.value = "";
        return null;
    }
    const matched =
        preferredId &&
        sessionList.value.find((item) => item.id === preferredId);
    currentSessionId.value = matched ? matched.id : sessionList.value[0].id;
    return currentSessionId.value;
}

async function loadSessionDetail(sessionId) {
    if (!sessionId) return;
    const { data } = await fetchChatSession(sessionId);
    replaceSessionMeta(data);
    currentSessionId.value = data.id;
    currentMessages.value = (data.messages || []).map(normalizeMessage);
    await scrollBottom();
}

async function initializeSessions() {
    const sessionId = await fetchSessionList();
    if (sessionId) {
        await loadSessionDetail(sessionId);
    } else {
        await newSession();
    }
}

async function ensureSession() {
    if (currentSessionId.value) return currentSessionId.value;
    return newSession();
}

async function newSession() {
    if (loading.value) return currentSessionId.value || null;
    const { data } = await createChatSession({ title: "" });
    replaceSessionMeta(data);
    currentSessionId.value = data.id;
    currentMessages.value = [];
    return data.id;
}

async function switchSession(sessionId) {
    if (!sessionId || loading.value || sessionId === currentSessionId.value)
        return;
    await loadSessionDetail(sessionId);
}

async function deleteSession(sessionId) {
    if (!sessionId || loading.value) return;
    await deleteChatSessionRequest(sessionId);
    sessionList.value = sessionList.value.filter(
        (item) => item.id !== sessionId,
    );
    if (sessionId !== currentSessionId.value) return;
    currentMessages.value = [];
    if (sessionList.value.length)
        await loadSessionDetail(sessionList.value[0].id);
    else {
        currentSessionId.value = "";
        await newSession();
    }
}

async function sendQuickPrompt(prompt) {
    setInputValue(prompt);
    await sendMessage();
}

function resolveQuickFollowupAction(text) {
    const normalized = String(text || "").trim();
    if (
        !["查看", "看下", "看看", "打开", "进入", "跳转", "前往"].includes(
            normalized,
        )
    ) {
        return null;
    }

    const lastAssistantMessage = [...currentMessages.value]
        .reverse()
        .find((msg) => msg.role === "assistant");
    if (!lastAssistantMessage) return null;

    const pageActions = (lastAssistantMessage.uiActions || []).filter(
        (action) => action && action.routePath && action.actionMode === "page",
    );
    if (pageActions.length === 1) {
        return { action: pageActions[0], mode: "page" };
    }

    if (!pageActions.length && lastAssistantMessage.navigate) {
        return {
            action: {
                routePath: lastAssistantMessage.navigate,
                openPageLabel: "打开当前页面",
            },
            mode: "page",
        };
    }
    return null;
}

async function handleEnter(event) {
    if (event.shiftKey) return;
    event.preventDefault();
    await sendMessage();
}

async function sendMessage() {
    const text = inputText.value.trim();
    if (!text || loading.value) return;

    const quickAction = resolveQuickFollowupAction(text);
    if (quickAction) {
        setInputValue("");
        await handleMessageAction(quickAction);
        return;
    }

    const sessionId = await ensureSession();
    if (!sessionId) return;

    currentMessages.value.push(
        normalizeMessage({ role: "user", content: text }),
    );
    if (!currentSessionMeta.value?.title) {
        replaceSessionMeta({
            id: sessionId,
            title: text.slice(0, 20) || "新对话",
        });
    }
    setInputValue("");
    loading.value = true;

    const assistantMessage = normalizeMessage({
        role: "assistant",
        content: "",
        reasoningContent: "",
    });
    currentMessages.value.push(assistantMessage);
    await scrollBottom();

    const history = currentMessages.value
        .slice(0, -2)
        .map((msg) => ({ role: msg.role, content: msg.content }));
    try {
        const response = await streamChat({
            session_id: sessionId,
            message: text,
            history,
            page_context: getCurrentPageContext(),
        });

        if (response.status === 401) {
            window.location.href = buildLoginUrl();
            return;
        }
        if (!response.ok || !response.body)
            throw new Error(`HTTP ${response.status}`);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop() || "";
            for (const line of lines) {
                if (!line.startsWith("data: ")) continue;
                const raw = line.slice(6).trim();
                if (!raw || raw === "[DONE]") continue;
                const chunk = JSON.parse(raw);
                if (chunk.type === "thinking") {
                    assistantMessage.reasoningContent = `${assistantMessage.reasoningContent || ""}${chunk.delta || ""}`;
                    continue;
                }
                if (chunk.delta)
                    assistantMessage.content = `${assistantMessage.content || ""}${chunk.delta}`;
                if (chunk.full_message && chunk.done)
                    assistantMessage.content = chunk.full_message;
                if (chunk.path)
                    assistantMessage.navigate =
                        normalizeEmbedPath(chunk.path) || null;
                if (chunk.related_pages)
                    assistantMessage.relatedPages = normalizeRelatedPages(
                        chunk.related_pages,
                    );
                if (chunk.reasoning_content)
                    assistantMessage.reasoningContent = chunk.reasoning_content;
                if (chunk.blocks)
                    assistantMessage.blocks = Array.isArray(chunk.blocks)
                        ? chunk.blocks
                        : [];
                if (chunk.ui_actions)
                    assistantMessage.uiActions = Array.isArray(chunk.ui_actions)
                        ? chunk.ui_actions
                        : [];
                if (chunk.interaction)
                    assistantMessage.interaction = chunk.interaction;
            }
            await scrollBottom();
        }
        currentMessages.value = [...currentMessages.value];
        if (assistantMessage.navigate) openEmbed(assistantMessage.navigate);
        llmOnline.value = true;
    } catch (error) {
        currentMessages.value.pop();
        await fallbackChat(text, history, sessionId);
    } finally {
        loading.value = false;
        await fetchSessionList(sessionId);
        await scrollBottom();
    }
}

async function fallbackChat(text, history, sessionId) {
    try {
        const { data } = await sendChatMessage({
            session_id: sessionId,
            message: text,
            history,
            page_context: getCurrentPageContext(),
        });
        const normalized = normalizeMessage(data);
        currentMessages.value.push(normalized);
        if (normalized.navigate) openEmbed(normalized.navigate);
        llmOnline.value = !String(normalized.content || "").includes(
            "离线模式",
        );
    } catch {
        currentMessages.value.push(
            normalizeMessage({
                role: "assistant",
                content: "请求失败，请检查后端服务是否正常运行。",
            }),
        );
        llmOnline.value = false;
    }
}

async function submitChatAction(payload) {
    const sessionId = await ensureSession();
    if (!sessionId || loading.value) return;
    loading.value = true;
    try {
        const { data } = await sendChatAction({
            session_id: sessionId,
            history: currentMessages.value.map((msg) => ({
                role: msg.role,
                content: msg.content,
            })),
            page_context: getCurrentPageContext(),
            ...payload,
        });
        if (data.action_user_message) {
            currentMessages.value.push(
                normalizeMessage({
                    role: "user",
                    content: data.action_user_message,
                }),
            );
        }
        const assistantMessage = normalizeMessage(data);
        currentMessages.value.push(assistantMessage);
        if (assistantMessage.navigate) openEmbed(assistantMessage.navigate);
        if (data.session) replaceSessionMeta(data.session);
    } catch (error) {
        message.error(
            `执行操作失败：${error.response?.data?.error || error.message}`,
        );
    } finally {
        loading.value = false;
        await scrollBottom();
    }
}

async function handleMessageAction({ action, mode }) {
    if (mode === "page" && action?.routePath) {
        openEmbed(action.routePath);
        return;
    }
    await submitChatAction({ option: action, action_mode: mode });
}

async function handleMessageInteraction(payload) {
    await submitChatAction({
        interaction: payload?.payload,
        option: payload?.option,
        values: payload?.values,
        value: payload?.value,
        action_mode: payload?.actionMode,
    });
}

async function probeLlmStatus() {
    try {
        const { data } = await sendChatMessage(
            { message: "你好", history: [] },
            { timeout: 10000 },
        );
        llmOnline.value = !String(data?.message || "").includes("离线模式");
    } catch {
        llmOnline.value = false;
    }
}

onMounted(async () => {
    await Promise.allSettled([initializeSessions(), probeLlmStatus()]);
});
</script>

<style lang="scss" scoped>
.ai-workspace {
    display: flex;
    min-height: calc(100vh - 198px);
    border-radius: 18px;
    overflow: hidden;
    background: #ffffff;
    box-shadow: 0 18px 40px rgba(15, 23, 42, 0.08);
    border: 1px solid #e5e7eb;
}
.workspace-sidebar {
    width: 250px;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    background: linear-gradient(180deg, #f8fafc 0%, #eef4ff 100%);
    border-right: 1px solid #e5e7eb;
    transition: width 0.25s ease;
}
.workspace-sidebar.collapsed {
    width: 56px;
}
.sidebar-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    min-height: 68px;
    padding: 14px 14px 12px;
    border-bottom: 1px solid #e5e7eb;
}
.sidebar-title {
    font-size: 15px;
    font-weight: 700;
    color: #111827;
}
.sidebar-subtitle {
    margin-top: 4px;
    font-size: 12px;
    color: #64748b;
}
.sidebar-toggle {
    color: #64748b;
}
.sidebar-actions {
    padding: 12px 14px;
}
.session-list {
    flex: 1;
    overflow-y: auto;
    padding: 8px 10px 12px;
}
.session-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 14px;
    color: #334155;
    cursor: pointer;
    transition:
        background-color 0.2s ease,
        color 0.2s ease;
}
.session-item:hover {
    background: #eaf2ff;
    color: #0f172a;
}
.session-item.active {
    background: linear-gradient(135deg, #dbeafe 0%, #c7d2fe 100%);
    color: #0f172a;
}
.session-copy {
    min-width: 0;
    flex: 1;
}
.session-title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 13px;
    font-weight: 600;
}
.session-time {
    margin-top: 2px;
    font-size: 11px;
    color: #64748b;
}
.session-delete {
    opacity: 0;
    color: #64748b;
    transition: opacity 0.2s ease;
}
.session-item:hover .session-delete {
    opacity: 1;
}
.workspace-main {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
}
.workspace-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    padding: 20px 24px 16px;
    border-bottom: 1px solid #e5e7eb;
}
.header-title {
    font-size: 24px;
    font-weight: 700;
    color: #111827;
}
.header-subtitle {
    margin-top: 6px;
    font-size: 13px;
    color: #64748b;
}
.header-tags {
    display: flex;
    gap: 8px;
}
.chat-history {
    flex: 1;
    overflow-y: auto;
    padding: 22px 24px 12px;
}
.welcome-state {
    min-height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 24px;
    padding: 40px 16px 84px;
    text-align: center;
}
.welcome-kicker {
    font-size: 14px;
    color: #64748b;
}
.welcome-state h2 {
    margin: 0;
    font-size: clamp(30px, 4vw, 48px);
    line-height: 1.18;
    font-weight: 700;
    color: #111827;
}
.welcome-desc {
    font-size: 15px;
    color: #475569;
}
.prompt-grid {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 12px;
    max-width: 860px;
}
.prompt-chip {
    border: 1px solid #dbe4f0;
    background: #ffffff;
    color: #334155;
    border-radius: 18px;
    padding: 12px 18px;
    font-size: 14px;
    cursor: pointer;
    transition:
        transform 0.2s ease,
        background-color 0.2s ease,
        border-color 0.2s ease;
}
.prompt-chip:hover {
    transform: translateY(-1px);
    background: #eff6ff;
    border-color: #93c5fd;
    color: #1d4ed8;
}
.message-row {
    display: flex;
    width: min(100%, 1400px);
    margin: 0 auto 24px;
    gap: 12px;
}
.message-user {
    flex-direction: row-reverse;
    padding-left: clamp(20px, 3vw, 42px);
}
.message-assistant {
    padding-right: clamp(20px, 3vw, 42px);
}
.avatar-user {
    background: #1677ff;
}
.avatar-ai {
    background: linear-gradient(135deg, #5f88ff 0%, #7ab0ff 100%);
    box-shadow: 0 10px 20px rgba(95, 136, 255, 0.2);
}
.message-main {
    flex: 1;
    min-width: 0;
    max-width: calc(100% - 52px);
    display: flex;
    flex-direction: column;
}
.message-user .message-main {
    align-items: flex-end;
}
.message-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 4px;
    font-size: 12px;
    color: #64748b;
}
.message-user .message-meta {
    flex-direction: row-reverse;
}
.message-time {
    font-size: 11px;
    opacity: 0.8;
}
.user-message-card {
    width: fit-content;
    max-width: min(100%, 860px);
}
.user-message-text {
    padding: 12px 16px;
    border-radius: 16px;
    background: linear-gradient(135deg, #1677ff 0%, #3b82f6 100%);
    color: #ffffff;
    font-size: 14px;
    line-height: 1.7;
    white-space: pre-wrap;
    word-break: break-word;
    box-shadow: 0 10px 20px rgba(59, 130, 246, 0.18);
}
.chat-input-area {
    padding: 8px 20px 18px;
    background: #f8fafc;
    border-top: 1px solid #e5e7eb;
}
.input-wrapper {
    max-width: 860px;
    margin: 0 auto;
    border: 1px solid #cbd5e1;
    border-radius: 26px;
    padding: 14px 18px 12px;
    background: #ffffff;
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
}
.input-wrapper :deep(.ant-input) {
    border: none;
    box-shadow: none;
    padding: 0;
    resize: none;
    max-height: 200px;
    min-height: 32px;
    font-size: 16px;
    line-height: 1.7;
}
.input-actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 12px;
}
.send-btn {
    min-width: 88px;
    height: 34px;
    border-radius: 999px;
}
.drawer-body {
    display: flex;
    flex-direction: column;
    gap: 10px;
    height: calc(100vh - 140px);
}
.drawer-toolbar {
    flex-shrink: 0;
}
.sidepanel-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    font-weight: 600;
    color: #1f2937;
}
.sidepanel-actions {
    display: flex;
    gap: 4px;
}
.sidepanel-iframe {
    flex: 1;
    width: 100%;
    min-height: 420px;
    border: 1px solid #eef2f7;
    border-radius: 14px;
    background: #fff;
}
@media (max-width: 960px) {
    .ai-workspace {
        flex-direction: column;
    }
    .workspace-sidebar,
    .workspace-sidebar.collapsed {
        width: 100%;
    }
}
</style>

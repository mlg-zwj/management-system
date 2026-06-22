"use client";

/**
 * 客户端使用的小型本地化字典，覆盖 UI 文案和生成事件。
 */

import type { LocalSettings } from "@/lib/localSettings";

type TermKey = "session" | "token" | "file" | "status" | "event";

const terms: Record<TermKey, { cn: string; en: string }> = {
  session: { cn: "会话", en: "Session" },
  token: { cn: "令牌", en: "Token" },
  file: { cn: "文件", en: "File" },
  status: { cn: "状态", en: "Status" },
  event: { cn: "事件", en: "Event" },
};

const uiText: Record<string, string> = {
  新对话: "New chat",
  待办事项: "To-dos",
  订单中心: "Order center",
  "打开中...": "Opening...",
  对话: "Chats",
  今天: "Today",
  昨天: "Yesterday",
  近七天: "Last 7 days",
  更早: "Older",
  最近: "Recent",
  暂无历史会话: "No chat history",
  置顶: "Pin",
  取消置顶: "Unpin",
  删除: "Delete",
  取消: "Cancel",
  "确认删除会话？": "Delete this chat?",
  "确认删除会话？会清理本机会话和未归档文件，已归档结果会保留。": "Delete this chat? Local chat data and unarchived files will be cleaned up. Archived results will be kept.",
  "确认删除会话？会清理本机会话和本地文件。": "Delete this chat? Local chat data and local files will be cleaned up.",
  "删除会话失败，请稍后重试。": "Failed to delete the chat. Please try again later.",
  "无法连接后端服务，请确认服务已启动后重试。": "Cannot reach the backend service. Make sure it is running and try again.",
  "清理中...": "Cleaning...",
  会话操作: "Chat actions",
  设置: "Settings",
  设置页面: "Settings",
  退出登录: "Sign out",
  "Agent 为你服务": "Agent",
  "放入文件，我来完成你的任务。": "Drop files in and I will complete the task.",
  "问问 Agent": "Ask Agent",
  "开始预处理": "Start preprocessing",
  "闲聊问答": "Ask a question",
  点击快速填入: "Click to fill",
  "AI小智可能会犯错，请核实重要信息。": "AI Xiaozhi can make mistakes. Verify important information.",
  发送: "Send",
  上传文件: "Upload file",
  任务状态: "Task status",
  会话: "Session",
  事件: "Events",
  文件: "Files",
  最近事件: "Latest event",
  暂无事件: "No events",
  "运行 ID": "Run ID",
  输入文件: "Inputs",
  进度: "Progress",
  等待: "Waiting",
  已选择: "Selected",
  已连接: "Connected",
  连接中: "Connecting",
  已断开: "Disconnected",
  多功能界面: "Multifunction",
  会话空间: "Session Space",
  刷新: "Refresh",
  会话文件: "Session Files",
  "正在读取会话文件...": "Loading session files...",
  "当前会话空间暂无文件。": "No files in this session space.",
  "先进入或创建一个会话，再查看该 session 空间下的文件。": "Enter or create a session before viewing files.",
};

const eventText: Record<string, string> = {
  "message.user.created": "用户消息",
  "message.assistant.created": "助手消息",
  "file.uploaded": "文件已上传",
};

export function isEnglish(settings: LocalSettings) {
  return settings.language === "en-US";
}

export function term(settings: LocalSettings, key: TermKey) {
  const value = terms[key];
  if (settings.terminology === "en") {
    return value.en;
  }
  if (settings.terminology === "bilingual") {
    return `${value.cn} ${value.en}`;
  }
  return isEnglish(settings) ? value.en : value.cn;
}

export function t(settings: LocalSettings, text: string) {
  if (!isEnglish(settings)) {
    return text;
  }
  return uiText[text] ?? text;
}

export function localizeEventType(settings: LocalSettings, eventType: string) {
  const shouldLocalize =
    settings.logLocalization &&
    (settings.languageScope === "ui_logs" || settings.languageScope === "all");
  if (!shouldLocalize) {
    return eventType;
  }

  if (isEnglish(settings)) {
    return eventType;
  }
  return eventText[eventType] ?? eventType;
}

export function localizeGeneratedMessage(settings: LocalSettings, cn: string, en: string) {
  if (settings.languageScope !== "all") {
    return cn;
  }
  return isEnglish(settings) ? en : cn;
}

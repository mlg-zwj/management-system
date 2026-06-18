"use client";

/**
 * 将本地设置转换为会话命名和保留策略的纯函数。
 */

import { readLocalSettings, type LocalSettings } from "@/lib/localSettings";

export type SessionTitleInput = {
  backendTitle?: string | null;
  fallbackTitle?: string | null;
  userInput?: string | null;
};

export function parsePositiveInteger(value: string, fallback: number) {
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export function createSessionTitle(input: SessionTitleInput, settings: LocalSettings) {
  if (settings.sessionTitleMode === "fixed") {
    return "新对话";
  }

  if (settings.sessionTitleMode === "backend" && input.backendTitle) {
    return input.backendTitle;
  }

  const source = input.userInput || input.backendTitle || input.fallbackTitle || "新对话";
  const normalized = source.replace(/\s+/g, " ").trim();
  return normalized.length > 28 ? `${normalized.slice(0, 28)}...` : normalized;
}

export function getRetentionDays(settings: LocalSettings) {
  const retention = Number.parseInt(settings.sessionRetentionDays, 10);
  return Number.isFinite(retention) && retention > 0 ? retention : 0;
}

export function isSessionWithinRetention(updatedAt: string, settings: LocalSettings) {
  const retentionDays = getRetentionDays(settings);
  if (retentionDays === 0) {
    return true;
  }

  const updatedTime = new Date(updatedAt).getTime();
  if (Number.isNaN(updatedTime)) {
    return true;
  }

  return Date.now() - updatedTime <= retentionDays * 86400000;
}

export function shouldPersistSessionSnapshot() {
  const settings = readLocalSettings();
  return {
    persistCurrent: settings.restoreSession || settings.defaultTarget === "last",
    persistHistory: settings.autoSaveSession,
  };
}

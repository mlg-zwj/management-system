"use client";

/**
 * 本地界面偏好设置的类型、默认值和本地存储持久化工具。
 */

export type DefaultTarget = "new" | "last";

export type LocalSettings = {
  accentColor: string;
  autoSaveSession: boolean;
  confirmBeforeClear: boolean;
  dateTimeFormat: string;
  defaultTarget: DefaultTarget;
  density: string;
  fontScale: string;
  language: string;
  languageScope: string;
  logLocalization: boolean;
  recentLimit: string;
  reduceMotion: boolean;
  restoreSession: boolean;
  sessionGroupMode: string;
  sessionRetentionDays: string;
  sessionTitleMode: string;
  terminology: string;
  theme: string;
};

export const LOCAL_SETTINGS_KEY = "platform1-local-settings";
export const LOCAL_SETTINGS_EVENT = "platform1-local-settings-change";

function safeLocalStorage() {
  if (typeof window === "undefined") {
    return undefined;
  }
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}

function normalizeDefaultTarget(value: unknown): DefaultTarget {
  if (value === "last" || value === "session") {
    return "last";
  }
  return "new";
}

export const defaultLocalSettings: LocalSettings = {
  accentColor: "green",
  autoSaveSession: true,
  confirmBeforeClear: true,
  dateTimeFormat: "relative",
  defaultTarget: "new",
  density: "comfortable",
  fontScale: "100",
  language: "zh-CN",
  languageScope: "ui",
  logLocalization: true,
  recentLimit: "10",
  reduceMotion: false,
  restoreSession: true,
  sessionGroupMode: "time",
  sessionRetentionDays: "30",
  sessionTitleMode: "auto",
  terminology: "cn",
  theme: "system",
};

export function readLocalSettings(): LocalSettings {
  if (typeof window === "undefined") {
    return defaultLocalSettings;
  }

  let rawSettings = "";
  try {
    rawSettings = safeLocalStorage()?.getItem(LOCAL_SETTINGS_KEY) ?? "";
  } catch {
    return defaultLocalSettings;
  }
  if (!rawSettings) {
    return defaultLocalSettings;
  }

  try {
    const settings = { ...defaultLocalSettings, ...JSON.parse(rawSettings) } as LocalSettings;
    return { ...settings, defaultTarget: normalizeDefaultTarget(settings.defaultTarget) };
  } catch {
    return defaultLocalSettings;
  }
}

export function writeLocalSettings(settings: LocalSettings) {
  if (typeof window === "undefined") {
    return;
  }

  try {
    safeLocalStorage()?.setItem(LOCAL_SETTINGS_KEY, JSON.stringify(settings));
  } catch {
    // 本地存储不可用时仍应用当前运行时设置。
  }
  window.dispatchEvent(new CustomEvent<LocalSettings>(LOCAL_SETTINGS_EVENT, { detail: settings }));
}

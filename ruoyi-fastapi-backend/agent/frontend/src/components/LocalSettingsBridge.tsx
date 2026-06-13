"use client";

/**
 * 将持久化本地设置应用到文档级主题和密度标记。
 */

import { useEffect } from "react";
import { LOCAL_SETTINGS_EVENT, readLocalSettings, type LocalSettings } from "@/lib/localSettings";

function resolveTheme(settings: LocalSettings) {
  if (settings.theme === "system") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  return settings.theme === "dark" ? "dark" : "light";
}

function applySettings(settings: LocalSettings) {
  const root = document.documentElement;
  const fontScale = Number(settings.fontScale);
  root.lang = settings.language;
  root.dataset.theme = resolveTheme(settings);
  root.dataset.density = settings.density;
  root.dataset.accent = settings.accentColor;
  root.dataset.motion = settings.reduceMotion ? "reduced" : "standard";
  root.style.setProperty("--font-scale", `${Number.isFinite(fontScale) ? fontScale / 100 : 1}`);
}

export function LocalSettingsBridge() {
  useEffect(() => {
    function syncSettings() {
      applySettings(readLocalSettings());
    }

    const media = window.matchMedia("(prefers-color-scheme: dark)");
    syncSettings();
    window.addEventListener("storage", syncSettings);
    window.addEventListener(LOCAL_SETTINGS_EVENT, syncSettings);
    media.addEventListener("change", syncSettings);
    return () => {
      window.removeEventListener("storage", syncSettings);
      window.removeEventListener(LOCAL_SETTINGS_EVENT, syncSettings);
      media.removeEventListener("change", syncSettings);
    };
  }, []);

  return null;
}

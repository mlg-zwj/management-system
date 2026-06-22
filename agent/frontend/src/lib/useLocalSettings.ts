"use client";

/**
 * 暴露本地界面设置，并将变更持久化到本地存储的 React 钩子。
 */

import { useEffect, useState } from "react";
import {
  defaultLocalSettings,
  LOCAL_SETTINGS_EVENT,
  readLocalSettings,
  type LocalSettings,
} from "@/lib/localSettings";

export function useLocalSettings() {
  const [settings, setSettings] = useState<LocalSettings>(defaultLocalSettings);

  useEffect(() => {
    function syncSettings() {
      setSettings(readLocalSettings());
    }

    syncSettings();
    window.addEventListener("storage", syncSettings);
    window.addEventListener(LOCAL_SETTINGS_EVENT, syncSettings);
    return () => {
      window.removeEventListener("storage", syncSettings);
      window.removeEventListener(LOCAL_SETTINGS_EVENT, syncSettings);
    };
  }, []);

  return settings;
}

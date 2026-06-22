"use client";

/**
 * 独立认证页和公开页面使用的紧凑顶部导航。
 */

import { PanelRight } from "lucide-react";
import { usePathname } from "next/navigation";
import { t } from "@/lib/localization";
import { useLocalSettings } from "@/lib/useLocalSettings";
import { useWorkspaceStore } from "@/stores/workspace";

export function TopFrostedNav() {
  const pathname = usePathname();
  const settings = useLocalSettings();
  const multifunctionOpen = useWorkspaceStore((state) => state.multifunctionOpen);
  const toggleMultifunction = useWorkspaceStore((state) => state.toggleMultifunction);
  const showSessionTools = pathname.startsWith("/session/");

  if (!showSessionTools) {
    return null;
  }

  return (
    <header className="top-frosted-shell">
      <nav className="top-frosted-nav" aria-label="会话工具栏">
        <div className="top-gemini-actions">
          <button
            className="top-expand-tab"
            data-active={multifunctionOpen}
            onClick={toggleMultifunction}
            type="button"
            aria-label={multifunctionOpen ? t(settings, "收起控制面板") : t(settings, "展开控制面板")}
            title={multifunctionOpen ? t(settings, "收起控制面板") : t(settings, "展开控制面板")}
          >
            <PanelRight size={20} strokeWidth={2} />
          </button>
        </div>
      </nav>
    </header>
  );
}

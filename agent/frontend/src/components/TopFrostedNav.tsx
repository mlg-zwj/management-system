"use client";

/**
 * 独立认证页和公开页面使用的紧凑顶部导航。
 */

import { ListChecks, PanelRight } from "lucide-react";
import { usePathname } from "next/navigation";
import { t } from "@/lib/localization";
import { useLocalSettings } from "@/lib/useLocalSettings";
import { useWorkspaceStore } from "@/stores/workspace";

export function TopFrostedNav() {
  const pathname = usePathname();
  const settings = useLocalSettings();
  const multifunctionOpen = useWorkspaceStore((state) => state.multifunctionOpen);
  const suggestedActions = useWorkspaceStore((state) => state.suggestedActions);
  const suggestedActionHandler = useWorkspaceStore((state) => state.suggestedActionHandler);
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
          {multifunctionOpen ? (
            <section className="top-control-panel" aria-label="控制面板">
              <div className="top-control-panel-title">
                <ListChecks size={14} />
                <span>下一步建议</span>
              </div>
              {suggestedActions.length ? (
                <div className="top-control-suggestion-list">
                  {suggestedActions.map((action, index) => (
                    <button
                      className="top-control-suggestion-chip"
                      data-risk={action.riskLevel ?? "low"}
                      key={action.id ?? `${action.prompt ?? action.title ?? "suggestion"}:${index}`}
                      title={action.prompt ?? action.description ?? action.title ?? undefined}
                      type="button"
                      onClick={() => suggestedActionHandler?.(action)}
                    >
                      {action.title ?? action.label ?? action.prompt ?? "继续追问"}
                    </button>
                  ))}
                </div>
              ) : (
                <div className="top-control-empty">暂无可用建议</div>
              )}
            </section>
          ) : null}
        </div>
      </nav>
    </header>
  );
}

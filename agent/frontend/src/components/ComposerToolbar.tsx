"use client";

import { Fragment, useMemo } from "react";

import { ensureDefaultConversationToolbarToolsRegistered } from "@/modules/conversationToolbar/registerDefaultConversationToolbarTools";
import {
  conversationToolbarRegistry,
  resolveToolbarToolDisabled,
  type ConversationToolbarContext,
} from "@/modules/platform/conversation/toolbarRegistry";

ensureDefaultConversationToolbarToolsRegistered();

export function ComposerToolbar({
  capabilities,
  roleKey,
  roleLabel,
  surface,
  onPreparedMessage,
}: ConversationToolbarContext) {
  const context = useMemo<ConversationToolbarContext>(
    () => ({
      capabilities,
      roleKey,
      roleLabel,
      surface,
      onPreparedMessage,
    }),
    [capabilities, roleKey, roleLabel, surface, onPreparedMessage],
  );
  const tools = useMemo(() => conversationToolbarRegistry.list(context), [context]);

  if (tools.length === 0) {
    return null;
  }

  return (
    <div className="composer-toolbar" role="toolbar" aria-label="输入工具栏">
      {tools.map((tool) => {
        if (tool.render) {
          return <Fragment key={tool.id}>{tool.render(context)}</Fragment>;
        }
        const Icon = tool.icon;
        return (
          <button
            className="composer-toolbar-button"
            type="button"
            disabled={resolveToolbarToolDisabled(tool, context)}
            aria-label={tool.title ?? tool.label}
            title={tool.title ?? tool.label}
            key={tool.id}
            onClick={() => {
              void tool.onClick?.(context);
            }}
          >
            {Icon ? <Icon size={16} /> : null}
            <span>{tool.label}</span>
          </button>
        );
      })}
    </div>
  );
}

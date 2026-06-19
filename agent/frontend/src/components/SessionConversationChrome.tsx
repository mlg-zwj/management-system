"use client";

import type { ReactNode } from "react";

import type { ChatMessage } from "@/components/sessionConversationTypes";
import type { RoleWorkbenchView } from "@/lib/roleProfiles";

export function SessionRoleContextBar({
  action,
  show,
  showFeatureLabels,
  workbench,
}: {
  action?: ReactNode;
  show: boolean;
  showFeatureLabels: boolean;
  workbench: RoleWorkbenchView;
}) {
  if (!show) {
    return null;
  }
  return (
    <section className="role-session-context" data-layout={workbench.layout}>
      <div>
        <strong>{workbench.title}</strong>
        <span>{workbench.summary}</span>
      </div>
      {action ? (
        action
      ) : showFeatureLabels ? (
        <div className="role-workspace-features compact" data-layout={workbench.layout}>
          {workbench.featureLabels.map((label) => (
            <span key={label}>{label}</span>
          ))}
        </div>
      ) : null}
    </section>
  );
}

export function SessionTodoNotices({
  messages,
  show,
}: {
  messages: ChatMessage[];
  show: boolean;
}) {
  if (!show || messages.length === 0) {
    return null;
  }
  return (
    <div className="todo-notice-list">
      {messages.map((message) => (
        <div className="todo-notice" key={message.id}>
          <strong>{message.meta}</strong>
          <span>{message.content}</span>
        </div>
      ))}
    </div>
  );
}

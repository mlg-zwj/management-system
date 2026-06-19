import { createSession, type CreateSessionOptions, type SessionResponse } from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { getString } from "@/components/sessionConversationModel";

export type SessionConversationRoleContext = {
  roleResidentKey: string;
  roleLabel?: string | null;
  roleTitle?: string | null;
};

type AddSession = (session: {
  sessionId: string;
  title: string;
  roleResidentKey?: string | null;
  conversationKind?: "chat" | "todo" | "supplier_order" | null;
  hasUnread?: boolean | null;
  updatedAt?: string | null;
  activate?: boolean;
}) => void;

export function sessionConversationRoleContext({
  roleLabel,
  roleResidentKey,
  sessionState,
}: {
  roleLabel?: string | null;
  roleResidentKey: string;
  sessionState?: Record<string, unknown>;
}): SessionConversationRoleContext | null {
  if (!roleResidentKey) {
    return null;
  }
  return {
    roleResidentKey,
    roleLabel,
    roleTitle:
      getString(sessionState?.roleResidentTitle) ??
      getString(sessionState?.roleContextTitle) ??
      null,
  };
}

export function sessionConversationCreateOptions(
  roleContext: SessionConversationRoleContext | null,
): CreateSessionOptions {
  if (!roleContext) {
    return {};
  }
  return {
    roleContextKey: roleContext.roleResidentKey,
    roleContextLabel: roleContext.roleLabel,
    roleContextTitle: roleContext.roleTitle ?? undefined,
  };
}

export function sessionConversationSessionPath(
  targetSessionId: string,
  roleContext: SessionConversationRoleContext | null,
) {
  const path = withEmbeddedErpParams(`/session/${targetSessionId}`);
  if (typeof window === "undefined" || !roleContext) {
    return path;
  }
  const url = new URL(path, window.location.origin);
  url.searchParams.set("roleResident", roleContext.roleResidentKey);
  if (roleContext.roleLabel) {
    url.searchParams.set("roleLabel", roleContext.roleLabel);
  }
  if (roleContext.roleTitle) {
    url.searchParams.set("roleTitle", roleContext.roleTitle);
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export async function createSessionConversation({
  addSession,
  roleContext,
  title,
}: {
  addSession: AddSession;
  roleContext: SessionConversationRoleContext | null;
  title: string;
}): Promise<SessionResponse> {
  const session = await createSession(title, sessionConversationCreateOptions(roleContext));
  addSession({
    sessionId: session.session_id,
    title: session.title ?? title,
    roleResidentKey: roleContext?.roleResidentKey,
    conversationKind: "chat",
    updatedAt: sessionSummaryUpdatedAt(session) ?? new Date().toISOString(),
  });
  return session;
}

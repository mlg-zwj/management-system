export type SidebarSessionVisibilityInput = {
  sessionId: string;
  title?: string | null;
  roleResidentKey?: string | null;
  conversationKind?: string | null;
};

export type SidebarSessionVisibilityExtension = (
  session: SidebarSessionVisibilityInput,
  roleResidentKey: string,
) => boolean;

const sidebarSessionVisibilityExtensions = new Set<SidebarSessionVisibilityExtension>();

function normalizedRoleKey(value: string | null | undefined) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

export function registerSidebarSessionVisibilityExtension(
  extension: SidebarSessionVisibilityExtension,
): () => boolean {
  sidebarSessionVisibilityExtensions.add(extension);
  return () => sidebarSessionVisibilityExtensions.delete(extension);
}

export function listSidebarSessionVisibilityExtensions(): SidebarSessionVisibilityExtension[] {
  return Array.from(sidebarSessionVisibilityExtensions);
}

export function isSidebarTodoSession(session: SidebarSessionVisibilityInput) {
  if (session.conversationKind === "todo") {
    return true;
  }
  const title = (session.title ?? "").trim();
  return Boolean(
    session.roleResidentKey &&
      (title.endsWith("常驻会话") || title.endsWith("待办工作台")),
  );
}

export function isSidebarSessionVisibleForRole(
  session: SidebarSessionVisibilityInput,
  roleResidentKey: string | null | undefined,
  activeSessionId: string | null,
  extensions: readonly SidebarSessionVisibilityExtension[] = [],
) {
  const currentRole = normalizedRoleKey(roleResidentKey);
  if (!currentRole) {
    return true;
  }
  if (session.sessionId === activeSessionId) {
    return true;
  }
  const sessionRole = normalizedRoleKey(session.roleResidentKey);
  if (sessionRole === currentRole) {
    return true;
  }
  for (const extension of extensions) {
    try {
      if (extension(session, currentRole)) {
        return true;
      }
    } catch {
      // 单个业务扩展失败不应阻断侧边栏基础可见性。
    }
  }
  return false;
}

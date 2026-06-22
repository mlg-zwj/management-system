type MoldOutsourceConversationMessage = {
  role?: string;
  content?: unknown;
  meta?: unknown;
  interaction?: {
    actionType?: unknown;
  };
};

type HasRecentMoldWholeOutsourceContextOptions = {
  moldWholeOutsourceIntent: (content: string) => boolean;
};

type ResolvePendingMoldWholeOutsourceFollowupOptions = {
  content: string;
  messages: MoldOutsourceConversationMessage[];
  pendingPrompt: boolean;
  extractMoldNo: (content: string) => string | null | undefined;
  moldWholeOutsourceIntent: (content: string) => boolean;
  requireBareContent?: boolean;
};

export function hasRecentMoldOutsourcePrompt(messages: MoldOutsourceConversationMessage[]) {
  const recentMessages = messages.slice(-8);
  let promptSeen = false;
  for (const message of recentMessages) {
    if (message.role !== "assistant") {
      continue;
    }
    const content = String(message.content || "");
    const meta = String(message.meta || "");
    const actionType = String(message.interaction?.actionType || "");
    if (actionType === "management.mold_outsource.confirm" || /确认.*整套模具.*委外/.test(content)) {
      promptSeen = false;
    }
    if (meta === "模具委外" && /请告诉我模具号|哪套模具|模具号/.test(content)) {
      promptSeen = true;
    }
  }
  return promptSeen;
}

export function isBareMoldNoText(content: string, extractMoldNo: (content: string) => string | null | undefined) {
  const moldNo = extractMoldNo(content);
  if (!moldNo) {
    return false;
  }
  const normalizedContent = content.replace(/[\s,，。.;；:：]/g, "").toUpperCase();
  return normalizedContent === moldNo.replace(/[\s,，。.;；:：]/g, "").toUpperCase();
}

export function hasRecentMoldWholeOutsourceContext(
  messages: MoldOutsourceConversationMessage[],
  { moldWholeOutsourceIntent }: HasRecentMoldWholeOutsourceContextOptions,
) {
  const recentMessages = messages.slice(-12);
  let contextSeen = false;
  for (const message of recentMessages) {
    const content = String(message.content || "");
    const meta = String(message.meta || "");
    const actionType = String(message.interaction?.actionType || "");
    if (actionType === "management.mold_outsource.confirm") {
      contextSeen = false;
      continue;
    }
    if (message.role === "user" && moldWholeOutsourceIntent(content)) {
      contextSeen = true;
      continue;
    }
    if (
      message.role === "assistant" &&
      (meta === "模具委外" || /模具委外|整套模具|哪套模具|请告诉我模具号/.test(content))
    ) {
      contextSeen = true;
    }
  }
  return contextSeen;
}

export function resolvePendingMoldWholeOutsourceFollowup({
  content,
  messages,
  pendingPrompt,
  extractMoldNo,
  moldWholeOutsourceIntent,
  requireBareContent = false,
}: ResolvePendingMoldWholeOutsourceFollowupOptions) {
  const moldNo = extractMoldNo(content);
  if (!moldNo) {
    return null;
  }
  const bareMoldNo = isBareMoldNoText(content, extractMoldNo);
  if (requireBareContent && !bareMoldNo) {
    return null;
  }
  const promptActive = pendingPrompt || hasRecentMoldOutsourcePrompt(messages);
  const contextActive =
    bareMoldNo && hasRecentMoldWholeOutsourceContext(messages, { moldWholeOutsourceIntent });
  return promptActive || contextActive ? moldNo : null;
}

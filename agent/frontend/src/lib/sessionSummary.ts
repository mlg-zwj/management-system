import type { SessionResponse } from "@/lib/api";

function stringValue(value: unknown) {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function validTime(value: unknown) {
  const text = stringValue(value);
  if (!text) {
    return null;
  }
  const time = new Date(text).getTime();
  return Number.isFinite(time) ? { text, time } : null;
}

export function sessionSummaryUpdatedAt(session: SessionResponse) {
  const messages = Array.isArray(session.state.messages) ? session.state.messages : [];
  let latestMessageTime: { text: string; time: number } | null = null;
  for (const message of messages) {
    if (!message || typeof message !== "object") {
      continue;
    }
    const source = message as Record<string, unknown>;
    const candidate = validTime(source.created_at ?? source.createdAt);
    if (candidate && (!latestMessageTime || candidate.time > latestMessageTime.time)) {
      latestMessageTime = candidate;
    }
  }
  const sessionTimeSource = session as SessionResponse & Record<string, unknown>;
  return (
    latestMessageTime?.text ??
    validTime(
      sessionTimeSource.updatedAt ??
        sessionTimeSource.updated_at ??
        sessionTimeSource.createdAt ??
        sessionTimeSource.created_at,
    )?.text ??
    null
  );
}

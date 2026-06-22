import type { RoleAttentionSummary } from "./types";

export function roleAttentionTitle(summary: RoleAttentionSummary): string | undefined {
  if (!summary.hasPending) {
    return undefined;
  }
  const sourceText = summary.sources
    .filter((source) => source.pendingCount > 0)
    .map((source) => `${source.label || source.id} ${source.pendingCount}`)
    .join("，");
  const title = `有 ${summary.pendingCount} 项待处理事件`;
  return sourceText ? `${title}：${sourceText}` : title;
}

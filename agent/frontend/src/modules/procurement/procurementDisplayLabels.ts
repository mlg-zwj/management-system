export function compactProcurementDisplayText(value: unknown): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  const text = String(value).trim();
  return text || null;
}

export function procurementBusinessKeyLabel(value: unknown): string | null {
  const text = compactProcurementDisplayText(value);
  if (!text) {
    return null;
  }
  const approvalMatch = text.match(/^purchase-approval:(.+)$/i);
  if (approvalMatch) {
    const approvalId = approvalMatch[1]?.trim();
    return approvalId ? `采购审批 ${approvalId}` : "采购审批任务";
  }
  return text;
}

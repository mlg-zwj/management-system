export function compactProcurementDisplayText(value: unknown): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  const text = String(value).trim();
  return text || null;
}

export function isInternalProcurementBusinessKey(value: unknown): boolean {
  const text = compactProcurementDisplayText(value);
  if (!text) {
    return false;
  }
  return /^(purchase-approval|auto-route|erp-decision-group|erp-purchase-order|debug):/i.test(text);
}

export function procurementBusinessKeyLabel(value: unknown): string | null {
  const text = compactProcurementDisplayText(value);
  if (!text) {
    return null;
  }
  if (/^purchase-approval:/i.test(text)) {
    return null;
  }
  const approvedRequestMatch = text.match(/^purchase-approved:(.+)$/i);
  if (approvedRequestMatch) {
    const requestNo = approvedRequestMatch[1]?.trim();
    return requestNo && /^(PO|PG|PR)/i.test(requestNo) ? requestNo : null;
  }
  return isInternalProcurementBusinessKey(text) ? null : text;
}

function normalizedDocumentNo(value: unknown): string | null {
  const text = compactProcurementDisplayText(value);
  if (!text || isInternalProcurementBusinessKey(text) || /^\d+$/.test(text)) {
    return null;
  }
  return text;
}

export function procurementDocumentLabel(
  values: unknown[],
  fallback: string | null = null,
): string | null {
  const labels = values.map(normalizedDocumentNo).filter((value): value is string => Boolean(value));
  return (
    labels.find((value) => /^PO/i.test(value)) ??
    labels.find((value) => /^PG/i.test(value)) ??
    labels.find((value) => /^PR/i.test(value)) ??
    fallback
  );
}

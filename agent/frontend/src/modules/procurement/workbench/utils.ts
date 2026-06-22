export function getString(value: unknown): string | null {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return null;
}

export function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

export function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item))) : [];
}

export function plainText(value: unknown, fallback = "-") {
  if (value === null || value === undefined || value === "") return fallback;
  return String(value);
}

export function formatDateTime(value: unknown) {
  const raw = getString(value);
  if (!raw) return "-";
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) return raw;
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

export function formatNumber(value: unknown) {
  const parsed = getNumberLike(value);
  if (parsed === null) return "-";
  return new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(parsed);
}

export function formatDateOnly(value: unknown) {
  const raw = getString(value);
  if (!raw) {
    return null;
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(date);
}

export function compactDisplayText(value: unknown): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === "string") {
    const text = value.trim();
    return text ? text : null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

export function firstCompactText(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): string | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        return text;
      }
    }
  }
  return null;
}

export function firstPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value >= 0) {
        return value;
      }
    }
  }
  return null;
}

export function firstStrictPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value > 0) {
        return value;
      }
    }
  }
  return null;
}

export function sumFirstNumberByRow(rows: Record<string, unknown>[], keys: string[]) {
  let total = 0;
  let matched = false;
  for (const row of rows) {
    for (const key of keys) {
      const value = getNumberLike(row[key]);
      if (value !== null && value >= 0) {
        total += value;
        matched = true;
        break;
      }
    }
  }
  return matched ? total : null;
}

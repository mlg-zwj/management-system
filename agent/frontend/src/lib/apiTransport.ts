import {
  clearAuthSession,
  readAuthToken,
  readErpHandoff,
  readErpToken,
} from "@/lib/auth";

const DEFAULT_JSON_TIMEOUT_MS = 12_000;

export const AGENT_MESSAGE_TIMEOUT_MS = 120_000;

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function authHeaders(): Record<string, string> {
  const erpToken = readErpToken();
  const erpHandoff = readErpHandoff();
  const headers: Record<string, string> = {};
  if (erpToken) {
    headers["x-procurement-token"] = `Bearer ${erpToken}`;
  }
  if (erpHandoff) {
    headers["x-procurement-handoff"] = erpHandoff;
  }
  if (Object.keys(headers).length > 0) {
    return headers;
  }
  const token = readAuthToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export function jsonHeaders(headers?: HeadersInit) {
  const nextHeaders = new Headers(headers);
  nextHeaders.set("content-type", "application/json");
  const erpToken = readErpToken();
  const erpHandoff = readErpHandoff();
  if (erpToken) {
    nextHeaders.set("x-procurement-token", `Bearer ${erpToken}`);
    nextHeaders.delete("Authorization");
  }
  if (erpHandoff) {
    nextHeaders.set("x-procurement-handoff", erpHandoff);
    nextHeaders.delete("Authorization");
  }
  if (erpToken || erpHandoff) {
    return nextHeaders;
  }
  const token = readAuthToken();
  if (token) {
    nextHeaders.set("Authorization", `Bearer ${token}`);
  }
  return nextHeaders;
}

export function agentProxyPath(path: string): string {
  const proxyPath = path.startsWith("/api/") ? path.slice("/api".length) : path;
  return `${basePath()}/api/procurement-agent${proxyPath}`;
}

export async function requestJson<T>(
  path: string,
  init: RequestInit,
  options: { timeoutMs?: number; proxy?: boolean; fetchErrorMessage?: string } = {},
): Promise<T> {
  // 所有 JSON 请求统一处理认证注入、超时和 401 清理，避免页面重复实现传输策略。
  const controller = new AbortController();
  const timer = window.setTimeout(
    () => controller.abort(new DOMException("Request timed out", "TimeoutError")),
    options.timeoutMs ?? DEFAULT_JSON_TIMEOUT_MS,
  );
  try {
    const response = await fetch(agentProxyPath(path), {
      ...init,
      headers: jsonHeaders(init.headers),
      signal: controller.signal,
    });
    if (!response.ok) {
      const body = await response.text();
      let message = body || `HTTP ${response.status}`;
      try {
        const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown };
        message = String(parsed.detail ?? parsed.message ?? message);
      } catch {
        // 非 JSON 后端错误保留原始响应体，方便排查。
      }
      if (response.status === 401) {
        clearAuthSession();
      }
      throw new ApiError(message, response.status);
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new Error("请求超时，请稍后重试。");
    }
    throw new Error(
      options.fetchErrorMessage ??
        (error instanceof Error ? error.message : "无法连接 Agent 后端。"),
    );
  } finally {
    window.clearTimeout(timer);
  }
}

function basePath(): string {
  const raw = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
  if (!raw.trim()) {
    return "";
  }
  const normalized = raw.trim().replace(/\/+$/, "");
  return normalized.startsWith("/") ? normalized : `/${normalized}`;
}

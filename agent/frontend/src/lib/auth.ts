"use client";

/**
 * 浏览器端认证会话存储和签名令牌过期判断工具。
 */

import { useEffect, useState } from "react";

export type AuthUser = {
  id: string;
  username: string;
  phone: string | null;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
};

export type AuthResponse = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export const AUTH_TOKEN_KEY = "agent-auth-token";
export const AUTH_USER_KEY = "agent-auth-user";
export const AUTH_EVENT = "agent-auth-change";
export const ERP_TOKEN_KEY = "agent-erp-token";
export const ERP_TOKEN_EVENT = "agent-erp-token-change";
export const ERP_HANDOFF_KEY = "agent-erp-handoff";
export const EMBEDDED_HOST_KEY = "agent-embedded-host";
export const EMBEDDED_HOST_EVENT = "agent-embedded-host-change";
export const ERP_EMBEDDED_HOST = "erp";
export const PENDING_PROMPT_KEY = "agent-pending-prompt";
export const PENDING_PROMPT_EVENT = "agent-pending-prompt-change";

let runtimeEmbeddedHost = "";
let runtimeErpToken = "";
let runtimeErpHandoff = "";

const ROUTE_BASE_MARKERS = ["/chat", "/session", "/todo", "/settings", "/login", "/register"];

function safeBrowserStorage(kind: "localStorage" | "sessionStorage") {
  if (typeof window === "undefined") {
    return undefined;
  }
  try {
    return window[kind];
  } catch {
    return undefined;
  }
}

function safeGetStorage(storage: Storage | undefined, key: string) {
  try {
    return storage?.getItem(key) ?? "";
  } catch {
    return "";
  }
}

function safeSetStorage(storage: Storage | undefined, key: string, value: string) {
  try {
    storage?.setItem(key, value);
  } catch {
    return;
  }
}

function safeRemoveStorage(storage: Storage | undefined, key: string) {
  try {
    storage?.removeItem(key);
  } catch {
    return;
  }
}

function readHandoffExpiresAt(handoff: string): number | null {
  const [, payload] = handoff.split(".");
  if (!payload) {
    return null;
  }
  try {
    const normalizedPayload = payload.replace(/-/g, "+").replace(/_/g, "/");
    const paddedPayload = normalizedPayload.padEnd(
      normalizedPayload.length + ((4 - (normalizedPayload.length % 4)) % 4),
      "=",
    );
    const data = JSON.parse(window.atob(paddedPayload)) as { exp?: unknown };
    return typeof data.exp === "number" ? data.exp : null;
  } catch {
    return null;
  }
}

function isHandoffExpired(handoff: string): boolean {
  const expiresAt = readHandoffExpiresAt(handoff);
  return expiresAt !== null && expiresAt < Math.floor(Date.now() / 1000);
}

function clearStoredErpHandoff() {
  runtimeErpHandoff = "";
  safeRemoveStorage(safeBrowserStorage("sessionStorage"), ERP_HANDOFF_KEY);
}

export function readEmbeddedHost() {
  if (typeof window === "undefined") {
    return "";
  }
  const params = new URLSearchParams(window.location.search);
  const embeddedHost = params.get("embedded");
  const tokenFromUrl = readErpTokenFromParams(params);
  const handoffFromUrl = readErpHandoffFromParams(params);
  if (embeddedHost === ERP_EMBEDDED_HOST || tokenFromUrl || handoffFromUrl) {
    markErpEmbedded();
    persistErpToken(tokenFromUrl);
    persistErpHandoff(handoffFromUrl);
    return ERP_EMBEDDED_HOST;
  }
  return runtimeEmbeddedHost === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("sessionStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("localStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST ||
    Boolean(readErpToken() || readErpHandoff())
    ? ERP_EMBEDDED_HOST
    : "";
}

function removeStoredAuthSession() {
  safeRemoveStorage(safeBrowserStorage("localStorage"), AUTH_TOKEN_KEY);
  safeRemoveStorage(safeBrowserStorage("localStorage"), AUTH_USER_KEY);
}

function readTokenExpiresAt(token: string): number | null {
  const [, payload] = token.split(".");
  if (!payload) {
    return null;
  }
  try {
    const normalizedPayload = payload.replace(/-/g, "+").replace(/_/g, "/");
    const paddedPayload = normalizedPayload.padEnd(
      normalizedPayload.length + ((4 - (normalizedPayload.length % 4)) % 4),
      "=",
    );
    const data = JSON.parse(window.atob(paddedPayload)) as { exp?: unknown };
    return typeof data.exp === "number" ? data.exp : null;
  } catch {
    return null;
  }
}

function isTokenExpired(token: string): boolean {
  const expiresAt = readTokenExpiresAt(token);
  return expiresAt !== null && expiresAt < Math.floor(Date.now() / 1000);
}

export function readAuthToken() {
  // 在任何接口请求复用令牌之前，先移除已过期令牌。
  if (typeof window === "undefined") {
    return "";
  }
  const token = safeGetStorage(safeBrowserStorage("localStorage"), AUTH_TOKEN_KEY);
  if (token && isTokenExpired(token)) {
    removeStoredAuthSession();
    return "";
  }
  return token;
}

export function readErpToken() {
  if (typeof window === "undefined") {
    return "";
  }
  const params = new URLSearchParams(window.location.search);
  const tokenFromUrl = readErpTokenFromParams(params);
  if (tokenFromUrl) {
    persistErpToken(tokenFromUrl);
    return tokenFromUrl;
  }
  return stripBearerScheme(
    safeGetStorage(safeBrowserStorage("sessionStorage"), ERP_TOKEN_KEY) ||
      safeGetStorage(safeBrowserStorage("localStorage"), ERP_TOKEN_KEY) ||
      runtimeErpToken ||
      "",
  );
}

export function readErpHandoff() {
  if (typeof window === "undefined") {
    return "";
  }
  const handoffFromUrl = readErpHandoffFromParams(new URLSearchParams(window.location.search));
  if (handoffFromUrl) {
    if (isHandoffExpired(handoffFromUrl)) {
      clearStoredErpHandoff();
      return "";
    }
    persistErpHandoff(handoffFromUrl);
    return handoffFromUrl;
  }
  const storedHandoff = (
    safeGetStorage(safeBrowserStorage("sessionStorage"), ERP_HANDOFF_KEY) ||
    runtimeErpHandoff ||
    ""
  ).trim();
  if (storedHandoff && isHandoffExpired(storedHandoff)) {
    clearStoredErpHandoff();
    return "";
  }
  return storedHandoff;
}

export function writeErpToken(token: string) {
  if (typeof window === "undefined") {
    return;
  }
  markErpEmbedded();
  persistErpToken(stripBearerScheme(token));
  window.dispatchEvent(new CustomEvent(ERP_TOKEN_EVENT));
}

export function writeErpHandoff(handoff: string) {
  if (typeof window === "undefined") {
    return;
  }
  markErpEmbedded();
  persistErpHandoff(handoff.trim());
  window.dispatchEvent(new CustomEvent(ERP_TOKEN_EVENT));
}

export function consumePendingPrompt(): string {
  if (typeof window === "undefined") {
    return "";
  }
  try {
    const prompt = sessionStorage.getItem(PENDING_PROMPT_KEY) || "";
    if (prompt) {
      sessionStorage.removeItem(PENDING_PROMPT_KEY);
    }
    return prompt;
  } catch {
    return "";
  }
}

export function markErpEmbedded() {
  if (typeof window === "undefined") {
    return;
  }
  const alreadyMarked =
    runtimeEmbeddedHost === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("sessionStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("localStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST;
  runtimeEmbeddedHost = ERP_EMBEDDED_HOST;
  safeSetStorage(safeBrowserStorage("sessionStorage"), EMBEDDED_HOST_KEY, ERP_EMBEDDED_HOST);
  safeSetStorage(safeBrowserStorage("localStorage"), EMBEDDED_HOST_KEY, ERP_EMBEDDED_HOST);
  if (!alreadyMarked) {
    window.dispatchEvent(new CustomEvent(EMBEDDED_HOST_EVENT));
  }
}

function readErpTokenFromParams(params: URLSearchParams) {
  const token =
    params.get("erpToken") ||
    params.get("procurementToken") ||
    (params.get("embedded") === ERP_EMBEDDED_HOST ? params.get("token") : "");
  return stripBearerScheme(token || "");
}

function readErpHandoffFromParams(params: URLSearchParams) {
  return (params.get("handoff") || params.get("erpHandoff") || "").trim();
}

function persistErpToken(token: string) {
  if (!token) {
    return;
  }
  runtimeErpToken = token;
  safeSetStorage(safeBrowserStorage("sessionStorage"), ERP_TOKEN_KEY, token);
  safeSetStorage(safeBrowserStorage("localStorage"), ERP_TOKEN_KEY, token);
}

function persistErpHandoff(handoff: string) {
  if (!handoff) {
    return;
  }
  runtimeErpHandoff = handoff;
  safeSetStorage(safeBrowserStorage("sessionStorage"), ERP_HANDOFF_KEY, handoff);
}

function stripBearerScheme(token: string) {
  const value = token.trim();
  const [scheme, ...rest] = value.split(/\s+/);
  if (scheme?.toLowerCase() === "bearer" && rest.length > 0) {
    return rest.join(" ").trim();
  }
  return value;
}

export function readAuthUser(): AuthUser | null {
  if (typeof window === "undefined") {
    return null;
  }
  if (!readAuthToken()) {
    return null;
  }
  const rawUser = safeGetStorage(safeBrowserStorage("localStorage"), AUTH_USER_KEY);
  if (!rawUser) {
    return null;
  }
  try {
    return JSON.parse(rawUser) as AuthUser;
  } catch {
    return null;
  }
}

export function writeAuthSession(response: AuthResponse) {
  if (typeof window === "undefined") {
    return;
  }
  safeSetStorage(safeBrowserStorage("localStorage"), AUTH_TOKEN_KEY, response.access_token);
  safeSetStorage(safeBrowserStorage("localStorage"), AUTH_USER_KEY, JSON.stringify(response.user));
  window.dispatchEvent(new CustomEvent(AUTH_EVENT, { detail: response.user }));
}

export function clearAuthSession() {
  if (typeof window === "undefined") {
    return;
  }
  removeStoredAuthSession();
  window.dispatchEvent(new CustomEvent(AUTH_EVENT));
}

export function useAuthSession() {
  const [token, setToken] = useState("");
  const [erpHandoff, setErpHandoff] = useState("");
  const [erpToken, setErpToken] = useState("");
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    function receiveErpToken(event: MessageEvent) {
      const data = event.data;
      if (!data || typeof data !== "object") {
        return;
      }
      const payload = data as { type?: unknown; handoff?: unknown; token?: unknown };
      if (payload.type === "agent.erpHandoff" && typeof payload.handoff === "string") {
        writeErpHandoff(payload.handoff);
        return;
      }
      if (payload.type === "agent.erpToken" && typeof payload.token === "string") {
        writeErpToken(payload.token);
      }
      if (payload.type === "agent.erpContext") {
        markErpEmbedded();
      }
      if (payload.type === "agent.sendPrompt" && typeof (payload as { prompt?: unknown }).prompt === "string") {
        const prompt = String((payload as { prompt: string }).prompt).trim();
        if (prompt) {
          try {
            sessionStorage.setItem(PENDING_PROMPT_KEY, prompt);
          } catch {
          }
          window.dispatchEvent(new CustomEvent(PENDING_PROMPT_EVENT, { detail: prompt }));
        }
      }
    }

    function syncAuth() {
      setToken(readAuthToken());
      setErpHandoff(readErpHandoff());
      setErpToken(readErpToken());
      setUser(readAuthUser());
      setReady(true);
    }

    syncAuth();
    window.addEventListener("message", receiveErpToken);
    window.addEventListener("storage", syncAuth);
    window.addEventListener(AUTH_EVENT, syncAuth);
    window.addEventListener(ERP_TOKEN_EVENT, syncAuth);
    return () => {
      window.removeEventListener("message", receiveErpToken);
      window.removeEventListener("storage", syncAuth);
      window.removeEventListener(AUTH_EVENT, syncAuth);
      window.removeEventListener(ERP_TOKEN_EVENT, syncAuth);
    };
  }, []);

  return { erpHandoff, erpToken, ready, token, user };
}

function normalizeBasePath(value: string) {
  const trimmed = value.trim().replace(/\/+$/, "");
  if (!trimmed || trimmed === "/") {
    return "";
  }
  return trimmed.startsWith("/") ? trimmed : `/${trimmed}`;
}

export function inferRuntimeBasePath(pathname: string) {
  const normalizedPathname = normalizeBasePath(pathname);
  if (!normalizedPathname) {
    return "";
  }
  for (const marker of ROUTE_BASE_MARKERS) {
    if (normalizedPathname === marker || normalizedPathname.startsWith(`${marker}/`)) {
      return "";
    }
    const markerIndex = normalizedPathname.indexOf(marker);
    if (markerIndex > 0) {
      const afterMarker = normalizedPathname.charAt(markerIndex + marker.length);
      if (!afterMarker || afterMarker === "/") {
        return normalizeBasePath(normalizedPathname.slice(0, markerIndex));
      }
    }
  }
  const lastSegment = normalizedPathname.split("/").pop() ?? "";
  return lastSegment.includes(".") ? "" : normalizedPathname;
}

function withRuntimeBasePath(path: string) {
  if (typeof window === "undefined") {
    return path;
  }
  if (normalizeBasePath(process.env.NEXT_PUBLIC_BASE_PATH || "")) {
    return path;
  }
  const runtimeBasePath = inferRuntimeBasePath(window.location.pathname);
  if (!runtimeBasePath || !path.startsWith("/") || path.startsWith(`${runtimeBasePath}/`)) {
    return path;
  }
  return path === "/" ? runtimeBasePath : `${runtimeBasePath}${path}`;
}

export function withEmbeddedErpParams(path: string) {
  if (typeof window === "undefined") {
    return path;
  }
  const currentParams = new URLSearchParams(window.location.search);
  const isEmbedded =
    currentParams.get("embedded") === ERP_EMBEDDED_HOST ||
    Boolean(readErpTokenFromParams(currentParams)) ||
    Boolean(readErpHandoffFromParams(currentParams)) ||
    runtimeEmbeddedHost === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("sessionStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST ||
    safeGetStorage(safeBrowserStorage("localStorage"), EMBEDDED_HOST_KEY) === ERP_EMBEDDED_HOST ||
    Boolean(
      stripBearerScheme(
        safeGetStorage(safeBrowserStorage("sessionStorage"), ERP_TOKEN_KEY) ||
          safeGetStorage(safeBrowserStorage("localStorage"), ERP_TOKEN_KEY) ||
          runtimeErpToken,
      ),
    );
  const hasStoredHandoff = Boolean(
    safeGetStorage(safeBrowserStorage("sessionStorage"), ERP_HANDOFF_KEY) ||
      runtimeErpHandoff,
  );
  if (!isEmbedded && !hasStoredHandoff) {
    return path;
  }
  const url = new URL(withRuntimeBasePath(path), window.location.origin);
  url.searchParams.set("embedded", ERP_EMBEDDED_HOST);
  for (const key of ["roleResident", "aiRole", "roleKey", "roleLabel", "roleTitle"]) {
    const value = currentParams.get(key);
    if (value && !url.searchParams.has(key)) {
      url.searchParams.set(key, value);
    }
  }
  const handoff = readErpHandoff();
  if (handoff && !url.searchParams.has("handoff")) {
    url.searchParams.set("handoff", handoff);
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

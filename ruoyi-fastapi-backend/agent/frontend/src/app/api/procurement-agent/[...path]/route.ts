import { NextResponse } from "next/server";

const DEFAULT_API_PORT = process.env.NEXT_PUBLIC_API_PORT ?? "19080";
const ERP_PROXY_PREFIXES = ["ai/agent-notification"];

function agentBackendBaseUrl() {
  return (
    process.env.AGENT_BACKEND_BASE_URL ||
    process.env.PROCUREMENT_AI_BASE_URL ||
    `http://127.0.0.1:${DEFAULT_API_PORT}`
  ).replace(/\/$/, "");
}

function erpBackendBaseUrl() {
  return (
    process.env.PROCUREMENT_ERP_BASE_URL ||
    process.env.PROCUREMENT_DOCKER_BASE_URL ||
    process.env.PROCUREMENT_BASE_URL ||
    "http://127.0.0.1:9099"
  ).replace(/\/$/, "");
}

function backendPath(params: { path?: string[] }) {
  return `/api/${(params.path ?? []).map(encodeURIComponent).join("/")}`;
}

function shouldProxyToErp(pathSegments: string[]) {
  const joined = pathSegments.join("/");
  return ERP_PROXY_PREFIXES.some(
    (prefix) => joined === prefix || joined.startsWith(`${prefix}/`),
  );
}

function resolveProxyBaseUrl(pathSegments: string[]) {
  return shouldProxyToErp(pathSegments) ? erpBackendBaseUrl() : agentBackendBaseUrl();
}

function normalizeAuthorization(value: string) {
  const trimmed = value.trim();
  if (!trimmed) {
    return "";
  }
  return /^Bearer\s+/i.test(trimmed) ? trimmed : `Bearer ${trimmed}`;
}

function forwardHeaders(request: Request, proxyToErp: boolean) {
  const headers = new Headers();
  for (const key of [
    "accept",
    "authorization",
    "content-type",
    "x-procurement-handoff",
    "x-procurement-token",
    "x-trace-id",
  ]) {
    const value = request.headers.get(key);
    if (value) {
      headers.set(key, value);
    }
  }
  if (proxyToErp && !headers.get("authorization")) {
    const procurementToken = request.headers.get("x-procurement-token");
    if (procurementToken) {
      headers.set("authorization", normalizeAuthorization(procurementToken));
    }
  }
  return headers;
}

async function proxy(request: Request, context: { params: Promise<{ path?: string[] }> }) {
  const params = await context.params;
  const pathSegments = params.path ?? [];
  const proxyToErp = shouldProxyToErp(pathSegments);
  const url = new URL(request.url);
  const target = new URL(`${resolveProxyBaseUrl(pathSegments)}${backendPath(params)}`);
  target.search = url.search;
  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  let response: Response;
  try {
    response = await fetch(target, {
      method: request.method,
      headers: forwardHeaders(request, proxyToErp),
      body: hasBody ? await request.arrayBuffer() : undefined,
    });
  } catch (error) {
    return NextResponse.json(
      {
        detail: "Agent 前端代理请求后端失败",
        target: target.toString(),
        error: error instanceof Error ? error.message : String(error),
      },
      { status: 502 },
    );
  }
  const responseHeaders = new Headers();
  for (const key of ["content-type", "cache-control", "x-trace-id"]) {
    const value = response.headers.get(key);
    if (value) {
      responseHeaders.set(key, value);
    }
  }
  return new NextResponse(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers: responseHeaders,
  });
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;

/**
 * Agent 前端轮询 ERP 后端的 `entrust_agent_notifications` 表，
 * 把加工商报价/接单/催单回复等事件同步到 AI 对话窗口。
 *
 * 业务场景：采购在 AI 对话发起询价 → 加工商在 ERP 报价 →
 * ERP 写入 entrust_agent_notifications 表 → 本 hook 轮询拉取 →
 * 通过 onNewNotifications 回调把通知追加到对话消息列表。
 */

import { useCallback, useEffect, useRef } from "react";

import { ERP_EMBEDDED_HOST, ERP_TOKEN_EVENT, readEmbeddedHost, readErpToken } from "@/lib/auth";

/** 单条通知（对应 ERP 的 EntrustAgentNotification 序列化结构） */
export type AgentNotification = {
  id: number;
  targetUserId?: number;
  supplierId?: number | null;
  supplierName?: string | null;
  notificationType: string;
  title: string;
  message?: string | null;
  payload?: Record<string, unknown> | null;
  status?: string;
  sessionId?: string | null;
  createdAt?: string | null;
  readAt?: string | null;
};

type UseAgentNotificationsOptions = {
  /** 收到新通知时回调；返回 false 表示未成功写入对话，下次轮询会重试 */
  onNewNotifications?: (
    notifications: AgentNotification[],
  ) => void | boolean | Promise<void | boolean>;
  /** 轮询间隔（毫秒），默认 10s */
  pollIntervalMs?: number;
  /** 是否启用轮询，默认 true */
  enabled?: boolean;
};

/** 已成功写入对话的通知 id（持久化成功后才会记录） */
const PROCESSED_IDS_STORAGE_KEY = "agent-notification-processed-ids-v2";
const PROCESSED_IDS_LIMIT = 200;

function readProcessedIds(): Set<number> {
  if (typeof window === "undefined") return new Set();
  try {
    const raw = window.sessionStorage.getItem(PROCESSED_IDS_STORAGE_KEY);
    if (!raw) return new Set();
    const list = JSON.parse(raw) as unknown;
    if (!Array.isArray(list)) return new Set();
    return new Set(
      list.filter((v): v is number => typeof v === "number" && Number.isFinite(v)),
    );
  } catch {
    return new Set();
  }
}

function writeProcessedIds(ids: Set<number>): void {
  if (typeof window === "undefined") return;
  try {
    const list = Array.from(ids).slice(-PROCESSED_IDS_LIMIT);
    window.sessionStorage.setItem(PROCESSED_IDS_STORAGE_KEY, JSON.stringify(list));
  } catch {
    // sessionStorage 满或不可用，静默忽略
  }
}

function normalizeAuthorization(value: string): string {
  const trimmed = value.trim();
  if (!trimmed) {
    return "";
  }
  return /^Bearer\s+/i.test(trimmed) ? trimmed : `Bearer ${trimmed}`;
}

function nextProxyBase(): string {
  if (typeof window === "undefined") return "/api/procurement-agent";
  const basePath = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").trim().replace(/\/+$/, "");
  return `${basePath}/api/procurement-agent`;
}

function buildPollRequest(sinceId: number, limit: number): { url: string; headers: Record<string, string> } {
  const token = readErpToken();
  const headers: Record<string, string> = { accept: "application/json" };
  const isErpEmbedded = readEmbeddedHost() === ERP_EMBEDDED_HOST;

  if (isErpEmbedded) {
    if (token) {
      headers.authorization = normalizeAuthorization(token);
    }
    return {
      url: `/dev-api/api/ai/agent-notification/list?since_id=${sinceId}&limit=${limit}`,
      headers,
    };
  }

  if (token) {
    headers["x-procurement-token"] = normalizeAuthorization(token);
  }
  return {
    url: `${nextProxyBase()}/ai/agent-notification/list?since_id=${sinceId}&limit=${limit}`,
    headers,
  };
}

/** 从 ERP ResponseUtil 包装的响应中提取通知列表 */
function extractRows(payload: unknown): AgentNotification[] {
  if (!payload || typeof payload !== "object") return [];
  const root = payload as Record<string, unknown>;
  if (typeof root.code === "number" && root.code !== 200) {
    return [];
  }
  // Ruoyi 常见包装：{ code, msg, data, rows } 或 { data: { rows: [...] } }
  const candidates: unknown[] = [
    root.rows,
    (root.data as Record<string, unknown> | undefined)?.rows,
    root.data,
  ];
  for (const c of candidates) {
    if (Array.isArray(c) && c.every((item) => item && typeof item === "object")) {
      return c as AgentNotification[];
    }
  }
  return [];
}

export function useAgentNotifications(options: UseAgentNotificationsOptions = {}): void {
  const { onNewNotifications, pollIntervalMs = 10_000, enabled = true } = options;

  // 用 ref 持有最新回调，避免每次重渲染都重启定时器
  const callbackRef = useRef(onNewNotifications);
  callbackRef.current = onNewNotifications;

  // 已处理过的 notification id（用于去重，避免重复追加到对话）
  const processedIdsRef = useRef<Set<number>>(new Set());
  // 上次拉取的最大 id，下次从这里继续
  const lastSinceIdRef = useRef(0);

  // 初始化：从 sessionStorage 恢复 processedIds + lastSinceId
  useEffect(() => {
    const restored = readProcessedIds();
    processedIdsRef.current = restored;
    if (restored.size > 0) {
      lastSinceIdRef.current = Array.from(restored).reduce((max, id) => Math.max(max, id), 0);
    }
  }, []);

  const pollOnce = useCallback(async () => {
    const token = readErpToken();
    if (!token) {
      // 没有 ERP token（未登录），跳过本次轮询
      if (typeof window !== "undefined") {
        console.info("[useAgentNotifications] skip: no ERP token");
      }
      return;
    }
    let rows: AgentNotification[] = [];
    try {
      const { url, headers } = buildPollRequest(lastSinceIdRef.current, 20);
      const resp = await fetch(url, {
        method: "GET",
        headers,
        cache: "no-store",
      });
      if (!resp.ok) {
        if (typeof window !== "undefined") {
          console.warn(
            `[useAgentNotifications] poll ${url} -> HTTP ${resp.status} ${resp.statusText}`,
          );
        }
        return;
      }
      const payload = (await resp.json()) as unknown;
      if (payload && typeof payload === "object") {
        const root = payload as Record<string, unknown>;
        if (typeof root.code === "number" && root.code !== 200) {
          if (typeof window !== "undefined") {
            console.warn(
              `[useAgentNotifications] poll business error code=${root.code} msg=${String(root.msg ?? "")}`,
            );
          }
          return;
        }
      }
      rows = extractRows(payload);
      if (typeof window !== "undefined" && rows.length > 0) {
        console.info(
          `[useAgentNotifications] poll ok, got ${rows.length} rows, since_id=${lastSinceIdRef.current}`,
          rows,
        );
      }
    } catch (err) {
      // 网络抖动等静默忽略，下一轮再试
      if (typeof window !== "undefined") {
        console.warn("[useAgentNotifications] poll error:", err);
      }
      return;
    }
    if (rows.length === 0) return;

    // 去重 + 按 id 升序处理
    const newOnes = rows
      .filter((r) => r && typeof r.id === "number" && !processedIdsRef.current.has(r.id))
      .sort((a, b) => a.id - b.id);

    if (newOnes.length === 0) {
      const maxSeenId = rows.reduce((max, r) => Math.max(max, r.id), lastSinceIdRef.current);
      lastSinceIdRef.current = maxSeenId;
      return;
    }

    const cb = callbackRef.current;
    const confirmed: AgentNotification[] = [];
    for (const notification of newOnes) {
      let ok = true;
      if (cb) {
        try {
          const result = await cb([notification]);
          ok = result !== false;
        } catch (err) {
          ok = false;
          if (typeof window !== "undefined") {
            console.warn("[useAgentNotifications] callback error:", err);
          }
        }
      }
      if (!ok) {
        continue;
      }
      confirmed.push(notification);
      processedIdsRef.current.add(notification.id);
      lastSinceIdRef.current = Math.max(lastSinceIdRef.current, notification.id);
    }

    if (confirmed.length === 0) {
      return;
    }

    writeProcessedIds(processedIdsRef.current);

    if (typeof window !== "undefined") {
      console.info(
        `[useAgentNotifications] confirmed ${confirmed.length} notifications`,
        confirmed,
      );
    }
  }, []);

  useEffect(() => {
    if (!enabled) return;
    if (typeof window !== "undefined") {
      console.info(
        `[useAgentNotifications] hook mounted, polling every ${pollIntervalMs}ms`,
      );
    }
    let cancelled = false;
    let timer: number | null = null;

    const tick = () => {
      if (cancelled) return;
      pollOnce().finally(() => {
        if (!cancelled) {
          timer = window.setTimeout(tick, pollIntervalMs);
        }
      });
    };

    const triggerImmediatePoll = () => {
      if (cancelled) return;
      void pollOnce();
    };

    tick();
    window.addEventListener(ERP_TOKEN_EVENT, triggerImmediatePoll);
    return () => {
      cancelled = true;
      if (timer !== null) window.clearTimeout(timer);
      window.removeEventListener(ERP_TOKEN_EVENT, triggerImmediatePoll);
    };
  }, [enabled, pollIntervalMs, pollOnce]);
}

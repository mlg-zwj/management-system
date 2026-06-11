"use client";

/**
 * 客户端事件缓存工具，用于合并后端快照和实时服务端事件更新，
 * 并避免重复展示已经处理过的事件序号。
 */

import { create } from "zustand";
import type { StandardEvent } from "@/lib/api";

export type { StandardEvent };

const MAX_CACHED_EVENTS_PER_SESSION = 500;

type CachedSessionEvents = {
  events: StandardEvent[];
  updatedAt: number;
};

type EventState = {
  activeSessionId: string | null;
  events: StandardEvent[];
  lastSeq: number;
  sessionEventCache: Record<string, CachedSessionEvents>;
  addEvent: (event: StandardEvent) => void;
  getCachedEvents: (sessionId: string) => StandardEvent[];
  setSessionEvents: (sessionId: string, events: StandardEvent[]) => void;
  reset: () => void;
};

function eventCacheKey(event: StandardEvent) {
  if (event.seq > 0) {
    return `seq:${event.seq}`;
  }
  return `fallback:${event.seq}:${event.type}`;
}

function normalizeSessionEvents(sessionId: string, events: StandardEvent[]) {
  // 后端事件序号是权威顺序；缓存键用于避免重连时快照和实时流
  // 重叠导致重复帧。
  const byKey = new Map<string, StandardEvent>();
  for (const event of events) {
    if (event.session_id !== sessionId) {
      continue;
    }
    byKey.set(eventCacheKey(event), event);
  }
  return [...byKey.values()]
    .sort((left, right) => left.seq - right.seq)
    .slice(-MAX_CACHED_EVENTS_PER_SESSION);
}

function lastPositiveSeq(events: StandardEvent[]) {
  return events.reduce((max, event) => Math.max(max, event.seq > 0 ? event.seq : 0), 0);
}

export const useEventStore = create<EventState>((set, get) => ({
  activeSessionId: null,
  events: [],
  lastSeq: 0,
  sessionEventCache: {},
  addEvent: (event) =>
    set((state) => {
      const cachedEvents = state.sessionEventCache[event.session_id]?.events ?? [];
      const sessionEvents = normalizeSessionEvents(event.session_id, [...cachedEvents, event]);
      const sessionEventCache = {
        ...state.sessionEventCache,
        [event.session_id]: {
          events: sessionEvents,
          updatedAt: Date.now(),
        },
      };
      if (state.activeSessionId !== event.session_id) {
        return { sessionEventCache };
      }
      return {
        events: sessionEvents,
        lastSeq: lastPositiveSeq(sessionEvents),
        sessionEventCache,
      };
    }),
  getCachedEvents: (sessionId) => get().sessionEventCache[sessionId]?.events ?? [],
  setSessionEvents: (sessionId, events) =>
    set((state) => {
      const sessionEvents = normalizeSessionEvents(sessionId, events);
      return {
        activeSessionId: sessionId,
        events: sessionEvents,
        lastSeq: lastPositiveSeq(sessionEvents),
        sessionEventCache: {
          ...state.sessionEventCache,
          [sessionId]: {
            events: sessionEvents,
            updatedAt: Date.now(),
          },
        },
      };
    }),
  reset: () => set({ activeSessionId: null, events: [], lastSeq: 0 }),
}));

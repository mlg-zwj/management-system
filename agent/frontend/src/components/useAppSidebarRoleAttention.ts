"use client";

import { useEffect, useState } from "react";

import {
  ROLE_ATTENTION_REFRESH_EVENT,
  loadRoleAttentionSummary,
  roleAttentionSummary,
  roleAttentionTitle,
  type RoleAttentionRefreshDetail,
  type RoleAttentionSummary,
} from "@/platform/roleAttention";

type RoleAttentionRefreshRequest = {
  version: number;
  sourceId: string | null;
};

function normalizeRoleAttentionSourceId(sourceId: string | null | undefined): string {
  return String(sourceId || "").trim().toLowerCase();
}

function normalizeRoleAttentionRoleKey(roleKey: string | null | undefined): string {
  return String(roleKey || "").trim().toLowerCase();
}

function mergeRoleAttentionSourceSummary(
  current: RoleAttentionSummary | null,
  nextSourceSummary: RoleAttentionSummary,
  roleKey: string,
  sourceId: string,
): RoleAttentionSummary {
  if (!current || !sourceId) {
    return nextSourceSummary;
  }
  const nextSources = [
    ...current.sources.filter(
      (source) => normalizeRoleAttentionSourceId(source.id) !== sourceId,
    ),
    ...nextSourceSummary.sources,
  ];
  return roleAttentionSummary(roleKey, nextSources);
}

export function useAppSidebarRoleAttention({
  hydrated,
  queueRefreshKey,
  roleResidentKey,
}: {
  hydrated: boolean;
  queueRefreshKey: string;
  roleResidentKey: string;
}) {
  const [roleAttentionSummaryState, setRoleAttentionSummaryState] =
    useState<RoleAttentionSummary | null>(null);
  const [roleAttentionRefreshRequest, setRoleAttentionRefreshRequest] =
    useState<RoleAttentionRefreshRequest>({ version: 0, sourceId: null });

  useEffect(() => {
    if (!hydrated || !roleResidentKey) {
      setRoleAttentionSummaryState(null);
      return;
    }

    let cancelled = false;
    loadRoleAttentionSummary({ roleKey: roleResidentKey })
      .then((summary) => {
        if (!cancelled) {
          setRoleAttentionSummaryState(summary);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setRoleAttentionSummaryState(null);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [hydrated, queueRefreshKey, roleResidentKey]);

  useEffect(() => {
    if (!hydrated || !roleResidentKey || roleAttentionRefreshRequest.version <= 0) {
      return;
    }

    let cancelled = false;
    const sourceId = roleAttentionRefreshRequest.sourceId;
    loadRoleAttentionSummary({ roleKey: roleResidentKey, sourceId })
      .then((summary) => {
        if (cancelled) {
          return;
        }
        if (!sourceId) {
          setRoleAttentionSummaryState(summary);
          return;
        }
        setRoleAttentionSummaryState((current) =>
          mergeRoleAttentionSourceSummary(current, summary, roleResidentKey, sourceId),
        );
      })
      .catch(() => {
        if (!cancelled && !sourceId) {
          setRoleAttentionSummaryState(null);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [hydrated, roleAttentionRefreshRequest, roleResidentKey]);

  useEffect(() => {
    if (!hydrated) {
      return;
    }

    function refreshRoleAttention(event: Event) {
      const detail = (event as CustomEvent<RoleAttentionRefreshDetail>).detail;
      const targetRole = normalizeRoleAttentionRoleKey(detail?.roleKey);
      const currentRole = normalizeRoleAttentionRoleKey(roleResidentKey);
      if (targetRole && targetRole !== currentRole) {
        return;
      }
      const sourceId = normalizeRoleAttentionSourceId(detail?.sourceId);
      setRoleAttentionRefreshRequest((request) => ({
        version: request.version + 1,
        sourceId: sourceId || null,
      }));
    }

    window.addEventListener(ROLE_ATTENTION_REFRESH_EVENT, refreshRoleAttention);
    return () => {
      window.removeEventListener(ROLE_ATTENTION_REFRESH_EVENT, refreshRoleAttention);
    };
  }, [hydrated, roleResidentKey]);

  return {
    roleAttentionCount: roleAttentionSummaryState?.hasPending
      ? roleAttentionSummaryState.pendingCount
      : 0,
    roleAttentionTooltip: roleAttentionSummaryState
      ? roleAttentionTitle(roleAttentionSummaryState)
      : undefined,
  };
}

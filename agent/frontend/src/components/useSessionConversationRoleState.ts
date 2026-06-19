"use client";

import { useEffect, useMemo, useState } from "react";
import { sessionConversationRoleContext } from "@/components/sessionConversationNavigation";
import { getRecord, getString } from "@/components/sessionConversationModel";
import type { ChatMessage } from "@/components/sessionConversationTypes";
import { ensureSupplierResidentSession } from "@/lib/api";
import {
  normalizeRoleResidentKey,
  roleCapabilities,
  roleWorkbenchForRole,
} from "@/lib/roleProfiles";

type AddSession = (session: {
  sessionId: string;
  title: string;
  roleResidentKey?: string | null;
  conversationKind?: "chat" | "todo" | "supplier_order" | null;
  hasUnread?: boolean | null;
  updatedAt?: string | null;
  activate?: boolean;
}) => void;

export function useSessionConversationRoleState({
  addSession,
  appendSupplierSyncError,
  sessionId,
  sessionState,
}: {
  addSession: AddSession;
  appendSupplierSyncError: (message: ChatMessage) => void;
  sessionId: string;
  sessionState?: Record<string, unknown>;
}) {
  const [supplierResidentState, setSupplierResidentState] = useState<Record<string, unknown> | null>(null);
  const roleResidentKey = useMemo(() => {
    const activeRole = getRecord(sessionState?.activeRole);
    return normalizeRoleResidentKey(
      sessionState?.roleResidentKey ??
        sessionState?.roleResident ??
        sessionState?.roleContextKey ??
        sessionState?.agent_profile ??
        activeRole?.key,
    );
  }, [sessionState]);
  const routeRoleResidentKey = useMemo(() => {
    if (typeof window === "undefined") {
      return "";
    }
    const params = new URLSearchParams(window.location.search);
    return normalizeRoleResidentKey(params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey"));
  }, [sessionId]);
  const effectiveRoleResidentKey = roleResidentKey || routeRoleResidentKey;
  const effectiveSessionState = useMemo(
    () => (supplierResidentState ? { ...(sessionState ?? {}), ...supplierResidentState } : sessionState),
    [sessionState, supplierResidentState],
  );
  const capability = useMemo(() => roleCapabilities(effectiveRoleResidentKey), [effectiveRoleResidentKey]);
  const effectiveRoleLabel = useMemo(() => {
    return (
      getString(effectiveSessionState?.roleResidentLabel) ??
      getString(effectiveSessionState?.roleContextLabel) ??
      getString((getRecord(effectiveSessionState?.roleProfile) ?? {}).label) ??
      null
    );
  }, [effectiveSessionState]);
  const roleWorkbench = useMemo(
    () => roleWorkbenchForRole(effectiveRoleResidentKey, capability, effectiveRoleLabel),
    [capability, effectiveRoleLabel, effectiveRoleResidentKey],
  );
  const conversationRoleContext = useMemo(
    () =>
      sessionConversationRoleContext({
        roleLabel: effectiveRoleLabel,
        roleResidentKey: effectiveRoleResidentKey,
        sessionState: effectiveSessionState,
      }),
    [effectiveRoleLabel, effectiveRoleResidentKey, effectiveSessionState],
  );

  useEffect(() => {
    let cancelled = false;
    if (effectiveRoleResidentKey !== "supplier") {
      setSupplierResidentState(null);
      return () => {
        cancelled = true;
      };
    }
    void ensureSupplierResidentSession()
      .then((session) => {
        if (cancelled) {
          return;
        }
        setSupplierResidentState(session.state);
        addSession({
          sessionId: session.session_id,
          title: session.title ?? "供应商常驻会话",
          roleResidentKey: "supplier",
          conversationKind: "todo",
        });
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return;
        }
        appendSupplierSyncError({
          id: `assistant:supplier-sync:${Date.now()}`,
          role: "assistant",
          content: error instanceof Error ? error.message : "供应商订单同步失败。",
          meta: "供应商常驻会话",
        });
      });
    return () => {
      cancelled = true;
    };
  }, [addSession, appendSupplierSyncError, effectiveRoleResidentKey, sessionId]);

  return {
    capability,
    conversationRoleContext,
    effectiveRoleLabel,
    effectiveRoleResidentKey,
    effectiveSessionState,
    roleWorkbench,
  };
}

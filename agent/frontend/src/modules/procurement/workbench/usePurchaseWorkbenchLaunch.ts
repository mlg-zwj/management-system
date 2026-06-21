"use client";

import { useCallback } from "react";
import { createSession, ensureBuyerSupplierOrderSession } from "@/lib/api";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import type { PendingSessionLaunch, SessionSummary } from "@/stores/session";
import { purchaseWorkbenchLaunchContent, purchaseWorkbenchLaunchDisplayContent } from "./actionLaunchModel";
import { purchaseWorkbenchActionLabel } from "./purchaseWorkbenchGroupDisplayModel";
import type { PurchaseWorkbenchAction, PurchaseWorkbenchGroup } from "./types";
import { getString } from "./utils";

type PurchaseWorkbenchLaunchRoleContext = {
  roleResidentKey?: string | null;
  roleLabel?: string | null;
};

type UsePurchaseWorkbenchLaunchOptions = {
  workflowSubmitting: boolean;
  setWorkflowSubmitting: (submitting: boolean) => void;
  addSession: (session: Omit<SessionSummary, "updatedAt"> & { updatedAt?: string | null }) => void;
  setPendingLaunch: (sessionId: string, launch: PendingSessionLaunch) => void;
  pushSessionPath: (sessionId: string) => void;
  appendError: (content: string, meta: string) => void;
  roleContext: PurchaseWorkbenchLaunchRoleContext;
};

export function usePurchaseWorkbenchLaunch({
  workflowSubmitting,
  setWorkflowSubmitting,
  addSession,
  setPendingLaunch,
  pushSessionPath,
  appendError,
  roleContext,
}: UsePurchaseWorkbenchLaunchOptions) {
  return useCallback(
    async (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => {
      if (workflowSubmitting) {
        return;
      }
      const actionLabel = purchaseWorkbenchActionLabel(action);
      const title = `采购${actionLabel} ${group.orderLabel}`;
      const content = purchaseWorkbenchLaunchContent(group, action);
      const displayContent = purchaseWorkbenchLaunchDisplayContent(group, action);
      const roleResidentKey = roleContext.roleResidentKey || null;
      const roleLabel = roleContext.roleLabel || null;
      setWorkflowSubmitting(true);
      try {
        const boundOrderSupplierId =
          action === "followup" || action === "exception" ? group.orderSupplierIds?.[0] : null;
        if (boundOrderSupplierId) {
          try {
            const session = await ensureBuyerSupplierOrderSession(boundOrderSupplierId);
            addSession({
              sessionId: session.session_id,
              title: session.title ?? title,
              roleResidentKey: (getString(session.state.roleResidentKey) ?? roleResidentKey) || "purchase_user",
              conversationKind: "supplier_order",
              updatedAt: sessionSummaryUpdatedAt(session),
            });
            setPendingLaunch(session.session_id, { content, displayContent });
            pushSessionPath(session.session_id);
            return;
          } catch {
            // 旧链路依赖供应商订单会话；如果后端暂时找不到绑定任务，仍打开普通采购会话承接跟单。
          }
        }
        const session = await createSession(
          title,
          roleResidentKey
            ? {
                roleContextKey: roleResidentKey,
                roleContextLabel: roleLabel,
                roleContextTitle: roleLabel ? `${roleLabel}工作台会话` : "采购工作台会话",
              }
            : {},
        );
        addSession({
          sessionId: session.session_id,
          title: session.title ?? title,
          roleResidentKey: roleResidentKey || undefined,
          conversationKind: "chat",
        });
        setPendingLaunch(session.session_id, { content, displayContent });
        pushSessionPath(session.session_id);
      } catch (error) {
        appendError(error instanceof Error ? error.message : "采购工作台会话创建失败。", "采购工作台");
      } finally {
        setWorkflowSubmitting(false);
      }
    },
    [
      addSession,
      appendError,
      pushSessionPath,
      roleContext.roleLabel,
      roleContext.roleResidentKey,
      setPendingLaunch,
      setWorkflowSubmitting,
      workflowSubmitting,
    ],
  );
}

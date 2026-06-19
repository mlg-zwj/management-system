"use client";

import { ClipboardList } from "lucide-react";
import type { BuyerProcurementTask, BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchSnapshot,
} from "./types";
import { BuyerQuoteDetailDialog } from "./BuyerQuotePanels";
import { PurchaseWorkbenchPanel } from "./PurchaseWorkbenchPanel";
import { purchaseWorkbenchOrderDeliveryDetails } from "./purchaseWorkbenchOrderDeliveryModel";

export type PurchaseWorkbenchToggleButtonProps = {
  busy: boolean;
  open: boolean;
  onToggle: () => void;
};

export type PurchaseWorkbenchSurfaceProps = {
  busy: boolean;
  canShow: boolean;
  error: string;
  loading: boolean;
  open: boolean;
  quoteItems: BuyerQuoteTimelineItem[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  selectedQuote: BuyerQuoteNotification | null;
  snapshot: PurchaseWorkbenchSnapshot;
  synced: boolean;
  todoOnly: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onRefresh: () => void;
  onSelectQuote: (notification: BuyerQuoteNotification | null) => void;
  onSubmitQuotes: (notification: BuyerQuoteNotification) => void;
};

export function PurchaseWorkbenchToggleButton({
  busy,
  open,
  onToggle,
}: PurchaseWorkbenchToggleButtonProps) {
  return (
    <button
      aria-expanded={open}
      className="role-session-action-button"
      data-active={open}
      disabled={busy}
      title={open ? "收起采购工作台" : "打开采购工作台"}
      type="button"
      onClick={onToggle}
    >
      <ClipboardList size={16} />
      <span>采购工作台</span>
    </button>
  );
}

export function PurchaseWorkbenchSurface({
  busy,
  canShow,
  error,
  loading,
  open,
  quoteItems,
  receiveSites,
  selectedQuote,
  snapshot,
  synced,
  todoOnly,
  onAction,
  onPublishSplit,
  onRefresh,
  onSelectQuote,
  onSubmitQuotes,
}: PurchaseWorkbenchSurfaceProps) {
  return (
    <>
      {open && canShow ? (
        <PurchaseWorkbenchPanel
          busy={busy}
          error={error}
          getOrderDeliveryDetails={purchaseWorkbenchOrderDeliveryDetails}
          loading={loading}
          quoteItems={quoteItems}
          receiveSites={receiveSites}
          snapshot={snapshot}
          synced={synced}
          todoOnly={todoOnly}
          onAction={onAction}
          onOpenQuote={onSelectQuote}
          onPublishSplit={onPublishSplit}
          onRefresh={onRefresh}
        />
      ) : null}
      {selectedQuote ? (
        <BuyerQuoteDetailDialog
          busy={busy}
          notification={selectedQuote}
          onClose={() => onSelectQuote(null)}
          onSubmitQuotes={onSubmitQuotes}
        />
      ) : null}
    </>
  );
}

"use client";

import { ClipboardList, RefreshCw } from "lucide-react";
import type { BuyerProcurementTask, BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSnapshot,
} from "./types";
import { purchaseWorkbenchActionLabel } from "./purchaseWorkbenchGroupDisplayModel";
import { PurchaseWorkbenchTree } from "./PurchaseWorkbenchTree";

export { purchaseWorkbenchActionLabel };

export function PurchaseWorkbenchPanel({
  busy,
  error,
  loading,
  quoteItems,
  receiveSites,
  snapshot,
  synced,
  todoOnly = false,
  onAction,
  onOpenQuote,
  onPublishSplit,
  onRefresh,
  getOrderDeliveryDetails,
}: {
  busy: boolean;
  error: string;
  loading: boolean;
  quoteItems: BuyerQuoteTimelineItem[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  snapshot: PurchaseWorkbenchSnapshot;
  synced: boolean;
  todoOnly?: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onRefresh: () => void;
  getOrderDeliveryDetails: (order: PurchaseWorkbenchOrderNode) => PurchaseWorkbenchDetail[];
}) {
  const syncing = loading || !synced;
  const showSnapshot = synced && snapshot.groupCount > 0;

  return (
    <section className="workflow-action-panel purchase-workbench-panel">
      <div className="purchase-workbench-alert">
        <div className="purchase-workbench-alert-icon">
          <ClipboardList size={17} />
        </div>
        <div>
          <strong>
            {syncing
              ? "正在同步采购数据"
              : snapshot.followupCount > 0
                ? `${snapshot.followupCount}个采购事项待处理`
                : "当前没有待处理采购事项"}
          </strong>
          <span>{syncing ? "请稍候" : `共 ${snapshot.groupCount} 个物料组`}</span>
        </div>
        <button
          aria-label="刷新采购工作台"
          className="purchase-workbench-refresh"
          disabled={busy || loading}
          title="刷新采购工作台"
          type="button"
          onClick={onRefresh}
        >
          <RefreshCw className={loading ? "spin" : undefined} size={16} />
        </button>
      </div>
      {error ? <div className="purchase-workbench-error">{error}</div> : null}
      {!synced ? <div className="buyer-workbench-empty">采购数据同步中，请稍候。</div> : null}
      {showSnapshot ? (
        <PurchaseWorkbenchTree
          busy={busy}
          getOrderDeliveryDetails={getOrderDeliveryDetails}
          quoteItems={quoteItems}
          receiveSites={receiveSites}
          snapshot={snapshot}
          todoOnly={todoOnly}
          onAction={onAction}
          onOpenQuote={onOpenQuote}
          onPublishSplit={onPublishSplit}
        />
      ) : null}
      {synced && !loading && snapshot.groupCount === 0 ? (
        <div className="buyer-workbench-empty">当前还没有可展示的采购订单、任务或报价。</div>
      ) : null}
    </section>
  );
}

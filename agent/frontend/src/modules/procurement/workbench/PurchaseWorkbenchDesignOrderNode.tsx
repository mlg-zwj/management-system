"use client";

import { ChevronDown, ChevronRight } from "lucide-react";
import type { BuyerProcurementTask, BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchDesignOrderNode as PurchaseWorkbenchDesignOrderNodeData,
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { PurchaseWorkbenchOrderNode as PurchaseWorkbenchOrderNodeView } from "./PurchaseWorkbenchOrderNode";

export function PurchaseWorkbenchDesignOrderNode({
  activeSplitGroupId,
  busy,
  designOrder,
  getOrderDeliveryDetails,
  isExpanded,
  isGroupExpanded,
  isOrderExpanded,
  quoteItems,
  receiveSites,
  todoOnly,
  onAction,
  onOpenQuote,
  onPrimaryAction,
  onPublishSplit,
  onSendInquiry,
  onToggleDesignOrder,
  onToggleGroup,
  onToggleOrder,
}: {
  activeSplitGroupId: string | null;
  busy: boolean;
  designOrder: PurchaseWorkbenchDesignOrderNodeData;
  getOrderDeliveryDetails: (order: PurchaseWorkbenchOrderNode) => PurchaseWorkbenchDetail[];
  isExpanded: boolean;
  isGroupExpanded: (id: string) => boolean;
  isOrderExpanded: (id: string) => boolean;
  quoteItems: BuyerQuoteTimelineItem[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  todoOnly: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPrimaryAction: (group: PurchaseWorkbenchGroup) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onSendInquiry: (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => void;
  onToggleDesignOrder: (id: string) => void;
  onToggleGroup: (id: string) => void;
  onToggleOrder: (id: string) => void;
}) {
  return (
    <section className="purchase-workbench-design-order">
      <button
        aria-expanded={isExpanded}
        className="purchase-workbench-node design-order"
        type="button"
        onClick={() => onToggleDesignOrder(designOrder.id)}
      >
        {isExpanded ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
        <div className="purchase-workbench-order-title">
          <strong>{designOrder.label}</strong>
          {designOrder.materialTypeLabels.map((label) => (
            <span className="purchase-workbench-material-tag" key={`${designOrder.id}:${label}`}>
              {label}
            </span>
          ))}
        </div>
        <span>{designOrder.progressLabel}</span>
        <span className="purchase-workbench-status" data-tone={designOrder.statusTone}>
          {designOrder.statusLabel}
        </span>
      </button>
      {isExpanded ? (
        <div className="purchase-workbench-order-list">
          {designOrder.orders.map((order) => (
            <PurchaseWorkbenchOrderNodeView
              activeSplitGroupId={activeSplitGroupId}
              busy={busy}
              getOrderDeliveryDetails={getOrderDeliveryDetails}
              isExpanded={isOrderExpanded(order.id)}
              isGroupExpanded={isGroupExpanded}
              key={order.id}
              order={order}
              quoteItems={quoteItems}
              receiveSites={receiveSites}
              todoOnly={todoOnly}
              onAction={onAction}
              onOpenQuote={onOpenQuote}
              onPrimaryAction={onPrimaryAction}
              onPublishSplit={onPublishSplit}
              onSendInquiry={onSendInquiry}
              onToggleGroup={onToggleGroup}
              onToggleOrder={onToggleOrder}
            />
          ))}
        </div>
      ) : null}
    </section>
  );
}

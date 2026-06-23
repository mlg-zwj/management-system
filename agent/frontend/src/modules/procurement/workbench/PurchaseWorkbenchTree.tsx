"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import type { BuyerProcurementTask, BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSnapshot,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { purchaseWorkbenchPrimaryAction } from "./purchaseWorkbenchTaskComponentModel";
import { PurchaseWorkbenchOrderNode as PurchaseWorkbenchOrderNodeView } from "./PurchaseWorkbenchOrderNode";

export function PurchaseWorkbenchTree({
  busy,
  getOrderDeliveryDetails,
  quoteItems,
  receiveSites,
  snapshot,
  todoOnly,
  onAction,
  onOpenQuote,
  onPublishSplit,
  onSendInquiry,
}: {
  busy: boolean;
  getOrderDeliveryDetails: (order: PurchaseWorkbenchOrderNode) => PurchaseWorkbenchDetail[];
  quoteItems: BuyerQuoteTimelineItem[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  snapshot: PurchaseWorkbenchSnapshot;
  todoOnly: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onSendInquiry: (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => void;
}) {
  const [expandedProjects, setExpandedProjects] = useState<Record<string, boolean>>({});
  const [expandedOrders, setExpandedOrders] = useState<Record<string, boolean>>({});
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});
  const [activeSplitGroupId, setActiveSplitGroupId] = useState<string | null>(null);

  const isProjectExpanded = (id: string) => expandedProjects[id] ?? true;
  const isOrderExpanded = (id: string) => expandedOrders[id] ?? true;
  const isGroupExpanded = (id: string) => expandedGroups[id] ?? false;

  function toggleProject(id: string) {
    setExpandedProjects((current) => ({ ...current, [id]: !(current[id] ?? true) }));
  }

  function toggleOrder(id: string) {
    setExpandedOrders((current) => ({ ...current, [id]: !(current[id] ?? true) }));
  }

  function toggleGroup(id: string) {
    setActiveSplitGroupId((current) => (current === id ? null : current));
    setExpandedGroups((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function handlePrimaryAction(group: PurchaseWorkbenchGroup) {
    const action = purchaseWorkbenchPrimaryAction(group);
    if (action === "split") {
      setActiveSplitGroupId(group.id);
      setExpandedGroups({ [group.id]: true });
      return;
    }
    onAction(group, action);
  }

  return (
    <div className="purchase-workbench-tree">
      {snapshot.projects.map((project) => (
        <section className="purchase-workbench-project" key={project.id}>
          <button
            aria-expanded={isProjectExpanded(project.id)}
            className="purchase-workbench-node project"
            type="button"
            onClick={() => toggleProject(project.id)}
          >
            {isProjectExpanded(project.id) ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
            <strong>{project.label}</strong>
            <span>{project.progressLabel}</span>
            <span className="purchase-workbench-status" data-tone={project.statusTone}>
              {project.statusLabel}
            </span>
          </button>
          {isProjectExpanded(project.id) ? (
            <div className="purchase-workbench-order-list">
              {project.orders.map((order) => (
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
                  onPrimaryAction={handlePrimaryAction}
                  onPublishSplit={onPublishSplit}
                  onSendInquiry={onSendInquiry}
                  onToggleGroup={toggleGroup}
                  onToggleOrder={toggleOrder}
                />
              ))}
            </div>
          ) : null}
        </section>
      ))}
    </div>
  );
}

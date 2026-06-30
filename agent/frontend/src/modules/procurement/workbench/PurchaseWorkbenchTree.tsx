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
import { PurchaseWorkbenchDesignOrderNode as PurchaseWorkbenchOrderNodeView } from "./PurchaseWorkbenchDesignOrderNode";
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
  const [expandedDesignOrders, setExpandedDesignOrders] = useState<Record<string, boolean>>({});
  const [expandedOrders, setExpandedOrders] = useState<Record<string, boolean>>({});
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});
  const [activeSplitGroupId, setActiveSplitGroupId] = useState<string | null>(null);

  const isProjectExpanded = (id: string) => expandedProjects[id] ?? false;
  const isDesignOrderExpanded = (id: string) => expandedDesignOrders[id] ?? false;
  const isOrderExpanded = (id: string) => expandedOrders[id] ?? false;
  const isGroupExpanded = (id: string) => expandedGroups[id] ?? false;

  function toggleProject(id: string) {
    setExpandedProjects((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function toggleDesignOrder(id: string) {
    setExpandedDesignOrders((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function toggleOrder(id: string) {
    setExpandedOrders((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function toggleGroup(id: string) {
    setActiveSplitGroupId((current) => (current === id ? null : current));
    setExpandedGroups((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function handlePrimaryAction(group: PurchaseWorkbenchGroup) {
    const action = purchaseWorkbenchPrimaryAction(group);
    if (action === "split") {
      setActiveSplitGroupId(group.id);
      setExpandedGroups((current) => ({ ...current, [group.id]: true }));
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
            <div className="purchase-workbench-design-order-list">
              {project.designOrders.map((designOrder) => (
                <PurchaseWorkbenchOrderNodeView
                  activeSplitGroupId={activeSplitGroupId}
                  busy={busy}
                  designOrder={designOrder}
                  getOrderDeliveryDetails={getOrderDeliveryDetails}
                  isExpanded={isDesignOrderExpanded(designOrder.id)}
                  isGroupExpanded={isGroupExpanded}
                  isOrderExpanded={isOrderExpanded}
                  key={designOrder.id}
                  quoteItems={quoteItems}
                  receiveSites={receiveSites}
                  todoOnly={todoOnly}
                  onAction={onAction}
                  onOpenQuote={onOpenQuote}
                  onPrimaryAction={handlePrimaryAction}
                  onPublishSplit={onPublishSplit}
                  onSendInquiry={onSendInquiry}
                  onToggleDesignOrder={toggleDesignOrder}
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

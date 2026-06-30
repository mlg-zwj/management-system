"use client";

import { ChevronDown, ChevronRight, ClipboardList, Eye, RefreshCw } from "lucide-react";
import type { BuyerProcurementTask, BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode as PurchaseWorkbenchOrderNodeType,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { purchaseWorkbenchActionLabel } from "./purchaseWorkbenchGroupDisplayModel";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";
import { purchaseWorkbenchPrimaryAction } from "./purchaseWorkbenchTaskComponentModel";
import { PurchaseWorkbenchGroupDetailContent } from "./PurchaseWorkbenchGroupDetailContent";
import { PurchaseWorkbenchOrderSupplierStatus } from "./PurchaseWorkbenchOrderSupplierStatus";
import {
  isBuyerTaskWorkbenchGroup,
  isPendingBuyerTaskSplitGroup,
  purchaseWorkbenchRelatedDetailCount,
  purchaseWorkbenchRelatedSplitGroups,
  shouldRenderPurchaseWorkbenchGroup,
} from "./purchaseWorkbenchTreeModel";

export function PurchaseWorkbenchOrderNode({
  activeSplitGroupId,
  busy,
  getOrderDeliveryDetails,
  isExpanded,
  isGroupExpanded,
  order,
  quoteItems,
  receiveSites,
  todoOnly,
  onAction,
  onOpenQuote,
  onPrimaryAction,
  onPublishSplit,
  onSendInquiry,
  onToggleGroup,
  onToggleOrder,
}: {
  activeSplitGroupId: string | null;
  busy: boolean;
  getOrderDeliveryDetails: (order: PurchaseWorkbenchOrderNodeType) => PurchaseWorkbenchDetail[];
  isExpanded: boolean;
  isGroupExpanded: (id: string) => boolean;
  order: PurchaseWorkbenchOrderNodeType;
  quoteItems: BuyerQuoteTimelineItem[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  todoOnly: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPrimaryAction: (group: PurchaseWorkbenchGroup) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onSendInquiry: (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => void;
  onToggleGroup: (id: string) => void;
  onToggleOrder: (id: string) => void;
}) {
  const visibleGroups = order.groups.filter((group) => shouldRenderPurchaseWorkbenchGroup(order, group));
  const taskGroups = visibleGroups.filter(isBuyerTaskWorkbenchGroup);
  const showTaskGroups = taskGroups.length > 0;

  return (
    <section className="purchase-workbench-order">
      <button
        aria-expanded={isExpanded}
        className="purchase-workbench-node order"
        type="button"
        onClick={() => onToggleOrder(order.id)}
      >
        {isExpanded ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
        <div className="purchase-workbench-order-title">
          <strong>{order.label}</strong>
          {order.materialTypeLabels.map((label) => (
            <span className="purchase-workbench-material-tag" key={`${order.id}:${label}`}>
              {label}
            </span>
          ))}
        </div>
        <span>{order.progressLabel}</span>
        <span className="purchase-workbench-status" data-tone={order.statusTone}>
          {order.statusLabel}
        </span>
      </button>
      {isExpanded ? (
        showTaskGroups ? (
          <div className="purchase-workbench-group-list">
            {taskGroups.map((group) => (
              <PurchaseWorkbenchGroupRow
                activeSplitGroupId={activeSplitGroupId}
                busy={busy}
                group={group}
                isExpanded={isGroupExpanded(group.id)}
                key={group.id}
                order={order}
                receiveSites={receiveSites}
                todoOnly={todoOnly}
                onAction={onAction}
                onPrimaryAction={onPrimaryAction}
                onPublishSplit={onPublishSplit}
                onToggleGroup={onToggleGroup}
              />
            ))}
          </div>
        ) : (
          <PurchaseWorkbenchOrderSupplierStatus
            busy={busy}
            deliveryDetails={getOrderDeliveryDetails(order)}
            order={order}
            quoteItems={quoteItems}
            todoOnly={todoOnly}
            onFollowup={(group) => onAction(group, "followup")}
            onOpenQuote={onOpenQuote}
            onReportException={(group) => onAction(group, "exception")}
            onSendInquiry={onSendInquiry}
          />
        )
      ) : null}
    </section>
  );
}

function PurchaseWorkbenchGroupRow({
  activeSplitGroupId,
  busy,
  group,
  isExpanded,
  order,
  receiveSites,
  todoOnly,
  onAction,
  onPrimaryAction,
  onPublishSplit,
  onToggleGroup,
}: {
  activeSplitGroupId: string | null;
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  isExpanded: boolean;
  order: PurchaseWorkbenchOrderNodeType;
  receiveSites: BuyerTaskReceiveSiteOption[];
  todoOnly: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onPrimaryAction: (group: PurchaseWorkbenchGroup) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onToggleGroup: (id: string) => void;
}) {
  const relatedGroups = purchaseWorkbenchRelatedSplitGroups(order, group);
  const isPendingSplitGroup = isPendingBuyerTaskSplitGroup(group);
  const detailCount = isPendingSplitGroup
    ? group.buyerTask?.details?.length || purchaseWorkbenchRelatedDetailCount(relatedGroups)
    : group.details.length;
  const fixedGroupCount = group.buyerTask?.splitGroups?.length || relatedGroups.length;
  const primaryAction = purchaseWorkbenchPrimaryAction(group);
  const title = isPendingSplitGroup
    ? "拆单处理"
    : safePurchaseWorkbenchRuleLabel(group.ruleLabel, group.label || "拆单分组");

  return (
    <div className="purchase-workbench-group">
      <div className="purchase-workbench-group-main">
        <div className="purchase-workbench-group-title">
          <strong>{title}</strong>
        </div>
        <span>{isPendingSplitGroup ? `${fixedGroupCount}个固定分组` : group.progressLabel}</span>
        <span>{detailCount}条明细</span>
        <span className="purchase-workbench-status" data-tone={group.statusTone}>
          {group.statusLabel}
        </span>
        {group.supplierName ? <em>{group.supplierName}</em> : null}
      </div>
      <div className="purchase-workbench-actions">
        <button aria-expanded={isExpanded} type="button" onClick={() => onToggleGroup(group.id)}>
          <Eye size={14} />
          <span>明细</span>
        </button>
        <button disabled={busy} type="button" onClick={() => onAction(group, "materials")}>
          <ClipboardList size={14} />
          <span>分析</span>
        </button>
        <button disabled={busy} type="button" onClick={() => onPrimaryAction(group)}>
          <RefreshCw size={14} />
          <span>{purchaseWorkbenchActionLabel(primaryAction)}</span>
        </button>
      </div>
      {isExpanded ? (
        <div className="purchase-workbench-detail-table-wrap">
          <PurchaseWorkbenchGroupDetailContent
            busy={busy}
            group={group}
            receiveSites={receiveSites}
            relatedGroups={relatedGroups}
            showSplitPanel={isPendingSplitGroup || activeSplitGroupId === group.id}
            onPublishSplit={onPublishSplit}
          />
        </div>
      ) : null}
    </div>
  );
}

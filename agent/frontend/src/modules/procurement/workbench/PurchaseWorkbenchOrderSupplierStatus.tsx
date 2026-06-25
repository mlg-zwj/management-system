import type { BuyerQuoteNotification } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { PurchaseWorkbenchOrderDeliveryDetailTable } from "./PurchaseWorkbenchOrderDeliveryDetailTable";
import { PurchaseWorkbenchSupplierProgressList } from "./PurchaseWorkbenchSupplierProgressList";
import {
  purchaseWorkbenchOrderGroupForSupplierTask,
  purchaseWorkbenchOrderSupplierStatusView,
} from "./purchaseWorkbenchSupplierStatusModel";

export function PurchaseWorkbenchOrderSupplierStatus({
  busy,
  order,
  quoteItems,
  onFollowup,
  onReportException,
  onSendInquiry,
  onOpenQuote,
  deliveryDetails,
}: {
  busy: boolean;
  order: PurchaseWorkbenchOrderNode;
  quoteItems: BuyerQuoteTimelineItem[];
  deliveryDetails: PurchaseWorkbenchDetail[];
  todoOnly?: boolean;
  onFollowup: (group: PurchaseWorkbenchGroup) => void;
  onReportException: (group: PurchaseWorkbenchGroup) => void;
  onSendInquiry: (group: PurchaseWorkbenchGroup, task: PurchaseWorkbenchSupplierTask) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
}) {
  const view = purchaseWorkbenchOrderSupplierStatusView({ order, quoteItems });
  if (view.kind === "empty") {
    return (
      <div className="purchase-workbench-detail-empty">
        <strong>{view.title}</strong>
        <span>{view.message}</span>
      </div>
    );
  }
  return (
    <div className="purchase-workbench-order-supplier-status">
      <PurchaseWorkbenchSupplierProgressList
        busy={busy}
        supplierTasks={view.supplierTasks}
        title={view.title}
        onFollowup={
          view.isAcceptanceFollowup
            ? (task) => {
                const group = supplierTaskGroup(order, task);
                if (group) {
                  onFollowup(group);
                }
              }
            : undefined
        }
        onReportException={
          view.isAcceptanceFollowup
            ? (task) => {
                const group = supplierTaskGroup(order, task);
                if (group) {
                  onReportException(group);
                }
              }
            : undefined
        }
        onOpenQuote={onOpenQuote}
        onSendInquiry={
          view.canSendInquiry
            ? (task) => {
                const group = supplierTaskGroup(order, task);
                if (group) {
                  onSendInquiry(group, task);
                }
              }
            : undefined
        }
      />
      {view.showDeliveryDetails ? <PurchaseWorkbenchOrderDeliveryDetailTable details={deliveryDetails} /> : null}
    </div>
  );
}

function supplierTaskGroup(
  order: PurchaseWorkbenchOrderNode,
  task: PurchaseWorkbenchSupplierTask,
) {
  return purchaseWorkbenchOrderGroupForSupplierTask(order, task);
}

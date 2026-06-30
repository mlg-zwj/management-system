import { AlertTriangle, ClipboardList, Eye, Send } from "lucide-react";
import type { BuyerQuoteNotification } from "@/lib/api";
import type { PurchaseWorkbenchSupplierTask } from "./types";
import {
  supplierProgressHeaderSummary,
  supplierProgressRowView,
} from "./supplierProgressDisplayModel";

export function PurchaseWorkbenchSupplierProgressList({
  busy = false,
  supplierTasks,
  title = "供应商询价状态",
  onOpenQuote,
  onSendInquiry,
  onFollowup,
  onReportException,
}: {
  busy?: boolean;
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title?: string;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onSendInquiry?: (task: PurchaseWorkbenchSupplierTask) => void;
  onFollowup?: (task: PurchaseWorkbenchSupplierTask) => void;
  onReportException?: (task: PurchaseWorkbenchSupplierTask) => void;
}) {
  if (supplierTasks.length === 0) {
    return null;
  }
  const headerSummary = supplierProgressHeaderSummary({ supplierTasks, title });
  return (
    <section className="purchase-workbench-supplier-progress">
      <div className="purchase-workbench-supplier-progress-toggle" data-static="true">
        <ClipboardList size={16} />
        <strong>{title}</strong>
        <span>{headerSummary}</span>
      </div>
      <div className="purchase-workbench-supplier-list">
        {supplierTasks.map((task) => (
          <PurchaseWorkbenchSupplierProgressRow
            busy={busy}
            key={task.id}
            task={task}
            onFollowup={onFollowup}
            onOpenQuote={onOpenQuote}
            onReportException={onReportException}
            onSendInquiry={onSendInquiry}
          />
        ))}
      </div>
    </section>
  );
}

function PurchaseWorkbenchSupplierProgressRow({
  busy,
  task,
  onOpenQuote,
  onSendInquiry,
  onFollowup,
  onReportException,
}: {
  busy: boolean;
  task: PurchaseWorkbenchSupplierTask;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onSendInquiry?: (task: PurchaseWorkbenchSupplierTask) => void;
  onFollowup?: (task: PurchaseWorkbenchSupplierTask) => void;
  onReportException?: (task: PurchaseWorkbenchSupplierTask) => void;
}) {
  const row = supplierProgressRowView({
    canFollowup: Boolean(onFollowup),
    canReportException: Boolean(onReportException),
    canSendInquiry: Boolean(onSendInquiry),
    task,
  });
  const acceptedAction = row.action.kind === "accepted" ? row.action : null;
  const labelAction = row.action.kind === "label" ? row.action : null;
  const canSendInquiry = row.action.kind === "inquiry" && onSendInquiry;
  const alreadyInquired = row.action.kind === "inquired";
  const quoteNotification = row.action.kind === "quote" ? row.action.notification : null;
  return (
    <div className="purchase-workbench-supplier-row">
      <div>
        <strong>{task.supplierName}</strong>
        <span>{row.supplierMeta}</span>
      </div>
      <div>
        <strong>{task.statusLabel}</strong>
        <span>{row.replyLabel}</span>
      </div>
      <div>
        <strong>{row.priceLabel}</strong>
        <span>{row.deliveryLabel}</span>
      </div>
      {acceptedAction ? (
        <div className="purchase-workbench-supplier-actions">
          {acceptedAction.canFollowup && onFollowup ? (
            <button
              className="workflow-secondary-button compact"
              disabled={busy}
              type="button"
              onClick={() => onFollowup(task)}
            >
              <Send size={14} />
              <span>跟单</span>
            </button>
          ) : null}
          {acceptedAction.canReportException && onReportException ? (
            <button
              className="workflow-secondary-button compact danger"
              disabled={busy}
              type="button"
              onClick={() => onReportException(task)}
            >
              <AlertTriangle size={14} />
              <span>异常上报</span>
            </button>
          ) : null}
        </div>
      ) : labelAction ? (
        <span className="purchase-workbench-supplier-placeholder">{labelAction.label}</span>
      ) : quoteNotification ? (
        <button
          className="workflow-secondary-button compact"
          type="button"
          onClick={() => onOpenQuote(quoteNotification)}
        >
          <Eye size={14} />
          <span>查看明细</span>
        </button>
      ) : canSendInquiry ? (
        <button
          className="workflow-secondary-button compact"
          disabled={busy}
          type="button"
          onClick={() => onSendInquiry(task)}
        >
          <Send size={14} />
          <span>询价</span>
        </button>
      ) : alreadyInquired ? (
        <span className="purchase-workbench-supplier-placeholder">已询价</span>
      ) : (
        <span className="purchase-workbench-supplier-placeholder">-</span>
      )}
    </div>
  );
}

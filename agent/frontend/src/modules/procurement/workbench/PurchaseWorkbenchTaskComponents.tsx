import { Send } from "lucide-react";
import type { BuyerProcurementTask } from "@/lib/api";
import type {
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchAction,
  PurchaseWorkbenchGroup,
} from "./types";
import { purchaseWorkbenchTaskComponents } from "./purchaseWorkbenchTaskComponentModel";
import { PurchaseWorkbenchSplitTaskCard } from "./PurchaseWorkbenchSplitTaskCard";

export function PurchaseWorkbenchTaskComponents({
  busy,
  group,
  relatedGroups,
  receiveSites,
  todoOnly = false,
  onAction,
  onPublishSplit,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  todoOnly?: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const components = purchaseWorkbenchTaskComponents(group);
  if (group.statusTone === "pending") {
    return (
      <div className="purchase-workbench-task-components">
        <PurchaseWorkbenchSplitTaskCard
          busy={busy}
          group={group}
          relatedGroups={relatedGroups}
          receiveSites={receiveSites}
          onPublish={onPublishSplit}
        />
      </div>
    );
  }
  return (
    <div className="purchase-workbench-task-components">
      {components.map((component) => (
        <section className="purchase-workbench-task-card" data-kind={component.kind} key={component.kind}>
          <div className="purchase-workbench-task-card-main">
            <div className="purchase-workbench-task-card-title">
              <strong>{component.title}</strong>
              <span className="purchase-workbench-status" data-tone={group.statusTone}>
                {component.statusLabel}
              </span>
            </div>
            <p>{component.summary}</p>
            <dl>
              {component.meta.map((item) => (
                <div key={item.label}>
                  <dt>{item.label}</dt>
                  <dd>{item.value || "-"}</dd>
                </div>
              ))}
            </dl>
          </div>
          {todoOnly ? null : (
            <button disabled={busy} type="button" onClick={() => onAction(group, component.action)}>
              <Send size={14} />
              <span>{component.actionLabel}</span>
            </button>
          )}
        </section>
      ))}
    </div>
  );
}

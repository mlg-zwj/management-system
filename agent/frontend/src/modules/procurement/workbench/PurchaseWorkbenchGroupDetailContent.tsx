import type { BuyerProcurementTask } from "@/lib/api";
import type {
  BuyerTaskReceiveSiteOption,
  PurchaseWorkbenchGroup,
} from "./types";
import {
  purchaseWorkbenchGroupFocusItems,
  purchaseWorkbenchGroupFocusTitle,
  purchaseWorkbenchGroupReceiveLabel,
  purchaseWorkbenchGroupSupplierLabel,
} from "./purchaseWorkbenchGroupDisplayModel";
import { PurchaseDrawingPreviewButton } from "./PurchaseDrawingPreview";
import { PurchaseWorkbenchSplitTaskCard } from "./PurchaseWorkbenchSplitTaskCard";

export function PurchaseWorkbenchGroupDetailContent({
  busy,
  group,
  relatedGroups,
  receiveSites,
  showSplitPanel,
  onPublishSplit,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  showSplitPanel: boolean;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const focusItems = purchaseWorkbenchGroupFocusItems(group);
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  const receiveLabel = purchaseWorkbenchGroupReceiveLabel(group);
  const reason = group.routeReason;
  if (showSplitPanel) {
    return (
      <div className="purchase-workbench-detail-content">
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
    <div className="purchase-workbench-detail-content">
      <div className="purchase-workbench-focus">
        <div className="purchase-workbench-focus-title">
          <span>{purchaseWorkbenchGroupFocusTitle(group)}</span>
          <strong>{group.nextStepLabel}</strong>
        </div>
        <dl>
          {focusItems.map((item) => (
            <div key={item.label}>
              <dt>{item.label}</dt>
              <dd>{item.value || "-"}</dd>
            </div>
          ))}
        </dl>
        {reason ? <p>{reason}</p> : null}
      </div>
      {group.details.length > 0 ? (
        <table className="purchase-workbench-detail-table">
          <thead>
            {group.statusTone === "pending" ? (
              <tr>
                <th>物料</th>
                <th>数量/规格</th>
                <th>拆单依据</th>
                <th>收货点</th>
              </tr>
            ) : group.statusTone === "active" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>询价对象</th>
                <th>状态/截止</th>
              </tr>
            ) : group.statusTone === "success" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>供应商/报价</th>
                <th>当前决策</th>
              </tr>
            ) : group.statusTone === "accepting" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>供应商</th>
                <th>接单状态</th>
              </tr>
            ) : (
              <tr>
                <th>物料</th>
                <th>总数</th>
                <th>已发</th>
                <th>已入</th>
              </tr>
            )}
          </thead>
          <tbody>
            {group.details.map((detail, index) => (
              <tr key={`${group.id}:${detail.id}:${index}`}>
                <td>
                  <strong>{detail.itemName}</strong>
                  <span>
                    {[detail.partNo, detail.moldNo]
                      .filter(Boolean)
                      .join(" / ") || "-"}
                  </span>
                  <PurchaseDrawingPreviewButton source={detail} />
                </td>
                {group.statusTone === "pending" ? (
                  <>
                    <td>
                      <strong>{detail.quantityLabel}</strong>
                      <span>{detail.specification}</span>
                    </td>
                    <td>
                      <strong>{detail.splitTypeLabel}</strong>
                      <span>{detail.materialTypeLabel}</span>
                    </td>
                    <td>
                      <strong>{detail.receiveSiteName ?? receiveLabel}</strong>
                      <span>{group.routeStatusLabel ?? "确认后判定"}</span>
                    </td>
                  </>
                ) : group.statusTone === "active" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.orderSupplierIds?.length ? `${group.orderSupplierIds.length} 个供应商任务` : "-"}</span>
                    </td>
                    <td>
                      <strong>{detail.statusLabel}</strong>
                      <span>{group.deadlineLabel ?? "未同步截止"}</span>
                    </td>
                  </>
                ) : group.statusTone === "success" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.priceStatusLabel ?? "待确认"}</span>
                    </td>
                    <td>
                      <strong>{group.routeStatusLabel ?? detail.statusLabel}</strong>
                      <span>{group.routeReason ?? group.nextStepLabel}</span>
                    </td>
                  </>
                ) : group.statusTone === "accepting" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.dispatchIds?.join("、") || "未同步派发ID"}</span>
                    </td>
                    <td>
                      <strong>{detail.statusLabel}</strong>
                      <span>{group.nextStepLabel}</span>
                    </td>
                  </>
                ) : (
                  <>
                    <td>{detail.totalQuantityLabel}</td>
                    <td>
                      <strong>{detail.deliveredQuantityLabel}</strong>
                      <span>{detail.statusLabel}</span>
                    </td>
                    <td>
                      <strong>{detail.inboundQuantityLabel}</strong>
                      <span>{detail.warehouseStatusLabel}</span>
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="purchase-workbench-detail-empty">
          当前订单未同步到逐项明细，可先用物料会话继续追问。
        </div>
      )}
    </div>
  );
}

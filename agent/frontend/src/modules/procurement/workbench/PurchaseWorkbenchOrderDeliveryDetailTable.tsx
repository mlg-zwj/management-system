import type { PurchaseWorkbenchDetail } from "./types";
import { PurchaseDrawingPreviewButton } from "./PurchaseDrawingPreview";

export function PurchaseWorkbenchOrderDeliveryDetailTable({ details }: { details: PurchaseWorkbenchDetail[] }) {
  if (details.length === 0) {
    return <div className="purchase-workbench-detail-empty">当前订单未同步到发货明细。</div>;
  }
  return (
    <div className="purchase-workbench-order-delivery">
      <table className="purchase-workbench-detail-table">
        <thead>
          <tr>
            <th>物料</th>
            <th>总数</th>
            <th>已发</th>
            <th>已入</th>
          </tr>
        </thead>
        <tbody>
          {details.map((detail, index) => (
            <tr key={`${detail.id}:${index}`}>
              <td>
                <strong>{detail.itemName}</strong>
                <span>{[detail.partNo, detail.moldNo].filter(Boolean).join(" / ") || detail.specification}</span>
                <PurchaseDrawingPreviewButton source={detail} />
              </td>
              <td>{detail.totalQuantityLabel}</td>
              <td>
                <strong>{detail.deliveredQuantityLabel}</strong>
                <span>{detail.statusLabel}</span>
              </td>
              <td>
                <strong>{detail.inboundQuantityLabel}</strong>
                <span>{detail.warehouseStatusLabel}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

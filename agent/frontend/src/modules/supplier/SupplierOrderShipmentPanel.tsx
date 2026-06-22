"use client";

import type { FormEvent } from "react";
import { Loader2, Truck } from "lucide-react";

import type { SupplierShipmentOption } from "@/lib/api";

import {
  formatDateTime,
  formatNumber,
  text,
} from "./supplierOrderSessionModel";
import {
  shipmentOptionKey,
  shipmentOptionLabel,
  shipmentOptionRemaining,
  shipmentRecordDetails,
  shipmentRecordNo,
  shipmentRecordPayload,
  shipmentRecordQr,
  shipmentRecordQuantity,
} from "./supplierOrderShipmentModel";

type SupplierOrderShipmentPanelProps = {
  canShip: boolean;
  onSelectAllShipmentOptions: (selected: boolean) => void;
  onShipmentExpectedArrivalChange: (value: string) => void;
  onShipmentLogisticsNoChange: (value: string) => void;
  onShipmentQtyChange: (key: string, value: string) => void;
  onShipmentRemarkChange: (value: string) => void;
  onShipmentSelectionChange: (key: string, selected: boolean) => void;
  onSubmitShipment: (event: FormEvent<HTMLFormElement>) => void;
  selectedShipmentCount: number;
  selectedShipmentQuantity: number;
  shipmentExpectedArrival: string;
  shipmentLoading: boolean;
  shipmentLogisticsNo: string;
  shipmentOptions: SupplierShipmentOption[];
  shipmentQty: Record<string, string>;
  shipmentRecords: Record<string, unknown>[];
  shipmentRemark: string;
  shipmentSelection: Record<string, boolean>;
  submitting: boolean;
};

export function SupplierOrderShipmentPanel({
  canShip,
  onSelectAllShipmentOptions,
  onShipmentExpectedArrivalChange,
  onShipmentLogisticsNoChange,
  onShipmentQtyChange,
  onShipmentRemarkChange,
  onShipmentSelectionChange,
  onSubmitShipment,
  selectedShipmentCount,
  selectedShipmentQuantity,
  shipmentExpectedArrival,
  shipmentLoading,
  shipmentLogisticsNo,
  shipmentOptions,
  shipmentQty,
  shipmentRecords,
  shipmentRemark,
  shipmentSelection,
  submitting,
}: SupplierOrderShipmentPanelProps) {
  return (
    <>
      {shipmentRecords.length > 0 ? (
        <section className="supplier-action-section">
          <div className="supplier-section-header">
            <div>
              <h3>已发货记录</h3>
              <span>发货回执已生成，后续等待仓库到货确认。</span>
            </div>
          </div>
          <div className="supplier-session-detail-table">
            <div className="supplier-session-table-scroll">
              <table className="supplier-session-table">
                <thead>
                  <tr>
                    <th>发货单</th>
                    <th>明细数</th>
                    <th>数量</th>
                    <th>预计到货</th>
                    <th>物流/车牌</th>
                    <th>备注</th>
                  </tr>
                </thead>
                <tbody>
                  {shipmentRecords.map((record, index) => {
                    const payload = shipmentRecordPayload(record);
                    const details = shipmentRecordDetails(record);
                    const qr = shipmentRecordQr(record);
                    return (
                      <tr key={`${shipmentRecordNo(record)}:${index}`}>
                        <td>
                          <div>{shipmentRecordNo(record)}</div>
                          {qr.url ? <small>{qr.url}{qr.version ? ` / v${qr.version}` : ""}</small> : null}
                        </td>
                        <td>{details.length}</td>
                        <td>{shipmentRecordQuantity(record)}</td>
                        <td>{formatDateTime(payload.expectedArrivalTime) ?? "-"}</td>
                        <td>{text(payload.logisticsNo, "-")}</td>
                        <td>{text(payload.remark, "-")}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      ) : null}

      {canShip ? (
        <form className="supplier-action-section" onSubmit={onSubmitShipment}>
          <div className="supplier-section-header">
            <div>
              <h3>发货登记</h3>
              <span>勾选本次发货零件，填写数量后生成发货单并推送仓库。</span>
            </div>
            <div className="supplier-shipment-toolbar">
              <strong>
                {shipmentLoading
                  ? "读取可发货明细"
                  : `已选 ${selectedShipmentCount}${selectedShipmentQuantity > 0 ? ` / 数量 ${selectedShipmentQuantity}` : ""}`}
              </strong>
              <button
                className="workflow-secondary-button"
                disabled={shipmentLoading || submitting || shipmentOptions.length === 0}
                type="button"
                onClick={() => onSelectAllShipmentOptions(true)}
              >
                全选可发
              </button>
              <button
                className="workflow-secondary-button"
                disabled={shipmentLoading || submitting || selectedShipmentCount === 0}
                type="button"
                onClick={() => onSelectAllShipmentOptions(false)}
              >
                清空
              </button>
            </div>
          </div>
          <div className="workflow-inline-fields">
            <input
              placeholder="物流单号/车牌，可选"
              value={shipmentLogisticsNo}
              onChange={(event) => onShipmentLogisticsNoChange(event.target.value)}
            />
            <input
              placeholder="预计到货时间，如 2026-06-13 15:00"
              value={shipmentExpectedArrival}
              onChange={(event) => onShipmentExpectedArrivalChange(event.target.value)}
            />
          </div>
          <input
            className="workflow-full-input"
            placeholder="发货备注"
            value={shipmentRemark}
            onChange={(event) => onShipmentRemarkChange(event.target.value)}
          />
          {shipmentLoading ? (
            <div className="supplier-shipment-empty">正在读取可发货明细。</div>
          ) : shipmentOptions.length > 0 ? (
            <div className="supplier-shipment-list">
              {shipmentOptions.map((row) => {
                const key = shipmentOptionKey(row);
                const remaining = shipmentOptionRemaining(row);
                const checked = Boolean(shipmentSelection[key]);
                return (
                  <div className="supplier-shipment-card" data-selected={checked ? "true" : "false"} key={key}>
                    <label className="supplier-shipment-check">
                      <input
                        aria-label={`选择 ${shipmentOptionLabel(row)} 发货`}
                        checked={checked}
                        className="supplier-shipment-checkbox"
                        disabled={remaining <= 0 || submitting}
                        type="checkbox"
                        onChange={(event) => onShipmentSelectionChange(key, event.target.checked)}
                      />
                      <span>选择</span>
                    </label>
                    <div className="supplier-shipment-card-main">
                      <strong>{shipmentOptionLabel(row)}</strong>
                      <span>{text(row.specification ?? row.materialMark, "未返回规格")}</span>
                      <span>收货点：{text(row.receiveSiteName ?? row.receiverPartnerName, "-")}</span>
                    </div>
                    <div className="supplier-shipment-card-side">
                      <span>剩余可发 {formatNumber(remaining) ?? "0"}</span>
                      <input
                        aria-label={`${shipmentOptionLabel(row)} 本次发货数量`}
                        className="supplier-shipment-qty"
                        disabled={!checked || remaining <= 0 || submitting}
                        inputMode="decimal"
                        value={shipmentQty[key] ?? ""}
                        onChange={(event) => onShipmentQtyChange(key, event.target.value)}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="supplier-shipment-empty">当前没有剩余可发明细。</div>
          )}
          <button
            className="workflow-primary-button"
            disabled={submitting || shipmentLoading || selectedShipmentCount === 0}
            type="submit"
          >
            {submitting ? <Loader2 className="spin" size={16} /> : <Truck size={16} />}
            <span>登记发货</span>
          </button>
        </form>
      ) : null}
    </>
  );
}

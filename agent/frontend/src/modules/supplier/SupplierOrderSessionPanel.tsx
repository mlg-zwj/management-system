"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  Loader2,
  XCircle,
} from "lucide-react";
import {
  createSupplierShipment,
  listSupplierShipmentOptions,
  replySupplierOrder,
  type ProcurementOrderAssignment,
  type SupplierShipmentDetailInput,
  type SupplierShipmentOption,
  type SupplierOrderReplyInput,
} from "@/lib/api";
import {
  compactValue,
  detailColumns,
  detailDisplayRecord,
  detailsFrom,
  detailTotals,
  existingLinePrices,
  formatDateTime,
  numberOrNull,
  orderDeliveryDate,
  orderStatusLabel,
  orderStatusTone,
  orderTaskHint,
  text,
} from "./supplierOrderSessionModel";
import {
  shipmentOptionKey,
  shipmentOptionLabel,
  shipmentOptionRemaining,
  shipmentQtyDefaults,
  shipmentRowsFrom,
  shipmentSelectionDefaults,
} from "./supplierOrderShipmentModel";
import { SupplierOrderHeader } from "./SupplierOrderHeader";
import { SupplierOrderShipmentPanel } from "./SupplierOrderShipmentPanel";

export function SupplierOrderSessionPanel({
  assignment,
  onOpenExceptionReport,
}: {
  assignment: ProcurementOrderAssignment;
  onOpenExceptionReport?: (assignment: ProcurementOrderAssignment) => void;
}) {
  const [order, setOrder] = useState(assignment);
  const [linePrices, setLinePrices] = useState<string[]>([]);
  const [finalPrice, setFinalPrice] = useState("");
  const [remark, setRemark] = useState("");
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [shipmentOptions, setShipmentOptions] = useState<SupplierShipmentOption[]>([]);
  const [shipmentSelection, setShipmentSelection] = useState<Record<string, boolean>>({});
  const [shipmentQty, setShipmentQty] = useState<Record<string, string>>({});
  const [shipmentLogisticsNo, setShipmentLogisticsNo] = useState("");
  const [shipmentExpectedArrival, setShipmentExpectedArrival] = useState("");
  const [shipmentRemark, setShipmentRemark] = useState("");
  const [shipmentLoading, setShipmentLoading] = useState(false);

  const rows = detailsFrom(order);
  const detailRecords = rows.map((detail, index) => detailDisplayRecord(detail, index));
  const detailColumnKeys = detailColumns(detailRecords);
  const requiresPrice = order.payload.requiresPrice !== false;
  const canReply = requiresPrice
    ? ["published", "quoted", "rejected"].includes(order.status)
    : order.status === "published";
  const canReportException = order.status === "accepted";
  const canShip = ["accepted", "exception_reported"].includes(order.status);
  const linePricePayload = rows.map((detail, index) => ({
    detailIndex: index + 1,
    materialName: text(detail.materialName ?? detail.partName, ""),
    specification: text(detail.specification, ""),
    quantity: detail.quantity as number | string | null | undefined,
    quotedPrice: numberOrNull(linePrices[index] ?? ""),
  }));
  const lineTotal = linePricePayload.reduce(
    (sum, item) => sum + (item.quotedPrice ?? 0),
    0,
  );
  const totals = detailTotals(rows);
  const showReplyForm = canReply;
  const showExceptionForm = canReportException;
  const statusTone = orderStatusTone(order.status);
  const shipmentRecords = shipmentRowsFrom(order);
  const selectedShipmentCount = shipmentOptions.filter(
    (row) => shipmentSelection[shipmentOptionKey(row)],
  ).length;
  const selectedShipmentQuantity = shipmentOptions.reduce((sum, row) => {
    if (!shipmentSelection[shipmentOptionKey(row)]) {
      return sum;
    }
    return sum + (numberOrNull(shipmentQty[shipmentOptionKey(row)] ?? "") ?? 0);
  }, 0);

  useEffect(() => {
    const rows = detailsFrom(assignment);
    setOrder(assignment);
    setLinePrices(existingLinePrices(assignment, rows));
    setFinalPrice(
      assignment.reply?.finalConfirmedPrice === null ||
        assignment.reply?.finalConfirmedPrice === undefined
        ? ""
        : String(assignment.reply.finalConfirmedPrice),
    );
    setRemark(text(assignment.reply?.remark, ""));
    setNotice("");
    setShipmentOptions([]);
    setShipmentSelection({});
    setShipmentQty({});
    setShipmentLogisticsNo("");
    setShipmentExpectedArrival("");
    setShipmentRemark("");
  }, [assignment]);

  useEffect(() => {
    let cancelled = false;
    if (!canShip) {
      setShipmentOptions([]);
      setShipmentSelection({});
      setShipmentQty({});
      setShipmentLoading(false);
      return () => {
        cancelled = true;
      };
    }
    setShipmentLoading(true);
    void listSupplierShipmentOptions(order.id)
      .then((result) => {
        if (cancelled) {
          return;
        }
        setShipmentOptions(result.rows);
        setShipmentSelection((current) => shipmentSelectionDefaults(result.rows, current));
        setShipmentQty((current) => shipmentQtyDefaults(result.rows, current));
      })
      .catch((error) => {
        if (!cancelled) {
          setShipmentOptions([]);
          setShipmentSelection({});
          setShipmentQty({});
          setNotice(error instanceof Error ? error.message : "读取 ERP 可发货明细失败。");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setShipmentLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [canShip, order.id]);

  function setLinePrice(index: number, value: string) {
    setLinePrices((current) => {
      const next = [...current];
      next[index] = value;
      return next;
    });
  }

  function setAllShipmentOptions(selected: boolean) {
    setShipmentSelection(() => {
      const next: Record<string, boolean> = {};
      for (const row of shipmentOptions) {
        next[shipmentOptionKey(row)] = selected && shipmentOptionRemaining(row) > 0;
      }
      return next;
    });
  }

  function setShipmentOptionSelected(key: string, selected: boolean) {
    setShipmentSelection((current) => ({
      ...current,
      [key]: selected,
    }));
  }

  function setShipmentQuantity(key: string, value: string) {
    setShipmentQty((current) => ({
      ...current,
      [key]: value,
    }));
  }

  async function submitReply(accepted: boolean) {
    if (!canReply) {
      setNotice("当前订单状态不允许重复提交回复。");
      return;
    }
    const finalPriceValue = numberOrNull(finalPrice) ?? (lineTotal > 0 ? lineTotal : null);
    if (accepted && requiresPrice && finalPriceValue === null) {
      setNotice("该订单未带价格，请填写最终报价。");
      return;
    }
    setSubmitting(true);
    setNotice("");
    try {
      const replyPayload: SupplierOrderReplyInput = {
        accepted,
        remark: remark.trim() || null,
        ...(requiresPrice
          ? {
              finalConfirmedPrice: finalPriceValue,
              linePrices: linePricePayload,
            }
          : {}),
      };
      const updated = await replySupplierOrder(order.id, replyPayload);
      setOrder(updated);
      setNotice(
        accepted
          ? requiresPrice
            ? "报价已提交，等待采购员截单或询价截止后统一比价。"
            : "接单确认已提交。"
          : "拒单回复已提交。",
      );
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "供应商回复提交失败。");
    } finally {
      setSubmitting(false);
    }
  }

  async function submitShipment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canShip) {
      setNotice("只有已接单订单可以登记发货。");
      return;
    }
    const detailList: SupplierShipmentDetailInput[] = [];
    let firstRow: SupplierShipmentOption | null = null;
    for (const row of shipmentOptions) {
      const key = shipmentOptionKey(row);
      if (!shipmentSelection[key]) {
        continue;
      }
      const qty = numberOrNull(shipmentQty[key] ?? "");
      const remaining = shipmentOptionRemaining(row);
      if (qty === null || qty <= 0) {
        setNotice(`请填写 ${shipmentOptionLabel(row)} 的本次发货数量。`);
        return;
      }
      if (remaining > 0 && qty > remaining) {
        setNotice(`${shipmentOptionLabel(row)} 本次发货数量不能超过剩余可发 ${remaining}。`);
        return;
      }
      firstRow ??= row;
      detailList.push({
        purchaseOrderDetailId: row.orderDetailId,
        sourceDirectDeliveryId: row.sourceDirectDeliveryId ?? null,
        deliveryQty: qty,
        materialNo: row.materialNo ?? null,
        materialName: row.materialName ?? null,
        materialMark: row.materialMark ?? null,
        specification: row.specification ?? null,
        unit: row.unit ?? null,
        moldNo: row.moldNo ?? null,
        partNo: row.partNo ?? null,
        partName: row.partName ?? null,
        receiveMode: row.receiveMode ?? null,
        receiveSiteId: row.receiveSiteId ?? null,
        receiveSiteName: row.receiveSiteName ?? null,
        receiveSiteType: row.receiveSiteType ?? null,
        receiverPartnerId: row.receiverPartnerId ?? null,
        receiverPartnerName: row.receiverPartnerName ?? null,
        receiverAddress: row.receiverAddress ?? null,
        remark: shipmentRemark.trim() || null,
      });
    }
    if (detailList.length === 0 || !firstRow) {
      setNotice("请至少勾选一条本次发货明细。");
      return;
    }
    setSubmitting(true);
    setNotice("");
    try {
      const result = await createSupplierShipment(order.id, {
        logisticsNo: shipmentLogisticsNo.trim() || null,
        expectedArrivalTime: shipmentExpectedArrival.trim() || null,
        receiveMode: firstRow.receiveMode ?? null,
        receiveSiteId: firstRow.receiveSiteId ?? null,
        receiveSiteName: firstRow.receiveSiteName ?? null,
        receiveSiteType: firstRow.receiveSiteType ?? null,
        receiverPartnerId: firstRow.receiverPartnerId ?? null,
        receiverPartnerName: firstRow.receiverPartnerName ?? null,
        receiverAddress: firstRow.receiverAddress ?? null,
        remark: shipmentRemark.trim() || null,
        detailList,
      });
      setOrder(result.order);
      setShipmentLogisticsNo("");
      setShipmentExpectedArrival("");
      setShipmentRemark("");
      try {
        const refreshed = await listSupplierShipmentOptions(result.order.id);
        setShipmentOptions(refreshed.rows);
        setShipmentSelection(shipmentSelectionDefaults(refreshed.rows));
        setShipmentQty(shipmentQtyDefaults(refreshed.rows));
      } catch {
        setShipmentOptions([]);
        setShipmentSelection({});
        setShipmentQty({});
      }
      setNotice("发货登记已提交 ERP，仓库会收到到货提醒。");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "发货登记提交失败。");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="workflow-action-panel supplier-session-panel">
      <SupplierOrderHeader
        detailCount={rows.length}
        order={order}
        requiresPrice={requiresPrice}
        statusTone={statusTone}
      />

      <section className="supplier-action-section supplier-detail-section">
        <div className="supplier-section-header">
          <div>
            <h3>料单明细</h3>
            <span>
              共 {rows.length} 条{totals.quantity ? `，数量 ${totals.quantity}` : ""}
              {totals.weight ? `，重量 ${totals.weight}` : ""}
              {totals.amount ? `，小计合计 ${totals.amount}` : ""}
            </span>
          </div>
          <strong>{requiresPrice ? "逐项填价" : "核对后接单"}</strong>
        </div>
        <div className="supplier-session-detail-table" data-rich="true">
          <div className="supplier-session-table-scroll">
            <table className="supplier-session-table">
              <thead>
                <tr>
                  {detailColumnKeys.map((key) => (
                    <th key={key}>{key}</th>
                  ))}
                  {requiresPrice ? <th>报价</th> : null}
                </tr>
              </thead>
              <tbody>
                {detailRecords.length > 0 ? (
                  detailRecords.map((detail, index) => (
                    <tr key={`${text(detail["物料名称"] ?? detail["零件"], "row")}:${index}`}>
                      {detailColumnKeys.map((key) => (
                        <td key={key}>{compactValue(key, detail[key])}</td>
                      ))}
                      {requiresPrice ? (
                        <td>
                          <input
                            inputMode="decimal"
                            placeholder="报价"
                            disabled={!canReply}
                            value={linePrices[index] ?? ""}
                            onChange={(event) => setLinePrice(index, event.target.value)}
                          />
                        </td>
                      ) : null}
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={detailColumnKeys.length + (requiresPrice ? 1 : 0) || 1}>
                      当前订单没有返回明细。
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {showReplyForm ? (
        <section className="supplier-action-section supplier-reply-section">
          <div className="supplier-section-header">
            <div>
              <h3>{requiresPrice ? "报价回复" : "接单回复"}</h3>
              <span>{requiresPrice ? "报价保存后继续等待其他供应商；采购截单或询价到期后统一比价。" : "接单后系统会把确认结果回传 ERP，并沿用订单交期。"}</span>
            </div>
          </div>
          {requiresPrice ? (
            <>
              <div className="workflow-supplier-summary">
                <strong>要求交期</strong>
                <span>{formatDateTime(orderDeliveryDate(order)) ?? text(orderDeliveryDate(order), "ERP 未返回")}</span>
              </div>
              <div className="workflow-inline-fields single">
              <input
                inputMode="decimal"
                placeholder={lineTotal > 0 ? `最终报价，默认 ${lineTotal}` : "最终报价"}
                disabled={!canReply}
                value={finalPrice}
                onChange={(event) => setFinalPrice(event.target.value)}
              />
              </div>
            </>
          ) : (
            <div className="workflow-supplier-summary">
              <strong>订单交期</strong>
              <span>{formatDateTime(orderDeliveryDate(order)) ?? text(orderDeliveryDate(order), "ERP 未返回")}</span>
            </div>
          )}
          <input
            className="workflow-full-input"
            placeholder="备注"
            disabled={!canReply}
            value={remark}
            onChange={(event) => setRemark(event.target.value)}
          />
          <div className="workflow-actions">
            <button
              className="workflow-secondary-button"
              disabled={submitting || !canReply}
              onClick={() => void submitReply(false)}
              type="button"
            >
              <XCircle size={16} />
              <span>拒单</span>
            </button>
            <button
              className="workflow-primary-button"
              disabled={submitting || !canReply}
              onClick={() => void submitReply(true)}
              type="button"
            >
              {submitting ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
              <span>{requiresPrice ? "提交报价" : "确认接单"}</span>
            </button>
          </div>
        </section>
      ) : (
        <section className="supplier-state-note" data-tone={statusTone}>
          {statusTone === "done" ? <Check size={17} /> : <AlertTriangle size={17} />}
          <div>
            <strong>{orderStatusLabel(order.status)}</strong>
            <span>{orderTaskHint(order, requiresPrice)}</span>
          </div>
        </section>
      )}

      <SupplierOrderShipmentPanel
        canShip={canShip}
        onSelectAllShipmentOptions={setAllShipmentOptions}
        onShipmentExpectedArrivalChange={setShipmentExpectedArrival}
        onShipmentLogisticsNoChange={setShipmentLogisticsNo}
        onShipmentQtyChange={setShipmentQuantity}
        onShipmentRemarkChange={setShipmentRemark}
        onShipmentSelectionChange={setShipmentOptionSelected}
        onSubmitShipment={submitShipment}
        selectedShipmentCount={selectedShipmentCount}
        selectedShipmentQuantity={selectedShipmentQuantity}
        shipmentExpectedArrival={shipmentExpectedArrival}
        shipmentLoading={shipmentLoading}
        shipmentLogisticsNo={shipmentLogisticsNo}
        shipmentOptions={shipmentOptions}
        shipmentQty={shipmentQty}
        shipmentRecords={shipmentRecords}
        shipmentRemark={shipmentRemark}
        shipmentSelection={shipmentSelection}
        submitting={submitting}
      />

      {showExceptionForm ? (
        <section className="supplier-action-section supplier-detail-section">
          <div className="supplier-section-header">
            <div>
              <h3>异常上报</h3>
              <span>点击后会在对话中生成可编辑的采购异常上报卡片。</span>
            </div>
            <button
              className="workflow-secondary-button danger"
              disabled={!canReportException || !onOpenExceptionReport}
              type="button"
              onClick={() => onOpenExceptionReport?.(order)}
            >
              <AlertTriangle size={16} />
              <span>异常上报</span>
            </button>
          </div>
        </section>
      ) : null}

      {notice ? <div className="settings-notice">{notice}</div> : null}
    </section>
  );
}

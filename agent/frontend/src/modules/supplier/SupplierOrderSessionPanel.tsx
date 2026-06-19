"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  ClipboardList,
  Clock,
  FileText,
  Loader2,
  Truck,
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
  candidateSuppliersFrom,
  compactValue,
  detailColumns,
  detailDisplayRecord,
  detailsFrom,
  detailTotals,
  existingLinePrices,
  formatDateTime,
  formatNumber,
  isEmpty,
  isRecord,
  numberOrNull,
  orderDeliveryDate,
  orderNo,
  orderStatusLabel,
  orderStatusTone,
  orderTaskHint,
  orderTaskTitle,
  text,
} from "./supplierOrderSessionModel";
import {
  shipmentOptionKey,
  shipmentOptionLabel,
  shipmentOptionRemaining,
  shipmentQtyDefaults,
  shipmentRecordDetails,
  shipmentRecordNo,
  shipmentRecordPayload,
  shipmentRecordQuantity,
  shipmentRowsFrom,
  shipmentSelectionDefaults,
} from "./supplierOrderShipmentModel";

function orderInfoRows(
  order: ProcurementOrderAssignment,
  detailCount: number,
): Array<{ label: string; value: unknown; icon: typeof ClipboardList; accent?: boolean }> {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const sourceFile = isRecord(orderPayload.sourceFile) ? orderPayload.sourceFile : {};
  const candidateSuppliers = candidateSuppliersFrom(order);
  const requiresPrice = order.payload.requiresPrice !== false;
  const deliveryDate = orderDeliveryDate(order);
  const rows: Array<{ label: string; value: unknown; icon: typeof ClipboardList; accent?: boolean }> = [
    { label: "当前供应商", value: `${order.supplierCode} / ${order.supplierName}`, icon: Truck },
    { label: "来源申请", value: order.payload.requestNo ?? order.order?.requestNo, icon: FileText },
    {
      label: "总价",
      value: formatNumber(order.payload.totalPrice ?? orderPayload.totalPrice),
      icon: ClipboardList,
      accent: true,
    },
    {
      label: "截止时间",
      value: formatDateTime(order.deadlineAt ?? orderPayload.quoteExpiresAt),
      icon: Clock,
      accent: order.status === "published",
    },
    {
      label: requiresPrice ? "要求交期" : "订单交期",
      value: formatDateTime(deliveryDate) ?? deliveryDate,
      icon: Clock,
      accent: !requiresPrice,
    },
    { label: "明细数", value: `${detailCount} 条`, icon: ClipboardList },
    {
      label: "候选范围",
      value: candidateSuppliers.length ? `${candidateSuppliers.length} 家供应商` : null,
      icon: Truck,
    },
    { label: "发布时间", value: formatDateTime(order.publishedAt), icon: Clock },
    { label: "源文件", value: order.order?.sourceFilename ?? sourceFile.filename, icon: FileText },
  ];
  return rows.filter((item) => !isEmpty(item.value));
}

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
      <div className="supplier-order-hero" data-tone={statusTone}>
        <div className="supplier-order-hero-main">
          <div className="supplier-order-kicker">
            <ClipboardList size={17} />
            <span>{orderTaskTitle(requiresPrice)}</span>
          </div>
          <h2>{orderNo(order)}</h2>
          <p>{orderTaskHint(order, requiresPrice)}</p>
          <div className="supplier-order-tags">
            <span>{text(order.payload.orderType, "采购单")}</span>
            <span>{requiresPrice ? "需供应商报价" : "ERP 已带价"}</span>
            <span>优先级 {text(order.payload.supplierPriorityIndex ?? order.priorityIndex)}</span>
          </div>
        </div>
        <div className="supplier-order-status">
          <span>当前状态</span>
          <strong>{orderStatusLabel(order.status)}</strong>
        </div>
      </div>

      <div className="supplier-order-info-grid">
        {orderInfoRows(order, rows.length).map(({ accent, icon: Icon, label, value }) => (
          <div className="supplier-order-info-item" data-accent={accent ? "true" : "false"} key={label}>
            <div className="supplier-order-info-icon">
              <Icon size={16} />
            </div>
            <span>{label}</span>
            <strong>{text(value)}</strong>
          </div>
        ))}
      </div>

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

      {shipmentRecords.length > 0 ? (
        <section className="supplier-action-section">
          <div className="supplier-section-header">
            <div>
              <h3>已发货记录</h3>
              <span>ERP 发货回执，后续等待仓库到货确认。</span>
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
                    return (
                      <tr key={`${shipmentRecordNo(record)}:${index}`}>
                        <td>{shipmentRecordNo(record)}</td>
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
        <form className="supplier-action-section" onSubmit={submitShipment}>
          <div className="supplier-section-header">
            <div>
              <h3>发货登记</h3>
              <span>勾选本次发货零件，填写数量后写入 ERP 发货单并推送仓库。</span>
            </div>
            <div className="supplier-shipment-toolbar">
              <strong>
                {shipmentLoading
                  ? "读取 ERP"
                  : `已选 ${selectedShipmentCount}${selectedShipmentQuantity > 0 ? ` / 数量 ${selectedShipmentQuantity}` : ""}`}
              </strong>
              <button
                className="workflow-secondary-button"
                disabled={shipmentLoading || submitting || shipmentOptions.length === 0}
                type="button"
                onClick={() => setAllShipmentOptions(true)}
              >
                全选可发
              </button>
              <button
                className="workflow-secondary-button"
                disabled={shipmentLoading || submitting || selectedShipmentCount === 0}
                type="button"
                onClick={() => setAllShipmentOptions(false)}
              >
                清空
              </button>
            </div>
          </div>
          <div className="workflow-inline-fields">
            <input
              placeholder="物流单号/车牌，可选"
              value={shipmentLogisticsNo}
              onChange={(event) => setShipmentLogisticsNo(event.target.value)}
            />
            <input
              placeholder="预计到货时间，如 2026-06-13 15:00"
              value={shipmentExpectedArrival}
              onChange={(event) => setShipmentExpectedArrival(event.target.value)}
            />
          </div>
          <input
            className="workflow-full-input"
            placeholder="发货备注"
            value={shipmentRemark}
            onChange={(event) => setShipmentRemark(event.target.value)}
          />
          {shipmentLoading ? (
            <div className="supplier-shipment-empty">正在读取 ERP 可发货明细。</div>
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
                        onChange={(event) =>
                          setShipmentSelection((current) => ({
                            ...current,
                            [key]: event.target.checked,
                          }))
                        }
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
                        onChange={(event) =>
                          setShipmentQty((current) => ({
                            ...current,
                            [key]: event.target.value,
                          }))
                        }
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="supplier-shipment-empty">ERP 当前没有剩余可发明细。</div>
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

"use client";

import { FormEvent, useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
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
  detailRequestDetailId,
  detailsFrom,
  existingLinePrices,
  numberOrNull,
  orderDeliveryDate,
  orderStatusTone,
  quoteDetailQuantity,
  quoteLineTotal,
  text,
} from "./supplierOrderSessionModel";
import {
  orderCanReportException,
  orderCanReply,
  orderCanShip,
  orderRequiresPrice,
} from "./supplierOrderActionModel";
import {
  shipmentOptionKey,
  shipmentOptionLabel,
  shipmentOptionRemaining,
  shipmentQtyDefaults,
  shipmentRowsFrom,
  shipmentSelectionDefaults,
} from "./supplierOrderShipmentModel";
import { SupplierOrderDetailPanel } from "./SupplierOrderDetailPanel";
import { SupplierOrderHeader } from "./SupplierOrderHeader";
import { SupplierOrderReplyPanel } from "./SupplierOrderReplyPanel";
import { SupplierOrderShipmentPanel } from "./SupplierOrderShipmentPanel";

export function SupplierOrderSessionPanel({
  assignment,
  onOpenExceptionReport,
  onOrderUpdated,
}: {
  assignment: ProcurementOrderAssignment;
  onOpenExceptionReport?: (assignment: ProcurementOrderAssignment) => void;
  onOrderUpdated?: (assignment: ProcurementOrderAssignment) => void;
}) {
  const [order, setOrder] = useState(assignment);
  const [linePrices, setLinePrices] = useState<string[]>([]);
  const [finalPrice, setFinalPrice] = useState("");
  const [promisedDeliveryDate, setPromisedDeliveryDate] = useState("");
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
  const requiresPrice = orderRequiresPrice(order);
  const canReply = orderCanReply(order);
  const canReportException = orderCanReportException(order);
  const canShip = orderCanShip(order);
  const linePricePayload = rows.map((detail, index) => ({
    requestDetailId: detailRequestDetailId(detail),
    detailIndex: index + 1,
    materialNo: text(detail.materialNo ?? detail.material_no, ""),
    materialName: text(detail.materialName ?? detail.partName, ""),
    specification: text(detail.specification, ""),
    quantity: quoteDetailQuantity(detail),
    quotedPrice: numberOrNull(linePrices[index] ?? ""),
  }));
  const lineTotal = quoteLineTotal(linePricePayload);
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
    setPromisedDeliveryDate(
      dateInputValue(assignment.reply?.promisedDeliveryDate ?? assignment.reply?.deliveryDate ?? orderDeliveryDate(assignment)),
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

  function dateInputValue(value: unknown) {
    const raw = text(value, "");
    if (!raw) {
      return "";
    }
    const datePart = raw.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})/);
    if (datePart) {
      return `${datePart[1]}-${datePart[2].padStart(2, "0")}-${datePart[3].padStart(2, "0")}`;
    }
    const parsed = new Date(raw);
    if (!Number.isNaN(parsed.getTime())) {
      return parsed.toISOString().slice(0, 10);
    }
    return raw.slice(0, 10);
  }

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
          setNotice(error instanceof Error ? error.message : "读取可发货明细失败。");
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

  function applyUpdatedOrder(updated: ProcurementOrderAssignment) {
    setOrder(updated);
    onOrderUpdated?.(updated);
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
    if (accepted && !promisedDeliveryDate.trim()) {
      setNotice(requiresPrice ? "请填写可交期。" : "请填写供应商承诺交期。");
      return;
    }
    if (!accepted && !remark.trim()) {
      setNotice("拒单必须填写原因。");
      return;
    }
    setSubmitting(true);
    setNotice("");
    try {
      const replyPayload: SupplierOrderReplyInput = {
        accepted,
        promisedDeliveryDate: promisedDeliveryDate.trim() || null,
        deliveryDate: promisedDeliveryDate.trim() || null,
        remark: remark.trim() || null,
        ...(requiresPrice
          ? {
              finalConfirmedPrice: finalPriceValue,
              linePrices: linePricePayload,
            }
          : {}),
      };
      const updated = await replySupplierOrder(order.id, replyPayload);
      applyUpdatedOrder(updated);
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
      applyUpdatedOrder(result.order);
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
      setNotice("发货登记已提交，仓库会收到到货提醒。");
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

      <SupplierOrderDetailPanel
        canReply={canReply}
        linePrices={linePrices}
        onLinePriceChange={setLinePrice}
        requiresPrice={requiresPrice}
        rows={rows}
      />

      <SupplierOrderReplyPanel
        canReply={canReply}
        finalPrice={finalPrice}
        lineTotal={lineTotal}
        onFinalPriceChange={setFinalPrice}
        onPromisedDeliveryDateChange={setPromisedDeliveryDate}
        onRemarkChange={setRemark}
        onSubmitReply={(accepted) => void submitReply(accepted)}
        order={order}
        promisedDeliveryDate={promisedDeliveryDate}
        remark={remark}
        requiresPrice={requiresPrice}
        submitting={submitting}
      />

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

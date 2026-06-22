import type {
  ProcurementOrderAssignment,
  SupplierShipmentOption,
} from "@/lib/api";
import {
  formatNumber,
  isRecord,
  numberValue,
  text,
} from "./supplierOrderSessionModel";

export function shipmentOptionKey(row: SupplierShipmentOption) {
  return `${row.orderDetailId}:${row.sourceDirectDeliveryId ?? "factory"}`;
}

export function shipmentOptionLabel(row: SupplierShipmentOption) {
  return text(row.materialName ?? row.partName ?? row.materialNo, "物料");
}

export function shipmentOptionRemaining(row: SupplierShipmentOption) {
  return (
    numberValue(row.remainingQuantity) ??
    numberValue(row.quantity) ??
    0
  );
}

export function defaultShipmentQty(row: SupplierShipmentOption) {
  const remaining = shipmentOptionRemaining(row);
  return remaining > 0 ? String(remaining) : "";
}

export function shipmentSelectionDefaults(
  rows: SupplierShipmentOption[],
  current: Record<string, boolean> = {},
) {
  const next: Record<string, boolean> = {};
  for (const row of rows) {
    const key = shipmentOptionKey(row);
    next[key] = current[key] ?? false;
  }
  return next;
}

export function shipmentQtyDefaults(
  rows: SupplierShipmentOption[],
  current: Record<string, string> = {},
) {
  const next: Record<string, string> = {};
  for (const row of rows) {
    const key = shipmentOptionKey(row);
    next[key] = current[key] ?? defaultShipmentQty(row);
  }
  return next;
}

export function shipmentRowsFrom(order: ProcurementOrderAssignment) {
  const rows = order.payload.shipments;
  return Array.isArray(rows)
    ? rows.filter((item): item is Record<string, unknown> => isRecord(item))
    : [];
}

export function shipmentRecordPayload(record: Record<string, unknown>) {
  return isRecord(record.payload) ? record.payload : record;
}

export function shipmentRecordDetails(record: Record<string, unknown>) {
  const payload = shipmentRecordPayload(record);
  const details = payload.detailList;
  return Array.isArray(details)
    ? details.filter((item): item is Record<string, unknown> => isRecord(item))
    : [];
}

export function shipmentRecordNo(record: Record<string, unknown>) {
  const erpResult = isRecord(record.erpResult) ? record.erpResult : {};
  const delivery = isRecord(erpResult.delivery) ? erpResult.delivery : {};
  const data = isRecord(erpResult.data) ? erpResult.data : {};
  return text(
    erpResult.deliveryNo ??
      erpResult.delivery_no ??
      delivery.deliveryNo ??
      delivery.delivery_no ??
      data.deliveryNo ??
      data.delivery_no,
    "发货单",
  );
}

export function shipmentRecordQr(record: Record<string, unknown>) {
  const erpResult = isRecord(record.erpResult) ? record.erpResult : {};
  const delivery = isRecord(erpResult.delivery) ? erpResult.delivery : {};
  const data = isRecord(erpResult.data) ? erpResult.data : {};
  return {
    url: text(
      erpResult.qrCodeUrl ??
        erpResult.qr_code_url ??
        delivery.qrCodeUrl ??
        delivery.qr_code_url ??
        data.qrCodeUrl ??
        data.qr_code_url,
      "",
    ),
    version: text(
      erpResult.qrVersion ??
        erpResult.qr_version ??
        delivery.qrVersion ??
        delivery.qr_version ??
        data.qrVersion ??
        data.qr_version,
      "",
    ),
  };
}

export function shipmentRecordQuantity(record: Record<string, unknown>) {
  const quantity = shipmentRecordDetails(record).reduce(
    (sum, item) => sum + (numberValue(item.deliveryQty) ?? 0),
    0,
  );
  return formatNumber(quantity) ?? "0";
}

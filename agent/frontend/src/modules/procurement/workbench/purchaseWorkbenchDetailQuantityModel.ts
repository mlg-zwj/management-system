import {
  firstCompactText,
  firstPositiveNumber,
  firstStrictPositiveNumber,
  formatNumber,
  sumFirstNumberByRow,
} from "./utils";

export const PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS = [
  "inboundQuantity",
  "inbound_quantity",
  "inboundQty",
  "inbound_qty",
  "stockInQuantity",
  "stock_in_quantity",
  "receivedQuantity",
  "received_quantity",
  "receivedQty",
  "received_qty",
  "receiptQuantity",
  "receipt_quantity",
  "warehouseInboundQuantity",
  "warehouse_inbound_quantity",
  "factoryInboundQuantity",
  "factory_inbound_quantity",
  "outsourceCompanyQuantity",
  "outsource_company_quantity",
  "actualInboundQuantity",
  "actual_inbound_quantity",
];

export const PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS = [
  "arrivalQuantity",
  "arrival_quantity",
  "arrivedQuantity",
  "arrived_quantity",
  "arrivalConfirmedQty",
  "arrival_confirmed_qty",
  "confirmedArrivalQty",
  "confirmed_arrival_qty",
  "confirmedArrivalQuantity",
  "confirmed_arrival_quantity",
  "factoryArrivalQuantity",
  "factory_arrival_quantity",
  "outsourceProcessorQuantity",
  "outsource_processor_quantity",
];

export const PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS = [
  "supplierDeliveryQuantity",
  "supplier_delivery_quantity",
  "supplierDeliveredQuantity",
  "supplier_delivered_quantity",
  "factoryDeliveryQuantity",
  "factory_delivery_quantity",
  "outsourceDeliveryQuantity",
  "outsource_delivery_quantity",
  "deliveryQty",
  "delivery_qty",
  "deliveryQuantity",
  "delivery_quantity",
  "deliveredQuantity",
  "delivered_quantity",
  "shipmentQuantity",
  "shipment_quantity",
  "shippedQuantity",
  "shipped_quantity",
];

export const PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS = [
  "totalQuantity",
  "total_quantity",
  "orderQuantity",
  "order_quantity",
  "purchaseQuantity",
  "purchase_quantity",
  "requiredQuantity",
  "required_quantity",
  "demandQuantity",
  "demand_quantity",
  "quantity",
  "qty",
];

export const PURCHASE_WORKBENCH_STOCK_QUANTITY_KEYS = [
  "availableQuantity",
  "available_quantity",
  "stockQuantity",
  "stock_quantity",
  "inventoryQuantity",
  "inventory_quantity",
  "onHandQuantity",
  "on_hand_quantity",
];

export function purchaseWorkbenchProgressTotal(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallbackCount: number,
) {
  return (
    firstStrictPositiveNumber(records, PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS) ??
    sumFirstNumberByRow(details, PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS) ??
    fallbackCount
  );
}

export function purchaseWorkbenchDeliveredTotal(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
) {
  return (
    sumFirstNumberByRow(details, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS) ??
    firstPositiveNumber(records, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS)
  );
}

export function purchaseWorkbenchQuantityLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const quantity =
    firstPositiveNumber(records, [
      "quantity",
      "qty",
      "orderQuantity",
      "order_quantity",
      "purchaseQuantity",
      "purchase_quantity",
      "requiredQuantity",
      "required_quantity",
      "demandQuantity",
      "demand_quantity",
    ]) ?? null;
  const unit = firstCompactText(records, ["unit", "unitName", "unit_name", "measureUnit", "measure_unit"]);
  if (quantity === null) {
    return unit ? `-${unit}` : "-";
  }
  return `${formatNumber(quantity)}${unit ?? ""}`;
}

export function purchaseWorkbenchShortageLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const direct = firstPositiveNumber(records, [
    "shortageQuantity",
    "shortage_quantity",
    "gapQuantity",
    "gap_quantity",
    "lackQuantity",
    "lack_quantity",
    "missingQuantity",
    "missing_quantity",
  ]);
  if (direct !== null) {
    return formatNumber(direct);
  }
  const required = firstPositiveNumber(records, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]);
  const available =
    firstPositiveNumber(records, PURCHASE_WORKBENCH_STOCK_QUANTITY_KEYS) ??
    firstPositiveNumber(records, PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS);
  if (required !== null && available !== null) {
    return formatNumber(Math.max(0, required - available));
  }
  return "-";
}

export function purchaseWorkbenchQuantityMetricLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
  fallback: string,
) {
  const quantity = firstPositiveNumber(records, keys);
  return quantity === null ? fallback : formatNumber(quantity);
}

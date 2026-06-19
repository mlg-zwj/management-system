import {
  compactDisplayText,
  firstCompactText,
  firstPositiveNumber,
  firstStrictPositiveNumber,
  formatNumber,
  getRecord,
  getRecordArray,
  sumFirstNumberByRow,
} from "./utils";

export const PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS = [
  "warehouseStatusLabel",
  "warehouse_status_label",
  "warehouseStatus",
  "warehouse_status",
  "inventoryStatusLabel",
  "inventory_status_label",
  "inventoryStatus",
  "inventory_status",
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "allocationStatusLabel",
  "allocation_status_label",
  "allocationStatus",
  "allocation_status",
  "stockStatusLabel",
  "stock_status_label",
  "stockStatus",
  "stock_status",
  "checkStatusLabel",
  "check_status_label",
  "checkStatus",
  "check_status",
  "qualityStatusLabel",
  "quality_status_label",
  "qualityStatus",
  "quality_status",
];

export const PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS = [
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "stockInStatusLabel",
  "stock_in_status_label",
  "stockInStatus",
  "stock_in_status",
  "receiptStatusLabel",
  "receipt_status_label",
  "receiptStatus",
  "receipt_status",
];

export const PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS = [
  "arrivalStatusLabel",
  "arrival_status_label",
  "arrivalStatus",
  "arrival_status",
  "receiveStatusLabel",
  "receive_status_label",
  "receiveStatus",
  "receive_status",
];

export const PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS = [
  "deliveryStatusLabel",
  "delivery_status_label",
  "deliveryStatus",
  "delivery_status",
  "shipmentStatusLabel",
  "shipment_status_label",
  "shipmentStatus",
  "shipment_status",
  "planStatusLabel",
  "plan_status_label",
  "planStatus",
  "plan_status",
];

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

function hasPurchaseWorkbenchRecordArray(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  return records.some((record) => record && keys.some((key) => getRecordArray(record[key]).length > 0));
}

function normalizedWarehouseStatusText(value: unknown) {
  const text = compactDisplayText(value);
  if (!text) {
    return null;
  }
  const normalized = text.toLowerCase();
  if (["completed", "complete", "done", "inbounded", "stocked", "received"].includes(normalized)) {
    return "已入库";
  }
  if (["partial", "partially_inbound", "partial_inbound", "partially_received"].includes(normalized)) {
    return "部分入库";
  }
  if (["not_shipped", "undelivered", "not_delivered"].includes(normalized) || text === "未发货") {
    return "未发货";
  }
  if (["partial_delivery", "partially_delivered", "partial_shipped"].includes(normalized) || text === "部分发货") {
    return "部分发货，待到货";
  }
  if (["delivered", "delivery_complete", "delivery_completed"].includes(normalized) || text === "已发货完成") {
    return "已发货，待到货";
  }
  if (["arrived", "arrival_confirmed", "received_pending_inbound"].includes(normalized)) {
    return "已到货，待入库";
  }
  if (["shipping", "shipped", "delivering", "delivery_created", "supplier_delivery_created"].includes(normalized)) {
    return "已发货，待到货";
  }
  if (["pending", "created", "draft", "waiting", "not_inbound", "not_received"].includes(normalized)) {
    return "未入库";
  }
  if (normalized === "1") {
    return "已入库";
  }
  if (normalized === "0") {
    return "未入库";
  }
  return text;
}

export function purchaseWorkbenchWarehouseStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  procurementStatusLabel: string,
) {
  const detailRecords = records.length > 0 ? [records[0]] : [];
  const executionRecords = detailRecords.length > 0 ? detailRecords : records;
  const required = firstPositiveNumber(executionRecords, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]) ?? firstPositiveNumber(records, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]);
  const inboundQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS);
  if (inboundQuantity !== null && inboundQuantity > 0) {
    if (required !== null && inboundQuantity < required) {
      return `部分入库 ${formatNumber(inboundQuantity)}/${formatNumber(required)}`;
    }
    return `已入库 ${formatNumber(inboundQuantity)}`;
  }

  const inboundStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS);
  if (inboundStatus) {
    return normalizedWarehouseStatusText(inboundStatus) ?? inboundStatus;
  }

  const arrivalQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS);
  if (arrivalQuantity !== null && arrivalQuantity > 0) {
    return "已到货，待入库";
  }
  const arrivalStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS);
  if (arrivalStatus) {
    return normalizedWarehouseStatusText(arrivalStatus) ?? arrivalStatus;
  }

  const deliveryQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS);
  if (deliveryQuantity !== null && deliveryQuantity > 0) {
    if (required !== null && deliveryQuantity < required) {
      return `部分发货 ${formatNumber(deliveryQuantity)}/${formatNumber(required)}，待到货`;
    }
    return "已发货，待到货";
  }
  const deliveryStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS);
  if (deliveryStatus) {
    return normalizedWarehouseStatusText(deliveryStatus) ?? deliveryStatus;
  }

  const directWarehouseStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS);
  if (directWarehouseStatus) {
    return normalizedWarehouseStatusText(directWarehouseStatus) ?? directWarehouseStatus;
  }

  if (hasPurchaseWorkbenchRecordArray(executionRecords, ["inbounds", "inboundRecords", "inbound_records"])) {
    return "有入库记录，待核对明细";
  }
  if (hasPurchaseWorkbenchRecordArray(executionRecords, ["arrivals", "arrivalConfirms", "arrival_confirms"])) {
    return "有到货记录，待入库";
  }
  if (
    hasPurchaseWorkbenchRecordArray(executionRecords, [
      "shipments",
      "deliveryPlans",
      "delivery_plans",
      "deliveryRecords",
      "delivery_records",
    ]) ||
    executionRecords.some((record) => getRecord(record?.lastShipment) || getRecord(record?.lastDelivery))
  ) {
    return "已发货，待到货";
  }

  if (["待拆单", "待询价", "待下单", "待接单"].includes(procurementStatusLabel)) {
    return "未进入发货";
  }
  if (procurementStatusLabel === "跟单中") {
    return "未发货（未查到发货记录）";
  }
  return "仓库未同步";
}

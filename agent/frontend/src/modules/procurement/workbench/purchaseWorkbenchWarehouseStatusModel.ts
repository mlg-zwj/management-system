import {
  firstCompactText,
  firstPositiveNumber,
  formatNumber,
  getRecord,
  getRecordArray,
} from "./utils";
import {
  PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS,
  PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS,
  PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS,
} from "./purchaseWorkbenchDetailQuantityModel";
import {
  normalizedWarehouseStatusText,
  PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS,
  PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS,
  PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS,
  PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS,
} from "./purchaseWorkbenchWarehouseStatusRules";

function hasPurchaseWorkbenchRecordArray(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  return records.some((record) => record && keys.some((key) => getRecordArray(record[key]).length > 0));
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

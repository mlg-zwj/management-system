import {
  compactDisplayText,
  firstCompactText,
} from "./utils";

export function purchaseWorkbenchDetailIdentity(row: Record<string, unknown>) {
  const explicitId = firstCompactText(
    [row],
    [
      "orderDetailId",
      "order_detail_id",
      "purchaseOrderDetailId",
      "purchase_order_detail_id",
      "requestDetailId",
      "request_detail_id",
      "detailId",
      "detail_id",
      "id",
    ],
  );
  if (explicitId) {
    return `id:${explicitId}`;
  }
  return purchaseWorkbenchDetailWeakIdentity(row);
}

export function purchaseWorkbenchDetailWeakIdentity(row: Record<string, unknown>) {
  return [
    "fallback",
    firstCompactText(
      [row],
      ["rowIndex", "row_index", "sourceRow", "source_row", "lineNo", "line_no", "seq", "sequence", "index"],
    ) ?? "",
    firstCompactText(
      [row],
      [
        "partNo",
        "part_no",
        "boardPartCode",
        "board_part_code",
        "materialNo",
        "material_no",
        "itemCode",
        "item_code",
        "item_code_full",
        "code",
      ],
    ) ?? "",
    firstCompactText([row], ["materialName", "material_name", "partName", "part_name", "itemName", "name"]) ?? "",
    firstCompactText([row], ["specification", "specificationText", "specification_text", "spec"]) ?? "",
    firstCompactText([row], ["quantity", "qty", "orderQuantity", "order_quantity"]) ?? "",
  ].join(":");
}

export function purchaseWorkbenchDetailCompleteness(row: Record<string, unknown>) {
  return [
    "orderDetailId",
    "purchaseOrderDetailId",
    "requestDetailId",
    "request_detail_id",
    "detailId",
    "detail_id",
    "partNo",
    "part_no",
    "boardPartCode",
    "board_part_code",
    "materialNo",
    "material_no",
    "itemCode",
    "item_code",
    "item_code_full",
    "code",
    "moldNo",
    "mold_no",
    "receiveSiteName",
    "receive_site_name",
    "deliveryStatus",
    "delivery_status",
    "deliveredQuantity",
    "delivered_quantity",
    "receivedQty",
    "received_qty",
  ].reduce((score, key) => score + (compactDisplayText(row[key]) ? 1 : 0), 0);
}

export function dedupePurchaseWorkbenchDetails(rows: Record<string, unknown>[]) {
  const byKey = new Map<string, Record<string, unknown>>();
  const weakKeyToKey = new Map<string, string>();
  for (const row of rows) {
    const key = purchaseWorkbenchDetailIdentity(row);
    const weakKey = purchaseWorkbenchDetailWeakIdentity(row);
    const targetKey = byKey.has(key) ? key : weakKeyToKey.get(weakKey) ?? key;
    const current = byKey.get(targetKey);
    if (!current || purchaseWorkbenchDetailCompleteness(row) > purchaseWorkbenchDetailCompleteness(current)) {
      byKey.set(targetKey, row);
    }
    weakKeyToKey.set(weakKey, targetKey);
  }
  return Array.from(byKey.values());
}

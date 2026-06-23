import { firstCompactText } from "./utils";
import { purchaseWorkbenchDetailStatusLabel } from "./purchaseWorkbenchStatusModel";
import {
  firstMoldLabel,
  materialGroupLabel,
} from "./purchaseWorkbenchMaterialGroupModel";
import { splitTypeLabel } from "./purchaseWorkbenchSplitGroupLabelModel";
import {
  PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS,
  PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS,
  PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS,
  purchaseWorkbenchQuantityLabel,
  purchaseWorkbenchQuantityMetricLabel,
  purchaseWorkbenchShortageLabel,
} from "./purchaseWorkbenchDetailQuantityModel";
import { purchaseWorkbenchWarehouseStatusLabel } from "./purchaseWorkbenchWarehouseStatusModel";
import type { PurchaseWorkbenchDetail } from "./types";

export const PURCHASE_WORKBENCH_RECEIVE_SITE_KEYS = [
  "receiveSiteName",
  "receive_site_name",
  "receiveAddressSnapshot",
  "receive_address_snapshot",
  "warehouseName",
  "warehouse_name",
  "deliveryAddress",
  "delivery_address",
  "address",
];

const PURCHASE_WORKBENCH_DRAWING_STATUS_KEYS = ["drawingStatus", "drawing_status"];
const PURCHASE_WORKBENCH_DRAWING_STATUS_LABEL_KEYS = ["drawingStatusLabel", "drawing_status_label", "drawingFlag", "drawing_flag"];
const PURCHASE_WORKBENCH_DRAWING_SOURCE_KEYS = ["drawingSource", "drawing_source", "drawingCategory", "drawing_category"];
const PURCHASE_WORKBENCH_DRAWING_PREVIEW_URL_KEYS = ["drawingPreviewUrl", "drawing_preview_url"];
const PURCHASE_WORKBENCH_DRAWING_DOWNLOAD_URL_KEYS = ["drawingDownloadUrl", "drawing_download_url"];
const PURCHASE_WORKBENCH_DRAWING_FILE_NAME_KEYS = ["drawingFileName", "drawing_file_name", "drawingName", "drawing_name"];

export function normalizePurchaseWorkbenchDetail(
  detail: Record<string, unknown>,
  index: number,
  options: {
    sourceRecords?: Array<Record<string, unknown> | null | undefined>;
    fallbackMoldNo?: string | null;
    fallbackMaterialTypeLabel?: string;
    fallbackSplitTypeLabel?: string;
    fallbackStatusLabel?: string;
  } = {},
): PurchaseWorkbenchDetail {
  const records = [detail, ...(options.sourceRecords ?? [])];
  const materialTypeLabel = materialGroupLabel(
    detail,
    [detail],
    options.fallbackMaterialTypeLabel ?? "物料",
  );
  const splitType = splitTypeLabel(detail, [], options.fallbackSplitTypeLabel ?? "未同步规则类别");
  const itemName =
    firstCompactText(records, [
      "materialName",
      "material_name",
      "partName",
      "part_name",
      "itemName",
      "item_name",
      "name",
      "material",
    ]) ?? "未命名物料";
  const partNo =
    firstCompactText(records, ["partNo", "part_no", "materialNo", "material_no", "itemNo", "item_no"]) ??
    undefined;
  const specification =
    firstCompactText(records, [
      "specification",
      "specificationText",
      "specification_text",
      "spec",
      "dimensionText",
      "dimension_text",
      "materialMark",
      "material_mark",
    ]) ?? "-";
  const sourceRecords = options.sourceRecords ?? [];
  const statusLabel = purchaseWorkbenchDetailStatusLabel(
    detail,
    sourceRecords,
    options.fallbackStatusLabel,
  );
  return {
    id:
      firstCompactText(records, ["id", "detailId", "detail_id", "requestDetailId", "request_detail_id"]) ??
      `detail-${index}`,
    moldNo: firstMoldLabel(records, options.fallbackMoldNo) ?? undefined,
    materialTypeLabel,
    splitTypeLabel: splitType,
    itemName,
    partNo,
    specification,
    quantityLabel: purchaseWorkbenchQuantityLabel(records),
    totalQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS, "-"),
    deliveredQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS, "0"),
    inboundQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS, "0"),
    statusLabel,
    warehouseStatusLabel: purchaseWorkbenchWarehouseStatusLabel(records, statusLabel),
    shortageLabel: purchaseWorkbenchShortageLabel(records),
    receiveSiteName:
      firstCompactText(records, PURCHASE_WORKBENCH_RECEIVE_SITE_KEYS) ?? undefined,
    drawingStatus: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_STATUS_KEYS) ?? undefined,
    drawingStatusLabel: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_STATUS_LABEL_KEYS) ?? undefined,
    drawingSource: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_SOURCE_KEYS) ?? undefined,
    drawingPreviewUrl: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_PREVIEW_URL_KEYS) ?? undefined,
    drawingDownloadUrl: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_DOWNLOAD_URL_KEYS) ?? undefined,
    drawingFileName: firstCompactText(records, PURCHASE_WORKBENCH_DRAWING_FILE_NAME_KEYS) ?? undefined,
  };
}

import type {
  ProcurementOrderAssignment,
  SupplierOrderLinePriceInput,
} from "@/lib/api";

export type DetailRow = Record<string, unknown>;

export function text(value: unknown, fallback = "-") {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  if (typeof value === "string") {
    return value.trim() ? value : fallback;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? String(value) : fallback;
  }
  if (typeof value === "boolean") {
    return value ? "是" : "否";
  }
  return String(value);
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export function isEmpty(value: unknown) {
  return value === null || value === undefined || value === "";
}

export function numberOrNull(value: string) {
  if (!value.trim()) {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function numberValue(value: unknown) {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : null;
  }
  if (typeof value !== "string" || !value.trim()) {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function quoteDetailQuantity(detail: DetailRow) {
  const quantity = numberValue(
    detail.orderQuantity ??
      detail.order_quantity ??
      detail.quantity ??
      detail.qty ??
      detail.groupQuantity ??
      detail.group_quantity,
  );
  return quantity === null ? 1 : quantity;
}

export function detailRequestDetailId(detail: DetailRow): string | number | null {
  const value = detail.requestDetailId ?? detail.request_detail_id ?? detail.detailId ?? detail.detail_id;
  return typeof value === "string" || typeof value === "number" ? value : null;
}

export function quoteLineAmount(unitPrice: unknown, quantity: unknown) {
  const price = typeof unitPrice === "string" ? numberOrNull(unitPrice) : numberValue(unitPrice);
  if (price === null) {
    return 0;
  }
  const parsedQuantity = numberValue(quantity);
  return price * (parsedQuantity === null ? 1 : parsedQuantity);
}

export function quoteLineTotal(lines: { quotedPrice?: unknown; quantity?: unknown }[]) {
  const total = lines.reduce(
    (sum, line) => sum + quoteLineAmount(line.quotedPrice, line.quantity),
    0,
  );
  return Math.round((total + Number.EPSILON) * 100) / 100;
}

export function formatNumber(value: unknown) {
  const parsed = numberValue(value);
  if (parsed === null) {
    return null;
  }
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
  }).format(parsed);
}

export function formatDateTime(value: unknown) {
  const raw = text(value, "");
  if (!raw) {
    return null;
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

export function compactValue(label: string, value: unknown) {
  if (["总价", "单价", "小计", "基础价", "长条费", "价格", "报价", "重量"].includes(label)) {
    return formatNumber(value) ?? text(value);
  }
  if (label.includes("日期") || label.includes("时间") || label.includes("At")) {
    return formatDateTime(value) ?? text(value);
  }
  return text(value);
}

export function detailsFrom(order: ProcurementOrderAssignment): DetailRow[] {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const details = order.payload.details ?? order.payload.groupDetails ?? orderPayload.details;
  return Array.isArray(details)
    ? details.filter((item): item is DetailRow => Boolean(item) && typeof item === "object")
    : [];
}

export function candidateSuppliersFrom(order: ProcurementOrderAssignment): DetailRow[] {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const candidates = order.payload.candidateSuppliers ?? orderPayload.candidateSuppliers;
  return Array.isArray(candidates)
    ? candidates.filter((item): item is DetailRow => Boolean(item) && typeof item === "object")
    : [];
}

export function orderNo(order: ProcurementOrderAssignment) {
  return text(order.payload.orderNo ?? order.order?.orderNo, "未返回单号");
}

const ORDER_DELIVERY_KEYS = [
  "deliveryDate",
  "delivery_date",
  "deliveryDueAt",
  "delivery_due_at",
  "expectedDate",
  "expected_date",
  "requiredDeliveryDate",
  "required_delivery_date",
] as const;

function firstDeliveryValue(record: Record<string, unknown>) {
  for (const key of ORDER_DELIVERY_KEYS) {
    const value = record[key];
    if (!isEmpty(value)) {
      return value;
    }
  }
  return null;
}

export function orderDeliveryDate(order: ProcurementOrderAssignment) {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const assignmentAwardPayload = isRecord(order.payload.awardPayload) ? order.payload.awardPayload : {};
  const orderAwardPayload = isRecord(orderPayload.awardPayload) ? orderPayload.awardPayload : {};
  const erpPayload = isRecord(orderPayload.erpPayload) ? orderPayload.erpPayload : {};
  return (
    firstDeliveryValue(order.payload) ??
    firstDeliveryValue(assignmentAwardPayload) ??
    firstDeliveryValue(orderPayload) ??
    firstDeliveryValue(orderAwardPayload) ??
    firstDeliveryValue(erpPayload)
  );
}

export type DetailDrawingInfo = {
  statusLabel: string | null;
  previewUrl: string | null;
  fileName: string | null;
  source: string | null;
  hasDrawing: boolean;
};

const DRAWING_REMARK_KEYS = new Set([
  "\u56fe\u7eb8",
  "\u56fe\u7eb8\u72b6\u6001",
  "\u56fe\u7eb8\u6765\u6e90",
  "\u56fe\u7eb8\u9884\u89c8",
  "\u56fe\u7eb8\u4e0b\u8f7d",
  "\u56fe\u7eb8\u6587\u4ef6",
  "drawing",
  "drawingstatus",
  "drawing_status",
  "drawingstatuslabel",
  "drawing_status_label",
  "drawingsource",
  "drawing_source",
  "drawingpreviewurl",
  "drawing_preview_url",
  "drawingdownloadurl",
  "drawing_download_url",
  "drawingfilename",
  "drawing_file_name",
]);

function cleanString(value: unknown) {
  if (typeof value === "string") {
    const trimmed = value.trim();
    return trimmed || null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function detailValue(detail: DetailRow, keys: readonly string[]) {
  const raw = isRecord(detail.raw) ? detail.raw : {};
  for (const source of [detail, raw]) {
    for (const key of keys) {
      const value = cleanString(source[key]);
      if (value) {
        return value;
      }
    }
  }
  return null;
}

function remarkSeparatorIndex(part: string) {
  const half = part.indexOf(":");
  const full = part.indexOf("\uff1a");
  if (half === -1) {
    return full;
  }
  if (full === -1) {
    return half;
  }
  return Math.min(half, full);
}

function normalizedDrawingRemarkKey(key: string) {
  return key.replace(/\s+/g, "").toLowerCase();
}

function drawingRemarkFields(detail: DetailRow) {
  const raw = isRecord(detail.raw) ? detail.raw : {};
  const remark = cleanString(detail.remark ?? raw.remark);
  const fields: Partial<Omit<DetailDrawingInfo, "hasDrawing">> = {};
  if (!remark) {
    return fields;
  }
  for (const part of remark.split("|")) {
    const trimmed = part.trim();
    const separatorIndex = remarkSeparatorIndex(trimmed);
    if (separatorIndex < 0) {
      continue;
    }
    const key = normalizedDrawingRemarkKey(trimmed.slice(0, separatorIndex));
    const value = trimmed.slice(separatorIndex + 1).trim();
    if (!value) {
      continue;
    }
    if (key === "\u56fe\u7eb8" || key === "\u56fe\u7eb8\u72b6\u6001" || key === "drawing" || key === "drawingstatus" || key === "drawing_status") {
      fields.statusLabel = value;
    } else if (key === "\u56fe\u7eb8\u6765\u6e90" || key === "drawingsource" || key === "drawing_source") {
      fields.source = value;
    } else if (key === "\u56fe\u7eb8\u9884\u89c8" || key === "drawingpreviewurl" || key === "drawing_preview_url") {
      fields.previewUrl = value;
    } else if (key === "\u56fe\u7eb8\u6587\u4ef6" || key === "drawingfilename" || key === "drawing_file_name") {
      fields.fileName = value;
    }
  }
  return fields;
}

export function drawingInfoFromDetail(detail: DetailRow): DetailDrawingInfo {
  const remarkFields = drawingRemarkFields(detail);
  const statusLabel =
    detailValue(detail, ["drawingStatusLabel", "drawing_status_label", "drawingStatus", "drawing_status"]) ??
    remarkFields.statusLabel ??
    null;
  const previewUrl =
    detailValue(detail, ["drawingPreviewUrl", "drawing_preview_url", "previewUrl", "preview_url"]) ??
    remarkFields.previewUrl ??
    null;
  const fileName =
    detailValue(detail, ["drawingFileName", "drawing_file_name", "fileName", "file_name"]) ??
    remarkFields.fileName ??
    null;
  const source =
    detailValue(detail, ["drawingSource", "drawing_source"]) ??
    remarkFields.source ??
    null;
  const normalizedStatus = normalizedDrawingRemarkKey(statusLabel ?? "");
  const statusMeansDrawing = Boolean(statusLabel) && !["0", "false", "none", "null", "\u65e0", "\u65e0\u56fe"].includes(normalizedStatus);
  const hasDrawing = Boolean(previewUrl || fileName || source || statusMeansDrawing);
  return {
    statusLabel: statusLabel ?? (hasDrawing ? "\u6709\u56fe" : null),
    previewUrl,
    fileName,
    source,
    hasDrawing,
  };
}

export function remarkTextWithoutDrawingMeta(detail: DetailRow) {
  const raw = isRecord(detail.raw) ? detail.raw : {};
  const remark = cleanString(detail.remark ?? raw.remark);
  if (!remark) {
    return null;
  }
  const visibleParts = remark
    .split("|")
    .map((part) => part.trim())
    .filter((part) => {
      const separatorIndex = remarkSeparatorIndex(part);
      if (separatorIndex < 0) {
        return Boolean(part);
      }
      const key = normalizedDrawingRemarkKey(part.slice(0, separatorIndex));
      return !DRAWING_REMARK_KEYS.has(key);
    });
  return visibleParts.length > 0 ? visibleParts.join(" | ") : null;
}

export function orderStatusLabel(status: string) {
  if (status === "quote_pending") {
    return "待报价";
  }
  if (status === "pending_acceptance") {
    return "待接单";
  }
  if (status === "published") {
    return "待确认";
  }
  if (status === "quoted") {
    return "已报价待下单";
  }
  if (status === "accepted") {
    return "已接单";
  }
  if (status === "rejected") {
    return "已拒单";
  }
  if (status === "exception_reported") {
    return "异常已上报";
  }
  if (status === "timeout_pending_backend_decision") {
    return "超时待后端决策";
  }
  if (status === "submitted_to_erp") {
    return "已提交";
  }
  if (status === "expired") {
    return "已过期";
  }
  if (status === "closed") {
    return "已关闭";
  }
  if (status === "queued") {
    return "排队中";
  }
  return status;
}

export function orderStatusTone(status: string) {
  if (["published", "quote_pending", "pending_acceptance"].includes(status)) {
    return "ready";
  }
  if (["accepted", "quoted", "submitted_to_erp"].includes(status)) {
    return "done";
  }
  if (["rejected", "closed", "expired", "timeout_pending_backend_decision"].includes(status)) {
    return "blocked";
  }
  return "waiting";
}

export function orderTaskTitle(requiresPrice: boolean) {
  return requiresPrice ? "询价报价" : "正式接单确认";
}

export function orderTaskHint(order: ProcurementOrderAssignment, requiresPrice: boolean) {
  if (order.status === "quote_pending" || order.status === "pending_acceptance") {
    return orderTaskHint({ ...order, status: "published" }, requiresPrice);
  }
  if (order.status === "published") {
    return requiresPrice
      ? "请核对料单明细，填写报价后提交；交期按订单要求执行。"
      : "系统已选中当前供应商，请核对料单明细和订单交期后确认是否接单。";
  }
  if (order.status === "quoted") {
    return "报价已保存，采购员可提前截单比价；未主动截单时会在询价截止后统一提交。";
  }
  if (order.status === "submitted_to_erp") {
    return "报价已提交，后续等待采购比价和正式下单。";
  }
  if (order.status === "accepted") {
    return "订单已接单，可在下方按零件登记发货；如有延期或异常，也可以提交异常。";
  }
  if (order.status === "timeout_pending_backend_decision") {
    return "这条任务已超过回复时限，正在等待后台发布下一步；当前仅保留查看。";
  }
  if (order.status === "queued") {
    return "当前任务还在排队，前序供应商拒单或超时后才会发布给你处理。";
  }
  if (order.status === "rejected") {
    return "当前供应商已拒单，任务状态已回传采购侧。";
  }
  if (order.status === "expired") {
    return "询价窗口已关闭，当前仅保留查看。";
  }
  return "请核对当前料单和任务状态。";
}

export function existingLinePrices(order: ProcurementOrderAssignment, rows: DetailRow[]) {
  const linePrices = Array.isArray(order.reply?.linePrices) ? order.reply.linePrices : [];
  return rows.map((detail, index) => {
    const requestDetailId = detailRequestDetailId(detail);
    const item = linePrices.find(
      (line): line is SupplierOrderLinePriceInput =>
        Boolean(line) &&
        typeof line === "object" &&
        ((requestDetailId !== null &&
          requestDetailId !== undefined &&
          String((line as SupplierOrderLinePriceInput).requestDetailId) === String(requestDetailId)) ||
          (line as SupplierOrderLinePriceInput).detailIndex === index + 1),
    );
    return item?.quotedPrice === null || item?.quotedPrice === undefined
      ? ""
      : String(item.quotedPrice);
  });
}

export function detailDisplayRecord(detail: DetailRow, index: number) {
  const raw = isRecord(detail.raw) ? detail.raw : {};
  const record: Record<string, unknown> = {
    序号: detail.lineNo ?? detail.line_no ?? index + 1,
    ...raw,
  };
  const append = (label: string, value: unknown) => {
    if (!isEmpty(value) && record[label] === undefined) {
      record[label] = value;
    }
  };

  const materialName = detail.materialName ?? detail.partName;
  const partName = detail.partName;
  append("物料号", detail.materialNo ?? detail.material_no);
  append("物料名称", materialName);
  if (partName !== materialName) {
    append("零件", partName);
  }
  append("规格/型号", detail.specification);
  append("材质", detail.materialMark ?? detail.material);
  append(
    "订购数量",
    detail.orderQuantity ??
      detail.order_quantity ??
      detail.quantity ??
      detail.qty ??
      detail.groupQuantity ??
      detail.group_quantity,
  );
  append("单位", detail.unit);
  append("重量", detail.splitWeight ?? detail.split_weight ?? detail.weight);
  append("单价", detail.unitPrice ?? detail.unit_price ?? detail.steelBaseUnitPrice);
  append("小计", detail.totalPrice ?? detail.total_price ?? detail.steelBaseAmount ?? detail.amount);
  append("基础价", detail.basePrice ?? detail.base_price);
  append("长条费", detail.surcharge);
  append("价格", detail.price);
  append("收货点", detail.receiveSiteName);
  append("要求日期", detail.requiredDate);
  append("备注", detail.remark);
  return record;
}

export function detailColumns(records: Record<string, unknown>[]) {
  const priority = [
    "序号",
    "物料号",
    "物料名称",
    "零件",
    "规格/型号",
    "材质",
    "订购数量",
    "单位",
    "重量",
    "单价",
    "小计",
    "基础价",
    "长条费",
    "价格",
    "收货点",
    "要求日期",
    "备注",
  ];
  const keys = new Set(records.flatMap((record) => Object.keys(record)));
  const columns = priority.filter((key) => keys.has(key));
  for (const record of records) {
    for (const key of Object.keys(record)) {
      if (!columns.includes(key)) {
        columns.push(key);
      }
    }
  }
  return columns;
}

export function detailTotals(rows: DetailRow[]) {
  const quantity = rows.reduce(
    (sum, item) =>
      sum +
      (numberValue(
        item.orderQuantity ??
          item.order_quantity ??
          item.quantity ??
          item.qty ??
          item.groupQuantity ??
          item.group_quantity,
      ) ?? 0),
    0,
  );
  const weight = rows.reduce(
    (sum, item) => sum + (numberValue(item.splitWeight ?? item.split_weight ?? item.weight) ?? 0),
    0,
  );
  const amount = rows.reduce(
    (sum, item) => sum + (numberValue(item.totalPrice ?? item.total_price ?? item.steelBaseAmount ?? item.amount) ?? 0),
    0,
  );
  return {
    quantity: quantity > 0 ? formatNumber(quantity) : null,
    weight: weight > 0 ? formatNumber(weight) : null,
    amount: amount > 0 ? formatNumber(amount) : null,
  };
}

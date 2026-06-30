import type {
  BuyerProcurementTask,
  BuyerQuoteNotification,
  BuyerReceiveSiteOption,
  ProcurementPurchaseOrder,
} from "@/lib/api";

export type BuyerTaskReceiveSiteOption = BuyerReceiveSiteOption & {
  value: string;
  label: string;
  aliases: string[];
};
export type BuyerQuoteTimelineItem = {
  id: string;
  notification: BuyerQuoteNotification;
  seq: number;
};

export type BuyerPriceApprovalLine = {
  requestDetailId: string | number;
  materialName?: string | null;
  specification?: string | null;
  quantity?: number | string | null;
  quotedUnitPrice?: number | string | null;
  unitPrice?: number | string | null;
};

export type BuyerPriceApprovalDraft = {
  purchaseOrderId: string;
  groupId: string | number;
  supplierId: string | number;
  supplierName?: string | null;
  remark?: string | null;
  blockReason?: string | null;
  lines: BuyerPriceApprovalLine[];
};

export type BuyerProcurementTaskTimelineItem = {
  id: string;
  task: BuyerProcurementTask;
  seq: number;
};

export type PurchaseWorkbenchAction = "materials" | "split" | "inquiry" | "order" | "acceptance" | "followup" | "exception";

export type PurchaseWorkbenchStatusTone = "pending" | "active" | "success" | "accepting" | "done" | "muted";

export type PurchaseWorkbenchDetail = {
  id: string;
  moldNo?: string;
  materialTypeLabel: string;
  splitTypeLabel: string;
  itemName: string;
  partNo?: string;
  specification: string;
  quantityLabel: string;
  totalQuantityLabel: string;
  deliveredQuantityLabel: string;
  inboundQuantityLabel: string;
  statusLabel: string;
  warehouseStatusLabel: string;
  shortageLabel: string;
  receiveSiteName?: string;
  drawingStatus?: string;
  drawingStatusLabel?: string;
  drawingSource?: string;
  drawingPreviewUrl?: string;
  drawingDownloadUrl?: string;
  drawingFileName?: string;
};

export type PurchaseWorkbenchSupplierTask = {
  id: string;
  supplierId?: string;
  supplierCode?: string;
  supplierName: string;
  priorityIndex?: number | null;
  status: string;
  statusLabel: string;
  finalConfirmedPrice?: number | string | null;
  deliveryDate?: string | null;
  deliveryDays?: number | string | null;
  quotedAt?: string | null;
  deadlineAt?: string | null;
  submittedAt?: string | null;
  closedAt?: string | null;
  inquiryDispatched?: boolean;
  quoteNotification?: BuyerQuoteNotification | null;
  actionLabel?: string | null;
};

export type PurchaseWorkbenchGroup = {
  id: string;
  projectLabel: string;
  orderLabel: string;
  label: string;
  ruleLabel: string;
  moldNo?: string;
  materialTypeLabel: string;
  rawOrderLabel: string;
  queryOrderNo?: string;
  requestNo?: string;
  requestKey?: string;
  externalOrderId?: string;
  erpOrderId?: string;
  erpGroupId?: string;
  groupNo?: string;
  supplierCode?: string;
  receiveSiteName?: string;
  receiveAddressSnapshot?: string;
  sourceOrderId?: string;
  deadlineLabel?: string;
  orderSupplierIds?: string[];
  dispatchIds?: string[];
  taskIds?: string[];
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  supplierName?: string;
  candidateSupplierNames?: string[];
  routeStatusLabel?: string;
  priceStatusLabel?: string;
  routeReason?: string;
  nextStepLabel: string;
  buyerTask?: BuyerProcurementTask;
  buyerTaskGroupKey?: string;
  buyerTaskGroupName?: string;
  details: PurchaseWorkbenchDetail[];
  contextLines: string[];
};

export type PurchaseWorkbenchTaskComponent = {
  kind: Exclude<PurchaseWorkbenchAction, "materials">;
  title: string;
  statusLabel: string;
  summary: string;
  actionLabel: string;
  action: PurchaseWorkbenchAction;
  meta: Array<{ label: string; value: string }>;
};

export type PurchaseWorkbenchOrderNode = {
  id: string;
  label: string;
  sourceOrder?: ProcurementPurchaseOrder;
  materialTypeLabels: string[];
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  groups: PurchaseWorkbenchGroup[];
};

export type PurchaseWorkbenchDesignOrderNode = {
  id: string;
  label: string;
  materialTypeLabels: string[];
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  orders: PurchaseWorkbenchOrderNode[];
};

export type PurchaseWorkbenchProjectNode = {
  id: string;
  label: string;
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  designOrders: PurchaseWorkbenchDesignOrderNode[];
};

export type PurchaseWorkbenchSnapshot = {
  projects: PurchaseWorkbenchProjectNode[];
  followupCount: number;
  groupCount: number;
};

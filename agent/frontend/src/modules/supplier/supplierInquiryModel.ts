"use client";

import type { StandardEvent, SupplierResponseInput } from "@/lib/api";

export type SupplierCandidate = {
  rank?: number;
  supplierId?: number | null;
  supplierName?: string | null;
  suggestedPrice?: number | string | null;
  deliveryDate?: string | null;
  deliveryDays?: number | string | null;
};

export type SupplierInquiryDetail = {
  index?: number;
  detailId?: number | string | null;
  materialName?: string | null;
  specification?: string | null;
  quantity?: number | string | null;
  unit?: string | null;
  receiveSiteName?: string | null;
  requiredDate?: string | null;
  remark?: string | null;
};

export type SupplierInquiryPrompt = {
  groupId: number;
  groupName?: string | null;
  currentSupplier?: SupplierCandidate | null;
  suppliers?: SupplierCandidate[];
  groupDetails?: SupplierInquiryDetail[];
  message?: string | null;
  requiresPrice?: boolean;
  suggestedPrice?: number | null;
  finalConfirmedPrice?: number | null;
  deliveryDate?: string | null;
};

export function latestSupplierPrompt(events: StandardEvent[]): SupplierInquiryPrompt | null {
  let prompt: SupplierInquiryPrompt | null = null;
  for (const event of events) {
    if (event.type === "workflow.procurement.supplier_inquiry_sent") {
      prompt = getSupplierPrompt(event.payload);
    }
    if (
      event.type === "workflow.procurement.supplier_response_submitted" ||
      event.type === "workflow.procurement.completed" ||
      event.type === "workflow.procurement.failed"
    ) {
      prompt = null;
    }
  }
  return prompt;
}

export function initialSupplierResponseForm(prompt: SupplierInquiryPrompt): SupplierResponseInput {
  const supplier = prompt.currentSupplier ?? {};
  return {
    groupId: prompt.groupId,
    supplierId: supplier.supplierId ?? null,
    supplierName: supplier.supplierName ?? "",
    accepted: true,
    finalConfirmedPrice:
      prompt.finalConfirmedPrice ?? prompt.suggestedPrice ?? getNumberLike(supplier.suggestedPrice),
    deliveryDate: prompt.deliveryDate ?? supplier.deliveryDate ?? null,
    remark: "",
  };
}

export function supplierPromptRequiresPrice(prompt: SupplierInquiryPrompt | null | undefined) {
  return prompt?.requiresPrice !== false;
}

function getSupplierPrompt(payload: Record<string, unknown>): SupplierInquiryPrompt | null {
  const groupId = getNumber(payload.groupId);
  if (groupId === null) {
    return null;
  }
  const fallbackSupplier =
    payload.supplierId || payload.supplierName
      ? {
          supplierId: getNumber(payload.supplierId),
          supplierName: getString(payload.supplierName),
        }
      : null;
  const currentSupplier =
    payload.currentSupplier && typeof payload.currentSupplier === "object"
      ? (payload.currentSupplier as SupplierCandidate)
      : fallbackSupplier;
  const rawDetails = Array.isArray(payload.groupDetails) ? payload.groupDetails : payload.details;
  return {
    groupId,
    groupName: getString(payload.groupName),
    currentSupplier,
    suppliers: Array.isArray(payload.suppliers)
      ? (payload.suppliers.filter(
          (supplier): supplier is SupplierCandidate => Boolean(supplier) && typeof supplier === "object",
        ) as SupplierCandidate[])
      : currentSupplier
        ? [currentSupplier]
        : [],
    groupDetails: Array.isArray(rawDetails)
      ? (rawDetails.filter(
          (detail): detail is SupplierInquiryDetail => Boolean(detail) && typeof detail === "object",
        ) as SupplierInquiryDetail[])
      : [],
    message: getString(payload.message) ?? getString(payload.question),
    requiresPrice: getBoolean(payload.requiresPrice) ?? true,
    suggestedPrice: getNumberLike(payload.suggestedPrice),
    finalConfirmedPrice: getNumberLike(payload.finalConfirmedPrice),
    deliveryDate:
      getString(payload.deliveryDate) ??
      getString(payload.deliveryDueAt) ??
      getString(payload.expectedDate) ??
      (currentSupplier as SupplierCandidate | null)?.deliveryDate ??
      null,
  };
}

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function getBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

"use client";

import { registerApprovalTaskCards } from "@/modules/approval/taskCards/registerApprovalTaskCards";
import { registerOutsourceTaskCards } from "@/modules/outsource/taskCards/registerOutsourceTaskCards";
import { registerProcurementTaskCards } from "@/modules/procurement/taskCards/registerProcurementTaskCards";
import { registerQualityTaskCards } from "@/modules/quality/taskCards/registerQualityTaskCards";
import { registerDefaultModuleExtensions } from "@/modules/registration";
import { registerSupplierTaskCards } from "@/modules/supplier/taskCards/registerSupplierTaskCards";
import { registerWarehouseTaskCards } from "@/modules/warehouse/taskCards/registerWarehouseTaskCards";

let registered = false;

const DEFAULT_TASK_CARD_REGISTRARS = [
  registerProcurementTaskCards,
  registerSupplierTaskCards,
  registerWarehouseTaskCards,
  registerApprovalTaskCards,
  registerQualityTaskCards,
  registerOutsourceTaskCards,
] as const;

export function ensureDefaultTaskCardsRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_TASK_CARD_REGISTRARS);
  registered = true;
}

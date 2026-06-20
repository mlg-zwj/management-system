"use client";

import { registerProcurementTraceSessionCard } from "@/modules/procurement/trace/registerProcurementTraceSessionCard";
import { registerDefaultModuleExtensions } from "@/modules/registration";

let registered = false;

const DEFAULT_SESSION_CARD_REGISTRARS = [
  registerProcurementTraceSessionCard,
] as const;

export function ensureDefaultSessionCardsRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_SESSION_CARD_REGISTRARS);
  registered = true;
}

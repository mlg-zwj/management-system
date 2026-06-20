"use client";

import { registerProcurementTraceSessionCard } from "@/modules/procurement/trace/registerProcurementTraceSessionCard";

let registered = false;

const DEFAULT_SESSION_CARD_REGISTRARS = [
  registerProcurementTraceSessionCard,
] as const;

export function ensureDefaultSessionCardsRegistered() {
  if (registered) {
    return;
  }
  for (const registerSessionCards of DEFAULT_SESSION_CARD_REGISTRARS) {
    registerSessionCards();
  }
  registered = true;
}

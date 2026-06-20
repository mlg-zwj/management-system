"use client";

import { sessionCardRegistry } from "@/platform/sessionCards/registry";
import type { SessionCardRendererProps } from "@/platform/sessionCards/types";

import { isProcurementTraceRole } from "./access";
import { ProcurementTraceCard } from "./ProcurementTraceCard";
import { PROCUREMENT_TRACE_SESSION_CARD_ID } from "./sourceIds";

let registered = false;

function ProcurementTraceSessionCard({ roleKey }: SessionCardRendererProps) {
  return <ProcurementTraceCard enabled roleKey={roleKey} />;
}

export function registerProcurementTraceSessionCard() {
  if (registered) {
    return;
  }
  sessionCardRegistry.register(
    {
      id: PROCUREMENT_TRACE_SESSION_CARD_ID,
      order: 10,
      label: "流程追踪",
      supports: ({ roleKey }) => isProcurementTraceRole(roleKey),
      renderer: ProcurementTraceSessionCard,
    },
    { replace: true },
  );
  registered = true;
}

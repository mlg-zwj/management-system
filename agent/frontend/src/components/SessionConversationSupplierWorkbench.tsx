"use client";

import type { ProcurementOrderAssignment } from "@/lib/api";
import { SupplierResidentWorkbench } from "@/modules/supplier/SupplierResidentWorkbench";

export function SessionConversationSupplierWorkbench({
  busy,
  onOpenExceptionReport,
}: {
  busy: boolean;
  onOpenExceptionReport: (order: ProcurementOrderAssignment) => void;
}) {
  return (
    <SupplierResidentWorkbench
      busy={busy}
      onOpenExceptionReport={onOpenExceptionReport}
    />
  );
}

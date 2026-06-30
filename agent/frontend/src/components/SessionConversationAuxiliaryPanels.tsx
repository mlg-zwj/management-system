"use client";

import {
  GeneratedWorkOrderTimelineCard,
  MoldZipProgressTimelineCard,
  WorkOrderGenerationTimelineCard,
} from "@/components/SessionConversationInlineCards";
import type { ProcurementOrderAssignment, StandardEvent, SupplierResponseInput } from "@/lib/api";
import { ProcurementReceiveSiteConversationPanel } from "@/modules/procurement/receiveSite/ProcurementReceiveSiteConversationPanel";
import type { MoldZipProgress } from "@/modules/production/moldZip/MoldZipImportProgress";
import type {
  GeneratedWorkOrderCardState,
  WorkOrderGenerationPanelState,
} from "@/modules/production/workOrders/WorkOrderGenerationCards";
import { SupplierInquiryResponsePanel } from "@/modules/supplier/SupplierInquiryResponsePanel";
import { SupplierResidentWorkbench } from "@/modules/supplier/SupplierResidentWorkbench";
import type { SupplierInquiryPrompt } from "@/modules/supplier/supplierInquiryModel";

type SessionConversationAuxiliaryPanelsProps = {
  appendAssistantMessage: (content: string, meta: string) => void;
  events: StandardEvent[];
  generatedWorkOrderAnchorKey: string | null;
  generatedWorkOrderCard: GeneratedWorkOrderCardState;
  moldZipDisplayPercent: number;
  moldZipProgress: MoldZipProgress | null;
  refreshProductionWorkOrderGenerationPanel: () => void;
  sessionId: string;
  showSupplierResidentWorkbench: boolean;
  submitProductionWorkOrderGeneration: () => void;
  submitSupplierResponse: (accepted: boolean) => void;
  openSupplierOrderExceptionReportCard: (order: ProcurementOrderAssignment) => void;
  supplierForm: SupplierResponseInput | null;
  supplierPrompt: SupplierInquiryPrompt | null;
  toggleAllProductionWorkOrderCandidates: () => void;
  toggleProductionWorkOrderCandidate: (partId: number) => void;
  updateSupplierForm: (patch: Partial<SupplierResponseInput>) => void;
  workflowSubmitting: boolean;
  setWorkflowSubmitting: (submitting: boolean) => void;
  workOrderGenerationAnchorKey: string | null;
  workOrderGenerationPanel: WorkOrderGenerationPanelState;
};

export function SessionConversationAuxiliaryPanels({
  appendAssistantMessage,
  events,
  generatedWorkOrderAnchorKey,
  generatedWorkOrderCard,
  moldZipDisplayPercent,
  moldZipProgress,
  refreshProductionWorkOrderGenerationPanel,
  sessionId,
  showSupplierResidentWorkbench,
  submitProductionWorkOrderGeneration,
  submitSupplierResponse,
  openSupplierOrderExceptionReportCard,
  supplierForm,
  supplierPrompt,
  toggleAllProductionWorkOrderCandidates,
  toggleProductionWorkOrderCandidate,
  updateSupplierForm,
  workflowSubmitting,
  setWorkflowSubmitting,
  workOrderGenerationAnchorKey,
  workOrderGenerationPanel,
}: SessionConversationAuxiliaryPanelsProps) {
  return (
    <>
      <MoldZipProgressTimelineCard
        displayPercent={moldZipDisplayPercent}
        progress={moldZipProgress}
      />
      {!workOrderGenerationAnchorKey ? (
        <WorkOrderGenerationTimelineCard
          state={workOrderGenerationPanel}
          onRefresh={refreshProductionWorkOrderGenerationPanel}
          onSubmit={submitProductionWorkOrderGeneration}
          onToggle={toggleProductionWorkOrderCandidate}
          onToggleAll={toggleAllProductionWorkOrderCandidates}
        />
      ) : null}
      {!generatedWorkOrderAnchorKey ? (
        <GeneratedWorkOrderTimelineCard state={generatedWorkOrderCard} />
      ) : null}

      <ProcurementReceiveSiteConversationPanel
        appendAssistantMessage={appendAssistantMessage}
        busy={workflowSubmitting}
        events={events}
        sessionId={sessionId}
        setWorkflowSubmitting={setWorkflowSubmitting}
      />

      {supplierPrompt && supplierForm ? (
        <SupplierInquiryResponsePanel
          busy={workflowSubmitting}
          form={supplierForm}
          prompt={supplierPrompt}
          onFormChange={updateSupplierForm}
          onSubmit={submitSupplierResponse}
        />
      ) : null}
      {showSupplierResidentWorkbench ? (
        <SupplierResidentWorkbench
          busy={workflowSubmitting}
          onOpenExceptionReport={openSupplierOrderExceptionReportCard}
        />
      ) : null}
    </>
  );
}

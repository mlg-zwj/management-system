"use client";

import { useEffect, useMemo, useState } from "react";

import {
  submitProcurementSupplierResponse,
  type StandardEvent,
  type SupplierResponseInput,
} from "@/lib/api";
import {
  initialSupplierResponseForm,
  latestSupplierPrompt,
  supplierPromptRequiresPrice,
} from "./supplierInquiryModel";

export function useSupplierInquiryResponse({
  events,
  sessionId,
  appendAssistantMessage,
  setWorkflowSubmitting,
}: {
  events: StandardEvent[];
  sessionId: string;
  appendAssistantMessage: (content: string, meta: string) => void;
  setWorkflowSubmitting: (submitting: boolean) => void;
}) {
  const [form, setForm] = useState<SupplierResponseInput | null>(null);
  const prompt = useMemo(() => latestSupplierPrompt(events), [events]);

  useEffect(() => {
    setForm(prompt ? initialSupplierResponseForm(prompt) : null);
  }, [prompt]);

  function updateForm(patch: Partial<SupplierResponseInput>) {
    setForm((current) => (current ? { ...current, ...patch } : current));
  }

  function submit(accepted: boolean) {
    if (!form) {
      return;
    }
    const payload: SupplierResponseInput = { ...form, accepted };
    if (accepted && supplierPromptRequiresPrice(prompt) && !payload.finalConfirmedPrice) {
      appendAssistantMessage("请填写供应商最终报价。", "供应商确认");
      return;
    }
    if (accepted && !payload.deliveryDate) {
      appendAssistantMessage("请填写供应商最终交期。", "供应商确认");
      return;
    }
    setWorkflowSubmitting(true);
    void submitProcurementSupplierResponse(sessionId, payload)
      .catch((error: unknown) => {
        appendAssistantMessage(
          error instanceof Error ? error.message : "供应商回复提交失败",
          "供应商回复提交失败",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  return {
    prompt,
    form,
    updateForm,
    submit,
  };
}

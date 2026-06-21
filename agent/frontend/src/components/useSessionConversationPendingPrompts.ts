"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  readStoredMoldOutsourcePrompt,
  readStoredPartProcessingPrompt,
  writeStoredMoldOutsourcePrompt,
  writeStoredPartProcessingPrompt,
} from "@/components/sessionConversationModel";

export function useSessionConversationPendingPrompts(sessionId: string) {
  const [, setPendingMoldOutsourcePrompt] = useState(false);
  const [, setPendingPartProcessingPartNo] = useState<string | null>(null);
  const pendingMoldOutsourcePromptRef = useRef(false);
  const pendingPartProcessingPartNoRef = useRef<string | null>(null);

  const setPendingMoldOutsourcePromptValue = useCallback(
    (next: boolean) => {
      pendingMoldOutsourcePromptRef.current = next;
      writeStoredMoldOutsourcePrompt(sessionId, next);
      setPendingMoldOutsourcePrompt(next);
    },
    [sessionId],
  );

  const setPendingPartProcessingPartNoValue = useCallback(
    (next: string | null) => {
      const normalized = next?.trim().toUpperCase() || null;
      pendingPartProcessingPartNoRef.current = normalized;
      writeStoredPartProcessingPrompt(sessionId, normalized);
      setPendingPartProcessingPartNo(normalized);
    },
    [sessionId],
  );

  const getPendingMoldOutsourcePrompt = useCallback(() => {
    return pendingMoldOutsourcePromptRef.current || readStoredMoldOutsourcePrompt(sessionId);
  }, [sessionId]);

  const getPendingPartProcessingPartNo = useCallback(() => {
    return pendingPartProcessingPartNoRef.current ?? readStoredPartProcessingPrompt(sessionId);
  }, [sessionId]);

  useEffect(() => {
    const storedPending = readStoredMoldOutsourcePrompt(sessionId);
    pendingMoldOutsourcePromptRef.current = storedPending;
    setPendingMoldOutsourcePrompt(storedPending);
    const storedPartProcessingPartNo = readStoredPartProcessingPrompt(sessionId);
    pendingPartProcessingPartNoRef.current = storedPartProcessingPartNo;
    setPendingPartProcessingPartNo(storedPartProcessingPartNo);
  }, [sessionId]);

  return {
    getPendingMoldOutsourcePrompt,
    getPendingPartProcessingPartNo,
    setPendingMoldOutsourcePromptValue,
    setPendingPartProcessingPartNoValue,
  };
}

"use client";

import { useEffect, useMemo, useState } from "react";
import type { BuyerProcurementTask, ProcurementSupplier } from "@/lib/api";
import type { BuyerTaskReceiveSiteOption } from "./types";
import { BUYER_RECEIVE_SITE_FALLBACKS, receiveSiteValueFromGroup } from "./receiveSiteHelpers";
import {
  buildBuyerTaskPublishGroups,
  fallbackSupplierCandidates,
  initialGroupReceiveSites,
  splitGroupKey,
  taskDetails,
  taskSplitGroups,
  taskSuppliers,
} from "./splitTaskHelpers";
import { plainText } from "./utils";

export function useBuyerSplitTaskPublishModel({
  fallbackSuppliers = [],
  receiveSites = [],
  task,
}: {
  fallbackSuppliers?: ProcurementSupplier[];
  receiveSites?: BuyerTaskReceiveSiteOption[];
  task: BuyerProcurementTask | null | undefined;
}) {
  const receiveSiteOptions = useMemo(
    () => (receiveSites.length > 0 ? receiveSites : BUYER_RECEIVE_SITE_FALLBACKS),
    [receiveSites],
  );
  const fallbackSupplierRecords = useMemo(
    () => fallbackSupplierCandidates(fallbackSuppliers),
    [fallbackSuppliers],
  );
  const rawDetails = useMemo(() => (task ? taskDetails(task) : []), [task]);
  const rawGroups = useMemo(() => {
    if (!task) {
      return [];
    }
    const taskCandidateSuppliers = taskSuppliers(task);
    const supplierPool =
      taskCandidateSuppliers.length > 0 ? taskCandidateSuppliers : fallbackSupplierRecords;
    return taskSplitGroups(task, supplierPool);
  }, [fallbackSupplierRecords, task]);
  const groupSelectionKey = rawGroups
    .map((item, index) => `${splitGroupKey(item, index)}:${plainText(item.receiveSiteName)}`)
    .join("|");
  const receiveSitesKey = receiveSiteOptions.map((site) => site.value).join("|");
  const [groupReceiveSites, setGroupReceiveSites] = useState<Record<string, string>>(
    () => initialGroupReceiveSites(rawGroups, receiveSiteOptions),
  );
  const isPublished = task?.status === "inquiry_published";
  const canPublish =
    Boolean(task) &&
    !isPublished &&
    rawDetails.length > 0 &&
    rawGroups.length > 0 &&
    receiveSiteOptions.length > 0 &&
    rawGroups.every((item, index) => Boolean(groupReceiveSites[splitGroupKey(item, index)]));
  const publishGroups = useMemo(
    () =>
      task
        ? buildBuyerTaskPublishGroups(
            task,
            groupReceiveSites,
            receiveSiteOptions,
            fallbackSupplierRecords,
          )
        : [],
    [fallbackSupplierRecords, groupReceiveSites, receiveSiteOptions, task],
  );

  useEffect(() => {
    setGroupReceiveSites((current) => {
      const next: Record<string, string> = {};
      for (const [index, item] of rawGroups.entries()) {
        const key = splitGroupKey(item, index);
        const currentValue = current[key];
        next[key] = receiveSiteOptions.some((site) => site.value === currentValue)
          ? currentValue
          : receiveSiteValueFromGroup(item, receiveSiteOptions);
      }
      const currentKeys = Object.keys(current);
      const nextKeys = Object.keys(next);
      if (
        currentKeys.length === nextKeys.length &&
        nextKeys.every((key) => current[key] === next[key])
      ) {
        return current;
      }
      return next;
    });
  }, [groupSelectionKey, receiveSitesKey, rawGroups, receiveSiteOptions, task?.id]);

  return {
    canPublish,
    groupReceiveSites,
    isPublished,
    publishGroups,
    rawDetails,
    rawGroups,
    receiveSiteOptions,
    setGroupReceiveSites,
  };
}

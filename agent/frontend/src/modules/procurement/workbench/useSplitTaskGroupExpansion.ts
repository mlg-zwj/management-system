"use client";

import { useEffect, useState } from "react";
import { rawSplitGroupKeys } from "./splitTaskDisplayModel";
import { splitGroupKey } from "./splitTaskHelpers";

function initialSplitExpandedGroupKeys(groups: Record<string, unknown>[], activeGroupKey: string) {
  return Object.fromEntries(
    groups.map((item, index) => {
      const key = splitGroupKey(item, index);
      return [key, activeGroupKey ? key === activeGroupKey : index === 0];
    }),
  );
}

function nextSplitExpandedGroupKeys(
  current: Record<string, boolean>,
  groups: Record<string, unknown>[],
  activeGroupKey: string,
) {
  const next: Record<string, boolean> = {};
  for (const [index, item] of groups.entries()) {
    const key = splitGroupKey(item, index);
    next[key] = current[key] ?? (activeGroupKey ? key === activeGroupKey : index === 0);
  }
  return next;
}

export function useSplitTaskGroupExpansion(
  groups: Record<string, unknown>[],
  activeGroupKey: string,
  taskId: string | undefined,
) {
  const groupSignature = rawSplitGroupKeys(groups);
  const [expandedGroupKeys, setExpandedGroupKeys] = useState<Record<string, boolean>>(
    () => initialSplitExpandedGroupKeys(groups, activeGroupKey),
  );
  useEffect(() => {
    setExpandedGroupKeys((current) => nextSplitExpandedGroupKeys(current, groups, activeGroupKey));
  }, [activeGroupKey, groupSignature, taskId]);
  return {
    expandedGroupKeys,
    toggleGroupExpanded: (groupKey: string) =>
      setExpandedGroupKeys((current) => ({ ...current, [groupKey]: !(current[groupKey] ?? false) })),
  };
}

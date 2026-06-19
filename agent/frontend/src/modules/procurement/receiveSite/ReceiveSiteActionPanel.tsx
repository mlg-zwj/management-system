"use client";

import { useEffect, useState } from "react";
import { Check, Loader2 } from "lucide-react";

import type { ReceiveSiteAssignment } from "@/lib/api";
import type { ReceiveSiteGroup } from "./receiveSitePromptModel";

export function ReceiveSiteActionPanel({
  busy,
  groups,
  onSubmit,
  onValidationError,
}: {
  busy: boolean;
  groups: ReceiveSiteGroup[];
  onSubmit: (assignments: ReceiveSiteAssignment[]) => void;
  onValidationError: (message: string) => void;
}) {
  const [forms, setForms] = useState<Record<string, ReceiveSiteAssignment>>({});

  useEffect(() => {
    if (groups.length === 0) {
      setForms({});
      return;
    }
    const next: Record<string, ReceiveSiteAssignment> = {};
    for (const group of groups) {
      const site = group.receiveSiteOptions?.[0] ?? {};
      next[group.targetGroupKey] = {
        targetGroupKey: group.targetGroupKey,
        receiveSiteId: site.receiveSiteId ?? null,
        receiveSiteName: site.receiveSiteName ?? "",
        receiveSiteType: site.receiveSiteType ?? "",
        receiveAddressSnapshot: site.receiveAddressSnapshot ?? "",
      };
    }
    setForms(next);
  }, [groups]);

  if (groups.length === 0) {
    return null;
  }

  function updateReceiveSite(groupKey: string, patch: Partial<ReceiveSiteAssignment>) {
    setForms((current) => ({
      ...current,
      [groupKey]: {
        ...(current[groupKey] ?? { targetGroupKey: groupKey }),
        ...patch,
      },
    }));
  }

  function handleOption(group: ReceiveSiteGroup, optionIndex: number) {
    const option = group.receiveSiteOptions?.[optionIndex];
    if (!option) {
      return;
    }
    updateReceiveSite(group.targetGroupKey, {
      receiveSiteId: option.receiveSiteId ?? null,
      receiveSiteName: option.receiveSiteName ?? "",
      receiveSiteType: option.receiveSiteType ?? "",
      receiveAddressSnapshot: option.receiveAddressSnapshot ?? "",
    });
  }

  function handleSubmit() {
    const missingGroups = groups.filter((group) => {
      const assignment = forms[group.targetGroupKey];
      return !assignment?.receiveSiteName;
    });
    if (missingGroups.length > 0) {
      onValidationError("请为当前显示的拆单分组选择收货点。");
      return;
    }
    const visibleGroupKeys = new Set(groups.map((group) => group.targetGroupKey));
    const assignments = Object.values(forms).filter(
      (assignment) => assignment.targetGroupKey && visibleGroupKeys.has(assignment.targetGroupKey),
    );
    onSubmit(assignments);
  }

  return (
    <section className="workflow-action-panel">
      <div className="workflow-action-heading">
        <div>
          <strong>选择收货点</strong>
          <span>采购流程已暂停，请为每个拆单分组指定收货点。</span>
        </div>
      </div>
      <div className="workflow-field-list">
        {groups.map((group) => {
          const form = forms[group.targetGroupKey] ?? {
            targetGroupKey: group.targetGroupKey,
          };
          return (
            <div className="workflow-field-card" key={group.targetGroupKey}>
              <div className="workflow-field-title">
                <strong>{group.groupName ?? group.targetGroupKey}</strong>
                <span>{group.itemCount ?? 0} 条明细</span>
              </div>
              <select
                disabled={!group.receiveSiteOptions || group.receiveSiteOptions.length === 0}
                value={Math.max(
                  0,
                  group.receiveSiteOptions?.findIndex(
                    (option) =>
                      String(option.receiveSiteId ?? option.receiveSiteName ?? "") ===
                      String(form.receiveSiteId ?? form.receiveSiteName ?? ""),
                  ) ?? 0,
                )}
                onChange={(event) => handleOption(group, Number(event.target.value))}
              >
                {group.receiveSiteOptions && group.receiveSiteOptions.length > 0 ? (
                  group.receiveSiteOptions.map((option, index) => (
                    <option key={`${group.targetGroupKey}:${index}`} value={index}>
                      {option.receiveSiteName ?? `收货点 ${index + 1}`}
                    </option>
                  ))
                ) : (
                  <option value={0}>暂无可选收货点</option>
                )}
              </select>
            </div>
          );
        })}
      </div>
      <button
        className="workflow-primary-button"
        disabled={busy}
        type="button"
        onClick={handleSubmit}
      >
        {busy ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
        <span>提交收货点并继续</span>
      </button>
    </section>
  );
}

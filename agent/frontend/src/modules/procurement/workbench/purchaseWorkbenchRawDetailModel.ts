import { normalizePurchaseWorkbenchDetail } from "./purchaseWorkbenchDetailNormalizeModel";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";
import type { PurchaseWorkbenchDetail } from "./types";

export function groupPurchaseWorkbenchDetails(
  details: Record<string, unknown>[],
  options: {
    sourceRecords?: Array<Record<string, unknown> | null | undefined>;
    fallbackProjectLabel: string;
    fallbackMaterialTypeLabel: string;
    fallbackGroupLabel?: string;
    fallbackSplitTypeLabel: string;
    fallbackStatusLabel: string;
  },
) {
  const normalized = details.map((detail, index) =>
    normalizePurchaseWorkbenchDetail(detail, index, {
      sourceRecords: options.sourceRecords,
      fallbackMoldNo: options.fallbackProjectLabel,
      fallbackMaterialTypeLabel: options.fallbackMaterialTypeLabel,
      fallbackSplitTypeLabel: options.fallbackSplitTypeLabel,
      fallbackStatusLabel: options.fallbackStatusLabel,
    }),
  );
  const groups = new Map<string, PurchaseWorkbenchDetail[]>();
  for (const detail of normalized) {
    const projectLabel = detail.moldNo ?? options.fallbackProjectLabel;
    const materialTypeLabel = detail.materialTypeLabel || options.fallbackMaterialTypeLabel;
    const split = safePurchaseWorkbenchRuleLabel(detail.splitTypeLabel, options.fallbackSplitTypeLabel || "拆单分组");
    const groupIdentity = options.fallbackGroupLabel || split;
    const key = `${projectLabel}:${materialTypeLabel}:${groupIdentity}:${split}`;
    groups.set(key, [...(groups.get(key) ?? []), detail]);
  }
  if (groups.size === 0) {
    groups.set(
      `${options.fallbackProjectLabel}:${options.fallbackMaterialTypeLabel}:${options.fallbackGroupLabel || options.fallbackSplitTypeLabel}:${safePurchaseWorkbenchRuleLabel(options.fallbackSplitTypeLabel, "拆单分组")}`,
      [],
    );
  }
  return Array.from(groups.entries()).map(([key, rows]) => {
    const [projectLabel, materialTypeLabel, groupLabel, ruleLabel] = key.split(":");
    const safeRuleLabel = safePurchaseWorkbenchRuleLabel(ruleLabel, "拆单分组");
    return {
      projectLabel: projectLabel || options.fallbackProjectLabel,
      materialTypeLabel: materialTypeLabel || options.fallbackMaterialTypeLabel,
      label: groupLabel || safeRuleLabel,
      ruleLabel: safeRuleLabel,
      details: rows,
    };
  });
}

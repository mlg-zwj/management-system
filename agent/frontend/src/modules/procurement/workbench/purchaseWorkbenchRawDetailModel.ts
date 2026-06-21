import { normalizePurchaseWorkbenchDetail } from "./purchaseWorkbenchDetailNormalizeModel";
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
    const split = detail.splitTypeLabel || options.fallbackSplitTypeLabel;
    const key = `${projectLabel}:${materialTypeLabel}:${split}`;
    groups.set(key, [...(groups.get(key) ?? []), detail]);
  }
  if (groups.size === 0) {
    groups.set(
      `${options.fallbackProjectLabel}:${options.fallbackMaterialTypeLabel}:${options.fallbackSplitTypeLabel}`,
      [],
    );
  }
  return Array.from(groups.entries()).map(([key, rows]) => {
    const [projectLabel, materialTypeLabel, ruleLabel] = key.split(":");
    return {
      projectLabel: projectLabel || options.fallbackProjectLabel,
      materialTypeLabel: materialTypeLabel || options.fallbackMaterialTypeLabel,
      label: options.fallbackGroupLabel || ruleLabel || options.fallbackSplitTypeLabel,
      ruleLabel: ruleLabel || options.fallbackSplitTypeLabel,
      details: rows,
    };
  });
}

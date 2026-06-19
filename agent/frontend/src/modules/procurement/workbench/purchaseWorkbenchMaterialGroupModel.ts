import type { PurchaseWorkbenchGroup } from "./types";
import {
  compactDisplayText,
  firstCompactText,
} from "./utils";

export const PURCHASE_WORKBENCH_MOLD_KEYS = [
  "moldNo",
  "mold_no",
  "moldCode",
  "mold_code",
  "mouldNo",
  "mould_no",
  "mouldCode",
  "mould_code",
  "projectNo",
  "project_no",
  "projectCode",
  "project_code",
];

export const PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS = [
  "bizType",
  "biz_type",
  "sheetType",
  "sheet_type",
  "sourceType",
  "source_type",
  "materialType",
  "material_type",
  "procurementCategory",
  "procurement_category",
  "materialCategory",
  "material_category",
  "itemCategory",
  "item_category",
  "productCategory",
  "product_category",
  "categoryType",
  "category_type",
  "groupKey",
  "group_key",
  "type",
];

export const PURCHASE_WORKBENCH_MATERIAL_LABELS: Record<string, string> = {
  steel: "钢料",
  steel_plate: "钢料",
  steelplate: "钢料",
  hardware: "五金",
  hardware_standard: "五金",
  hardwarestandard: "五金",
};

function moldLabelFromText(value: string | null | undefined) {
  const text = value?.trim();
  if (!text) {
    return null;
  }
  const match = text.match(/M\d{4,}(?:[.-]?P\d+)?/i);
  return match?.[0] ?? null;
}

export function firstMoldLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  fallback?: string | null,
) {
  const direct = firstCompactText(records, PURCHASE_WORKBENCH_MOLD_KEYS);
  return direct ?? moldLabelFromText(fallback ?? "") ?? null;
}

function normalizeWorkbenchToken(value: string) {
  return value.trim().toLowerCase().replace(/[\s-]+/g, "_");
}

function materialGroupLabelFromText(text: string, fallback = "物料") {
  const tokenLabel = PURCHASE_WORKBENCH_MATERIAL_LABELS[normalizeWorkbenchToken(text)];
  if (tokenLabel) {
    return tokenLabel;
  }
  if (/钢|steel|plate|sheet/i.test(text)) {
    return "钢料";
  }
  if (/五金|零件|标准件|螺丝|螺钉|垫圈|轴承|hardware|standard|part|component/i.test(text)) {
    return "五金";
  }
  return fallback;
}

export function materialGroupLabel(
  source: Record<string, unknown> | null | undefined,
  details: Record<string, unknown>[],
  fallback = "物料",
) {
  const sourceLabel = firstCompactText(
    [source],
    PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS,
  );
  if (sourceLabel) {
    return materialGroupLabelFromText(sourceLabel, sourceLabel);
  }
  const detailText = details
    .slice(0, 6)
    .map((detail) =>
      [
        detail.materialName,
        detail.partName,
        detail.name,
        detail.categoryName,
        detail.category_name,
        detail.category,
        detail.sheetType,
        detail.sheet_type,
        detail.materialType,
        detail.material_type,
        detail.sourceType,
        detail.source_type,
        detail.material,
        detail.spec,
        detail.specification,
      ]
        .map(compactDisplayText)
        .filter(Boolean)
        .join(" "),
    )
    .join(" ");
  return materialGroupLabelFromText(detailText, fallback);
}

export function materialGroupLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallback = "物料",
) {
  const sourceLabel = firstCompactText(records, PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS);
  if (sourceLabel) {
    return materialGroupLabelFromText(sourceLabel, sourceLabel);
  }
  return materialGroupLabel(null, details, fallback);
}

export function groupedDetailsByMaterial(details: Record<string, unknown>[], fallbackLabel: string) {
  const groups = new Map<string, Record<string, unknown>[]>();
  for (const detail of details) {
    const label = materialGroupLabel(null, [detail], fallbackLabel);
    groups.set(label, [...(groups.get(label) ?? []), detail]);
  }
  if (groups.size === 0) {
    groups.set(fallbackLabel, []);
  }
  return Array.from(groups.entries()).map(([label, rows]) => ({ label, rows }));
}

export function purchaseWorkbenchMaterialTypeTag(group: PurchaseWorkbenchGroup) {
  const label = group.materialTypeLabel;
  if (!label || label === "物料") {
    return null;
  }
  if (label.includes("钢料")) {
    return group.deadlineLabel ? `${label} · 交期 ${group.deadlineLabel}` : label;
  }
  return label;
}

export function purchaseWorkbenchMaterialTypeLabels(groups: PurchaseWorkbenchGroup[]) {
  return Array.from(
    new Set(
      groups
        .map(purchaseWorkbenchMaterialTypeTag)
        .filter((label): label is string => Boolean(label && label !== "物料")),
    ),
  );
}

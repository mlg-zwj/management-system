import { PURCHASE_WORKBENCH_MATERIAL_LABELS } from "./purchaseWorkbenchMaterialGroupModel";
import {
  compactDisplayText,
  firstCompactText,
  getRecordArray,
} from "./utils";

export const PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS = [
  "categoryName",
  "category_name",
  "legacyCategoryName",
  "legacy_category_name",
  "ruleCategory",
  "rule_category",
  "splitRuleCategory",
  "split_rule_category",
  "splitType",
  "split_type",
  "splitCategory",
  "split_category",
  "matchKeyword",
  "match_keyword",
];

export const PURCHASE_WORKBENCH_GROUP_TITLE_KEYS = [
  "erpSplitGroupNo",
  "erp_split_group_no",
  "splitGroupNo",
  "split_group_no",
  "groupNo",
  "group_no",
  "groupName",
  "group_name",
];

export const PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS = [
  "groupKey",
  "group_key",
  "erpGroupKey",
  "erp_group_key",
  "erpSplitGroupId",
  "erp_split_group_id",
  "erpGroupId",
  "erp_group_id",
  "groupId",
  "group_id",
  "erpSplitGroupNo",
  "erp_split_group_no",
  "groupNo",
  "group_no",
  "groupName",
  "group_name",
];

function normalizeWorkbenchToken(value: string) {
  return value.trim().toLowerCase().replace(/[\s-]+/g, "_");
}

function isMaterialTypeOnlyLabel(text: string) {
  const normalized = text.trim();
  if (!normalized) {
    return false;
  }
  if (PURCHASE_WORKBENCH_MATERIAL_LABELS[normalizeWorkbenchToken(normalized)]) {
    return true;
  }
  return ["钢料", "五金"].includes(normalized);
}

function splitTypeLabelFromText(text: string, fallback = "未匹配规则") {
  const normalized = text.trim();
  if (!normalized) {
    return fallback;
  }
  if (isMaterialTypeOnlyLabel(normalized)) {
    return fallback;
  }
  return normalized;
}

export function splitTypeLabel(
  source: Record<string, unknown> | null | undefined,
  details: Record<string, unknown>[],
  fallback = "未匹配规则",
) {
  const sourceLabel = firstCompactText([source], PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (sourceLabel) {
    return splitTypeLabelFromText(sourceLabel, fallback);
  }
  const detailLabel = firstCompactText(details, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (detailLabel) {
    return splitTypeLabelFromText(detailLabel, fallback);
  }
  return fallback;
}

export function splitTypeLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallback = "未同步规则类别",
) {
  const sourceLabel = firstCompactText(records, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (sourceLabel) {
    return splitTypeLabelFromText(sourceLabel, fallback);
  }
  const identityValues = new Set(
    records
      .flatMap((record) => PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS.map((key) => compactDisplayText(record?.[key])))
      .filter((value): value is string => Boolean(value)),
  );
  for (const record of records) {
    if (!record) {
      continue;
    }
    const groups = [
      ...getRecordArray(record.splitGroups),
      ...getRecordArray(record.groups),
      ...getRecordArray(record.dispatchGroups),
      ...getRecordArray(record.split_groups),
    ];
    const matchedGroups = groups.filter((group) =>
      PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS.some((key) => {
        const value = compactDisplayText(group[key]);
        return Boolean(value && identityValues.has(value));
      }),
    );
    const groupLabel = firstCompactText(
      matchedGroups.length > 0 ? matchedGroups : groups,
      PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS,
    );
    if (groupLabel) {
      return splitTypeLabelFromText(groupLabel, fallback);
    }
  }
  const detailLabel = firstCompactText(details, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (detailLabel) {
    return splitTypeLabelFromText(detailLabel, fallback);
  }
  return fallback;
}

export function groupTitleLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  fallback = "拆单组",
) {
  return firstCompactText(records, PURCHASE_WORKBENCH_GROUP_TITLE_KEYS) ?? fallback;
}

import { dedupePurchaseWorkbenchDetails } from "./purchaseWorkbenchDetailIdentityModel";
import {
  firstCompactText,
  getRecordArray,
} from "./utils";

export function purchaseWorkbenchEffectiveDetails(
  group: Record<string, unknown>,
  allDetails: Record<string, unknown>[],
) {
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) {
    return mergePurchaseWorkbenchDeliveryMetrics(
      dedupePurchaseWorkbenchDetails(groupDetails),
      allDetails,
    );
  }
  if (!Array.isArray(group.detailIndexes)) {
    return dedupePurchaseWorkbenchDetails(allDetails);
  }
  return dedupePurchaseWorkbenchDetails(group.detailIndexes
    .map((value) => {
      const index = Number(value);
      return Number.isInteger(index) && index >= 0 && index < allDetails.length ? allDetails[index] : null;
    })
    .filter((item): item is Record<string, unknown> => Boolean(item)));
}

export function purchaseWorkbenchDeliveryMergeKey(row: Record<string, unknown>) {
  const materialNo =
    firstCompactText(
      [row],
      [
        "materialNo",
        "material_no",
        "partNo",
        "part_no",
        "itemCode",
        "item_code",
        "specification",
        "specificationText",
        "specification_text",
        "materialMark",
        "material_mark",
      ],
    ) ?? "";
  if (!materialNo.trim()) {
    return null;
  }
  const moldNo = firstCompactText([row], ["moldNo", "mold_no", "projectNo", "project_no"]) ?? "";
  return `${materialNo.trim().toLowerCase()}|${moldNo.trim().toLowerCase()}`;
}

function mergePurchaseWorkbenchDeliveryMetrics(
  baseDetails: Record<string, unknown>[],
  latestDetails: Record<string, unknown>[],
) {
  if (baseDetails.length === 0 || latestDetails.length === 0) {
    return baseDetails;
  }
  const latestByKey = new Map<string, Record<string, unknown>>();
  for (const detail of latestDetails) {
    const key = purchaseWorkbenchDeliveryMergeKey(detail);
    if (key) {
      latestByKey.set(key, detail);
    }
  }
  if (latestByKey.size === 0) {
    return baseDetails;
  }
  return baseDetails.map((detail) => {
    const key = purchaseWorkbenchDeliveryMergeKey(detail);
    const latest = key ? latestByKey.get(key) : undefined;
    return latest ? { ...detail, ...latest } : detail;
  });
}

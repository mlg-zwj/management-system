import { dedupePurchaseWorkbenchDetails } from "./purchaseWorkbenchDetailIdentityModel";
import {
  getRecord,
  getRecordArray,
} from "./utils";

export function expandPurchaseWorkbenchRecords(records: Array<Record<string, unknown> | null | undefined>) {
  const result: Record<string, unknown>[] = [];
  const pushRecord = (record: Record<string, unknown> | null | undefined) => {
    if (record && !result.includes(record)) {
      result.push(record);
    }
  };
  for (const record of records) {
    pushRecord(record);
    const payload = getRecord(record?.payload);
    const erpPayload = getRecord(record?.erpPayload);
    const erpProgress = getRecord(record?.erpProgress);
    pushRecord(payload);
    pushRecord(erpPayload);
    pushRecord(erpProgress);
    pushRecord(getRecord(record?.group));
    pushRecord(getRecord(payload?.group));
    pushRecord(getRecord(erpPayload?.group));
    pushRecord(getRecord(payload?.erpProgress));
    pushRecord(getRecord(erpPayload?.erpProgress));
    pushRecord(getRecord(erpPayload?.progressSnapshot));
    pushRecord(getRecord(erpPayload?.payload));
    pushRecord(getRecord(record?.buyerTask));
    pushRecord(getRecord(payload?.buyerTask));
    pushRecord(getRecord(erpPayload?.buyerTask));
    pushRecord(getRecord(record?.publishPayload));
    pushRecord(getRecord(payload?.publishPayload));
    pushRecord(getRecord(erpPayload?.publishPayload));
    pushRecord(getRecord(record?.erpRoutePreview));
    pushRecord(getRecord(record?.routePreview));
    pushRecord(getRecord(payload?.erpRoutePreview));
    pushRecord(getRecord(payload?.routePreview));
    pushRecord(getRecord(erpPayload?.erpRoutePreview));
    pushRecord(getRecord(erpPayload?.routePreview));
  }
  return result;
}

export function detailRowsFromRecord(record: Record<string, unknown> | null | undefined): Record<string, unknown>[] {
  if (!record) {
    return [];
  }
  const erpPayload = getRecord(record.erpPayload);
  const erpProgress = getRecord(record.erpProgress);
  const erpSnapshot = getRecord(erpPayload?.progressSnapshot);
  const nestedErpProgress = getRecord(erpPayload?.erpProgress);
  const records = [
    erpProgress,
    erpSnapshot,
    nestedErpProgress,
    erpPayload,
    record,
    getRecord(record.payload),
  ].filter((item): item is Record<string, unknown> => Boolean(item));
  for (const source of records) {
    for (const key of ["details", "items", "rows", "materialRows", "pendingDetails", "detailList"]) {
      const rows = getRecordArray(source[key]);
      if (rows.length > 0) {
        return dedupePurchaseWorkbenchDetails(rows);
      }
    }
  }
  return [];
}

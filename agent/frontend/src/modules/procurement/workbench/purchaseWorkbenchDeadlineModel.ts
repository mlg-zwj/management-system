import { formatDateOnly } from "./utils";

export const PURCHASE_WORKBENCH_DEADLINE_KEYS = [
  "expectedDate",
  "expected_date",
  "latestExpectedDate",
  "latest_expected_date",
  "expectedArrivalDate",
  "expected_arrival_date",
  "estimatedArrivalDate",
  "estimated_arrival_date",
  "deliveryDate",
  "delivery_date",
  "plannedDeliveryDate",
  "planned_delivery_date",
  "requiredDeliveryDate",
  "required_delivery_date",
  "deliveryDeadline",
  "delivery_deadline",
  "deadlineAt",
  "deadline_at",
  "dueDate",
  "due_date",
  "expectedArrivalTime",
  "expected_arrival_time",
  "estimatedArrivalTime",
  "estimated_arrival_time",
  "arrivalEta",
  "arrival_eta",
];

function firstDateLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): string | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const date = formatDateOnly(record[key]);
      if (date) {
        return date;
      }
    }
  }
  return null;
}

export function purchaseWorkbenchDeadlineLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
) {
  return firstDateLabel(records, PURCHASE_WORKBENCH_DEADLINE_KEYS) ?? firstDateLabel(details, PURCHASE_WORKBENCH_DEADLINE_KEYS);
}

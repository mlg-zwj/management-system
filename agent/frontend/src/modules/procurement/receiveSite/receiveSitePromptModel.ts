import type { StandardEvent } from "@/lib/api";

export type ReceiveSiteOption = {
  receiveSiteId?: number | string | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiveAddressSnapshot?: string | null;
};

export type ReceiveSiteGroup = {
  targetGroupKey: string;
  groupName?: string | null;
  itemCount?: number;
  currentReceiveSite?: ReceiveSiteOption | null;
  receiveSiteOptions?: ReceiveSiteOption[];
};

export const FIXED_RECEIVE_SITE_OPTIONS: ReceiveSiteOption[] = [
  {
    receiveSiteId: 1,
    receiveSiteName: "青岛",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "青岛",
  },
  {
    receiveSiteId: 2,
    receiveSiteName: "江苏",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "江苏",
  },
];

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

export function getReceiveSiteOptions(value: unknown): ReceiveSiteOption[] {
  if (!Array.isArray(value)) {
    return FIXED_RECEIVE_SITE_OPTIONS;
  }
  const options = value.filter(
    (item): item is ReceiveSiteOption =>
      Boolean(item) && typeof item === "object" && Boolean((item as ReceiveSiteOption).receiveSiteName),
  );
  return options.length > 0 ? options : FIXED_RECEIVE_SITE_OPTIONS;
}

export function getReceiveSiteGroups(payload: Record<string, unknown>): ReceiveSiteGroup[] {
  const groups = payload.groups;
  if (!Array.isArray(groups)) {
    return [];
  }
  const uniqueGroups = new Map<string, ReceiveSiteGroup>();
  groups
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === "object")
    .forEach((item, index) => {
      const targetGroupKey = getString(item.targetGroupKey) ?? `group-${index + 1}`;
      const existing = uniqueGroups.get(targetGroupKey);
      uniqueGroups.set(targetGroupKey, {
        targetGroupKey,
        groupName: existing?.groupName ?? getString(item.groupName),
        itemCount: (existing?.itemCount ?? 0) + (getNumber(item.itemCount) ?? 0),
        currentReceiveSite:
          existing?.currentReceiveSite ??
          (item.currentReceiveSite && typeof item.currentReceiveSite === "object"
            ? (item.currentReceiveSite as ReceiveSiteOption)
            : null),
        receiveSiteOptions: existing?.receiveSiteOptions ?? getReceiveSiteOptions(item.receiveSiteOptions),
      });
    });
  return Array.from(uniqueGroups.values());
}

export function latestReceiveSitePrompt(events: StandardEvent[]): ReceiveSiteGroup[] {
  let groups: ReceiveSiteGroup[] = [];
  for (const event of events) {
    if (event.type === "workflow.procurement.receive_site_required") {
      groups = getReceiveSiteGroups(event.payload);
    }
    if (
      event.type === "workflow.procurement.receive_site_submitted" ||
      event.type === "workflow.procurement.completed" ||
      event.type === "workflow.procurement.failed"
    ) {
      groups = [];
    }
  }
  return groups;
}

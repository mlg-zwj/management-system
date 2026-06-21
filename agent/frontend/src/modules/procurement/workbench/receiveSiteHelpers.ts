import type { BuyerReceiveSiteOption } from "@/lib/api";
import type { BuyerTaskReceiveSiteOption } from "./types";
import { plainText } from "./utils";

export type BuyerReceiveSiteValue = "qingdao" | "jiangsu";

export const DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS = ["qingdao", "青岛", "qd"];

export const BUYER_RECEIVE_SITE_FALLBACKS: BuyerTaskReceiveSiteOption[] = [
  {
    value: "qingdao",
    label: "青岛",
    aliases: ["qingdao", "青岛", "qd"],
    receiveSiteId: 1,
    receiveSiteName: "青岛",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "青岛",
  },
  {
    value: "jiangsu",
    label: "江苏",
    aliases: ["jiangsu", "江苏", "js"],
    receiveSiteId: 2,
    receiveSiteName: "江苏",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "江苏",
  },
];

export function normalizeBuyerReceiveSiteOption(
  option: BuyerReceiveSiteOption,
  index: number,
): BuyerTaskReceiveSiteOption | null {
  const receiveSiteName = plainText(option.receiveSiteName, "").trim();
  if (!receiveSiteName) {
    return null;
  }
  const receiveSiteId = option.receiveSiteId ?? receiveSiteName;
  const value = String(receiveSiteId ?? receiveSiteName ?? index);
  const receiveSiteType = option.receiveSiteType ?? null;
  const receiveAddressSnapshot = option.receiveAddressSnapshot?.trim() || receiveSiteName;
  const siteCode = option.siteCode?.trim() || null;
  const siteTypeLabel = option.siteTypeLabel?.trim() || null;
  const aliases = [value, receiveSiteName, receiveAddressSnapshot, siteCode, receiveSiteType]
    .filter((item): item is string => Boolean(item))
    .map((item) => item.toLowerCase());
  return {
    receiveSiteId,
    receiveSiteName,
    receiveSiteType,
    receiveAddressSnapshot,
    siteCode,
    siteTypeLabel,
    value,
    label: siteTypeLabel ? `${receiveSiteName} (${siteTypeLabel})` : receiveSiteName,
    aliases,
  };
}

export function normalizeBuyerReceiveSiteOptions(
  options: BuyerReceiveSiteOption[],
): BuyerTaskReceiveSiteOption[] {
  const sites: BuyerTaskReceiveSiteOption[] = [];
  const seen = new Set<string>();
  for (const [index, option] of options.entries()) {
    const site = normalizeBuyerReceiveSiteOption(option, index);
    if (!site || seen.has(site.value)) {
      continue;
    }
    seen.add(site.value);
    sites.push(site);
  }
  return sites.length > 0 ? sites : BUYER_RECEIVE_SITE_FALLBACKS;
}

export function selectedReceiveSite(
  value: string,
  receiveSites: BuyerTaskReceiveSiteOption[] = BUYER_RECEIVE_SITE_FALLBACKS,
) {
  return (
    receiveSites.find((site) => site.value === value) ??
    defaultBuyerReceiveSite(receiveSites) ??
    BUYER_RECEIVE_SITE_FALLBACKS[0]
  );
}

export function normalizeRegion(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

export function buyerReceiveSiteMatchesDefault(site: {
  value?: string | null;
  label?: string | null;
  receiveSiteName?: string | null;
  receiveAddressSnapshot?: string | null;
  aliases?: string[];
}) {
  const text = [
    site.value,
    site.label,
    site.receiveSiteName,
    site.receiveAddressSnapshot,
    ...(site.aliases ?? []),
  ]
    .map((item) => normalizeRegion(item))
    .filter(Boolean)
    .join(" ");
  return DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS.some((keyword) => text.includes(keyword));
}

export function defaultBuyerReceiveSite(receiveSites: BuyerTaskReceiveSiteOption[]) {
  return receiveSites.find(buyerReceiveSiteMatchesDefault) ?? receiveSites[0];
}

export function receiveSiteValueFromGroup(
  group: Record<string, unknown>,
  receiveSites: BuyerTaskReceiveSiteOption[],
): string {
  const receiveSiteId = group.receiveSiteId;
  if (receiveSiteId !== undefined && receiveSiteId !== null && receiveSiteId !== "") {
    const matchedById = receiveSites.find(
      (site) => String(site.receiveSiteId) === String(receiveSiteId),
    );
    if (matchedById) {
      return matchedById.value;
    }
  }
  const source = normalizeRegion(
    group.receiveSiteName ?? group.receiveAddressSnapshot ?? group.region ?? group.area,
  );
  if (source) {
    const matched = receiveSites.find(
      (site) =>
        source.includes(site.value) ||
        source.includes(site.receiveSiteName.toLowerCase()) ||
        source.includes(site.label.toLowerCase()) ||
        site.aliases.some((alias) => source.includes(alias)),
    );
    if (matched) {
      return matched.value;
    }
  }
  return defaultBuyerReceiveSite(receiveSites)?.value ?? BUYER_RECEIVE_SITE_FALLBACKS[0].value;
}

import type {
  RoleAttentionLoadContext,
  RoleAttentionProvider,
  RoleAttentionSource,
  RoleAttentionSummary,
} from "./types";

export type RoleAttentionRegistryOptions = {
  replace?: boolean;
};

function normalizeRoleKey(roleKey: string | null | undefined): string {
  return String(roleKey || "").trim().toLowerCase();
}

export function normalizeRoleAttentionSourceId(
  sourceId: string | null | undefined,
  fallback = "",
): string {
  return String(sourceId || fallback).trim().toLowerCase();
}

function normalizePendingCount(value: number | null | undefined): number {
  return Number.isFinite(value) ? Math.max(Number(value), 0) : 0;
}

function roleAttentionProviderSupportsRole(provider: RoleAttentionProvider, roleKey: string): boolean {
  try {
    return provider.supportsRole?.(roleKey) !== false;
  } catch {
    return false;
  }
}

export class RoleAttentionRegistry {
  private readonly providers = new Map<string, RoleAttentionProvider>();

  register(provider: RoleAttentionProvider, options: RoleAttentionRegistryOptions = {}): () => boolean {
    const providerId = normalizeRoleAttentionSourceId(provider.id);
    if (!providerId) {
      throw new Error("Role attention provider id is required.");
    }
    if (this.providers.has(providerId) && options.replace !== true) {
      throw new Error(`Role attention provider already registered: ${providerId}`);
    }
    this.providers.set(providerId, {
      ...provider,
      id: providerId,
    });
    return () => this.unregister(providerId);
  }

  unregister(providerId: string): boolean {
    return this.providers.delete(normalizeRoleAttentionSourceId(providerId));
  }

  list(): RoleAttentionProvider[] {
    return Array.from(this.providers.values()).sort((left, right) => left.id.localeCompare(right.id));
  }

  async loadSummary(context: RoleAttentionLoadContext): Promise<RoleAttentionSummary> {
    const roleKey = normalizeRoleKey(context.roleKey);
    if (!roleKey) {
      return roleAttentionSummary(roleKey, []);
    }
    const sourceId = normalizeRoleAttentionSourceId(context.sourceId);
    const providers = this.list().filter((provider) =>
      (!sourceId || provider.id === sourceId) &&
      roleAttentionProviderSupportsRole(provider, roleKey),
    );
    const results = await Promise.allSettled(
      providers.map(async (provider) => {
        const source = await provider.load({ roleKey, sourceId: sourceId || null });
        return source ? { provider, source } : null;
      }),
    );
    const sources = results
      .flatMap((result) => (result.status === "fulfilled" && result.value ? [result.value] : []))
      .map(({ provider, source }) => ({
        ...source,
        id: normalizeRoleAttentionSourceId(source.id, provider.id),
        pendingCount: normalizePendingCount(source.pendingCount),
      }))
      .filter((source) => source.pendingCount > 0);
    return roleAttentionSummary(roleKey, sources);
  }

  clear(): void {
    this.providers.clear();
  }
}

export function roleAttentionSummary(
  roleKey: string,
  sources: RoleAttentionSource[],
): RoleAttentionSummary {
  const pendingCount = sources.reduce((sum, source) => sum + normalizePendingCount(source.pendingCount), 0);
  return {
    roleKey,
    pendingCount,
    hasPending: pendingCount > 0,
    sources,
  };
}

export function mergeRoleAttentionSourceSummary(
  current: RoleAttentionSummary | null,
  nextSourceSummary: RoleAttentionSummary,
  roleKey: string,
  sourceId: string,
): RoleAttentionSummary {
  const normalizedSourceId = normalizeRoleAttentionSourceId(sourceId);
  if (!current || !normalizedSourceId) {
    return nextSourceSummary;
  }
  const nextSources = [
    ...current.sources.filter(
      (source) => normalizeRoleAttentionSourceId(source.id) !== normalizedSourceId,
    ),
    ...nextSourceSummary.sources,
  ];
  return roleAttentionSummary(roleKey, nextSources);
}

export function roleAttentionRoleKeysMatch(
  leftRoleKey: string | null | undefined,
  rightRoleKey: string | null | undefined,
  sourceId?: string | null,
): boolean {
  const left = normalizeRoleKey(leftRoleKey);
  const right = normalizeRoleKey(rightRoleKey);
  if (!left || !right) {
    return false;
  }
  if (left === right) {
    return true;
  }
  const normalizedSourceId = normalizeRoleAttentionSourceId(sourceId);
  return roleAttentionRegistry.list().some(
    (provider) =>
      typeof provider.supportsRole === "function" &&
      (!normalizedSourceId || provider.id === normalizedSourceId) &&
      roleAttentionProviderSupportsRole(provider, left) &&
      roleAttentionProviderSupportsRole(provider, right),
  );
}

export const roleAttentionRegistry = new RoleAttentionRegistry();

export function loadRoleAttentionSummary(context: RoleAttentionLoadContext): Promise<RoleAttentionSummary> {
  return roleAttentionRegistry.loadSummary(context);
}

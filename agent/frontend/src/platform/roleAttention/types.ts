export type RoleAttentionLoadContext = {
  roleKey: string;
};

export type RoleAttentionSource = {
  id: string;
  label?: string;
  pendingCount: number;
  latestAt?: string | null;
};

export type RoleAttentionProvider = {
  id: string;
  supportsRole?: (roleKey: string) => boolean;
  load: (context: RoleAttentionLoadContext) => Promise<RoleAttentionSource | null>;
};

export type RoleAttentionSummary = {
  roleKey: string;
  pendingCount: number;
  hasPending: boolean;
  sources: RoleAttentionSource[];
};

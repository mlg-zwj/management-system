export {
  ROLE_ATTENTION_REFRESH_EVENT,
  notifyRoleAttentionChanged,
  notifyRoleAttentionChangedSafely,
  type RoleAttentionRefreshDetail,
} from "./events";
export { ROLE_QUEUE_ATTENTION_SOURCE_ID } from "./sourceIds";
export {
  RoleAttentionRegistry,
  loadRoleAttentionSummary,
  mergeRoleAttentionSourceSummary,
  normalizeRoleAttentionSourceId,
  roleAttentionRoleKeysMatch,
  roleAttentionRegistry,
  roleAttentionSummary,
} from "./registry";
export { roleAttentionTitle } from "./summaryTitle";
export type {
  RoleAttentionLoadContext,
  RoleAttentionProvider,
  RoleAttentionSource,
  RoleAttentionSummary,
} from "./types";

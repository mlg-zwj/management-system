export {
  ROLE_ATTENTION_REFRESH_EVENT,
  notifyRoleAttentionChanged,
  type RoleAttentionRefreshDetail,
} from "./events";
export {
  RoleAttentionRegistry,
  loadRoleAttentionSummary,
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

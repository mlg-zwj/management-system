import { getRoleQueueSummary } from "@/lib/api";

import { roleAttentionRegistry } from "../registry";
import { ROLE_QUEUE_ATTENTION_SOURCE_ID } from "../sourceIds";

let registered = false;

export function registerRoleQueueAttentionProvider() {
  if (registered) {
    return;
  }
  roleAttentionRegistry.register({
    id: ROLE_QUEUE_ATTENTION_SOURCE_ID,
    async load({ roleKey }) {
      const summary = await getRoleQueueSummary(roleKey);
      return {
        id: ROLE_QUEUE_ATTENTION_SOURCE_ID,
        label: summary.label,
        pendingCount: summary.hasPending ? summary.pendingCount : 0,
      };
    },
  });
  registered = true;
}

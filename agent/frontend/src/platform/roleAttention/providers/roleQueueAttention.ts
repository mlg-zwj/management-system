import { getRoleQueueSummary } from "@/lib/api";

import { roleAttentionRegistry } from "../registry";

let registered = false;

export function registerRoleQueueAttentionProvider() {
  if (registered) {
    return;
  }
  roleAttentionRegistry.register({
    id: "role_queue",
    async load({ roleKey }) {
      const summary = await getRoleQueueSummary(roleKey);
      return {
        id: "role_queue",
        label: summary.label,
        pendingCount: summary.hasPending ? summary.pendingCount : 0,
      };
    },
  });
  registered = true;
}

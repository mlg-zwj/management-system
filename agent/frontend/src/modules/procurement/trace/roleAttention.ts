import { getProcurementTraceSummary } from "@/lib/api";
import { roleAttentionRegistry } from "@/platform/roleAttention";

import { isProcurementTraceRole } from "./access";

let registered = false;

export function registerProcurementTraceRoleAttention() {
  if (registered) {
    return;
  }
  roleAttentionRegistry.register({
    id: "procurement_trace",
    supportsRole: isProcurementTraceRole,
    async load({ roleKey }) {
      const summary = await getProcurementTraceSummary({ role_key: roleKey });
      return {
        id: "procurement_trace",
        label: "流程追踪",
        pendingCount: summary.unread_count,
        latestAt: summary.latest_occurred_at,
      };
    },
  });
  registered = true;
}

import { getProcurementTraceSummary } from "@/modules/procurement/trace/api";
import { roleAttentionRegistry } from "@/platform/roleAttention";

import { isProcurementTraceRole } from "./access";
import { PROCUREMENT_TRACE_ATTENTION_SOURCE_ID } from "./sourceIds";

let registered = false;

export function registerProcurementTraceRoleAttention() {
  if (registered) {
    return;
  }
  roleAttentionRegistry.register({
    id: PROCUREMENT_TRACE_ATTENTION_SOURCE_ID,
    supportsRole: isProcurementTraceRole,
    async load({ roleKey }) {
      const summary = await getProcurementTraceSummary({ role_key: roleKey });
      return {
        id: PROCUREMENT_TRACE_ATTENTION_SOURCE_ID,
        label: "流程追踪",
        pendingCount: summary.unread_count,
        latestAt: summary.latest_occurred_at,
      };
    },
  });
  registered = true;
}

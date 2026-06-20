import { resolvePendingMoldWholeOutsourceFollowup } from "@/modules/outsource/moldWholeOutsource/moldWholeOutsourceConversation";
import { ensureDefaultConversationInputRoutesRegistered } from "@/modules/conversationInputRoutes/registerDefaultConversationInputRoutes";
import {
  exceptionReportIntent,
  extractMoldNoFromText,
  moldWholeOutsourceIntent,
} from "@/modules/scheduling/conversationIntent";
import {
  conversationInputRouteRegistry,
  type ConversationInputRouteMessage,
  type ConversationInputRouteStage,
} from "@/modules/platform/conversation/inputRouteRegistry";

ensureDefaultConversationInputRoutesRegistered();

type SchedulingWriteActionType =
  | "scheduling.batch_schedule.confirm"
  | "scheduling.formal_schedule.confirm";

type SchedulingView = "gantt" | "machine_schedule" | "urgent_order";
type WorkOrderRoute =
  | { kind: "work_order_direct"; content: string }
  | { kind: "work_order_preview"; content: string };

export type SessionConversationInputRoute =
  | { kind: "empty" }
  | { kind: "todo"; content: string }
  | { kind: "pending_mold_whole_outsource"; content: string; moldNo: string }
  | { kind: "mold_whole_outsource"; content: string }
  | { kind: "embedded_outsource_suggestions"; content: string }
  | { kind: "scheduling_outsource_modal"; content: string }
  | { kind: "scheduling_route_adjustment_modal"; content: string }
  | { kind: "procurement_exception_report"; content: string }
  | { kind: "outsource_exception_report"; content: string }
  | { kind: "production_exception_report"; content: string }
  | { kind: "pending_part_processing"; content: string; query: string; partNo: string }
  | { kind: "scheduling_order_parts"; content: string }
  | { kind: "part_processing_status"; content: string }
  | { kind: "scheduling_view"; content: string; view: SchedulingView }
  | {
      kind: "scheduling_write";
      content: string;
      actionType: SchedulingWriteActionType;
      orders: string[];
      batchScope?: "explicit_orders" | "pending_orders";
    }
  | { kind: "embedded_preplan"; content: string }
  | { kind: "send"; content: string };

export type SessionConversationInputContext = {
  attachmentsCount: number;
  todoOnly: boolean;
  schedulingInlineToolsEnabled: boolean;
  procurementExceptionReportEnabled: boolean;
  outsourceConversationEnabled: boolean;
  messages: ConversationInputRouteMessage[];
  pendingMoldOutsourcePrompt: boolean;
  pendingPartProcessingPartNo: string | null;
};

export type SessionConversationSubmitRoute =
  | { kind: "empty" }
  | { kind: "todo"; content: string }
  | { kind: "pending_mold_whole_outsource"; content: string; moldNo: string }
  | WorkOrderRoute
  | { kind: "prepared_message"; content: string };

export type SessionConversationPendingLaunchRoute =
  | { kind: "empty" }
  | WorkOrderRoute
  | { kind: "prepared_message"; content: string };

type PendingMoldWholeOutsourceContext = {
  attachmentsCount: number;
  schedulingInlineToolsEnabled: boolean;
  messages: ConversationInputRouteMessage[];
  pendingMoldOutsourcePrompt: boolean;
  requireBareContent?: boolean;
};

function resolvePendingMoldWholeOutsourceRoute(
  content: string,
  context: PendingMoldWholeOutsourceContext,
): Extract<SessionConversationInputRoute, { kind: "pending_mold_whole_outsource" }> | null {
  if (context.attachmentsCount > 0 || !context.schedulingInlineToolsEnabled) {
    return null;
  }
  const pendingMoldNo = resolvePendingMoldWholeOutsourceFollowup({
    content,
    messages: context.messages,
    pendingPrompt: context.pendingMoldOutsourcePrompt,
    extractMoldNo: extractMoldNoFromText,
    moldWholeOutsourceIntent,
    requireBareContent: context.requireBareContent,
  });
  return pendingMoldNo
    ? { kind: "pending_mold_whole_outsource", content, moldNo: pendingMoldNo }
    : null;
}

export function resolveSessionConversationWorkOrderRoute(
  messageContent: string,
  workOrderGenerationEnabled: boolean,
): WorkOrderRoute | null {
  const content = messageContent.trim();
  return resolveRegisteredInputRoute("submit", content, {
    workOrderGenerationEnabled,
  }) as WorkOrderRoute | null;
}

export function resolveSessionConversationSubmitRoute(
  messageContent: string,
  context: {
    attachmentsCount: number;
    todoOnly: boolean;
    schedulingInlineToolsEnabled: boolean;
    workOrderGenerationEnabled: boolean;
    messages: ConversationInputRouteMessage[];
    pendingMoldOutsourcePrompt: boolean;
  },
): SessionConversationSubmitRoute {
  const content = messageContent.trim();
  if (!content) {
    return { kind: "empty" };
  }
  if (context.todoOnly) {
    return { kind: "todo", content };
  }
  const pendingMoldRoute = resolvePendingMoldWholeOutsourceRoute(content, {
    attachmentsCount: context.attachmentsCount,
    schedulingInlineToolsEnabled: context.schedulingInlineToolsEnabled,
    messages: context.messages,
    pendingMoldOutsourcePrompt: context.pendingMoldOutsourcePrompt,
    requireBareContent: true,
  });
  if (pendingMoldRoute) {
    return pendingMoldRoute;
  }
  return (
    (resolveRegisteredInputRoute("submit", content, {
      attachmentsCount: context.attachmentsCount,
      todoOnly: context.todoOnly,
      schedulingInlineToolsEnabled: context.schedulingInlineToolsEnabled,
      workOrderGenerationEnabled: context.workOrderGenerationEnabled,
      messages: context.messages,
      pendingMoldOutsourcePrompt: context.pendingMoldOutsourcePrompt,
    }) as SessionConversationSubmitRoute | null) ?? { kind: "prepared_message", content }
  );
}

export function resolveSessionConversationPendingLaunchRoute(
  messageContent: string,
  context: { workOrderGenerationEnabled: boolean },
): SessionConversationPendingLaunchRoute {
  const content = messageContent.trim();
  if (!content) {
    return { kind: "empty" };
  }
  return (
    (resolveRegisteredInputRoute("pendingLaunch", content, {
      workOrderGenerationEnabled: context.workOrderGenerationEnabled,
    }) as SessionConversationPendingLaunchRoute | null) ?? { kind: "prepared_message", content }
  );
}

export function resolveSessionConversationInputRoute(
  messageContent: string,
  context: SessionConversationInputContext,
): SessionConversationInputRoute {
  const content = messageContent.trim();
  if (!content) {
    return { kind: "empty" };
  }
  if (context.todoOnly) {
    return { kind: "todo", content };
  }

  const hasAttachments = context.attachmentsCount > 0;
  if (!hasAttachments && context.schedulingInlineToolsEnabled) {
    const pendingMoldRoute = resolvePendingMoldWholeOutsourceRoute(content, {
      attachmentsCount: context.attachmentsCount,
      schedulingInlineToolsEnabled: context.schedulingInlineToolsEnabled,
      messages: context.messages,
      pendingMoldOutsourcePrompt: context.pendingMoldOutsourcePrompt,
    });
    if (pendingMoldRoute) {
      return pendingMoldRoute;
    }
  }

  if (!hasAttachments && context.procurementExceptionReportEnabled && exceptionReportIntent(content)) {
    return { kind: "procurement_exception_report", content };
  }
  if (!hasAttachments && context.outsourceConversationEnabled && exceptionReportIntent(content)) {
    return { kind: "outsource_exception_report", content };
  }
  if (!hasAttachments && context.schedulingInlineToolsEnabled && exceptionReportIntent(content)) {
    return { kind: "production_exception_report", content };
  }

  return (
    (resolveRegisteredInputRoute("input", content, context) as SessionConversationInputRoute | null) ?? {
      kind: "send",
      content,
    }
  );
}

function resolveRegisteredInputRoute(
  stage: ConversationInputRouteStage,
  content: string,
  context: Partial<SessionConversationInputContext> & {
    workOrderGenerationEnabled?: boolean;
  },
) {
  return conversationInputRouteRegistry.resolve(stage, {
    content,
    attachmentsCount: context.attachmentsCount ?? 0,
    hasAttachments: (context.attachmentsCount ?? 0) > 0,
    todoOnly: context.todoOnly ?? false,
    schedulingInlineToolsEnabled: context.schedulingInlineToolsEnabled ?? false,
    procurementExceptionReportEnabled: context.procurementExceptionReportEnabled ?? false,
    outsourceConversationEnabled: context.outsourceConversationEnabled ?? false,
    workOrderGenerationEnabled: context.workOrderGenerationEnabled ?? false,
    messages: context.messages ?? [],
    pendingMoldOutsourcePrompt: context.pendingMoldOutsourcePrompt ?? false,
    pendingPartProcessingPartNo: context.pendingPartProcessingPartNo ?? null,
  });
}

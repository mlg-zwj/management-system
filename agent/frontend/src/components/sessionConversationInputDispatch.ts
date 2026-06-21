import type { AttachmentRef } from "@/lib/api";

import type {
  SessionConversationInputRoute,
  SessionConversationPendingLaunchRoute,
  SessionConversationSubmitRoute,
} from "@/components/sessionConversationInputRouter";

type MaybePromise = void | Promise<void>;

type PendingMoldWholeOutsourceRoute = Extract<
  SessionConversationInputRoute,
  { kind: "pending_mold_whole_outsource" }
>;
type PendingPartProcessingRoute = Extract<
  SessionConversationInputRoute,
  { kind: "pending_part_processing" }
>;
type SchedulingViewRoute = Extract<SessionConversationInputRoute, { kind: "scheduling_view" }>;
type SchedulingWriteRoute = Extract<SessionConversationInputRoute, { kind: "scheduling_write" }>;

export type SessionConversationInputDispatchDeps = {
  appendUserMessage: (content: string) => void;
  attachments: AttachmentRef[];
  displayContent?: string;
  openTodoInputInChat: (content: string, attachments: AttachmentRef[]) => MaybePromise;
  setPendingMoldOutsourcePromptValue: (next: boolean) => void;
  openMoldWholeOutsourceConfirmation: (moldNo: string) => void;
  openMoldWholeOutsourceFromChat: (content: string) => void;
  showEmbeddedOutsourceSuggestionsFromChat: (content: string) => void;
  openSchedulingOutsourceModalCard: (content: string) => void;
  openSchedulingRouteAdjustmentModalCard: (content: string) => void;
  openProcurementExceptionReportCard: (content: string) => MaybePromise;
  openOutsourceExceptionReportCard: (content: string) => MaybePromise;
  openExceptionReportCard: (content: string) => MaybePromise;
  showPartProcessingStatusFromChat: (
    content: string,
    options?: { appendUser?: boolean; fallbackPartNo?: string | null },
  ) => void;
  showSchedulingOrderPartsFromChat: (content: string) => void;
  openSchedulingViewCard: (route: SchedulingViewRoute) => void;
  openSchedulingWriteConfirmationCard: (route: SchedulingWriteRoute) => void;
  runEmbeddedPreplanFromChat: (content: string) => void;
  sendPreparedMessage: (
    content: string,
    attachments: AttachmentRef[],
    displayContent?: string,
  ) => void;
};

export type SessionConversationSubmitDispatchDeps = {
  attachments: AttachmentRef[];
  openTodoInputInChat: (content: string, attachments: AttachmentRef[]) => MaybePromise;
  appendUserMessage: (content: string) => void;
  setPendingMoldOutsourcePromptValue: (next: boolean) => void;
  openMoldWholeOutsourceConfirmation: (moldNo: string) => void;
  directGenerateProductionWorkOrders: (content: string) => MaybePromise;
  openProductionWorkOrderGenerationPanel: (content: string, mode: "inline") => void;
  queuePreparedMessage: (content: string, attachments: AttachmentRef[]) => void;
};

export type SessionConversationPendingLaunchDispatchDeps = {
  attachments: AttachmentRef[];
  displayContent?: string;
  directGenerateProductionWorkOrders: (content: string) => MaybePromise;
  openProductionWorkOrderGenerationPanel: (content: string, mode: "inline") => void;
  queuePreparedMessage: (
    content: string,
    attachments: AttachmentRef[],
    displayContent?: string,
  ) => void;
};

export function dispatchSessionConversationInputRoute(
  route: SessionConversationInputRoute,
  deps: SessionConversationInputDispatchDeps,
) {
  switch (route.kind) {
    case "empty":
      return;
    case "todo":
      void deps.openTodoInputInChat(route.content, deps.attachments);
      return;
    case "pending_mold_whole_outsource":
      dispatchPendingMoldWholeOutsourceRoute(route, deps);
      return;
    case "mold_whole_outsource":
      deps.openMoldWholeOutsourceFromChat(route.content);
      return;
    case "embedded_outsource_suggestions":
      deps.showEmbeddedOutsourceSuggestionsFromChat(route.content);
      return;
    case "scheduling_outsource_modal":
      deps.openSchedulingOutsourceModalCard(route.content);
      return;
    case "scheduling_route_adjustment_modal":
      deps.openSchedulingRouteAdjustmentModalCard(route.content);
      return;
    case "procurement_exception_report":
      void deps.openProcurementExceptionReportCard(route.content);
      return;
    case "outsource_exception_report":
      void deps.openOutsourceExceptionReportCard(route.content);
      return;
    case "production_exception_report":
      void deps.openExceptionReportCard(route.content);
      return;
    case "pending_part_processing":
      dispatchPendingPartProcessingRoute(route, deps);
      return;
    case "scheduling_order_parts":
      deps.showSchedulingOrderPartsFromChat(route.content);
      return;
    case "part_processing_status":
      deps.showPartProcessingStatusFromChat(route.content);
      return;
    case "scheduling_view":
      deps.appendUserMessage(route.content);
      deps.openSchedulingViewCard(route);
      return;
    case "scheduling_write":
      deps.appendUserMessage(route.content);
      deps.openSchedulingWriteConfirmationCard(route);
      return;
    case "embedded_preplan":
      deps.runEmbeddedPreplanFromChat(route.content);
      return;
    case "send":
      deps.sendPreparedMessage(route.content, deps.attachments, deps.displayContent);
      return;
    default:
      return assertNever(route);
  }
}

export function dispatchSessionConversationSubmitRoute(
  route: SessionConversationSubmitRoute,
  deps: SessionConversationSubmitDispatchDeps,
) {
  switch (route.kind) {
    case "empty":
      return;
    case "todo":
      void deps.openTodoInputInChat(route.content, deps.attachments);
      return;
    case "pending_mold_whole_outsource":
      deps.appendUserMessage(route.content);
      deps.setPendingMoldOutsourcePromptValue(false);
      deps.openMoldWholeOutsourceConfirmation(route.moldNo);
      return;
    case "work_order_direct":
      void deps.directGenerateProductionWorkOrders(route.content);
      return;
    case "work_order_preview":
      deps.openProductionWorkOrderGenerationPanel(route.content, "inline");
      return;
    case "prepared_message":
      deps.queuePreparedMessage(route.content, deps.attachments);
      return;
    default:
      return assertNever(route);
  }
}

export function dispatchSessionConversationPendingLaunchRoute(
  route: SessionConversationPendingLaunchRoute,
  deps: SessionConversationPendingLaunchDispatchDeps,
) {
  switch (route.kind) {
    case "empty":
      return;
    case "work_order_direct":
      void deps.directGenerateProductionWorkOrders(route.content);
      return;
    case "work_order_preview":
      deps.openProductionWorkOrderGenerationPanel(route.content, "inline");
      return;
    case "prepared_message":
      deps.queuePreparedMessage(route.content, deps.attachments, deps.displayContent);
      return;
    default:
      return assertNever(route);
  }
}

function dispatchPendingMoldWholeOutsourceRoute(
  route: PendingMoldWholeOutsourceRoute,
  deps: Pick<
    SessionConversationInputDispatchDeps,
    "appendUserMessage" | "setPendingMoldOutsourcePromptValue" | "openMoldWholeOutsourceConfirmation"
  >,
) {
  deps.appendUserMessage(route.content);
  deps.setPendingMoldOutsourcePromptValue(false);
  deps.openMoldWholeOutsourceConfirmation(route.moldNo);
}

function dispatchPendingPartProcessingRoute(
  route: PendingPartProcessingRoute,
  deps: Pick<
    SessionConversationInputDispatchDeps,
    "appendUserMessage" | "showPartProcessingStatusFromChat"
  >,
) {
  deps.appendUserMessage(route.content);
  deps.showPartProcessingStatusFromChat(route.query, {
    appendUser: false,
    fallbackPartNo: route.partNo,
  });
}

function assertNever(value: never): never {
  throw new Error(`Unhandled session conversation route: ${String(value)}`);
}

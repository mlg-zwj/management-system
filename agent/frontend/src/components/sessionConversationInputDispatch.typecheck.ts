import type {
  SessionConversationInputRoute,
  SessionConversationPendingLaunchRoute,
  SessionConversationSubmitRoute,
} from "./sessionConversationInputRouter";
import type {
  SessionConversationInputDispatchDeps,
  SessionConversationPendingLaunchDispatchDeps,
  SessionConversationSubmitDispatchDeps,
} from "./sessionConversationInputDispatch";

const inputDispatchHandlers = {
  empty: "none",
  todo: "openTodoInputInChat",
  pending_mold_whole_outsource: "openMoldWholeOutsourceConfirmation",
  mold_whole_outsource: "openMoldWholeOutsourceFromChat",
  embedded_outsource_suggestions: "showEmbeddedOutsourceSuggestionsFromChat",
  scheduling_outsource_modal: "openSchedulingOutsourceModalCard",
  scheduling_route_adjustment_modal: "openSchedulingRouteAdjustmentModalCard",
  procurement_exception_report: "openProcurementExceptionReportCard",
  outsource_exception_report: "openOutsourceExceptionReportCard",
  production_exception_report: "openExceptionReportCard",
  pending_part_processing: "showPartProcessingStatusFromChat",
  scheduling_order_parts: "showSchedulingOrderPartsFromChat",
  part_processing_status: "showPartProcessingStatusFromChat",
  scheduling_view: "openSchedulingViewCard",
  scheduling_write: "openSchedulingWriteConfirmationCard",
  embedded_preplan: "runEmbeddedPreplanFromChat",
  send: "sendPreparedMessage",
} satisfies Record<SessionConversationInputRoute["kind"], keyof SessionConversationInputDispatchDeps | "none">;

const submitDispatchHandlers = {
  empty: "none",
  todo: "openTodoInputInChat",
  pending_mold_whole_outsource: "openMoldWholeOutsourceConfirmation",
  work_order_direct: "directGenerateProductionWorkOrders",
  work_order_preview: "openProductionWorkOrderGenerationPanel",
  prepared_message: "queuePreparedMessage",
} satisfies Record<SessionConversationSubmitRoute["kind"], keyof SessionConversationSubmitDispatchDeps | "none">;

const pendingLaunchDispatchHandlers = {
  empty: "none",
  work_order_direct: "directGenerateProductionWorkOrders",
  work_order_preview: "openProductionWorkOrderGenerationPanel",
  prepared_message: "queuePreparedMessage",
} satisfies Record<
  SessionConversationPendingLaunchRoute["kind"],
  keyof SessionConversationPendingLaunchDispatchDeps | "none"
>;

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

const pendingMoldFields: Pick<PendingMoldWholeOutsourceRoute, "content" | "moldNo"> = {
  content: "",
  moldNo: "",
};
const pendingPartFields: Pick<PendingPartProcessingRoute, "content" | "query" | "partNo"> = {
  content: "",
  query: "",
  partNo: "",
};
const schedulingViewFields: Pick<SchedulingViewRoute, "content" | "view"> = {
  content: "",
  view: "gantt",
};
const schedulingWriteFields: Pick<
  SchedulingWriteRoute,
  "content" | "actionType" | "orders" | "batchScope"
> = {
  content: "",
  actionType: "scheduling.formal_schedule.confirm",
  orders: [],
};

void inputDispatchHandlers;
void submitDispatchHandlers;
void pendingLaunchDispatchHandlers;
void pendingMoldFields;
void pendingPartFields;
void schedulingViewFields;
void schedulingWriteFields;

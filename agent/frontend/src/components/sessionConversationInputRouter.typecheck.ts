import type {
  SessionConversationInputRoute,
  SessionConversationPendingLaunchRoute,
  SessionConversationSubmitRoute,
} from "./sessionConversationInputRouter";

const routeKinds: Record<SessionConversationInputRoute["kind"], true> = {
  empty: true,
  todo: true,
  pending_mold_whole_outsource: true,
  mold_whole_outsource: true,
  embedded_outsource_suggestions: true,
  scheduling_outsource_modal: true,
  scheduling_route_adjustment_modal: true,
  procurement_exception_report: true,
  outsource_exception_report: true,
  production_exception_report: true,
  pending_part_processing: true,
  scheduling_order_parts: true,
  part_processing_status: true,
  scheduling_view: true,
  scheduling_write: true,
  embedded_preplan: true,
  send: true,
};

const submitRouteKinds: Record<SessionConversationSubmitRoute["kind"], true> = {
  empty: true,
  todo: true,
  pending_mold_whole_outsource: true,
  work_order_direct: true,
  work_order_preview: true,
  prepared_message: true,
};

const pendingLaunchRouteKinds: Record<SessionConversationPendingLaunchRoute["kind"], true> = {
  empty: true,
  work_order_direct: true,
  work_order_preview: true,
  prepared_message: true,
};

function assertNever(value: never): never {
  throw new Error(`Unhandled route kind: ${String(value)}`);
}

function routeKindLabel(route: SessionConversationInputRoute): string {
  switch (route.kind) {
    case "empty":
    case "todo":
    case "pending_mold_whole_outsource":
    case "mold_whole_outsource":
    case "embedded_outsource_suggestions":
    case "scheduling_outsource_modal":
    case "scheduling_route_adjustment_modal":
    case "procurement_exception_report":
    case "outsource_exception_report":
    case "production_exception_report":
    case "pending_part_processing":
    case "scheduling_order_parts":
    case "part_processing_status":
    case "scheduling_view":
    case "scheduling_write":
    case "embedded_preplan":
    case "send":
      return route.kind;
    default:
      return assertNever(route);
  }
}

function submitRouteKindLabel(route: SessionConversationSubmitRoute): string {
  switch (route.kind) {
    case "empty":
    case "todo":
    case "pending_mold_whole_outsource":
    case "work_order_direct":
    case "work_order_preview":
    case "prepared_message":
      return route.kind;
    default:
      return assertNever(route);
  }
}

function pendingLaunchRouteKindLabel(route: SessionConversationPendingLaunchRoute): string {
  switch (route.kind) {
    case "empty":
    case "work_order_direct":
    case "work_order_preview":
    case "prepared_message":
      return route.kind;
    default:
      return assertNever(route);
  }
}

void routeKinds;
void submitRouteKinds;
void pendingLaunchRouteKinds;
void routeKindLabel;
void submitRouteKindLabel;
void pendingLaunchRouteKindLabel;

import type { ConversationToolbarTool } from "@/modules/platform/conversation/toolbarRegistry";

import {
  PRODUCTION_PLANNER_CONVERSATION_TOOLBAR_TOOLS,
  PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS,
  productionPlannerSchedulingViewRequestValues,
} from "./registerProductionPlannerConversationToolbarTools";

const expectedToolIds = [
  "production-planner.gantt",
  "production-planner.machine-schedule",
  "production-planner.more-tools",
] as const satisfies typeof PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS;

const expectedTools =
  PRODUCTION_PLANNER_CONVERSATION_TOOLBAR_TOOLS satisfies readonly ConversationToolbarTool[];

const ganttRequest = productionPlannerSchedulingViewRequestValues("gantt") satisfies Record<string, unknown>;
const machineScheduleRequest = productionPlannerSchedulingViewRequestValues("machine_schedule") satisfies Record<
  string,
  unknown
>;

void expectedToolIds;
void expectedTools;
void ganttRequest;
void machineScheduleRequest;

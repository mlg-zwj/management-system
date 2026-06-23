"use client";

import { ChartGantt, Ellipsis, MonitorCog } from "lucide-react";

import { requestSchedulingView } from "@/modules/platform/conversation/erpBridge";
import {
  conversationToolbarRegistry,
  type ConversationToolbarTool,
} from "@/modules/platform/conversation/toolbarRegistry";

type ProductionPlannerSchedulingView = "gantt" | "machine_schedule";

export const PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS = [
  "production-planner.gantt",
  "production-planner.machine-schedule",
  "production-planner.more-tools",
] as const;

export function registerProductionPlannerConversationToolbarTools() {
  PRODUCTION_PLANNER_CONVERSATION_TOOLBAR_TOOLS.forEach((tool) => {
    conversationToolbarRegistry.register(tool, { replace: true });
  });
}

export const PRODUCTION_PLANNER_CONVERSATION_TOOLBAR_TOOLS = [
  {
    id: PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS[0],
    label: "甘特图",
    title: "打开只读甘特图",
    icon: ChartGantt,
    order: 10,
    roleKeys: ["production_planner"],
    onClick: () => {
      openProductionPlannerSchedulingView("gantt");
    },
  },
  {
    id: PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS[1],
    label: "机台排程",
    title: "打开只读机台排程",
    icon: MonitorCog,
    order: 20,
    roleKeys: ["production_planner"],
    onClick: () => {
      openProductionPlannerSchedulingView("machine_schedule");
    },
  },
  {
    id: PRODUCTION_PLANNER_TOOLBAR_TOOL_IDS[2],
    label: "更多工具",
    title: "更多排产工具待接入",
    icon: Ellipsis,
    order: 30,
    roleKeys: ["production_planner"],
    disabled: true,
  },
] satisfies readonly ConversationToolbarTool[];

export function productionPlannerSchedulingViewRequestValues(view: ProductionPlannerSchedulingView) {
  return {
    view,
    title: view === "gantt" ? "甘特图" : "机台排程",
    query: {
      fromAgent: "1",
      readOnly: "1",
    },
  } satisfies Record<string, unknown>;
}

function openProductionPlannerSchedulingView(view: ProductionPlannerSchedulingView) {
  const result = requestSchedulingView(productionPlannerSchedulingViewRequestValues(view));
  if (result.ok || typeof window === "undefined") {
    return;
  }
  window.alert(
    result.reason === "not_embedded"
      ? "当前不在 management-system 内嵌会话中，无法打开排产弹窗。"
      : "暂不支持这个排产视图。",
  );
}

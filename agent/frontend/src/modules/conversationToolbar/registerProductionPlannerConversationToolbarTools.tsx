"use client";

import { useEffect, useId, useRef, useState, type CSSProperties } from "react";
import {
  AlertTriangle,
  ChartGantt,
  ClipboardList,
  Ellipsis,
  GitBranch,
  MonitorCog,
  Route,
  WandSparkles,
} from "lucide-react";

import { requestSchedulingView } from "@/modules/platform/conversation/erpBridge";
import {
  conversationToolbarRegistry,
  type ConversationToolbarContext,
  type ConversationToolbarTool,
} from "@/modules/platform/conversation/toolbarRegistry";

type ProductionPlannerSchedulingView =
  | "gantt"
  | "machine_schedule"
  | "exception_report"
  | "urgent_order"
  | "route_adjustment";

type ProductionPlannerMoreTool = {
  id: string;
  label: string;
  description: string;
  action?: () => void;
  disabled?: boolean;
};

type ProductionPlannerMoreToolGroup = {
  title: string;
  tools: ProductionPlannerMoreTool[];
};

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
    order: 30,
    roleKeys: ["production_planner"],
    render: (context) => <ProductionPlannerMoreToolsButton context={context} />,
  },
] satisfies readonly ConversationToolbarTool[];

export function productionPlannerSchedulingViewRequestValues(view: ProductionPlannerSchedulingView) {
  return {
    view,
    title: productionPlannerSchedulingViewTitle(view),
    query: {
      fromAgent: "1",
      ...(view === "gantt" || view === "machine_schedule" ? { readOnly: "1" } : {}),
    },
  } satisfies Record<string, unknown>;
}

function productionPlannerSchedulingViewTitle(view: ProductionPlannerSchedulingView) {
  if (view === "gantt") return "甘特图";
  if (view === "machine_schedule") return "机台排程";
  if (view === "exception_report") return "异常上报";
  if (view === "urgent_order") return "紧急插单";
  return "工艺路线调整";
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

function productionPlannerMoreToolGroups(context: ConversationToolbarContext): ProductionPlannerMoreToolGroup[] {
  const queuePreparedMessage = productionPlannerPreparedMessageQueue(context);
  const preparedMessageAction = (prompt: string) =>
    queuePreparedMessage
      ? {
          action: () => queuePreparedMessage(prompt),
        }
      : {
          disabled: true,
        };
  const preparedDescription = (enabledDescription: string, prompt: string) =>
    queuePreparedMessage ? enabledDescription : `后续接入 queuePreparedMessage：${prompt}`;

  return [
    {
      title: "查看类",
      tools: [
        {
          id: "more-gantt",
          label: "甘特图",
          description: "打开只读甘特计划弹窗",
          action: () => openProductionPlannerSchedulingView("gantt"),
        },
        {
          id: "more-machine-schedule",
          label: "机台排程",
          description: "打开只读设备排程弹窗",
          action: () => openProductionPlannerSchedulingView("machine_schedule"),
        },
      ],
    },
    {
      title: "预排产类",
      tools: [
        {
          id: "more-pending-orders",
          label: "查看待排产工单",
          description: preparedDescription("查询当前待排产工单", "看看现在有哪些工单待排产"),
          ...preparedMessageAction("看看现在有哪些工单待排产"),
        },
        {
          id: "more-preplan",
          label: "生成预排产",
          description: preparedDescription("按当前待排产范围生成预排方案", "对当前待排产工单做预排产"),
          ...preparedMessageAction("对当前待排产工单做预排产"),
        },
        {
          id: "more-outsource-suggestion",
          label: "查看委外建议",
          description: preparedDescription("读取最近一次预排产委外建议", "查看刚才预排产方案里的委外建议"),
          ...preparedMessageAction("查看刚才预排产方案里的委外建议"),
        },
      ],
    },
    {
      title: "处理类",
      tools: [
        {
          id: "more-urgent-order",
          label: "紧急插单",
          description: "打开紧急插单弹窗",
          action: () => openProductionPlannerSchedulingView("urgent_order"),
        },
        {
          id: "more-route-adjustment",
          label: "工艺路线调整",
          description: "打开工艺路线调整弹窗",
          action: () => openProductionPlannerSchedulingView("route_adjustment"),
        },
        {
          id: "more-exception-report",
          label: "异常上报",
          description: "打开生产异常上报弹窗",
          action: () => openProductionPlannerSchedulingView("exception_report"),
        },
      ],
    },
  ];
}

function productionPlannerPreparedMessageQueue(
  context: ConversationToolbarContext,
): ((prompt: string) => void) | null {
  return context.onPreparedMessage ?? null;
}

function ProductionPlannerMoreToolsButton({ context }: { context: ConversationToolbarContext }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const buttonRef = useRef<HTMLButtonElement | null>(null);
  const panelRef = useRef<HTMLDivElement | null>(null);
  const groups = productionPlannerMoreToolGroups(context);
  const panelPosition = moreToolsPanelPosition(buttonRef.current);

  useEffect(() => {
    if (!open) {
      return;
    }
    function handlePointerDown(event: PointerEvent) {
      const target = event.target as Node | null;
      if (!target || buttonRef.current?.contains(target) || panelRef.current?.contains(target)) {
        return;
      }
      setOpen(false);
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        buttonRef.current?.focus();
      }
    }
    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div className="production-planner-more-tools">
      <button
        ref={buttonRef}
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-controls={open ? panelId : undefined}
        className="composer-toolbar-button"
        data-active={open}
        title="打开更多排产工具"
        type="button"
        onClick={() => setOpen((current) => !current)}
      >
        <Ellipsis size={16} />
        <span>更多工具</span>
      </button>
      {open ? (
        <div
          ref={panelRef}
          aria-label="更多排产工具"
          className="production-planner-tool-panel"
          id={panelId}
          role="dialog"
          style={panelPosition}
        >
          <div className="production-planner-tool-panel__header">
            <strong>排产工具</strong>
            <span>{context.roleLabel || "排产人员"}</span>
          </div>
          <div className="production-planner-tool-panel__body">
            {groups.map((group) => (
              <section className="production-planner-tool-group" key={group.title}>
                <div className="production-planner-tool-group__title">{group.title}</div>
                <div className="production-planner-tool-grid">
                  {group.tools.map((tool) => (
                    <button
                      className="production-planner-tool-item"
                      disabled={tool.disabled || !tool.action}
                      key={tool.id}
                      title={tool.description}
                      type="button"
                      onClick={() => {
                        tool.action?.();
                        setOpen(false);
                      }}
                    >
                      <span className="production-planner-tool-item__icon">{productionPlannerToolIcon(tool.id)}</span>
                      <span className="production-planner-tool-item__text">
                        <strong>{tool.label}</strong>
                        <small>{tool.description}</small>
                      </span>
                    </button>
                  ))}
                </div>
              </section>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function moreToolsPanelPosition(anchor: HTMLButtonElement | null): CSSProperties | undefined {
  if (!anchor || typeof window === "undefined") {
    return undefined;
  }
  const rect = anchor.getBoundingClientRect();
  const width = 380;
  const viewportPadding = 16;
  const estimatedHeight = 430;
  const spaceBelow = window.innerHeight - rect.bottom - viewportPadding;
  const left = Math.min(
    Math.max(viewportPadding, rect.left),
    Math.max(viewportPadding, window.innerWidth - width - viewportPadding),
  );
  if (spaceBelow >= Math.min(estimatedHeight, window.innerHeight - viewportPadding * 2)) {
    return { left, top: rect.bottom + 8 };
  }
  return { left, bottom: Math.max(viewportPadding, window.innerHeight - rect.top + 8) };
}

function productionPlannerToolIcon(toolId: string) {
  if (toolId.includes("gantt")) return <ChartGantt size={15} />;
  if (toolId.includes("machine")) return <MonitorCog size={15} />;
  if (toolId.includes("pending")) return <ClipboardList size={15} />;
  if (toolId.includes("preplan")) return <WandSparkles size={15} />;
  if (toolId.includes("outsource")) return <GitBranch size={15} />;
  if (toolId.includes("route")) return <Route size={15} />;
  if (toolId.includes("exception") || toolId.includes("urgent")) return <AlertTriangle size={15} />;
  return <Ellipsis size={15} />;
}

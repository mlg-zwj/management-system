import type { MessageWidget, UIAction } from "@/components/AiRichMessage";
import { extractSchedulingOrderFromText } from "./conversationIntent";

export const SUGGESTED_QUESTION_ACTION = "chat.suggested_question.send";

type SchedulingActionMessage = {
  role?: string;
  content?: string;
  widgets?: MessageWidget[];
  uiActions?: UIAction[];
};

function getString(value: unknown): string | null {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return null;
}

export function schedulingViewIntent(content: string): "gantt" | "machine_schedule" | "urgent_order" | null {
  const text = content.trim();
  if (!text || !/(查看|打开|看|弹窗|窗口|页面|图|计划|排程|插单)/.test(text)) {
    return null;
  }
  if (/(甘特图|甘特计划|甘特)/.test(text)) {
    return "gantt";
  }
  if (/(机台排程|机台计划|设备排程|设备计划|机器排程|资源排程)/.test(text)) {
    return "machine_schedule";
  }
  if (/(紧急)?插单|急单/.test(text)) {
    return "urgent_order";
  }
  return null;
}

export function extractSchedulingPreplanSessionFromText(content: string): string | null {
  const match = content.match(
    /(?<![A-Za-z0-9_.-])(?:PP[A-Za-z0-9_.-]{4,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?![A-Za-z0-9_.-])/i,
  );
  return match ? match[0] : null;
}

export function expandSchedulingWorkOrderRange(startOrder: string, endOrder: string): string[] {
  const startMatch = startOrder.toUpperCase().match(/^(WO.*?)(\d+)$/);
  const endMatch = endOrder.toUpperCase().match(/^(WO.*?)(\d+)$/);
  if (!startMatch || !endMatch || startMatch[1] !== endMatch[1]) {
    return [startOrder.toUpperCase(), endOrder.toUpperCase()];
  }
  const startNumber = Number(startMatch[2]);
  const endNumber = Number(endMatch[2]);
  if (!Number.isSafeInteger(startNumber) || !Number.isSafeInteger(endNumber) || startNumber > endNumber) {
    return [startOrder.toUpperCase(), endOrder.toUpperCase()];
  }
  const width = startMatch[2].length;
  return Array.from(
    { length: endNumber - startNumber + 1 },
    (_, index) => `${startMatch[1]}${String(startNumber + index).padStart(width, "0")}`,
  );
}

export function extractSchedulingOrdersFromText(content: string): string[] {
  const matches = content.match(/(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])/gi) ?? [];
  const rangeMatches = Array.from(
    content.matchAll(
      /(?<![A-Za-z0-9_.-])(WO[A-Za-z0-9_.-]*\d+)\s*(?:到|至|-|~|－|—)\s*(WO[A-Za-z0-9_.-]*\d+)(?![A-Za-z0-9_.-])/gi,
    ),
  );
  const expandedOrders: string[] = [];
  for (const match of rangeMatches) {
    expandedOrders.push(...expandSchedulingWorkOrderRange(match[1], match[2]));
  }
  return Array.from(new Set([...expandedOrders, ...matches.map((item) => item.toUpperCase())]));
}

export function extractSchedulingModeFromText(content: string): "backward" | "forward" | undefined {
  if (/倒排/.test(content)) {
    return "backward";
  }
  if (/正排/.test(content)) {
    return "forward";
  }
  return undefined;
}

export function suggestedQuestionAction(
  title: string,
  prompt: string,
  riskLevel: string = "low",
  description?: string,
): UIAction {
  const normalizedPrompt = prompt.trim();
  return {
    id: `suggested-question:${normalizedPrompt}`,
    label: title,
    title,
    description: description ?? normalizedPrompt,
    actionType: SUGGESTED_QUESTION_ACTION,
    riskLevel,
    prompt: normalizedPrompt,
  };
}

export function uiActionPrompt(action: UIAction): string {
  return getString((action as UIAction & { prompt?: unknown }).prompt) ?? "";
}

function firstWidgetRowValue(widgets: MessageWidget[] | undefined, keys: string[]): string | null {
  for (const widget of widgets ?? []) {
    for (const section of widget.sections ?? []) {
      for (const row of section.rows ?? []) {
        for (const key of keys) {
          const value = getString(row[key]);
          if (value) {
            return value;
          }
        }
      }
    }
  }
  return null;
}

function firstWidgetStatValue(widgets: MessageWidget[] | undefined, labels: string[]): string | null {
  const normalizedLabels = new Set(labels);
  for (const widget of widgets ?? []) {
    for (const stat of widget.stats ?? []) {
      const label = getString(stat.label);
      const value = getString(stat.value);
      if (label && value && normalizedLabels.has(label)) {
        return value;
      }
    }
  }
  return null;
}

export function firstSchedulingOrderFromMessage(message: SchedulingActionMessage): string | null {
  const textCandidates = [
    message.content,
    ...(message.widgets ?? []).flatMap((widget) => [widget.title ?? "", widget.subtitle ?? ""]),
    firstWidgetStatValue(message.widgets, ["工单号", "工单"]),
    firstWidgetRowValue(message.widgets, ["order", "orderNo", "workOrderNo", "reference"]),
  ];
  for (const candidate of textCandidates) {
    const order = extractSchedulingOrderFromText(String(candidate ?? ""));
    if (order) {
      return order;
    }
  }
  return null;
}

function firstSchedulingResourceFromMessage(message: SchedulingActionMessage): string | null {
  return firstWidgetRowValue(message.widgets, ["resource", "machine", "machineName", "equipment"]) ?? null;
}

function firstSchedulingPreplanSessionFromMessage(message: SchedulingActionMessage): string | null {
  const textCandidates = [
    message.content,
    ...(message.widgets ?? []).flatMap((widget) => [widget.title ?? "", widget.subtitle ?? ""]),
    firstWidgetStatValue(message.widgets, ["会话", "预排产会话"]),
  ];
  for (const candidate of textCandidates) {
    const sessionId = extractSchedulingPreplanSessionFromText(String(candidate ?? ""));
    if (sessionId) {
      return sessionId;
    }
  }
  return null;
}

function messageWidgetTypes(message: SchedulingActionMessage): Set<string> {
  return new Set((message.widgets ?? []).map((widget) => getString(widget.type) ?? "").filter(Boolean));
}

function messageHasWidgetType(message: SchedulingActionMessage, candidates: string[]): boolean {
  const types = messageWidgetTypes(message);
  return candidates.some((candidate) => types.has(candidate));
}

export function schedulingSuggestedQuestionActions(message: SchedulingActionMessage): UIAction[] {
  if (message.role !== "assistant") {
    return [];
  }
  const actions: UIAction[] = [];
  const order = firstSchedulingOrderFromMessage(message);
  const resource = firstSchedulingResourceFromMessage(message);
  const preplanSessionId = firstSchedulingPreplanSessionFromMessage(message);
  const add = (title: string, prompt: string, riskLevel = "low") => {
    actions.push(suggestedQuestionAction(title, prompt, riskLevel));
  };

  if (messageHasWidgetType(message, ["scheduling.list_orders"])) {
    if (order) {
      add("查看工单零件", `查看 ${order} 的零件`);
      add("查看工序工时", `查看 ${order} 的工序工时`);
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
  } else if (messageHasWidgetType(message, ["scheduling.order_parts", "scheduling.order.parts"])) {
    if (order) {
      add("查看工序工时", `查看 ${order} 的工序工时`);
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
    add("查看机台排程", "查看机台排程");
  } else if (messageHasWidgetType(message, ["scheduling.part_operations", "part.processing.status"])) {
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
    if (order) {
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
    add("查看甘特图", "查看甘特图");
  } else if (messageHasWidgetType(message, ["scheduling.preplan.preview"])) {
    if (order) {
      add("正式排产确认", `进入 ${order} 的正式排产确认`, "high");
    } else {
      add("批量排产确认", "进入当前预排产方案的批量正式排产确认", "high");
    }
    if (preplanSessionId) {
      add("查看委外建议", `查看预排产会话 ${preplanSessionId} 的委外建议`);
      add("读取预排结果", `查看预排产会话 ${preplanSessionId} 的预排产结果`);
    } else {
      add("查看委外建议", "查看刚才预排产方案里的委外建议");
    }
    add("发起工序委外", "发起工序委外", "high");
    add("发起零件委外", "发起零件委外", "high");
    add("查看甘特图", "查看甘特图");
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
  } else if (messageHasWidgetType(message, ["scheduling.outsource.suggestion"])) {
    add("发起工序委外", "发起工序委外", "high");
    add("发起零件委外", "发起零件委外", "high");
    add("发起整套委外", "发起模具整套委外", "high");
    if (preplanSessionId) {
      add("读取预排结果", `查看预排产会话 ${preplanSessionId} 的预排产结果`);
    }
    add("查看甘特图", "查看甘特图");
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
  } else if (messageHasWidgetType(message, ["scheduling.machine_schedule"])) {
    add("查看甘特图", "查看甘特图");
    if (order) {
      add("查看工序工时", `查看 ${order} 的工序工时`);
    }
    add("查看待排产工单", "看看现在有哪些工单待排产");
  }

  return actions;
}

export function mergeUiActionsWithSuggestions(
  message: SchedulingActionMessage,
  inheritedSuggestions: UIAction[] = [],
): UIAction[] | undefined {
  const existing = message.uiActions ?? [];
  const suggestions = schedulingSuggestedQuestionActions(message);
  if (!existing.length && !suggestions.length && !inheritedSuggestions.length) {
    return undefined;
  }
  const seen = new Set<string>();
  const merged: UIAction[] = [];
  for (const action of [...existing, ...suggestions, ...inheritedSuggestions]) {
    const key = `${action.actionType ?? ""}:${uiActionPrompt(action) || action.title || action.label || action.id || ""}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    merged.push(action);
  }
  return merged;
}

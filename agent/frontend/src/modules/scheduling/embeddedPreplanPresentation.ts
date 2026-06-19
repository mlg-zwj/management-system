import type {
  InteractionRequest,
  MessageWidget,
} from "@/components/AiRichMessage";
import type { EmbeddedPreplanRunResult } from "@/lib/api";

export function parsePreplanDateTime(value: string | null | undefined): Date | null {
  const text = String(value ?? "").trim();
  if (!text || text === "-") {
    return null;
  }
  const normalized = text.includes("T") ? text : text.replace(" ", "T");
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatPreplanDateTime(value: string | null | undefined) {
  const text = String(value ?? "").trim();
  if (!text || text === "-") {
    return "-";
  }
  const date = parsePreplanDateTime(text);
  if (!date) {
    return text.replace("T", " ").replace(/([+-]\d{2}:?\d{2}|Z)$/i, "").trim();
  }
  const currentYear = new Date().getFullYear();
  const options: Intl.DateTimeFormatOptions = {
    timeZone: "Asia/Shanghai",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  };
  if (date.getFullYear() !== currentYear) {
    options.year = "numeric";
  }
  return new Intl.DateTimeFormat("zh-CN", options).format(date).replace(/\//g, "-");
}

export function formatPreplanFullMinute(value: string | null | undefined) {
  const text = String(value ?? "").trim();
  if (!text || text === "-") {
    return "-";
  }
  const date = parsePreplanDateTime(text);
  if (!date) {
    const match = text.replace("T", " ").match(/^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})/);
    return match
      ? `${match[1]} ${match[2]}`
      : text.replace("T", " ").replace(/([+-]\d{2}:?\d{2}|Z)$/i, "").trim();
  }
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  })
    .format(date)
    .replace(/\//g, "-");
}

export function formatPreplanTimeRange(
  start: string | null | undefined,
  end: string | null | undefined,
) {
  const startText = formatPreplanDateTime(start);
  const endText = formatPreplanDateTime(end);
  if (startText === "-" && endText === "-") {
    return "未返回完整时间窗";
  }
  if (startText === "-") {
    return endText;
  }
  if (endText === "-") {
    return startText;
  }
  const [startDay, startTime] = startText.split(" ");
  const [endDay, endTime] = endText.split(" ");
  if (startDay && endDay && startDay === endDay && startTime && endTime) {
    return `${startDay} ${startTime} ~ ${endTime}`;
  }
  return `${startText} ~ ${endText}`;
}

export function formatPreplanDuration(
  start: string | null | undefined,
  end: string | null | undefined,
) {
  const startDate = parsePreplanDateTime(start);
  const endDate = parsePreplanDateTime(end);
  if (!startDate || !endDate) {
    return "-";
  }
  const minutes = Math.max(0, Math.round((endDate.getTime() - startDate.getTime()) / 60000));
  if (minutes < 60) {
    return `${minutes} 分钟`;
  }
  const hours = minutes / 60;
  return `${Number.isInteger(hours) ? hours : hours.toFixed(1)} 小时`;
}

export function formatRiskLevel(value: string | null | undefined) {
  const normalized = String(value ?? "").trim().toLowerCase();
  if (normalized === "high") {
    return "高";
  }
  if (normalized === "medium") {
    return "中";
  }
  if (normalized === "low") {
    return "低";
  }
  return value || "-";
}

export function buildEmbeddedPreplanWidget(
  result: EmbeddedPreplanRunResult,
  order: string | null,
): MessageWidget {
  const displayRows = result.rows.slice(0, 20).map((row) => ({
    sequence: row.sequence,
    order: row.order ?? "-",
    mold: row.mold,
    part: row.part,
    operation: row.process && row.process !== "-" ? row.process : row.operation,
    faceDetail: row.faceDetail,
    resource: row.resource,
    start: formatPreplanDateTime(row.start),
    end: formatPreplanDateTime(row.end),
    delay: row.delay,
    latestMaterial: formatPreplanDateTime(row.latestMaterial),
    outsource: row.outsource,
    risk: formatRiskLevel(row.risk),
  }));
  const supplierSummary = result.outsourceSupplierError
    ? `候选加载失败：${result.outsourceSupplierError}`
    : result.outsourceSupplierCandidates.length
      ? `已返回 ${result.outsourceSupplierCandidates.length} 个候选`
      : "未返回候选";
  const outsourceDisplayRows = result.outsourceRows.slice(0, 10).map((row) => ({
    ...row,
    supplierSummary,
    windowStart: formatPreplanFullMinute(row.windowStart),
    windowEnd: formatPreplanFullMinute(row.windowEnd),
    window: row.window.includes("~")
      ? formatPreplanTimeRange(...(row.window.split("~").map((item) => item.trim()) as [string, string]))
      : formatPreplanDateTime(row.window),
  }));
  const supplierRows = result.outsourceSupplierCandidates.slice(0, 20).map((supplier, index) => ({
    sequence: index + 1,
    code: supplier.code || "-",
    name: supplier.name,
    type: supplier.type === "outsource" ? "委外加工商" : "供应商",
  }));
  const title = order ? `${order} 预排产方案` : "全部工单预排产方案";
  const modeText = result.usedModes.length
    ? result.usedModes.map((mode) => (mode === "forward" ? "正排" : "倒排")).join("、")
    : "自动";
  return {
    id: `embedded-scheduling-preplan-${result.lastSessionId ?? Date.now()}`,
    type: "scheduling.preplan.preview",
    title,
    subtitle: "management-system 内嵌排产通道返回的预排产结果",
    badges: ["预排产", modeText],
    stats: [
      ...(result.lastSessionId ? [{ label: "会话", value: result.lastSessionId }] : []),
      { label: "成功工单", value: result.successCount },
      { label: "失败工单", value: result.failureCount },
      { label: "工序数", value: result.taskCount },
      { label: "完成时间", value: formatPreplanDateTime(result.expectedFinish) },
      { label: "风险", value: formatRiskLevel(result.riskLevel) },
      { label: "委外工序", value: result.outsourceOperationCount },
      { label: "额外建议", value: result.outsourceSuggestionCount },
      { label: "候选供应商", value: result.outsourceSupplierCandidates.length },
    ],
    sections: [
      {
        title: "工序安排",
        columns: [
          { key: "sequence", label: "序号" },
          { key: "order", label: "工单号" },
          { key: "mold", label: "模具号" },
          { key: "part", label: "零件号" },
          { key: "operation", label: "工序" },
          { key: "faceDetail", label: "面别明细" },
          { key: "resource", label: "设备" },
          { key: "start", label: "开始" },
          { key: "end", label: "结束" },
          { key: "delay", label: "延期(h)" },
          { key: "latestMaterial", label: "最晚到料" },
          { key: "outsource", label: "委外判断" },
          { key: "risk", label: "风险" },
        ],
        rows: displayRows,
        total: result.taskCount,
        unit: "道",
        truncated: result.taskCount > displayRows.length,
        emptyText: "暂无预排工序",
      },
      {
        title: "委外判断",
        columns: [
          { key: "target", label: "目标" },
          { key: "resource", label: "设备/资源" },
          { key: "windowStart", label: "开始时间" },
          { key: "windowEnd", label: "结束时间" },
          { key: "supplierSummary", label: "候选供应商" },
          { key: "delayBefore", label: "委外前延期(h)" },
          { key: "delayAfter", label: "委外后延期(h)" },
          { key: "gain", label: "收益(h)" },
          { key: "reason", label: "原因" },
        ],
        rows: outsourceDisplayRows,
        total: result.outsourceRows.length,
        unit: "条",
        truncated: result.outsourceRows.length > 10,
        emptyText: "本次预排没有委外工序或额外委外建议",
      },
      {
        title: "候选供应商",
        columns: [
          { key: "sequence", label: "序号" },
          { key: "code", label: "编码" },
          { key: "name", label: "名称" },
          { key: "type", label: "类型" },
        ],
        rows: supplierRows,
        total: result.outsourceSupplierCandidates.length,
        unit: "个",
        truncated: result.outsourceSupplierCandidates.length > supplierRows.length,
        emptyText: result.outsourceSupplierError ?? "排产服务未返回候选供应商",
      },
    ],
  };
}

export function buildEmbeddedPreplanInteraction(
  result: EmbeddedPreplanRunResult,
  order: string | null,
  widget: MessageWidget,
): InteractionRequest {
  const sessionId = result.lastSessionId ?? "";
  const operationSection = widget.sections?.find((section) => section.title === "工序安排") ?? null;
  const outsourceSection = widget.sections?.find((section) => section.title === "委外判断") ?? null;
  const supplierSection = widget.sections?.find((section) => section.title === "候选供应商") ?? null;
  const timelineRows = result.rows
    .slice()
    .sort((left, right) => {
      const leftTime = parsePreplanDateTime(left.start)?.getTime() ?? Number.MAX_SAFE_INTEGER;
      const rightTime = parsePreplanDateTime(right.start)?.getTime() ?? Number.MAX_SAFE_INTEGER;
      return leftTime - rightTime;
    })
    .slice(0, 40)
    .map((row, index) => ({
      slot: index + 1,
      timeWindow: formatPreplanTimeRange(row.start, row.end),
      duration: formatPreplanDuration(row.start, row.end),
      order: row.order ?? "-",
      mold: row.mold,
      part: row.part,
      operation: row.process && row.process !== "-" ? row.process : row.operation,
      faceDetail: row.faceDetail,
      resource: row.resource,
      outsource: row.outsource,
    }));
  const timelineSection = {
    title: "预排时间线",
    columns: [
      { key: "slot", label: "时间序" },
      { key: "timeWindow", label: "时间段" },
      { key: "duration", label: "耗时" },
      { key: "order", label: "工单号" },
      { key: "mold", label: "模具号" },
      { key: "part", label: "零件号" },
      { key: "operation", label: "工序" },
      { key: "faceDetail", label: "面别明细" },
      { key: "resource", label: "设备/资源" },
      { key: "outsource", label: "委外判断" },
    ],
    rows: timelineRows,
    total: result.taskCount,
    unit: "道",
    truncated: result.taskCount > timelineRows.length,
    emptyText: "暂无预排时间线",
  };
  return {
    id: `embedded-preplan-open-${sessionId || Date.now()}`,
    type: "approval",
    actionType: "embedded.preplan.open",
    title: "预排结果操作",
    message: "预排产只做分析预案，不写入正式排产；可在对话内查看明细。",
    riskLevel: "low",
    values: {
      sessionId,
      order,
      requestedOrders: result.requestedOrders,
      preplanRows: result.rows.map((row) => ({
        order: row.order,
        mold: row.mold,
        part: row.part,
      })),
      title: widget.title ?? (order ? `${order} 预排产方案` : "预排产方案"),
      stats: widget.stats ?? [],
      operationSection,
      timelineSection,
      outsourceSection,
      supplierSection,
      outsourceRows: result.outsourceRows,
      supplierCandidates: result.outsourceSupplierCandidates,
      supplierError: result.outsourceSupplierError,
    },
    options: [
      { label: "查看工序明细", value: "operations", description: "在对话内查看完整预排工序、设备和风险" },
      { label: "查看时间线", value: "timeline", description: "按开始/结束时间查看预排落点" },
      { label: "转正式排产", value: "formalSchedule", description: "确认无误后提交正式排产" },
      ...(result.outsourceRows.length > 0
        ? [
            { label: "查看委外判断", value: "outsource", description: "在对话内查看委外工序、原因和候选" },
            { label: "选择委外处理", value: "outsourceChoice", description: "记录选择后进入委外确认，确认前不写入" },
          ]
        : []),
    ],
  };
}

export function embeddedPreplanAnalysisMessage(
  result: EmbeddedPreplanRunResult,
  order: string | null,
) {
  const scopeText = order ? `工单 ${order}` : `全部 ${result.requestedOrders.length} 个工单`;
  const modeText = result.usedModes.length
    ? result.usedModes.map((mode) => (mode === "forward" ? "正排" : "倒排")).join("、")
    : "自动";
  const resourcesText = result.resources.length ? result.resources.slice(0, 8).join("、") : "未返回设备分配";
  const moreResourcesText = result.resources.length > 8 ? `等 ${result.resources.length} 个资源` : "";
  const windowText = formatPreplanTimeRange(result.earliestStart, result.expectedFinish);
  const riskItems = [
    result.riskLevel ? `风险 ${formatRiskLevel(result.riskLevel)}` : null,
    result.delayedCount !== null ? `延期工序 ${result.delayedCount}` : null,
    result.unscheduledCount !== null ? `未排工序 ${result.unscheduledCount}` : null,
    result.latestMaterialTime ? `最晚到料 ${formatPreplanDateTime(result.latestMaterialTime)}` : null,
    result.latestStartTime ? `最晚/最早开工 ${formatPreplanDateTime(result.latestStartTime)}` : null,
  ].filter(Boolean);
  const outsourceText = result.outsourceOperationCount
    ? `已有 ${result.outsourceOperationCount} 道工序排到委外；额外委外优化建议 ${result.outsourceSuggestionCount} 条。`
    : result.outsourceSuggestionCount
      ? `有 ${result.outsourceSuggestionCount} 条额外委外建议，优先看卡片里的“委外判断”表。`
      : "暂无委外工序，也没有额外委外建议。";
  const failureText = result.failureCount
    ? `\n失败：${result.failureCount} 个。${result.failures
        .slice(0, 3)
        .map((item) => `${item.order}: ${item.error}`)
        .join("；")}${result.failures.length > 3 ? "；..." : ""}`
    : "";
  return [
    `已通过 management-system 内嵌排产通道生成${scopeText}的预排分析。`,
    `模式：${modeText}；成功 ${result.successCount} 个，失败 ${result.failureCount} 个；共排出 ${result.taskCount} 道工序。`,
    `排程落点：${windowText}；设备/资源：${resourcesText}${moreResourcesText}。`,
    `风险判断：${riskItems.length ? riskItems.join("；") : "未返回风险摘要"}。`,
    `委外判断：${outsourceText}`,
    `预排会话：${result.lastSessionId ?? "-"}。${failureText}`,
  ].join("\n");
}

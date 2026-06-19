import type { MessageWidget } from "@/components/AiRichMessage";
import type {
  EmbeddedSchedulingOrderPartRow,
  PartProcessingStatusResult,
} from "@/lib/api";

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim() !== "" && Number.isFinite(Number(value))) {
    return Number(value);
  }
  return null;
}

function getBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function partProcessingValue(row: Record<string, unknown>, keys: string[]) {
  for (const key of keys) {
    const value = row[key];
    const textValue = getString(value);
    if (textValue) {
      return value;
    }
    const numberValue = getNumberLike(value);
    if (numberValue !== null) {
      return numberValue;
    }
  }
  return null;
}

export function partProcessingText(
  row: Record<string, unknown>,
  keys: string[],
  fallback = "-",
) {
  const value = partProcessingValue(row, keys);
  if (value === null) {
    return fallback;
  }
  const textValue = getString(value);
  if (textValue) {
    return textValue;
  }
  const numberValue = getNumberLike(value);
  if (numberValue !== null) {
    return String(numberValue);
  }
  return fallback;
}

export function partProcessingDateTimeText(value: unknown) {
  const text = getString(value);
  if (!text || text === "-") {
    return "-";
  }
  const match = text.match(/^(\d{4}-\d{2}-\d{2})[T\s](\d{2}:\d{2}:\d{2})/);
  if (match) {
    return `${match[1]} ${match[2]}`;
  }
  const cleaned = text.replace("T", " ").replace(/(?:Z|[+-]\d{2}:?\d{2})$/i, "").trim();
  return cleaned || "-";
}

export function partProcessingOutsourceText(row: Record<string, unknown>) {
  const value =
    getBoolean(row.isOutsourced) ??
    getBoolean(row.is_outsourced) ??
    getBoolean(row.outsourced) ??
    getBoolean(row.outsource);
  if (value !== null) {
    return value ? "是" : "否";
  }
  return partProcessingText(
    row,
    ["outsourceStatus", "outsource_status", "outsourcedText", "outsourced_text"],
    "-",
  );
}

export function partProcessingProgressText(row: Record<string, unknown>) {
  const text = partProcessingText(row, ["progressText", "progress_text", "progressRate", "progress_rate"], "");
  if (text) {
    return text;
  }
  const progress = getNumberLike(row.progress ?? row.progressPercent ?? row.progress_percent);
  if (progress === null) {
    return "-";
  }
  return progress > 0 && progress <= 1 ? `${Math.round(progress * 100)}%` : `${progress}%`;
}

export function partProcessingOperationText(row: Record<string, unknown>) {
  const processName = partProcessingText(row, ["processName", "process_name", "procedureName", "procedure_name"], "");
  const faceDetail = partProcessingText(row, ["faceDetail", "face_detail", "faceName", "face_name"], "");
  if (processName && faceDetail) {
    return `${processName}（${faceDetail}）`;
  }
  if (processName) {
    return processName;
  }
  const operationName = partProcessingText(row, ["operationName", "operation_name", "operation", "process"], "");
  const simplified = operationName
    .replace(/^[^\s]+[\s]+/, "")
    .replace(/-U[0-9A-Fa-f]{8}$/i, "")
    .trim();
  return simplified || operationName || "-";
}

export function partProcessingTimeRange(
  row: Record<string, unknown>,
  startKeys: string[],
  endKeys: string[],
) {
  const startValue = partProcessingValue(row, startKeys);
  const endValue = partProcessingValue(row, endKeys);
  const start = partProcessingDateTimeText(startValue);
  const end = partProcessingDateTimeText(endValue);
  if (start !== "-" && end !== "-") {
    return `${start} ~ ${end}`;
  }
  return start !== "-" ? start : end;
}

export function partProcessingTimeValue(
  row: Record<string, unknown>,
  startKeys: string[],
  endKeys: string[],
  singleKeys: string[],
) {
  const range = partProcessingTimeRange(row, startKeys, endKeys);
  return range === "-" ? partProcessingDateTimeText(partProcessingValue(row, singleKeys)) : range;
}

export function buildPartProcessingWidget(result: PartProcessingStatusResult): MessageWidget {
  const summary = getRecord(result.summary) ?? {};
  const part = getRecord(result.part);
  const statusLabel = getString(summary.statusLabel ?? summary.status_label);
  const progress = getNumberLike(summary.progress);
  const completedCount = getNumberLike(summary.completedCount ?? summary.completed_count);
  const runningCount = getNumberLike(summary.runningCount ?? summary.running_count);
  const outsourcedCount = getNumberLike(summary.outsourcedCount ?? summary.outsourced_count);
  const rows = result.rows.map((row, index) => ({
    sequence: index + 1,
    operation: partProcessingOperationText(row),
    machine: partProcessingText(row, [
      "equipment",
      "equipmentName",
      "equipment_name",
      "machine",
      "machineName",
      "machine_name",
      "resource",
      "resourceName",
      "resource_name",
    ]),
    plannedTime: partProcessingTimeValue(
      row,
      ["plannedStart", "planned_start", "planStart", "plan_start", "startPlanTime", "plan_start_time"],
      ["plannedEnd", "planned_end", "planEnd", "plan_end", "endPlanTime", "plan_end_time"],
      ["plannedTime", "planned_time", "planTime", "plan_time"],
    ),
    actualTime: partProcessingTimeValue(
      row,
      ["actualStart", "actual_start", "startActualTime", "actual_start_time"],
      ["actualEnd", "actual_end", "endActualTime", "actual_end_time"],
      ["actualTime", "actual_time"],
    ),
    status: partProcessingText(row, ["statusLabel", "status_label", "status", "state", "operationStatus", "operation_status"]),
    progress: partProcessingProgressText(row),
    outsourced: partProcessingOutsourceText(row),
    latestReportTime: partProcessingDateTimeText(partProcessingValue(row, [
      "latestReportTime",
      "latest_report_time",
      "lastReportTime",
      "last_report_time",
      "reportedAt",
      "reported_at",
      "workReportTime",
      "work_report_time",
    ])),
  }));
  const hasActualTime = rows.some((row) => row.actualTime !== "-");
  const hasOutsourced = rows.some((row) => row.outsourced === "是");
  const hasLatestReportTime = rows.some((row) => row.latestReportTime !== "-");
  const partRows = part
    ? [
        {
          partName: partProcessingText(part, ["partName", "part_name"], "-"),
          quantity: partProcessingText(part, ["quantity"], "-"),
          material: partProcessingText(part, ["material"], "-"),
          dimension: partProcessingText(part, ["dimension"], "-"),
          processName: partProcessingText(
            part,
            ["processCode", "process_code", "routeCode", "route_code", "processName", "process_name"],
            "-",
          ),
          status: partProcessingText(part, ["statusLabel", "status_label", "status"], "-"),
        },
      ]
    : [];
  return {
    id: `part-processing-status-${result.moldNo}-${result.partNo}-${Date.now()}`,
    type: "part.processing.status",
    title: `${result.moldNo} / ${result.partNo} 加工情况`,
    badges: ["只读查询", "加工信息"],
    stats: [
      { label: "模具号", value: result.moldNo },
      { label: "零件号", value: result.partNo },
      ...(part ? [{ label: "零件名称", value: partProcessingText(part, ["partName", "part_name"], "-") }] : []),
      ...(result.projectNo ? [{ label: "项目号", value: result.projectNo }] : []),
      ...(statusLabel ? [{ label: "总体状态", value: statusLabel }] : []),
      ...(progress !== null ? [{ label: "总进度", value: `${progress}%` }] : []),
      { label: "工序数", value: rows.length },
      ...(completedCount !== null ? [{ label: "已完成", value: completedCount }] : []),
      ...(runningCount !== null ? [{ label: "加工中", value: runningCount }] : []),
      ...(outsourcedCount !== null ? [{ label: "已委外", value: outsourcedCount }] : []),
    ],
    sections: [
      ...(partRows.length
        ? [
            {
              title: "零件信息",
              columns: [
                { key: "partName", label: "零件名称" },
                { key: "quantity", label: "数量" },
                { key: "material", label: "材料" },
                { key: "dimension", label: "规格" },
                { key: "processName", label: "工艺路线" },
                { key: "status", label: "零件状态" },
              ],
              rows: partRows,
            },
          ]
        : []),
      {
        title: "加工信息",
        columns: [
          { key: "sequence", label: "序号" },
          { key: "operation", label: "工序" },
          { key: "machine", label: "机台" },
          { key: "plannedTime", label: "计划时间" },
          ...(hasActualTime ? [{ key: "actualTime", label: "实际时间" }] : []),
          { key: "status", label: "状态" },
          { key: "progress", label: "进度" },
          ...(hasOutsourced ? [{ key: "outsourced", label: "委外" }] : []),
          ...(hasLatestReportTime ? [{ key: "latestReportTime", label: "最新报工" }] : []),
        ],
        rows,
        total: rows.length,
        unit: "道",
        emptyText: "暂无加工信息",
      },
    ],
  };
}

export function buildSchedulingOrderPartsWidget(
  orderNo: string,
  parts: EmbeddedSchedulingOrderPartRow[],
): MessageWidget {
  return {
    id: `scheduling-order-parts-${orderNo}-${Date.now()}`,
    type: "scheduling.order.parts",
    title: `${orderNo} 零件清单`,
    badges: ["只读查询", "排产工单"],
    stats: [
      { label: "工单号", value: orderNo },
      { label: "零件数", value: parts.length },
    ],
    sections: [
      {
        title: "零件清单",
        columns: [
          { key: "sequence", label: "序号" },
          { key: "partNo", label: "零件号" },
          { key: "partName", label: "零件名称" },
          { key: "moldNo", label: "模具号" },
          { key: "quantity", label: "数量" },
          { key: "status", label: "状态" },
          { key: "operationCount", label: "工序数" },
        ],
        rows: parts,
        total: parts.length,
        unit: "个",
        emptyText: "未查询到该工单零件",
      },
    ],
  };
}

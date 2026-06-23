"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  CircleGauge,
  ClipboardList,
  ListChecks,
  X,
} from "lucide-react";
import { DesignApprovalLaunchDrawer } from "@/modules/procurement/designUpload/DesignApprovalLaunchDrawer";

export type MessageMetrics = {
  model?: string | null;
  modelVersion?: string | null;
  latencyMs?: number | null;
  promptTokens?: number | null;
  completionTokens?: number | null;
  totalTokens?: number | null;
  finishReason?: string | null;
  errorClass?: string | null;
};

export type UIAction = {
  id?: string | null;
  label?: string | null;
  title?: string | null;
  description?: string | null;
  actionType?: string | null;
  completeBeforeOpenInteractionType?: string | null;
  prompt?: string | null;
  routePath?: string | null;
  routeQuery?: Record<string, unknown> | null;
  messageId?: string | null;
  notificationId?: number | null;
  riskLevel?: string | null;
};

export type InteractionOption = {
  label?: string | null;
  value?: string | number | boolean | null;
  description?: string | null;
};

export type InteractionSchemaField = {
  name?: string | null;
  prop?: string | null;
  label?: string | null;
  type?: "text" | "number" | "date" | "select" | "textarea" | string | null;
  required?: boolean | null;
  options?: InteractionOption[];
  dependsOn?: string | null;
  dependsOnKeys?: string[] | null;
  optionGroups?: Record<string, InteractionOption[]>;
  linkedValues?: Record<string, Record<string, unknown>>;
};

export type InteractionRequest = {
  id?: string | null;
  type?: "approval" | "select" | "form" | "preview" | string | null;
  title?: string | null;
  message?: string | null;
  actionType?: string | null;
  riskLevel?: "low" | "medium" | "high" | string | null;
  options?: InteractionOption[];
  schema?: InteractionSchemaField[];
  previewRows?: Record<string, unknown>[];
  tableColumns?: Array<{ prop?: string | null; label?: string | null }>;
  submitLabel?: string | null;
  defaultValue?: string | number | boolean | null;
  values?: Record<string, unknown>;
  draftData?: Record<string, unknown>;
};

export type MessageWidgetColumn = {
  key?: string | null;
  prop?: string | null;
  label?: string | null;
};

export type MessageWidgetSection = {
  title?: string | null;
  columns?: MessageWidgetColumn[];
  rows?: Record<string, unknown>[];
  total?: number | string | null;
  truncated?: boolean | null;
  unit?: string | null;
  emptyText?: string | null;
};

export type MessageWidget = {
  id?: string | null;
  type?: string | null;
  title?: string | null;
  subtitle?: string | null;
  badges?: Array<string | number | null>;
  stats?: Array<{ label?: string | null; value?: string | number | null }>;
  sections?: MessageWidgetSection[];
};

export type InteractionSubmission = {
  interaction: InteractionRequest;
  value?: string | number | boolean | null;
  values?: Record<string, unknown>;
  option?: InteractionOption | null;
};

export type InteractionState = {
  submitted?: boolean;
  submitting?: boolean;
};

type AiRichMessageProps = {
  role: "assistant" | "user";
  meta?: string;
  content: string;
  streaming?: boolean;
  reasoningContent?: string;
  metrics?: MessageMetrics;
  uiActions?: UIAction[];
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
  interactionState?: InteractionState;
  autoOpenApprovalDialog?: boolean;
  beforeInteraction?: ReactNode;
  onUiActionClick?: (action: UIAction) => void;
  onInteractionSubmit?: (submission: InteractionSubmission) => void;
};

function isPlainUrl(value: string) {
  return value.startsWith("https://") || value.startsWith("http://");
}

function isInlineOnlyAction(action: UIAction) {
  return (
    action.actionType === "embedded.preplan.outsource_suggestions.open" ||
    action.actionType === "embedded.preplan.formal_schedule.open"
  );
}

function renderInlineMarkdown(
  text: string,
  keyPrefix: string,
  actions: UIAction[] = [],
  onActionClick?: (action: UIAction) => void,
): ReactNode[] {
  const nodes: ReactNode[] = [];
  const tokenPattern = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|https?:\/\/[^\s]+)/g;
  let cursor = 0;
  let match: RegExpExecArray | null;

  while ((match = tokenPattern.exec(text)) !== null) {
    if (match.index > cursor) {
      nodes.push(text.slice(cursor, match.index));
    }
    const token = match[0];
    const key = `${keyPrefix}-${match.index}`;
    if (token.startsWith("**") && token.endsWith("**")) {
      nodes.push(<strong key={key}>{token.slice(2, -2)}</strong>);
    } else if (token.startsWith("`") && token.endsWith("`")) {
      nodes.push(<code key={key}>{token.slice(1, -1)}</code>);
    } else if (token.startsWith("[") && token.includes("](") && token.endsWith(")")) {
      const labelEnd = token.indexOf("](");
      const label = token.slice(1, labelEnd);
      const href = token.slice(labelEnd + 2, -1);
      if (href.startsWith("agent-action:")) {
        const actionId = href.slice("agent-action:".length);
        const action = actions.find((item) => item.id === actionId);
        nodes.push(
          <button
            className="ai-inline-action"
            disabled={!action}
            key={key}
            type="button"
            onClick={() => {
              if (action) {
                onActionClick?.(action);
              }
            }}
          >
            {label}
          </button>,
        );
      } else {
        nodes.push(
          <a href={href} key={key} rel="noreferrer" target="_blank">
            {label}
          </a>,
        );
      }
    } else if (isPlainUrl(token)) {
      nodes.push(
        <a href={token} key={key} rel="noreferrer" target="_blank">
          {token}
        </a>,
      );
    }
    cursor = match.index + token.length;
  }

  if (cursor < text.length) {
    nodes.push(text.slice(cursor));
  }
  return nodes;
}

function MarkdownBlock({
  actions,
  content,
  onActionClick,
}: {
  actions?: UIAction[];
  content: string;
  onActionClick?: (action: UIAction) => void;
}) {
  const parts = useMemo(() => {
    const blocks: Array<{ type: "text" | "code"; content: string; language?: string }> = [];
    const fencePattern = /```([a-zA-Z0-9_-]*)\n?([\s\S]*?)```/g;
    let cursor = 0;
    let match: RegExpExecArray | null;
    while ((match = fencePattern.exec(content)) !== null) {
      if (match.index > cursor) {
        blocks.push({ type: "text", content: content.slice(cursor, match.index) });
      }
      blocks.push({ type: "code", language: match[1], content: match[2].replace(/\n$/, "") });
      cursor = match.index + match[0].length;
    }
    if (cursor < content.length) {
      blocks.push({ type: "text", content: content.slice(cursor) });
    }
    return blocks.length > 0 ? blocks : [{ type: "text" as const, content }];
  }, [content]);

  return (
    <div className="ai-message-markdown">
      {parts.map((block, blockIndex) => {
        if (block.type === "code") {
          return (
            <pre className="ai-code-block" key={`code-${blockIndex}`}>
              {block.language ? <span>{block.language}</span> : null}
              <code>{block.content}</code>
            </pre>
          );
        }

        const lines = block.content.split(/\n/);
        const rendered: ReactNode[] = [];
        let listItems: string[] = [];
        const flushList = () => {
          if (listItems.length === 0) {
            return;
          }
          const items = listItems;
          listItems = [];
          rendered.push(
            <ul key={`ul-${blockIndex}-${rendered.length}`}>
              {items.map((item, itemIndex) => (
                <li key={`li-${itemIndex}`}>
                  {renderInlineMarkdown(item, `li-${blockIndex}-${itemIndex}`, actions, onActionClick)}
                </li>
              ))}
            </ul>,
          );
        };

        lines.forEach((line, lineIndex) => {
          const trimmed = line.trim();
          if (!trimmed) {
            flushList();
            return;
          }
          const bullet = trimmed.match(/^[-*]\s+(.+)$/);
          if (bullet) {
            listItems.push(bullet[1]);
            return;
          }
          const heading = trimmed.match(/^(#{1,3})\s+(.+)$/);
          if (heading) {
            flushList();
            const HeadingTag = `h${heading[1].length}` as "h1" | "h2" | "h3";
            rendered.push(
              <HeadingTag key={`h-${blockIndex}-${lineIndex}`}>
                {renderInlineMarkdown(heading[2], `h-${blockIndex}-${lineIndex}`, actions, onActionClick)}
              </HeadingTag>,
            );
            return;
          }
          flushList();
          rendered.push(
            <p key={`p-${blockIndex}-${lineIndex}`}>
              {renderInlineMarkdown(trimmed, `p-${blockIndex}-${lineIndex}`, actions, onActionClick)}
            </p>,
          );
        });
        flushList();
        return rendered;
      })}
    </div>
  );
}

function ReasoningPanel({ content, streaming }: { content: string; streaming?: boolean }) {
  const [open, setOpen] = useState(streaming ?? false);
  return (
    <section className="ai-reasoning-panel">
      <button type="button" onClick={() => setOpen((value) => !value)}>
        {open ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
        <span>{streaming ? "执行中" : "执行轨迹"}</span>
      </button>
      {open ? <MarkdownBlock content={content} /> : null}
    </section>
  );
}

function MetricValue({ label, value }: { label: string; value: ReactNode }) {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  return (
    <div className="ai-metric-item">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function MetricsPanel({ metrics }: { metrics: MessageMetrics }) {
  return (
    <details className="ai-message-details">
      <summary>
        <CircleGauge size={15} />
        <span>调用指标</span>
      </summary>
      <div className="ai-metrics-grid">
        <MetricValue label="模型" value={metrics.model ?? metrics.modelVersion} />
        <MetricValue label="耗时" value={metrics.latencyMs ? `${metrics.latencyMs} ms` : null} />
        <MetricValue label="输入" value={metrics.promptTokens} />
        <MetricValue label="输出" value={metrics.completionTokens} />
        <MetricValue label="合计" value={metrics.totalTokens} />
        <MetricValue label="结束" value={metrics.finishReason} />
        <MetricValue label="错误" value={metrics.errorClass} />
      </div>
    </details>
  );
}

function isNormalFinishReason(value: string | null | undefined) {
  const normalized = (value ?? "").trim().toLowerCase();
  return !normalized || ["stop", "completed", "complete", "success", "done"].includes(normalized);
}

function hasMetricWarning(metrics: MessageMetrics | undefined) {
  if (!metrics) {
    return false;
  }
  return Boolean(metrics.errorClass || !isNormalFinishReason(metrics.finishReason));
}

function UIActionList({
  actions,
  onActionClick,
}: {
  actions: UIAction[];
  onActionClick?: (action: UIAction) => void;
}) {
  if (actions.length === 0) {
    return null;
  }
  const regularActions = actions.filter(
    (action) => !(action.actionType === "chat.suggested_question.send" && Boolean(action.prompt)) && !isInlineOnlyAction(action),
  );

  if (regularActions.length === 0) {
    return null;
  }

  return (
    <div className="ai-action-list">
      {regularActions.map((action, index) => {
        const content = (
          <>
            <ListChecks size={15} />
            <div>
              <strong>{action.title ?? action.label ?? action.actionType ?? "待处理动作"}</strong>
              {action.description ? <span>{action.description}</span> : null}
            </div>
          </>
        );
        const isSuggestedQuestion =
          action.actionType === "chat.suggested_question.send" && Boolean(action.prompt);
        const isErpNavigate =
          action.actionType === "erp.page.open" && Boolean(action.routePath);
        const isConversationFocus = action.actionType === "agent.conversation.focus";

        return isSuggestedQuestion || isErpNavigate || isConversationFocus ? (
          <button
            className="ai-action-chip"
            data-risk={action.riskLevel ?? "low"}
            key={action.id ?? index}
            type="button"
            onClick={() => onActionClick?.(action)}
          >
            {content}
          </button>
        ) : (
          <div className="ai-action-chip" data-risk={action.riskLevel ?? "low"} key={action.id ?? index}>
            {content}
          </div>
        );
      })}
    </div>
  );
}

function displayCellValue(value: unknown, key?: string) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  if (key === "success" && typeof value === "boolean") {
    return value ? "成功" : "失败";
  }
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return JSON.stringify(value);
}

function MultiValueCell({ items }: { items: string[] }) {
  const [open, setOpen] = useState(false);
  if (items.length <= 1) {
    return <>{items[0] ?? "-"}</>;
  }
  return (
    <div className="ai-multi-value-cell">
      <button
        type="button"
        className={"ai-multi-value-trigger" + (open ? " is-open" : "")}
        onClick={() => setOpen((prev) => !prev)}
      >
        <span className="ai-multi-value-first">{items[0]}</span>
        <span className="ai-multi-value-badge">+{items.length - 1}</span>
        <ChevronDown size={12} className="ai-multi-value-chevron" />
      </button>
      {open ? (
        <div className="ai-multi-value-dropdown" role="list">
          {items.map((item, index) => (
            <div key={index} className="ai-multi-value-item" role="listitem">
              {item}
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function TableCellValue({ value, keyName }: { value: unknown; keyName?: string }) {
  if (Array.isArray(value)) {
    const items = value
      .map((v) => (v === null || v === undefined ? "" : String(v).trim()))
      .filter((v) => v !== "");
    if (items.length === 0) {
      return <>-</>;
    }
    if (items.length === 1) {
      return <>{items[0]}</>;
    }
    return <MultiValueCell items={items} />;
  }
  return <>{displayCellValue(value, keyName)}</>;
}

function columnKey(column: MessageWidgetColumn, index: number) {
  return column.key ?? column.prop ?? `column_${index}`;
}

const TREE_CHILDREN_KEY = "children";

type TreeRenderRow = {
  row: Record<string, unknown>;
  rowKey: string;
  depth: number;
  hasChildren: boolean;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isWarehouseInventoryWidget(widgetType?: string | null) {
  return widgetType === "warehouse.inventory.query";
}

function treeChildRows(row: Record<string, unknown>) {
  const children = row[TREE_CHILDREN_KEY];
  return Array.isArray(children) ? children.filter(isRecord) : [];
}

function treeRowKey(row: Record<string, unknown>, path: number[]) {
  const identity = [
    row.materialId,
    row.partId,
    row.materialNo,
    row.partNo,
    row.sourceMaterialNo,
    row.sharedGroupCode,
    row.rowKind,
  ]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join("|");
  return identity ? `${path.join(".")}:${identity}` : path.join(".");
}

function collectExpandableRowKeys(rows: Record<string, unknown>[], path: number[] = []) {
  const keys: string[] = [];
  rows.forEach((row, index) => {
    const rowPath = [...path, index];
    const children = treeChildRows(row);
    if (children.length > 0) {
      keys.push(treeRowKey(row, rowPath), ...collectExpandableRowKeys(children, rowPath));
    }
  });
  return keys;
}

function flattenTreeRows(
  rows: Record<string, unknown>[],
  expandedRowKeys: Set<string>,
  path: number[] = [],
  depth = 0,
) {
  const flattened: TreeRenderRow[] = [];
  rows.forEach((row, index) => {
    const rowPath = [...path, index];
    const rowKey = treeRowKey(row, rowPath);
    const children = treeChildRows(row);
    const hasChildren = children.length > 0;
    flattened.push({ row, rowKey, depth, hasChildren });
    if (hasChildren && expandedRowKeys.has(rowKey)) {
      flattened.push(...flattenTreeRows(children, expandedRowKeys, rowPath, depth + 1));
    }
  });
  return flattened;
}

function treeRowLabel(row: Record<string, unknown>, columns: MessageWidgetColumn[]) {
  for (let index = 0; index < columns.length; index += 1) {
    const key = columnKey(columns[index], index);
    const value = displayCellValue(row[key], key);
    if (value !== "-") {
      return value;
    }
  }
  return "该行";
}

function displayColumnLabel(column: MessageWidgetColumn, key: string) {
  const labelMap: Record<string, string> = {
    order: "工单号",
    orderNo: "工单号",
    workOrderNo: "工单号",
    success: "结果",
    message: "返回信息",
    created: "新增",
    updated: "更新",
    reused: "沿用",
    action: "动作",
    status: "状态",
    part: "零件",
    operation: "工序",
    operation_key: "工序标识",
    sequence: "序号",
    reference: "任务单号",
    resource: "设备",
    startdate: "计划开始",
    enddate: "计划结束",
  };
  const label = column.label ?? key;
  return label === key ? labelMap[key] ?? label : label;
}

const MATERIAL_DETAIL_COLUMNS: MessageWidgetColumn[] = [
  { key: "materialNo", label: "编号" },
  { key: "materialName", label: "名称" },
  { key: "materialMark", label: "材质" },
  { key: "specification", label: "规格" },
  { key: "quantity", label: "数量" },
];

function hasOwnValue(row: Record<string, unknown>, key: string) {
  return Object.prototype.hasOwnProperty.call(row, key) && row[key] !== null && row[key] !== undefined && row[key] !== "";
}

function isScrapInventoryTable(rows: Record<string, unknown>[], columns: MessageWidgetColumn[]) {
  const firstRow = rows[0] ?? {};
  const columnKeys = new Set(columns.map((column, index) => columnKey(column, index)));
  return (
    columnKeys.has("availableQuantity") ||
    columnKeys.has("reservedQuantity") ||
    columnKeys.has("usedQuantity") ||
    hasOwnValue(firstRow, "availableQuantity") ||
    hasOwnValue(firstRow, "reservedQuantity") ||
    hasOwnValue(firstRow, "usedQuantity")
  );
}

function dataWidgetColumns(section: MessageWidgetSection, rows: Record<string, unknown>[], widgetType?: string | null) {
  const baseColumns =
    section.columns && section.columns.length > 0
      ? section.columns
      : Object.keys(rows[0] ?? {}).map((key) => ({ key, label: key }));
  const columns = isWarehouseInventoryWidget(widgetType)
    ? baseColumns.filter((column, index) => columnKey(column, index) !== TREE_CHILDREN_KEY)
    : baseColumns;
  const firstRow = rows[0] ?? {};
  const columnKeys = new Set(columns.map((column, index) => columnKey(column, index)));
  const hasMaterialIdentity = hasOwnValue(firstRow, "materialNo") || hasOwnValue(firstRow, "materialMark");
  const isMaterialDetailTable =
    !isScrapInventoryTable(rows, columns) &&
    hasMaterialIdentity &&
    columnKeys.has("materialName") &&
    columnKeys.has("specification") &&
    columnKeys.has("quantity");
  return isMaterialDetailTable && !columnKeys.has("imageStatus") ? MATERIAL_DETAIL_COLUMNS : columns;
}

function isWarehouseListSection(
  widgetType: string | null | undefined,
  section: MessageWidgetSection,
  columns: MessageWidgetColumn[],
) {
  const columnKeys = columns.map((column, index) => columnKey(column, index));
  return (
    widgetType === "warehouse.inventory.query" &&
    section.title === "仓库列表" &&
    columnKeys.length === 1 &&
    columnKeys[0] === "warehouseName"
  );
}

function DataWidgetSection({ section, widgetType }: { section: MessageWidgetSection; widgetType?: string | null }) {
  const rows = section.rows ?? [];
  const columns = dataWidgetColumns(section, rows, widgetType);
  const total = section.total ?? rows.length;
  const unit = section.unit ?? "项";
  const title = section.title ?? "明细";
  const warehouseListSection = isWarehouseListSection(widgetType, section, columns);
  const treeEnabled = isWarehouseInventoryWidget(widgetType) && rows.some((row) => treeChildRows(row).length > 0);
  const defaultExpandedRowKeys = useMemo(() => new Set(collectExpandableRowKeys(rows)), [rows]);
  const [expandedRowKeys, setExpandedRowKeys] = useState<Set<string>>(() => defaultExpandedRowKeys);
  const visibleRows = useMemo(
    () =>
      treeEnabled
        ? flattenTreeRows(rows, expandedRowKeys)
        : rows.map((row, index) => ({
            row,
            rowKey: String(index),
            depth: 0,
            hasChildren: false,
          })),
    [expandedRowKeys, rows, treeEnabled],
  );

  useEffect(() => {
    if (!treeEnabled) {
      return;
    }
    setExpandedRowKeys((current) => {
      const next = new Set(current);
      let changed = false;
      defaultExpandedRowKeys.forEach((key) => {
        if (!next.has(key)) {
          next.add(key);
          changed = true;
        }
      });
      current.forEach((key) => {
        if (!defaultExpandedRowKeys.has(key)) {
          next.delete(key);
          changed = true;
        }
      });
      return changed ? next : current;
    });
  }, [defaultExpandedRowKeys, treeEnabled]);

  function toggleTreeRow(rowKey: string) {
    setExpandedRowKeys((current) => {
      const next = new Set(current);
      if (next.has(rowKey)) {
        next.delete(rowKey);
      } else {
        next.add(rowKey);
      }
      return next;
    });
  }

  return (
    <div
      className={`ai-data-widget-section${warehouseListSection ? " ai-data-widget-section--warehouse-list" : ""}`}
      data-section-title={title}
    >
      <div className="ai-data-widget-section-heading">
        <strong>{title}</strong>
        {section.truncated ? <span>显示前 {rows.length} / {total} {unit}</span> : null}
      </div>
      {warehouseListSection && rows.length > 0 ? (
        <div className="ai-warehouse-list">
          {rows.map((row, rowIndex) => {
            const warehouseName = displayCellValue(row.warehouseName);
            return (
              <span className="ai-warehouse-list-item" key={`${warehouseName}-${rowIndex}`}>
                {warehouseName}
              </span>
            );
          })}
        </div>
      ) : rows.length > 0 ? (
        <div className="ai-data-table-wrap">
          <table className={treeEnabled ? "ai-data-table ai-data-tree-table" : "ai-data-table"}>
            <thead>
              <tr>
                {columns.map((column, index) => {
                  const key = columnKey(column, index);
                  return (
                    <th data-column-key={key} key={key}>
                      {displayColumnLabel(column, key)}
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {visibleRows.map(({ row, rowKey, depth, hasChildren }) => (
                <tr data-tree-level={treeEnabled ? depth : undefined} key={rowKey}>
                  {columns.map((column, columnIndex) => {
                    const key = columnKey(column, columnIndex);
                    const cell = <TableCellValue value={row[key]} keyName={key} />;
                    return (
                      <td data-column-key={key} key={key}>
                        {treeEnabled && columnIndex === 0 ? (
                          <div className="ai-data-tree-cell" style={{ paddingLeft: depth * 16 }}>
                            {hasChildren ? (
                              <button
                                aria-expanded={expandedRowKeys.has(rowKey)}
                                aria-label={`${expandedRowKeys.has(rowKey) ? "收起" : "展开"} ${treeRowLabel(row, columns)}`}
                                className="ai-data-tree-toggle"
                                type="button"
                                onClick={() => toggleTreeRow(rowKey)}
                              >
                                {expandedRowKeys.has(rowKey) ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                              </button>
                            ) : (
                              <span className="ai-data-tree-spacer" />
                            )}
                            <span className="ai-data-tree-value">{cell}</span>
                          </div>
                        ) : (
                          cell
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <span className="ai-data-widget-empty">{section.emptyText ?? "暂无数据"}</span>
      )}
    </div>
  );
}

function DataWidgetCard({ widget }: { widget: MessageWidget }) {
  const stats = widget.stats ?? [];
  const sections = widget.sections ?? [];
  return (
    <section className="ai-data-widget" data-widget-type={widget.type ?? "default"}>
      <div className="ai-data-widget-heading">
        <ClipboardList size={17} />
        <div>
          <strong>{widget.title ?? "采购记录"}</strong>
          {widget.subtitle ? <span>{widget.subtitle}</span> : null}
        </div>
        {widget.badges && widget.badges.length > 0 ? (
          <div className="ai-data-widget-badges">
            {widget.badges.map((badge, index) =>
              badge === null || badge === undefined || badge === "" ? null : (
                <span key={`${badge}-${index}`}>{badge}</span>
              ),
            )}
          </div>
        ) : null}
      </div>
      {stats.length > 0 ? (
        <div className="ai-data-widget-stats">
          {stats.map((stat, index) => (
            <span key={`${stat.label ?? index}`}>
              <b>{stat.value ?? "-"}</b>
              {stat.label ?? ""}
            </span>
          ))}
        </div>
      ) : null}
      {sections.map((section, index) => (
        <DataWidgetSection key={`${section.title ?? "section"}-${index}`} section={section} widgetType={widget.type} />
      ))}
    </section>
  );
}

function MessageWidgetList({ widgets }: { widgets: MessageWidget[] }) {
  if (widgets.length === 0) {
    return null;
  }
  return (
    <div className="ai-data-widget-list">
      {widgets.map((widget, index) => (
        <DataWidgetCard key={widget.id ?? `${widget.type ?? "widget"}-${index}`} widget={widget} />
      ))}
    </div>
  );
}

function isApprovalDetailWidget(widget: MessageWidget) {
  return (
    widget.type === "procurement.design_manager_approval.detail" ||
    widget.type === "procurement.purchase_manager_approval.detail"
  );
}

function ApprovalPreviewDialog({
  widget,
  interaction,
  state,
  autoOpen,
  onSubmit,
}: {
  widget: MessageWidget;
  interaction: InteractionRequest;
  state?: InteractionState;
  autoOpen?: boolean;
  onSubmit?: (submission: InteractionSubmission) => void;
}) {
  const [open, setOpen] = useState(autoOpen === true);
  const submitted = state?.submitted === true;
  const submitting = state?.submitting === true;
  const disabled = submitted || submitting;
  const sections = widget.sections ?? [];
  const stats = widget.stats ?? [];
  const rejectSupported =
    widget.type === "procurement.purchase_manager_approval.detail" ||
    interaction.values?.rejectSupported === true;

  function submitAction(action: "approve" | "reject") {
    if (disabled || (action === "reject" && !rejectSupported)) {
      return;
    }
    onSubmit?.({
      interaction,
      value: null,
      values: {
        ...(interaction.values ?? {}),
        action,
        comment: action === "approve" ? "同意" : "驳回",
      },
      option: null,
    });
  }

  if (!open) {
    return null;
  }

  return (
    <div className="approval-preview-backdrop" onClick={() => setOpen(false)}>
      <section
        aria-modal="true"
        className="approval-preview-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="approval-preview-header">
          <div>
            <span>{widget.badges?.filter(Boolean).join(" / ") || "审批详情"}</span>
            <h2>{widget.title ?? "审批详情"}</h2>
            {widget.subtitle ? <p>{widget.subtitle}</p> : null}
          </div>
          <button aria-label="关闭审批详情" title="关闭" type="button" onClick={() => setOpen(false)}>
            <X size={18} />
          </button>
        </header>

        {stats.length > 0 ? (
          <div className="approval-preview-summary">
            {stats.map((stat, index) => (
              <div key={`${stat.label ?? "stat"}-${index}`}>
                <span>{stat.label ?? "字段"}</span>
                <strong>{stat.value ?? "-"}</strong>
              </div>
            ))}
          </div>
        ) : null}

        <div className="approval-preview-body">
          {sections.length > 0 ? (
            sections.map((section, index) => (
              <DataWidgetSection key={`${section.title ?? "section"}-${index}`} section={section} widgetType={widget.type} />
            ))
          ) : (
            <span className="ai-data-widget-empty">暂未返回详情</span>
          )}
        </div>

        <footer className="approval-preview-actions">
          {!rejectSupported ? <span>ERP 当前未提供设计主管驳回接口</span> : null}
          <button
            className="approval-preview-reject"
            disabled={disabled || !rejectSupported}
            title={rejectSupported ? "拒绝审批" : "ERP 当前未提供设计主管驳回接口"}
            type="button"
            onClick={() => submitAction("reject")}
          >
            拒绝审批
          </button>
          <button
            className="approval-preview-approve"
            disabled={disabled}
            type="button"
            onClick={() => submitAction("approve")}
          >
            {submitted ? "已提交" : submitting ? "提交中..." : "审批通过"}
          </button>
        </footer>
      </section>
    </div>
  );
}

function getFieldName(field: InteractionSchemaField, index: number) {
  return field.name ?? field.prop ?? `field_${index}`;
}

function toInputValue(value: unknown) {
  return value === null || value === undefined ? "" : String(value);
}

function InteractionCard({
  interaction,
  state,
  onSubmit,
}: {
  interaction: InteractionRequest;
  state?: InteractionState;
  onSubmit?: (submission: InteractionSubmission) => void;
}) {
  const type = interaction.type ?? "approval";
  const options = interaction.options ?? [];
  const schema = interaction.schema ?? [];
  const previewRows = interaction.previewRows ?? [];
  const initialValues = interaction.values ?? interaction.draftData ?? {};
  const submitted = state?.submitted === true;
  const submitting = state?.submitting === true;
  const isApprovalDetailOpen = interaction.actionType === "procurement.approval.detail.open";
  const isHighRiskSchedulingWrite =
    interaction.riskLevel === "high" &&
    typeof interaction.actionType === "string" &&
    interaction.actionType.startsWith("scheduling.");
  const isConfirmInteraction =
    typeof interaction.actionType === "string" && interaction.actionType.includes(".confirm");
  const shouldShowCancel = !isApprovalDetailOpen && (interaction.riskLevel === "high" || isConfirmInteraction);
  const disabled = isApprovalDetailOpen ? submitting : submitted || submitting;
  const [selectedValue, setSelectedValue] = useState<string>(
    toInputValue(interaction.defaultValue ?? options[0]?.value ?? "approve"),
  );
  const [values, setValues] = useState<Record<string, unknown>>(() => {
    const next: Record<string, unknown> = { ...initialValues };
    schema.forEach((field, index) => {
      const name = getFieldName(field, index);
      next[name] = initialValues[name] ?? "";
    });
    return next;
  });
  const [formError, setFormError] = useState("");

  if (submitted && interaction.actionType === "procurement.design_import.confirm") {
    return null;
  }

  if (interaction.actionType === "procurement.design_import.confirm") {
    return (
      <DesignApprovalLaunchDrawer
        interaction={interaction}
        state={state}
        onSubmit={onSubmit}
      />
    );
  }

  function resolveFieldOptionGroupKey(field: InteractionSchemaField) {
    const keys =
      field.dependsOnKeys && field.dependsOnKeys.length > 0
        ? field.dependsOnKeys
        : field.dependsOn
          ? [field.dependsOn]
          : [];
    for (const key of keys) {
      const groupKey = toInputValue(values[key]);
      if (groupKey && field.optionGroups?.[groupKey]) {
        return groupKey;
      }
    }
    return "";
  }

  function fieldOptions(field: InteractionSchemaField) {
    if (field.optionGroups) {
      const groupKey = resolveFieldOptionGroupKey(field);
      return field.optionGroups[groupKey] ?? field.optionGroups[""] ?? field.options ?? [];
    }
    return field.options ?? [];
  }

  function updateFieldValue(field: InteractionSchemaField, name: string, value: string) {
    setValues((current) => {
      const next = { ...current, [name]: value };
      const linked = field.linkedValues?.[value];
      if (linked) {
        Object.assign(next, linked);
      }
      return next;
    });
    setFormError("");
  }

  function splitDateTimeValue(value: unknown) {
    const text = toInputValue(value);
    const match = text.match(/^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}))?/);
    return {
      date: match?.[1] ?? "",
      time: match?.[2] ?? "",
    };
  }

  function updateSplitDateTime(field: InteractionSchemaField, name: string, nextPart: { date?: string; time?: string }) {
    const current = splitDateTimeValue(values[name]);
    const date = nextPart.date ?? current.date;
    const time = nextPart.time ?? current.time;
    updateFieldValue(field, name, date || time ? `${date}T${time}` : "");
  }

  function selectedCheckboxValues(name: string) {
    const current = values[name];
    if (Array.isArray(current)) {
      return current.map((item) => String(item));
    }
    const text = toInputValue(current);
    return text ? text.split(",").map((item) => item.trim()).filter(Boolean) : [];
  }

  function updateCheckboxGroup(field: InteractionSchemaField, name: string, nextValues: string[]) {
    setValues((current) => {
      const next = { ...current, [name]: nextValues };
      const linked = field.linkedValues?.[nextValues[0] ?? ""];
      if (linked) {
        Object.assign(next, linked);
      }
      return next;
    });
  }

  function submit(value?: string | number | boolean | null) {
    if (disabled) {
      return;
    }
    if (type === "form") {
      const missing = schema.find((field, index) => field.required && !toInputValue(values[getFieldName(field, index)]));
      if (missing) {
        setFormError(`请先选择${missing.label ?? "必填项"}`);
        return;
      }
    }
    const effectiveValue = value ?? (type === "form" ? null : selectedValue);
    const option = options.find((item) => String(item.value) === String(effectiveValue)) ?? null;
    onSubmit?.({ interaction, value: effectiveValue, values, option });
  }

  function cancel() {
    if (disabled) {
      return;
    }
    onSubmit?.({ interaction, value: "__cancel", values, option: null });
  }

  if (isApprovalDetailOpen && options.length > 0) {
    return (
      <div className="ai-approval-link-list">
        {options.map((option, index) => (
          <button
            disabled={disabled}
            key={`${option.value ?? index}`}
            type="button"
            onClick={() => submit(option.value)}
          >
            {option.label ?? String(option.value ?? `审批 ${index + 1}`)}
          </button>
        ))}
      </div>
    );
  }

  if (type === "form" && schema.length === 0) {
    return (
      <div className="ai-inline-interaction-actions">
        <button disabled={disabled} type="button" onClick={() => submit()}>
          {submitted ? "已提交" : submitting ? "提交中..." : interaction.submitLabel ?? "确认"}
        </button>
        {shouldShowCancel ? (
          <button className="ai-interaction-cancel-button" disabled={disabled} type="button" onClick={cancel}>
            取消
          </button>
        ) : null}
      </div>
    );
  }

  return (
    <section
      className="ai-interaction-card"
      data-action-type={interaction.actionType ?? interaction.id ?? ""}
      data-risk={interaction.riskLevel ?? "low"}
      data-submitted={submitted ? "true" : "false"}
    >
      <div className="ai-interaction-heading">
        <div>
          <strong>{interaction.title ?? "需要确认"}</strong>
          {interaction.message ? <span>{interaction.message}</span> : null}
        </div>
        {interaction.riskLevel === "high" ? <AlertTriangle size={17} /> : <CheckCircle2 size={17} />}
      </div>
      {isHighRiskSchedulingWrite ? (
        <div className="ai-data-widget-empty">
          请确认后提交；未确认前不会写入排产结果。
        </div>
      ) : null}

      {type === "preview" && previewRows.length > 0 ? (
        <div className="ai-preview-table">
          {previewRows.slice(0, 5).map((row, rowIndex) => (
            <div className="ai-preview-row" key={rowIndex}>
              {Object.entries(row)
                .slice(0, 4)
                .map(([key, value]) => (
                  <span key={key}>
                    <b>{key}</b>
                    {String(value ?? "-")}
                  </span>
                ))}
            </div>
          ))}
        </div>
      ) : null}

      {type === "select" ? (
        <div className="ai-option-list">
          {options.map((option, index) => (
            <label key={`${option.value ?? index}`}>
              <input
                checked={String(selectedValue) === String(option.value)}
                disabled={disabled}
                name={`interaction-${interaction.id ?? "select"}`}
                type="radio"
                value={toInputValue(option.value)}
                onChange={(event) => setSelectedValue(event.target.value)}
              />
              <span>
                <strong>{option.label ?? String(option.value ?? `选项 ${index + 1}`)}</strong>
                {option.description ? <small>{option.description}</small> : null}
              </span>
            </label>
          ))}
        </div>
      ) : null}

      {type === "form" && schema.length > 0 ? (
        <div className="ai-interaction-form">
          {schema.map((field, index) => {
            const name = getFieldName(field, index);
            const fieldType = field.type ?? "text";
            if (fieldType === "textarea") {
              return (
                <label key={name}>
                  <span>{field.label ?? name}</span>
                  <textarea
                    disabled={disabled}
                    value={toInputValue(values[name])}
                    onChange={(event) => updateFieldValue(field, name, event.target.value)}
                  />
                </label>
              );
            }
            if (fieldType === "select") {
              return (
                <label key={name}>
                  <span>{field.label ?? name}</span>
                  <select
                    disabled={disabled}
                    value={toInputValue(values[name])}
                    onChange={(event) => updateFieldValue(field, name, event.target.value)}
                  >
                    {fieldOptions(field).map((option, optionIndex) => (
                      <option key={`${option.value ?? optionIndex}`} value={toInputValue(option.value)}>
                        {option.label ?? String(option.value ?? "")}
                      </option>
                    ))}
                  </select>
                </label>
              );
            }
            if (fieldType === "checkbox-group") {
              const options = fieldOptions(field);
              const selectedValues = selectedCheckboxValues(name);
              const optionValues = options.map((option) => toInputValue(option.value)).filter(Boolean);
              const allSelected = optionValues.length > 0 && optionValues.every((value) => selectedValues.includes(value));
              return (
                <div className="ai-interaction-field" key={name}>
                  <span>
                    {field.label ?? name}
                    {field.required ? " *" : ""}
                  </span>
                  <div className="ai-checkbox-group">
                    <label className="ai-checkbox-group-all">
                      <input
                        checked={allSelected}
                        disabled={disabled}
                        type="checkbox"
                        onChange={(event) => updateCheckboxGroup(field, name, event.target.checked ? optionValues : [])}
                      />
                      <span>全选</span>
                      <small>{selectedValues.length} / {optionValues.length}</small>
                    </label>
                    {options.map((option, optionIndex) => {
                      const value = toInputValue(option.value);
                      return (
                        <label key={`${option.value ?? optionIndex}`}>
                          <input
                            checked={selectedValues.includes(value)}
                            disabled={disabled}
                            type="checkbox"
                            value={value}
                            onChange={(event) => {
                              const checked = event.target.checked;
                              const nextValues = checked
                                ? Array.from(new Set([...selectedValues, value]))
                                : selectedValues.filter((item) => item !== value);
                              updateCheckboxGroup(field, name, nextValues);
                            }}
                          />
                          <span>
                            <strong>{option.label ?? value}</strong>
                            {option.description ? <small>{option.description}</small> : null}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              );
            }
            if (fieldType === "datalist" || fieldType === "combobox") {
              const listId = `interaction-${interaction.id ?? "form"}-${name}`;
              return (
                <label key={name}>
                  <span>
                    {field.label ?? name}
                    {field.required ? " *" : ""}
                  </span>
                  <input
                    disabled={disabled}
                    list={listId}
                    value={toInputValue(values[name])}
                    onChange={(event) => updateFieldValue(field, name, event.target.value)}
                  />
                  <datalist id={listId}>
                    {fieldOptions(field).map((option, optionIndex) => (
                      <option key={`${option.value ?? optionIndex}`} value={toInputValue(option.value)}>
                        {option.label ?? String(option.value ?? "")}
                      </option>
                    ))}
                  </datalist>
                </label>
              );
            }
            if (fieldType === "datetime-split") {
              const dateTime = splitDateTimeValue(values[name]);
              return (
                <label key={name}>
                  <span>
                    {field.label ?? name}
                    {field.required ? " *" : ""}
                  </span>
                  <div className="ai-datetime-split">
                    <input
                      disabled={disabled}
                      type="date"
                      value={dateTime.date}
                      onChange={(event) => updateSplitDateTime(field, name, { date: event.target.value })}
                    />
                    <input
                      disabled={disabled}
                      step="60"
                      type="time"
                      value={dateTime.time}
                      onChange={(event) => updateSplitDateTime(field, name, { time: event.target.value })}
                    />
                  </div>
                </label>
              );
            }
            return (
              <label key={name}>
                <span>
                  {field.label ?? name}
                  {field.required ? " *" : ""}
                </span>
                <input
                  disabled={disabled}
                  type={["number", "date", "time", "datetime-local"].includes(fieldType) ? fieldType : "text"}
                  value={toInputValue(values[name])}
                  onChange={(event) => updateFieldValue(field, name, event.target.value)}
                />
              </label>
            );
          })}
          {formError ? <p className="ai-interaction-error">{formError}</p> : null}
        </div>
      ) : null}

      <div className="ai-interaction-actions">
        {type !== "select" && options.length > 0
          ? options.map((option, index) => (
              <button
                disabled={disabled}
                key={`${option.value ?? index}`}
                type="button"
                onClick={() => submit(option.value)}
              >
                {option.label ?? String(option.value ?? `选项 ${index + 1}`)}
              </button>
            ))
          : null}
        {type === "select" || options.length === 0 ? (
          <button disabled={disabled} type="button" onClick={() => submit()}>
            {submitted ? "已提交" : submitting ? "提交中..." : interaction.submitLabel ?? "确认"}
          </button>
        ) : null}
        {shouldShowCancel ? (
          <button className="ai-interaction-cancel-button" disabled={disabled} type="button" onClick={cancel}>
            取消
          </button>
        ) : null}
      </div>
    </section>
  );
}

export function AiRichMessage({
  role,
  meta,
  content,
  streaming,
  reasoningContent,
  metrics,
  uiActions = [],
  widgets = [],
  interaction,
  interactionState,
  autoOpenApprovalDialog,
  beforeInteraction,
  onUiActionClick,
  onInteractionSubmit,
}: AiRichMessageProps) {
  const approvalDetailWidget = widgets.find(isApprovalDetailWidget);
  const visibleWidgets = approvalDetailWidget ? widgets.filter((widget) => !isApprovalDetailWidget(widget)) : widgets;
  const showApprovalDialog =
    role === "assistant" &&
    approvalDetailWidget !== undefined &&
    interaction?.actionType === "procurement.approval.action";
  const showInteraction = interaction !== undefined && !showApprovalDialog;
  const hasDiagnosticSurface =
    visibleWidgets.length > 0 || uiActions.length > 0 || showApprovalDialog || showInteraction;
  const showReasoningPanel = Boolean(
    reasoningContent &&
      ((streaming && !content.trim()) || hasDiagnosticSurface || hasMetricWarning(metrics)),
  );
  const showMetricsPanel = Boolean(metrics && hasMetricWarning(metrics));

  return (
    <div className="ai-rich-message" data-role={role}>
      {meta ? <div className="message-meta">{meta}</div> : null}
      {showReasoningPanel && reasoningContent ? (
        <ReasoningPanel content={reasoningContent} streaming={streaming} />
      ) : null}
      <div className="message-content" data-streaming={streaming ? "true" : "false"}>
        {content ? <MarkdownBlock actions={uiActions} content={content} onActionClick={onUiActionClick} /> : streaming ? " " : null}
      </div>
      <MessageWidgetList widgets={visibleWidgets} />
      {beforeInteraction}
      {showApprovalDialog ? (
        <ApprovalPreviewDialog
          interaction={interaction}
          key={approvalDetailWidget.id ?? approvalDetailWidget.title ?? approvalDetailWidget.type ?? "approval-detail"}
          autoOpen={autoOpenApprovalDialog}
          state={interactionState}
          widget={approvalDetailWidget}
          onSubmit={onInteractionSubmit}
        />
      ) : null}
      {showInteraction ? (
        <InteractionCard interaction={interaction} state={interactionState} onSubmit={onInteractionSubmit} />
      ) : null}
      <UIActionList actions={uiActions} onActionClick={onUiActionClick} />
      {showMetricsPanel && metrics ? <MetricsPanel metrics={metrics} /> : null}
    </div>
  );
}

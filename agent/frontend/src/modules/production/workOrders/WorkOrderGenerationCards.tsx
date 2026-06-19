"use client";

import { Check, Loader2, RefreshCw } from "lucide-react";
import type { UIAction } from "@/components/AiRichMessage";
import type {
  ProductionWorkOrderCandidate,
  ProductionWorkOrderCandidateQuery,
  ProductionWorkOrderGenerateResult,
} from "@/lib/api";

const SUGGESTED_QUESTION_ACTION = "chat.suggested_question.send";

export type WorkOrderCandidateRow = {
  partId: number;
  projectNo: string;
  moldId: number | null;
  moldNo: string;
  partNo: string;
  partName: string;
  partQuantity: number;
  remainingQuantity: number;
  processName: string;
  operationCount: number;
  bomVersion: string;
  bomCount: number;
  shortageItemCount: number;
  ncProgramStatus: string;
  ncProgramStatusLabel: string;
  selectable: boolean;
  blockReason: string;
  simulatedPlanQuantity: number;
};

export type WorkOrderGenerationMode = "inline";

export type WorkOrderGenerationPanelState = {
  visible: boolean;
  mode: WorkOrderGenerationMode;
  loading: boolean;
  submitting: boolean;
  query: ProductionWorkOrderCandidateQuery;
  candidates: WorkOrderCandidateRow[];
  selectedPartIds: number[];
  error: string | null;
  result: ProductionWorkOrderGenerateResult | null;
  anchorMessageId: string | null;
};

export type GeneratedWorkOrderCardState = {
  visible: boolean;
  result: ProductionWorkOrderGenerateResult | null;
  query: ProductionWorkOrderCandidateQuery;
  anchorMessageId: string | null;
};

export const EMPTY_WORK_ORDER_GENERATION_PANEL: WorkOrderGenerationPanelState = {
  visible: false,
  mode: "inline",
  loading: false,
  submitting: false,
  query: {},
  candidates: [],
  selectedPartIds: [],
  error: null,
  result: null,
  anchorMessageId: null,
};

export const EMPTY_GENERATED_WORK_ORDER_CARD: GeneratedWorkOrderCardState = {
  visible: false,
  result: null,
  query: {},
  anchorMessageId: null,
};

function getString(value: unknown): string | null {
  if (typeof value === "string") {
    return value.trim() || null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function suggestedQuestionAction(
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

export function normalizeProductionWorkOrderCandidate(
  source: ProductionWorkOrderCandidate,
): WorkOrderCandidateRow | null {
  const partId = getNumberLike(source.partId ?? source.part_id);
  if (!partId) {
    return null;
  }
  return {
    partId,
    projectNo: getString(source.projectNo ?? source.project_no) ?? "",
    moldId: getNumberLike(source.moldId ?? source.mold_id),
    moldNo: getString(source.moldNo ?? source.mold_no) ?? "",
    partNo: getString(source.partNo ?? source.part_no) ?? "",
    partName: getString(source.partName ?? source.part_name) ?? "",
    partQuantity: getNumberLike(source.partQuantity ?? source.part_quantity) ?? 0,
    remainingQuantity: getNumberLike(source.remainingQuantity ?? source.remaining_quantity) ?? 0,
    processName: getString(source.processName ?? source.process_name) ?? "",
    operationCount: getNumberLike(source.operationCount ?? source.operation_count) ?? 0,
    bomVersion: getString(source.bomVersion ?? source.bom_version) ?? "",
    bomCount: getNumberLike(source.bomCount ?? source.bom_count) ?? 0,
    shortageItemCount: getNumberLike(source.shortageItemCount ?? source.shortage_item_count) ?? 0,
    ncProgramStatus: getString(source.ncProgramStatus ?? source.nc_program_status) ?? "",
    ncProgramStatusLabel: getString(source.ncProgramStatusLabel ?? source.nc_program_status_label) ?? "",
    selectable: Boolean(source.selectable),
    blockReason:
      getString(source.blockReason ?? source.block_reason) ??
      getString(source.simulatedBlockReason ?? source.simulated_block_reason) ??
      "",
    simulatedPlanQuantity: getNumberLike(source.simulatedPlanQuantity ?? source.simulated_plan_quantity) ?? 0,
  };
}

export function workOrderGenerationIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  if (/(待排产|已排产|预排产|正式排产|排产计划|排程|机台|设备|工序|工时|甘特|产能)/.test(text)) {
    return false;
  }
  return (
    /(可下达|可下|能下|候选).{0,12}(生产)?工单|工单.{0,12}(可下达|可下|能下|候选)/.test(text) ||
    /(生成|创建|新增|开|发|下达).{0,12}(生产)?工单|工单.{0,12}(生成|下达|创建|批量|全选)/.test(text)
  );
}

export function workOrderGenerationIntentMode(content: string): "preview" | "direct" | null {
  if (!workOrderGenerationIntent(content)) {
    return null;
  }
  const text = content.trim();
  if (
    /(直接|自动|全部|全量|立刻|马上|帮我|给我).{0,8}(下|生成|创建|下达).{0,8}(生产)?工单|工单.{0,8}(直接|自动|全部|全量|马上|立刻).{0,8}(下达|生成|创建)/.test(
      text,
    )
  ) {
    return "direct";
  }
  return "preview";
}

export function extractWorkOrderCandidateQuery(
  content: string,
  fallbackMoldNo?: string | null,
): ProductionWorkOrderCandidateQuery {
  const text = content.trim();
  const moldMatch = text.match(/[A-Za-z]\d{4,}[A-Za-z0-9]*(?:-[A-Za-z0-9]+)?/);
  const moldNo = moldMatch?.[0] ?? fallbackMoldNo ?? "";
  return moldNo ? { moldNo } : {};
}

export function workOrderGenerationStats(candidates: WorkOrderCandidateRow[]) {
  const selectable = candidates.filter((item) => item.selectable);
  const blocked = candidates.filter((item) => !item.selectable);
  const reasonSummary = blocked.reduce<Record<string, number>>((summary, item) => {
    const reason = item.blockReason || "未满足生成条件";
    summary[reason] = (summary[reason] ?? 0) + 1;
    return summary;
  }, {});
  return {
    total: candidates.length,
    selectableCount: selectable.length,
    blockedCount: blocked.length,
    reasonSummary,
  };
}

export function formatWorkOrderReasonSummary(summary: Record<string, number>) {
  const entries = Object.entries(summary);
  if (!entries.length) {
    return "当前结果均可生成";
  }
  return entries.map(([reason, count]) => `${reason}${count > 1 ? `${count}个` : ""}`).join("，");
}

export function generatedDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  if (!result) {
    return [];
  }
  return result.generatedDetails ?? result.generated_details ?? [];
}

export function skippedDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  if (!result) {
    return [];
  }
  return result.skippedDetails ?? result.skipped_details ?? [];
}

export function generatedWorkOrderDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  return generatedDetailsOf(result).filter((item) => item && typeof item === "object");
}

export function workOrderGenerateCount(result: ProductionWorkOrderGenerateResult | null, key: string, snakeKey: string) {
  if (!result) {
    return 0;
  }
  return getNumberLike(result[key] ?? result[snakeKey]) ?? 0;
}

function workOrderDetailText(item: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getString(item[key]);
    if (value) {
      return value;
    }
  }
  return "";
}

export function workOrderNumbersFromResult(result: ProductionWorkOrderGenerateResult | null) {
  return generatedWorkOrderDetailsOf(result)
    .map((item) =>
      workOrderDetailText(
        item,
        "orderNo",
        "order_no",
        "workOrderNo",
        "work_order_no",
        "workOrderCode",
        "work_order_code",
      ),
    )
    .filter(Boolean);
}

export function formatGeneratedWorkOrderNumbers(result: ProductionWorkOrderGenerateResult | null) {
  const orderNos = Array.from(new Set(workOrderNumbersFromResult(result)));
  if (!orderNos.length) {
    return "后端未返回工单编号";
  }
  if (orderNos.length === 1) {
    return `工单编号为 ${orderNos[0]}`;
  }
  return `工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}，共 ${orderNos.length} 张`;
}

export function workOrderPreplanSuggestionActions(
  query: ProductionWorkOrderCandidateQuery,
  result?: ProductionWorkOrderGenerateResult | null,
): UIAction[] {
  const orderNos = Array.from(new Set(workOrderNumbersFromResult(result ?? null)));
  const moldNo = getString(query.moldNo);
  if (orderNos.length === 1) {
    const prompt = `只对本次刚生成的工单 ${orderNos[0]} 做预排产`;
    return [suggestedQuestionAction("做预排产", prompt, "medium", "仅预排本次刚生成的工单")];
  }
  if (orderNos.length > 1) {
    const prompt = `只对本次刚生成的 ${orderNos.length} 张工单进行预排产，工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}`;
    return [suggestedQuestionAction("批量预排产", prompt, "medium", "仅预排本次刚生成的工单")];
  }
  if (moldNo) {
    return [suggestedQuestionAction("进入预排产", `给模具 ${moldNo} 的可下达工单做预排产`, "medium")];
  }
  return [suggestedQuestionAction("进入预排产", "只对本次刚生成的生产工单做预排产", "medium")];
}

export function workOrderBlockCategory(row: WorkOrderCandidateRow) {
  const text = `${row.blockReason} ${row.ncProgramStatus} ${row.ncProgramStatusLabel} ${row.bomVersion}`.toLowerCase();
  if (/nc|程序|加工程序|刀路|program/.test(text)) {
    return "缺程序";
  }
  if (/缺料|物料|齐套|bom|库存|shortage|material/.test(text)) {
    return "缺料";
  }
  return "其他原因";
}

export function blockedWorkOrderReasonMessage(candidates: WorkOrderCandidateRow[]) {
  if (!candidates.length) {
    return "没可下工单：没有查询到可分析的零件数据。";
  }
  const blockedRows = candidates.filter((item) => !item.selectable);
  const rows = blockedRows.length ? blockedRows : candidates;
  const categorySummary = rows.reduce<Record<string, number>>((summary, row) => {
    const category = workOrderBlockCategory(row);
    summary[category] = (summary[category] ?? 0) + 1;
    return summary;
  }, {});
  const detailSummary = rows.reduce<Record<string, number>>((summary, row) => {
    const reason = row.blockReason || row.ncProgramStatusLabel || "未满足生成条件";
    summary[reason] = (summary[reason] ?? 0) + 1;
    return summary;
  }, {});
  const categoryText = Object.entries(categorySummary)
    .map(([reason, count]) => `${reason} ${count} 个`)
    .join("，");
  const detailText = Object.entries(detailSummary)
    .slice(0, 5)
    .map(([reason, count]) => `${reason}${count > 1 ? ` ${count} 个` : ""}`)
    .join("；");
  return `没可下工单：${categoryText || "未满足生成条件"}。${detailText ? `具体原因：${detailText}。` : ""}`;
}

export function ProductionWorkOrderGenerationCard({
  state,
  onRefresh,
  onToggle,
  onToggleAll,
  onSubmit,
}: {
  state: WorkOrderGenerationPanelState;
  onRefresh: () => void;
  onToggle: (partId: number) => void;
  onToggleAll: () => void;
  onSubmit: () => void;
}) {
  const stats = workOrderGenerationStats(state.candidates);
  const selectedSet = new Set(state.selectedPartIds);
  const selectableIds = state.candidates.filter((item) => item.selectable).map((item) => item.partId);
  const allSelected = selectableIds.length > 0 && selectableIds.every((partId) => selectedSet.has(partId));
  const queryText = [state.query.moldNo, state.query.partNo, state.query.partName].filter(Boolean).join(" / ");
  return (
    <section className="work-order-generation-card">
      <div className="work-order-generation-card__header">
        <div>
          <span>生产工单生成</span>
          <strong>{queryText || "全部候选零件"}</strong>
        </div>
        <button disabled={state.loading || state.submitting} type="button" onClick={onRefresh}>
          {state.loading ? <Loader2 className="spin" size={14} /> : <RefreshCw size={14} />}
          <span>刷新</span>
        </button>
      </div>

      <div className="work-order-generation-card__stats">
        <div>
          <span>候选零件</span>
          <strong>{stats.total}</strong>
        </div>
        <div>
          <span>可生成</span>
          <strong>{stats.selectableCount}</strong>
        </div>
        <div>
          <span>不可生成</span>
          <strong data-danger={stats.blockedCount > 0}>{stats.blockedCount}</strong>
        </div>
        <div>
          <span>已勾选</span>
          <strong>{state.selectedPartIds.length}</strong>
        </div>
      </div>

      {state.error ? <div className="work-order-generation-card__alert">{state.error}</div> : null}
      {!state.error && stats.blockedCount > 0 ? (
        <div className="work-order-generation-card__note">{formatWorkOrderReasonSummary(stats.reasonSummary)}</div>
      ) : null}

      <div className="work-order-generation-card__toolbar">
        <button disabled={state.loading || state.submitting || selectableIds.length === 0} type="button" onClick={onToggleAll}>
          {allSelected ? "取消全选" : "全选可生成"}
        </button>
        <button
          className="work-order-generation-card__primary"
          disabled={state.loading || state.submitting || state.selectedPartIds.length === 0}
          type="button"
          onClick={onSubmit}
        >
          {state.submitting ? <Loader2 className="spin" size={14} /> : <Check size={14} />}
          <span>批量生成工单</span>
        </button>
      </div>

      <div className="work-order-generation-card__table" aria-busy={state.loading}>
        <div className="work-order-generation-card__row" data-header="true">
          <span></span>
          <span>模具 / 零件</span>
          <span>NC</span>
          <span>物料</span>
          <span>结果</span>
        </div>
        {state.loading ? (
          <div className="work-order-generation-card__empty">
            <Loader2 className="spin" size={16} />
            <span>正在读取候选零件</span>
          </div>
        ) : state.candidates.length > 0 ? (
          state.candidates.slice(0, 80).map((row) => (
            <div className="work-order-generation-card__row" data-disabled={!row.selectable} key={row.partId}>
              <label>
                <input
                  checked={selectedSet.has(row.partId)}
                  disabled={!row.selectable || state.submitting}
                  type="checkbox"
                  onChange={() => onToggle(row.partId)}
                />
              </label>
              <span title={`${row.moldNo} / ${row.partNo} ${row.partName}`}>
                <strong>{row.partNo || "-"}</strong>
                <small>
                  {row.moldNo || "-"} · {row.partName || "-"}
                </small>
              </span>
              <span>{row.ncProgramStatusLabel || (row.ncProgramStatus === "ready" ? "齐全" : "-")}</span>
              <span>
                {row.bomCount > 0 && row.shortageItemCount <= 0 ? "已齐套" : row.blockReason || row.bomVersion || "-"}
              </span>
              <span>
                {row.selectable ? `可生成${row.simulatedPlanQuantity || row.remainingQuantity || 1}件` : row.blockReason || "不可生成"}
              </span>
            </div>
          ))
        ) : (
          <div className="work-order-generation-card__empty">未查询到可分析的零件数据</div>
        )}
      </div>

      {state.candidates.length > 80 ? (
        <div className="work-order-generation-card__note">当前卡片显示前 80 条，批量生成仍按已勾选项提交。</div>
      ) : null}
    </section>
  );
}

export function GeneratedWorkOrdersCard({ state }: { state: GeneratedWorkOrderCardState }) {
  const result = state.result;
  const details = generatedWorkOrderDetailsOf(result);
  const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
  const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
  const queryText = [state.query.moldNo, state.query.partNo, state.query.partName].filter(Boolean).join(" / ");
  return (
    <section className="generated-work-orders-card">
      <div className="generated-work-orders-card__header">
        <div>
          <span>生产工单</span>
          <strong>{queryText || "本次下达结果"}</strong>
        </div>
        <span>
          {generatedCount} 张工单{skippedCount > 0 ? `，跳过 ${skippedCount} 个` : ""}
        </span>
      </div>
      <div className="generated-work-orders-card__list">
        {details.length ? (
          details.slice(0, 12).map((item, index) => {
            const orderNo = workOrderDetailText(
              item,
              "orderNo",
              "order_no",
              "workOrderNo",
              "work_order_no",
              "workOrderCode",
              "work_order_code",
            );
            const partNo = workOrderDetailText(item, "partNo", "part_no");
            const partName = workOrderDetailText(item, "partName", "part_name");
            const moldNo = workOrderDetailText(item, "moldNo", "mold_no") || state.query.moldNo || "";
            const quantity =
              getNumberLike(item.planQuantity ?? item.plan_quantity ?? item.quantity ?? item.qty) ??
              getNumberLike(item.generatedQuantity ?? item.generated_quantity);
            return (
              <article className="generated-work-orders-card__item" key={`${orderNo || "order"}:${index}`}>
                <strong>{orderNo || "新工单"}</strong>
                <div>
                  <span>{partNo || "-"}</span>
                  <span>{partName || "未返回零件名称"}</span>
                </div>
                <small>
                  {moldNo ? `模具 ${moldNo}` : "模具 -"}
                  {quantity ? ` · 数量 ${quantity}` : ""}
                </small>
              </article>
            );
          })
        ) : (
          <div className="generated-work-orders-card__empty">后端未返回可展示的工单明细。</div>
        )}
      </div>
      {details.length > 12 ? <div className="generated-work-orders-card__note">当前卡片显示前 12 张工单。</div> : null}
    </section>
  );
}

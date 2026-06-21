import type { MessageWidget } from "@/components/AiRichMessage";

export type EmbeddedPreplanModalKind = "operations" | "timeline" | "outsource";

export type EmbeddedPreplanModalState = {
  kind: EmbeddedPreplanModalKind;
  title: string;
  stats: NonNullable<MessageWidget["stats"]>;
  sections: NonNullable<MessageWidget["sections"]>;
};

export type EmbeddedPreplanOpenDecision =
  | { kind: "outsource_choice" }
  | { kind: "formal_schedule" }
  | { kind: "modal"; state: EmbeddedPreplanModalState };

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function embeddedPreplanModalKind(value: string): EmbeddedPreplanModalKind {
  return value === "timeline" || value === "outsource" ? value : "operations";
}

export function embeddedPreplanModalState(
  selectedValue: string,
  values: Record<string, unknown>,
): EmbeddedPreplanModalState {
  const selected = embeddedPreplanModalKind(selectedValue);
  const stats = getRecordArray(values.stats);
  const title = getString(values.title) ?? "预排产分析";
  const section =
    selected === "timeline"
      ? getRecord(values.timelineSection)
      : selected === "outsource"
        ? getRecord(values.outsourceSection)
        : getRecord(values.operationSection);
  const supplierSection = selected === "outsource" ? getRecord(values.supplierSection) : null;
  const fallbackTitle =
    selected === "timeline" ? "预排时间线" : selected === "outsource" ? "委外判断" : "工序明细";

  return {
    kind: selected,
    title: `${title} - ${fallbackTitle}`,
    stats: stats as NonNullable<MessageWidget["stats"]>,
    sections: section
      ? [
          section as NonNullable<MessageWidget["sections"]>[number],
          ...(supplierSection ? [supplierSection as NonNullable<MessageWidget["sections"]>[number]] : []),
        ]
      : [
          {
            title: fallbackTitle,
            rows: [],
            emptyText: selected === "outsource" ? "本次预排没有委外工序或额外委外建议" : "暂无预排明细",
          },
        ],
  };
}

export function embeddedPreplanOpenDecision(
  submissionValue: unknown,
  values: Record<string, unknown>,
): EmbeddedPreplanOpenDecision {
  const selectedValue = String(submissionValue ?? "operations");
  if (selectedValue === "outsourceChoice") {
    return { kind: "outsource_choice" };
  }
  if (selectedValue === "formalSchedule") {
    return { kind: "formal_schedule" };
  }
  return { kind: "modal", state: embeddedPreplanModalState(selectedValue, values) };
}

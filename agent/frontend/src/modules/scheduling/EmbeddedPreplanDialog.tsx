"use client";

import type { EmbeddedPreplanModalState } from "@/modules/scheduling/embeddedPreplanModalModel";

export function EmbeddedPreplanDialog({
  state,
  onClose,
}: {
  state: EmbeddedPreplanModalState | null;
  onClose: () => void;
}) {
  if (!state) {
    return null;
  }
  return (
    <div className="embedded-preplan-dialog-backdrop" role="presentation" onClick={onClose}>
      <section
        aria-modal="true"
        className="embedded-preplan-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="embedded-preplan-dialog-header">
          <div>
            <span>预排产分析</span>
            <h2>{state.title}</h2>
          </div>
          <button aria-label="关闭" type="button" onClick={onClose}>
            ×
          </button>
        </header>
        {state.stats.length > 0 ? (
          <div className="embedded-preplan-dialog-stats">
            {state.stats.map((stat, index) => (
              <div key={`${stat.label ?? index}`}>
                <span>{stat.label ?? ""}</span>
                <strong>{stat.value ?? "-"}</strong>
              </div>
            ))}
          </div>
        ) : null}
        <div className="embedded-preplan-dialog-body">
          {state.sections.map((section, sectionIndex) => {
            const columns = section.columns ?? [];
            const rows = section.rows ?? [];
            return (
              <section className="embedded-preplan-section" key={`${section.title ?? sectionIndex}`}>
                <div className="embedded-preplan-section-heading">
                  <strong>{section.title ?? "明细"}</strong>
                  <span>
                    共 {section.total ?? rows.length} {section.unit ?? "条"}
                    {section.truncated ? "，已截取展示" : ""}
                  </span>
                </div>
                {rows.length > 0 && columns.length > 0 ? (
                  <div className="embedded-preplan-table-wrap">
                    <table className="embedded-preplan-table">
                      <thead>
                        <tr>
                          {columns.map((column, columnIndex) => (
                            <th key={column.key ?? column.prop ?? columnIndex}>
                              {column.label ?? column.key ?? column.prop ?? "-"}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            {columns.map((column, columnIndex) => {
                              const key = column.key ?? column.prop ?? "";
                              return <td key={`${key}-${columnIndex}`}>{String(row[key] ?? "-")}</td>;
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="embedded-preplan-empty">{section.emptyText ?? "暂无明细"}</div>
                )}
              </section>
            );
          })}
        </div>
      </section>
    </div>
  );
}

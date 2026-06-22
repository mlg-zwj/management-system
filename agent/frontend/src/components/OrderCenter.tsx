"use client";

import { Search, X } from "lucide-react";
import { type FormEvent, useCallback, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";

import { readRoleResidentKeyFromSearchParams } from "@/lib/roleResidentNavigation";
import { isProcurementTraceRole } from "@/modules/procurement/trace/access";
import { ProcurementTraceCard } from "@/modules/procurement/trace/ProcurementTraceCard";

export function OrderCenter() {
  const searchParams = useSearchParams();
  const [queryDraft, setQueryDraft] = useState("");
  const [query, setQuery] = useState("");
  const routeRoleKey = useMemo(
    () => readRoleResidentKeyFromSearchParams(searchParams),
    [searchParams],
  );
  const traceRoleKey = routeRoleKey || "purchase_user";
  const showProcurementTrace = isProcurementTraceRole(traceRoleKey);

  const submitQuery = useCallback(
    (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      setQuery(queryDraft.trim());
    },
    [queryDraft],
  );

  const clearQuery = useCallback(() => {
    setQueryDraft("");
    setQuery("");
  }, []);

  return (
    <main className="order-center">
      <section className="order-center-query-panel" aria-label="订单流程查询">
        <form className="order-center-search" role="search" onSubmit={submitQuery}>
          <Search size={18} />
          <input
            aria-label="查询订单流程"
            placeholder="查询设计单、模号、采购申请、订单、零件、供应商"
            value={queryDraft}
            onChange={(event) => setQueryDraft(event.target.value)}
          />
          {query || queryDraft ? (
            <button
              aria-label="清除订单查询"
              className="order-center-search-clear"
              title="清除查询"
              type="button"
              onClick={clearQuery}
            >
              <X size={16} />
            </button>
          ) : null}
          <button className="order-center-query-button" type="submit">
            查询
          </button>
        </form>
      </section>

      <div className="order-center-layout">
        {showProcurementTrace ? (
          <section className="order-center-trace" aria-label="订单流程追踪">
            <ProcurementTraceCard
              enabled
              query={query}
              roleKey={traceRoleKey}
              showSearch={false}
            />
          </section>
        ) : (
          <section className="order-center-trace-unavailable" aria-label="订单流程追踪">
            <strong>当前角色暂未接入流程追踪</strong>
            <span>可通过待办事项处理任务，或新建对话查询具体业务单据。</span>
          </section>
        )}
      </div>
    </main>
  );
}

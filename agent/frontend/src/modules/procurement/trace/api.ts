import { requestJson } from "@/lib/apiTransport";
import type {
  ProcurementTrace,
  ProcurementTraceListOptions,
  ProcurementTraceReadReceipt,
  ProcurementTraceSummary,
} from "@/lib/api";

function traceQuery(options: ProcurementTraceListOptions = {}): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(options)) {
    if (value === undefined || value === null || value === "") {
      continue;
    }
    params.set(key, String(value));
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

export async function listProcurementTraces(
  options: ProcurementTraceListOptions = {},
): Promise<ProcurementTrace[]> {
  return requestJson<ProcurementTrace[]>(`/api/procurement/traces${traceQuery(options)}`, {
    method: "GET",
  });
}

export async function getProcurementTraceSummary(
  options: Pick<ProcurementTraceListOptions, "role_key"> = {},
): Promise<ProcurementTraceSummary> {
  return requestJson<ProcurementTraceSummary>(
    `/api/procurement/traces/summary${traceQuery(options)}`,
    { method: "GET" },
  );
}

export async function markProcurementTracesRead(
  options: Pick<ProcurementTraceListOptions, "role_key"> = {},
): Promise<ProcurementTraceReadReceipt> {
  return requestJson<ProcurementTraceReadReceipt>(
    `/api/procurement/traces/read${traceQuery(options)}`,
    { method: "POST" },
  );
}

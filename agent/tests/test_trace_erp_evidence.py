from __future__ import annotations

import asyncio
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import trace_erp_evidence
from backend.app.modules.procurement.adapters.trace_erp_evidence import (
    TraceErpEvidenceChecker,
    TraceErpIdentity,
)


def test_trace_erp_evidence_checker_filters_design_without_request_link(
    monkeypatch: Any,
) -> None:
    calls: dict[str, Any] = {"args": []}

    class FakeConnection:
        async def fetchrow(self, sql: str, *args: Any) -> dict[str, Any]:
            calls["sql"] = sql
            calls["args"].append(args)
            request_no, _order_no, _design_id = args
            return {
                "has_erp_evidence": request_no == "PR20260623090309",
                "design_order_valid": request_no == "PR20260623090309",
                "evidence_sources": ["purchase_request"] if request_no.startswith("PR20") else [],
            }

        async def close(self) -> None:
            calls["closed"] = True

    async def fake_connect(**kwargs: Any) -> FakeConnection:
        calls["connect"] = kwargs
        return FakeConnection()

    monkeypatch.setattr(trace_erp_evidence.asyncpg, "connect", fake_connect)

    result = asyncio.run(
        TraceErpEvidenceChecker(
            Settings(
                DB_HOST="erp-db",
                DB_PORT=15432,
                DB_USERNAME="postgres",
                DB_PASSWORD="123",
                DB_DATABASE="erp",
            )
        ).check_identities(
            [
                TraceErpIdentity(
                    trace_key="real",
                    request_no="PR20260623090309",
                    order_no="PO20260623001",
                    design_order_id="458",
                ),
                TraceErpIdentity(
                    trace_key="orphan",
                    request_no="PR-3",
                    order_no=None,
                    design_order_id="201",
                ),
            ]
        )
    )

    assert result["real"].has_erp_evidence is True
    assert result["real"].design_order_id == "458"
    assert result["real"].evidence_sources == ("purchase_request",)
    assert result["orphan"].has_erp_evidence is False
    assert result["orphan"].design_order_id is None
    assert calls["connect"]["host"] == "erp-db"
    assert calls["args"] == [
        ("PR20260623090309", "PO20260623001", "458"),
        ("PR-3", "", "201"),
    ]
    assert calls["closed"] is True

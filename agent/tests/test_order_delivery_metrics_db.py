from __future__ import annotations

import asyncio
from typing import Any

from backend.app.config.settings import Settings
from backend.app.modules.procurement.adapters import order_delivery_metrics_db


def test_fetch_delivery_metric_details_from_database_maps_rows(monkeypatch: Any) -> None:
    calls: dict[str, Any] = {}

    class FakeConnection:
        async def fetch(self, sql: str, *args: Any) -> list[dict[str, Any]]:
            calls["sql"] = sql
            calls["args"] = args
            return [
                {
                    "material_key": "a02-m250238-p4|m250238-p4",
                    "delivered": "4",
                    "arrived": "3",
                    "received": "2",
                }
            ]

        async def close(self) -> None:
            calls["closed"] = True

    async def fake_connect(**kwargs: Any) -> FakeConnection:
        calls["connect"] = kwargs
        return FakeConnection()

    monkeypatch.setattr(order_delivery_metrics_db.asyncpg, "connect", fake_connect)

    result = asyncio.run(
        order_delivery_metrics_db.fetch_erp_supplier_delivery_metric_details_from_database(
            {
                "orderNo": "PO-1",
                "payload": {
                    "details": [{"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4"}],
                    "erpPayload": {"orderId": "501"},
                },
                "assignments": [{"partnerId": 920212}],
            },
            [{"materialNo": "A02-M250238-P4", "moldNo": "M250238-P4"}],
            Settings(DB_HOST="erp-db"),
        )
    )

    assert result == [
        {
            "materialKey": "a02-m250238-p4|m250238-p4",
            "deliveryQty": 4.0,
            "arrivalConfirmedQty": 3.0,
            "receivedQty": 2.0,
        }
    ]
    assert calls["connect"]["host"] == "erp-db"
    assert calls["args"] == (
        [920212],
        ["M250238-P4"],
        ["a02-m250238-p4|m250238-p4"],
        "PO-1",
        501,
    )
    assert calls["closed"] is True

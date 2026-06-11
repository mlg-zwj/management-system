from __future__ import annotations

import json
import unittest
from datetime import datetime
from types import SimpleNamespace

from module_ai.service.procurement_handoff_service import ProcurementHandoffService


class _Dept:
    def model_dump(self, **_: object) -> dict[str, object]:
        return {
            "deptId": 12,
            "deptName": "设计部",
            "createTime": datetime(2026, 6, 11, 9, 30, 0),
            "extra": {"updateTime": datetime(2026, 6, 11, 10, 0, 0)},
        }


class ProcurementHandoffServiceTestCase(unittest.TestCase):
    def test_issue_ticket_serializes_datetime_in_nested_context(self) -> None:
        current_user = SimpleNamespace(
            roles=["admin"],
            permissions=["*:*:*"],
            user=SimpleNamespace(
                admin=True,
                user_id=1,
                user_name="admin",
                nick_name="管理员",
                partner_id=None,
                partner_name=None,
                dept=_Dept(),
            ),
        )

        result = ProcurementHandoffService.issue_ticket(current_user)

        self.assertTrue(result["handoff"].startswith("ag1."))
        json.dumps(result["context"], ensure_ascii=False)
        self.assertEqual(result["context"]["dept"]["createTime"], "2026-06-11T09:30:00")
        self.assertEqual(result["context"]["dept"]["extra"]["updateTime"], "2026-06-11T10:00:00")


if __name__ == "__main__":
    unittest.main()

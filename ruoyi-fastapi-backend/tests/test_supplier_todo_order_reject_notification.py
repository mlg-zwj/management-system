import sys
import types
from pathlib import Path

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_entrust.entity.vo.supplier_todo_vo import SupplierTodoCompleteModel
from module_entrust.service.todo_service import (
    _build_next_step_actions,
    _is_order_reject_response,
    _order_reject_reason,
)


def test_supplier_todo_complete_preserves_top_level_accept_decision():
    model = SupplierTodoCompleteModel.model_validate(
        {
            "accepted": False,
            "reason": "产能不足",
        }
    )

    assert model.normalized_response_data() == {
        "accepted": False,
        "reason": "产能不足",
    }


def test_order_reject_response_uses_reject_actions_without_material_ship():
    response = {"accepted": False, "reason": "产能不足"}

    assert _is_order_reject_response(response) is True
    assert _order_reject_reason(response) == "产能不足"

    actions = _build_next_step_actions(
        "order_reject",
        "E26-0001",
        order_no="EO-1781488477-0150",
        order_id=150,
    )

    action_ids = [item["id"] for item in actions]
    assert "reaward-E26-0001" in action_ids
    assert not any(action_id.startswith("ship-material-") for action_id in action_ids)

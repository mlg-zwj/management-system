import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from module_ai.entity.vo.outsource_action_vo import OutsourceAiActionRequestModel


def test_outsource_action_model_accepts_service_supported_actions():
    actions = [
        "submit_decision",
        "batch_inquiry",
        "award_order",
        "material_ship",
        "product_receipt",
        "followup_remind",
        "report_exception",
        "scan_followups",
        "ack_followup",
        "send_followup",
    ]

    for action in actions:
        model = OutsourceAiActionRequestModel.model_validate(
            {
                "action": action,
                "question": "E26-0001 定标",
                "projectNo": "E26-0001",
                "orderNo": "EO-1781487519-0148",
                "supplierName": "青岛铭锐迪精密机械有限公司",
                "confirm": True,
            }
        )

        assert model.action == action
        assert model.project_no == "E26-0001"
        assert model.order_no == "EO-1781487519-0148"
        assert model.supplier_name == "青岛铭锐迪精密机械有限公司"

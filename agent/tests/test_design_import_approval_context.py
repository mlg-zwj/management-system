from __future__ import annotations

from backend.app.modules.procurement.adapters import approval_context_cards
from backend.app.modules.procurement.adapters import approval_presentation_widgets
from backend.app.modules.procurement.adapters import design_import_payloads
from backend.app.modules.procurement.adapters import design_import_presentation
from backend.app.routers.procurement import DesignImportConfirmBody


def test_design_import_confirm_payload_passes_design_type_and_approver_overrides() -> None:
    payload = design_import_payloads.design_import_confirm_payload(
        {
            "parseSessionId": "parse-1",
            "sheetType": "hardware",
            "fileName": "M250238-P4.csv",
            "parseResult": {"moldCode": "M250238-P4"},
            "previewRows": [{"materialName": "内导柱", "quantity": 8}],
            "idempotencyKey": "idem-1",
        },
        {
            "designOrderType": "repair_other",
            "approverOverrides": [
                {"nodeCode": "DESIGN_MANAGER_APPROVAL", "approverIds": [36]},
                "invalid",
            ],
        },
    )

    assert payload["designOrderType"] == "repair_other"
    assert payload["approverOverrides"] == [
        {"nodeCode": "DESIGN_MANAGER_APPROVAL", "roleIds": [], "userIds": [36]}
    ]


def test_design_import_copy_uses_design_approval_language() -> None:
    state = {
        "fileName": "M250238-P4.csv",
        "canImport": True,
        "requestNo": "PR202606220001",
        "importResult": {"processName": "设计新模审批"},
        "idempotencyKey": "idem-1",
    }

    assert design_import_presentation.design_import_message(state) == (
        "设计文件 M250238-P4.csv 已解析完成（新模，默认交期 -），可提交设计审批。"
    )
    assert design_import_presentation.design_import_imported_message(state) == (
        "设计上传申请已发起，等待审批：PR202606220001（设计新模审批）。"
    )
    interaction = design_import_presentation.design_import_interaction(state)
    assert interaction["title"] == "提交设计审批"
    assert interaction["submitLabel"] == "提交设计审批"
    assert "采购申请" not in interaction["message"]


def test_design_import_interaction_carries_launch_config_for_approval_drawer() -> None:
    state = {
        "fileName": "M250238-P4.csv",
        "canImport": True,
        "idempotencyKey": "idem-1",
        "launchConfig": {
            "nodes": [
                {
                    "nodeCode": "DESIGN_MANAGER_APPROVAL",
                    "nodeName": "设计主管审批",
                    "nodeType": "approval",
                    "selectionMode": "role_user_select",
                    "candidateUsers": [
                        {"userId": 36, "nickName": "设计主管", "roleName": "设计主管"},
                    ],
                },
                {
                    "nodeCode": "PURCHASE_MANAGER_APPROVAL",
                    "nodeName": "采购主管审批",
                    "nodeType": "approval",
                    "selectionMode": "role_auto",
                    "candidateUsers": [
                        {"userId": 32, "nickName": "采购主管", "roleName": "采购主管"},
                    ],
                },
            ]
        },
    }

    interaction = design_import_presentation.design_import_interaction(state)
    schema, values = design_import_presentation.design_import_approver_schema(state)

    assert interaction["message"] == "请确认新模、修模或改模，再按对应审批流程添加审批人员。"
    assert interaction["schema"] == []
    assert interaction["values"]["designOrderType"] == "new_model"
    assert interaction["values"]["launchConfig"] == state["launchConfig"]
    assert interaction["values"]["launchConfigs"] == {}
    assert schema == [
        {
            "name": "approverUser:DESIGN_MANAGER_APPROVAL",
            "label": "设计主管审批人",
            "type": "select",
            "required": True,
            "options": [
                {"label": "请选择审批人", "value": ""},
                {"label": "设计主管", "value": "36", "description": "设计主管"},
            ],
        }
    ]
    assert values["approverUser:DESIGN_MANAGER_APPROVAL"] == "36"


def test_design_import_confirm_payload_converts_selected_approver_fields() -> None:
    payload = design_import_payloads.design_import_confirm_payload(
        {
            "parseSessionId": "parse-1",
            "sheetType": "hardware",
            "fileName": "M250238-P4.csv",
            "parseResult": {"moldCode": "M250238-P4"},
            "previewRows": [{"materialName": "内导柱", "quantity": 8}],
            "idempotencyKey": "idem-1",
        },
        {
            "approverUser:DESIGN_MANAGER_APPROVAL": "36",
            "approverUser:PURCHASE_MANAGER_APPROVAL": "32",
        },
    )

    assert payload["approverOverrides"] == [
        {"nodeCode": "DESIGN_MANAGER_APPROVAL", "roleIds": [], "userIds": [36]},
        {"nodeCode": "PURCHASE_MANAGER_APPROVAL", "roleIds": [], "userIds": [32]},
    ]


def test_design_import_confirm_body_keeps_dynamic_approver_fields() -> None:
    body = DesignImportConfirmBody(
        accepted=True,
        **{"approverUser:DESIGN_MANAGER_APPROVAL": "36"},
    )

    assert body.model_extra == {"approverUser:DESIGN_MANAGER_APPROVAL": "36"}


def test_design_import_imported_message_mentions_selected_approvers() -> None:
    message = design_import_presentation.design_import_imported_message(
        {
            "requestNo": "PR202606220001",
            "processName": "设计新模审批",
            "launchConfig": {
                "nodes": [
                    {
                        "nodeCode": "DESIGN_MANAGER_APPROVAL",
                        "nodeName": "设计主管审批",
                        "candidateUsers": [{"userId": 36, "nickName": "设计主管"}],
                    }
                ]
            },
            "confirmPayload": {
                "approverOverrides": [
                    {"nodeCode": "DESIGN_MANAGER_APPROVAL", "userIds": [36]},
                ]
            },
        }
    )

    assert message == (
        "设计上传申请已发起：PR202606220001（设计新模审批），等待审批。已指定审批人：设计主管：设计主管。"
    )


def test_design_import_approval_context_cards_include_expected_card_types() -> None:
    cards = approval_context_cards.design_import_approval_context_cards(
        {
            "previewRows": [
                {
                    "materialName": "内导柱",
                    "specification": "SGPH 25-140",
                    "quantity": 8,
                    "inventoryStatus": "库存不足",
                },
                {
                    "materialName": "耐磨块",
                    "quantity": 4,
                    "remark": "可用闲置料替代",
                },
            ],
            "warnings": ["Row 3 has no brand"],
        }
    )

    by_key = {card["key"]: card for card in cards}
    assert set(by_key) == {
        "material_match",
        "idle_material_match",
        "inventory_impact",
        "risk_notice",
    }
    assert by_key["material_match"]["metrics"][0] == {"label": "明细", "value": 2}
    assert by_key["idle_material_match"]["metrics"][0]["value"] == 1
    assert by_key["inventory_impact"]["status"] == "warning"
    assert by_key["risk_notice"]["rows"] == [{"message": "Row 3 has no brand"}]


def test_approval_detail_widget_exposes_context_cards_for_drawer() -> None:
    widget = approval_presentation_widgets.approval_detail_widget(
        "design_manager_approval",
        {
            "request": {"requestNo": "PR202606220001"},
            "details": [{"materialName": "氮气弹簧", "quantity": 4}],
        },
    )

    assert "businessCards" not in widget
    assert {card["key"] for card in widget["approvalContextCards"]} >= {
        "material_match",
        "idle_material_match",
        "inventory_impact",
        "risk_notice",
    }
    assert widget["sections"][0]["title"] == "物料明细"

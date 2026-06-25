from __future__ import annotations

from backend.app.modules.procurement.adapters.conversation_workflow import (
    local_purchase_order_message,
    normalize_supplier_response_for_resume,
    procurement_receive_site_options,
    supplier_inquiry_payload,
    supplier_category_from_content,
    supplier_range_from_content,
    supplier_reply_message,
)


def test_supplier_inquiry_payload_uses_acceptance_mode_when_price_exists() -> None:
    payload = supplier_inquiry_payload(
        inquiry_id="inq-1",
        payload={
            "requestId": 10,
            "requestNo": "PR-10",
            "groupId": 2,
            "groupName": "青岛组",
            "requiresPrice": False,
            "suggestedPrice": 12.5,
            "currentSupplier": {
                "supplierId": 9001,
                "supplierName": "青岛供应商",
                "expectedDate": "2026-06-30",
            },
            "groupDetails": [{"itemName": "模板"}, "bad"],
        },
    )

    assert payload["replyApi"] == "/api/procurement/supplier-inquiries/inq-1/reply"
    assert payload["requiresPrice"] is False
    assert payload["inquiryMode"] == "acceptance_only"
    assert payload["finalConfirmedPrice"] == 12.5
    assert payload["deliveryDate"] == "2026-06-30"
    assert payload["details"] == [{"itemName": "模板"}]
    assert "已包含价格" in payload["question"]


def test_normalize_supplier_response_inherits_prompt_price_and_delivery() -> None:
    response = normalize_supplier_response_for_resume(
        workflow={
            "supplierInquiry": {
                "requiresPrice": False,
                "finalConfirmedPrice": 88,
                "deliveryDate": "2026-07-01",
            }
        },
        response={
            "accepted": True,
            "supplierName": "测试供应商",
            "deliveryDays": 3,
        },
    )

    assert response["finalConfirmedPrice"] == 88
    assert response["deliveryDate"] == "2026-07-01"
    assert "deliveryDays" not in response


def test_normalize_supplier_quote_response_keeps_supplier_delivery() -> None:
    response = normalize_supplier_response_for_resume(
        workflow={
            "supplierInquiry": {
                "requiresPrice": True,
                "deliveryDate": "2026-07-01",
            }
        },
        response={
            "accepted": True,
            "supplierName": "测试供应商",
            "finalConfirmedPrice": 88,
            "deliveryDate": "2026-07-05",
        },
    )

    assert response["deliveryDate"] == "2026-07-05"


def test_procurement_receive_site_options_normalizes_and_falls_back() -> None:
    options = procurement_receive_site_options(
        '[{"receiveSiteId": 8, "receiveSiteName": "即墨", "addressSnapshot": "即墨厂区"}]'
    )

    assert options == [
        {
            "receiveSiteId": 8,
            "receiveSiteName": "即墨",
            "receiveAddressSnapshot": "即墨厂区",
        }
    ]
    assert procurement_receive_site_options("bad-json")[0]["receiveSiteName"] == "青岛"


def test_procurement_conversation_messages_are_business_facing() -> None:
    message = local_purchase_order_message(
        {
            "order": {"orderNo": "PO-1", "payload": {"hasPrice": True}},
            "assignments": [{"supplierName": "A"}, {"supplierName": "B"}],
        }
    )

    assert "PO-1" in message
    assert "2 家供应商" in message
    assert "接单确认" in message
    assert supplier_reply_message({"accepted": False, "supplierName": "A"}) == (
        "A 拒绝接单，系统将询问下一家供应商。"
    )


def test_supplier_range_from_content_supports_ranges_and_counts() -> None:
    assert supplier_range_from_content("发给供应商第3到1") == (1, 3)
    assert supplier_range_from_content("first 4 suppliers") == (1, 4)
    assert supplier_range_from_content("正常发布采购单") == (None, None)


def test_supplier_category_from_content_requires_single_category() -> None:
    assert supplier_category_from_content("只发钢材供应商") == "钢料"
    assert supplier_category_from_content("五金供应商") == "五金"
    assert supplier_category_from_content("钢料和五金都看一下") is None

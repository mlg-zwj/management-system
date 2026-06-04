from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_processor_semi_finished_full_return_transfers_to_virtual_inventory():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert '_try_transfer_processor_returned_semi_finished_to_virtual' in source
    assert '_processor_outsource_expected_quantity' in source
    assert 'processor_return:{outsource_order_id}:semi_finished_to_virtual:{inventory.id}' in source
    assert "'business_type': 'semi_finished_to_production'" in source
    assert 'INSERT INTO virtual_inventory' in source
    assert "'mold-scheduling'" in source
    assert 'representative_inventory = inventories[0][0]' in source
    assert 'quantity=total_quantity' in source


def test_processor_semi_finished_transfer_callbacks_scheduling_after_commit():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert '_send_processor_callback_tasks' in source
    assert "await db.commit()\n        await cls._send_processor_callback_tasks" in source
    assert "'path': '/scheduling/api/outsource/return-unlocked/'" in source
    assert "'inventoryType': 'virtual'" in source
    assert "'outsourceOrderNo'" in source
    assert "'quantity': float(total_quantity)" in source
    assert "'availableQuantity': float(total_quantity)" in source
    assert "'transferFlowNos': flow_nos" in source
    assert "PartInventoryService._send_flow_callback" in source


def test_processor_finished_inbound_can_callback_scheduling_by_outsource_order_no():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert "'path': '/scheduling/api/outsource/finished-inbound/'" in source
    assert '_processor_outsource_callback_identity' in source
    assert "'outsourceOrderId': int(outsource_order_id)" in source

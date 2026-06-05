from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_processor_semi_finished_inbound_notifies_scheduling_planners():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert '_notify_processor_semi_finished_waiting_schedule' in source
    assert '半成品已入库，等待排产' in source
    assert "module_name='排产管理'" in source
    assert "operation_type_label='半成品入库'" in source
    assert "operation_status_label='等待排产'" in source
    assert "business_type='semi_finished_inbound_waiting_schedule'" in source
    assert "route_path='/scheduling/planning/order'" in source
    assert "recipient_user_ids=recipient_ids" in source

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_production_finished_inbound_endpoint_is_wired():
    controller = (ROOT / 'module_admin/controller/part_inventory_controller.py').read_text(encoding='utf-8')
    service = (ROOT / 'module_admin/service/part_inventory_service.py').read_text(encoding='utf-8')
    vo = (ROOT / 'module_admin/entity/vo/part_inventory_vo.py').read_text(encoding='utf-8')

    assert "'/production/finished-inbound'" in controller
    assert 'ProductionFinishedInboundModel' in vo
    assert 'production_finished_inbound_services' in service
    assert "'business_type': 'finished_inbound'" in service
    assert "source_type='production'" in service

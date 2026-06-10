from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_processor_finished_inbound_branches_to_part_inventory():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert "processor_inbound_target == 'finished'" in source
    assert '_sync_processor_finished_part_inventory' in source
    assert "processor_inbound_target == 'semi_finished'" in source
    assert '_sync_processor_semi_finished_part_inventory' in source
    assert 'is_processor_part_inventory_detail' in source
    assert 'detail.material_id = None' in source
    assert "_sync_material_batch_and_stock(db, inbound_model, detail_list)" in source
    assert '加工商半成品入库确认暂未实现' not in source


def test_processor_target_only_applies_to_other_inbound():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert 'if int(material_inbound.inbound_type or 0) != 3:' in source
    assert 'material_inbound.processor_inbound_target = None' in source


def test_processor_operation_inbound_creates_semi_finished_inventory_flow():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert "inventory_type='semi_finished'" in source
    assert "'business_type': 'outsource_inbound'" in source
    assert '_normalize_last_operation_flag' in source
    assert '_processor_detail_expected_target' in source
    assert "'finished' if is_last_operation else 'semi_finished'" in source
    assert "工序委外必须标识是否最后一道工序" in source
    assert "最后一道工序或零件委外回厂必须选择成品入库" in source
    assert "非最后一道工序委外回厂必须选择半成品入库" in source

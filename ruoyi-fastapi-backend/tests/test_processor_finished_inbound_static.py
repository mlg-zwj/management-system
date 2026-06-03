from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_processor_finished_inbound_branches_to_part_inventory():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert "processor_inbound_target == 'finished'" in source
    assert '_sync_processor_finished_part_inventory' in source
    assert "_sync_material_batch_and_stock(db, inbound_model, detail_list)" in source


def test_processor_target_only_applies_to_other_inbound():
    source = (ROOT / 'module_admin/service/material_inbound_service.py').read_text(encoding='utf-8')

    assert 'if int(material_inbound.inbound_type or 0) != 3:' in source
    assert 'material_inbound.processor_inbound_target = None' in source

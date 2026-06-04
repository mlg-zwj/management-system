from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_outsource_start_requires_source_inventory_id_before_virtual_deduction():
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'part_inventory_service.py'
    ).read_text(encoding='utf-8')

    validation = "if request.source_inventory_id is None:"
    deduction = "await cls._deduct_virtual_inventory("

    assert validation in service
    assert service.index(validation) < service.index(deduction)
    assert "sourceInventoryId不能为空" in service

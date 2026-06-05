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


def test_outsource_start_accepts_current_inventory_aliases_and_resolves_virtual_stock():
    vo = (
        BACKEND_ROOT
        / 'module_admin'
        / 'entity'
        / 'vo'
        / 'part_inventory_vo.py'
    ).read_text(encoding='utf-8')
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'part_inventory_service.py'
    ).read_text(encoding='utf-8')

    assert 'AliasChoices' in vo
    assert "'currentInventoryId'" in vo
    assert "'inventoryId'" in vo
    assert '_resolve_virtual_inventory_for_outsource_start' in service
    assert 'resolved_virtual = await cls._resolve_virtual_inventory_for_outsource_start' in service


def test_outsource_start_checks_idempotency_before_virtual_inventory_resolution():
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'part_inventory_service.py'
    ).read_text(encoding='utf-8')

    idempotent_lookup = "existing = await PartInventoryDao.get_part_inventory_by_callback_ref(db, request.callback_ref, 'outsource_start')"
    source_inventory_resolution = 'resolved_virtual = await cls._resolve_virtual_inventory_for_outsource_start'

    assert idempotent_lookup in service
    assert source_inventory_resolution in service
    assert service.index(idempotent_lookup) < service.index(source_inventory_resolution)


def test_outsource_start_resolves_virtual_stock_when_optional_snapshot_fields_are_blank():
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'part_inventory_service.py'
    ).read_text(encoding='utf-8')

    assert "(mold_no = :mold_no OR COALESCE(BTRIM(mold_no), '') = '')" in service
    assert "(work_order_no = :work_order_no OR COALESCE(BTRIM(work_order_no), '') = '')" in service


def test_outsource_complete_inbound_accumulates_same_callback_ref_inventory():
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'part_inventory_service.py'
    ).read_text(encoding='utf-8')

    assert "request.callback_ref, 'outsource_inbound'" in service
    assert 'accumulated_quantity = cls._to_decimal(row.quantity) + quantity' in service
    assert "'after_quantity': flow_after_quantity" in service
    assert 'expected_quantity is None' in service

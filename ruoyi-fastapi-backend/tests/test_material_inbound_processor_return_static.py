from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_processor_return_can_transfer_without_local_outsource_order_snapshot():
    service = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'material_inbound_service.py'
    ).read_text(encoding='utf-8')

    assert 'if outsource_order_id is None:' in service
    assert 'if expected_quantity is None:' not in service
    assert 'if returned_quantity <= 0:' in service
    assert 'if expected_quantity is not None and returned_quantity < expected_quantity:' in service
    assert 'if expected_quantity is not None and returned_quantity > expected_quantity:' in service

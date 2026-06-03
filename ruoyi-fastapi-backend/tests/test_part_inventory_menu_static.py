from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_part_inventory_menu_entries_are_named_and_iconed_consistently():
    semi_finished_sql = (
        BACKEND_ROOT
        / 'sql'
        / '2026-06-03_semi_finished_inventory_menu.sql'
    ).read_text(encoding='utf-8')
    finished_sql = (
        BACKEND_ROOT
        / 'sql'
        / '2026-06-03_processor_finished_inbound.sql'
    ).read_text(encoding='utf-8')

    assert "半成品库存" in semi_finished_sql
    assert "成品库存" in finished_sql
    assert "'table'" in semi_finished_sql
    assert "'table'" in finished_sql

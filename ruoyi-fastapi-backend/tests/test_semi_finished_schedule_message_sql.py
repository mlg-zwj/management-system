from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_backfill_sql_creates_waiting_schedule_messages_for_existing_semi_finished_inventory():
    content = (ROOT / 'sql/2026-06-05_backfill_semi_finished_schedule_messages.sql').read_text(encoding='utf-8')

    assert "ALTER COLUMN remark TYPE text" in content
    assert "pi.inventory_type = 'semi_finished'" in content
    assert "pi.source_type = 'outsource_inbound'" in content
    assert '"bt":"semi_finished_inbound_waiting_schedule"' in content
    assert "'rp', '/scheduling/planning/order'" in content
    assert "'autoRun', '1'" in content
    assert "'ru', pr.recipient_ids" in content

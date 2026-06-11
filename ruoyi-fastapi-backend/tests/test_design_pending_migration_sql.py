from pathlib import Path


def test_design_pending_migration_is_narrow_and_soft_deletes_only_safe_rows():
    source = Path("ruoyi-fastapi-backend/sql/2026-06-11_migrate_design_pending_requests_to_drafts.sql").read_text(
        encoding="utf-8"
    )

    assert "pr.source_system = 'design_upload'" in source
    assert "pr.approval_status = 'design_pending'" in source
    assert "pr.workflow_instance_id IS NULL" in source
    assert "NOT EXISTS" in source
    assert "FROM purchase_order po" in source
    assert "FROM purchase_request_split_group sg" in source
    assert "INSERT INTO design_order_draft" in source
    assert "approval_status = 'migrated_to_draft'" in source
    assert "is_deleted = 1" in source

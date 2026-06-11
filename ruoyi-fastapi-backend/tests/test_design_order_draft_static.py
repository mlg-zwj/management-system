from pathlib import Path


ROOT = Path("ruoyi-fastapi-backend")


def test_design_order_draft_model_contains_two_stage_fields():
    source = (ROOT / "module_admin/entity/do/design_order_draft_do.py").read_text(encoding="utf-8")

    assert '__tablename__ = "design_order_draft"' in source
    assert "parsed_payload_json" in source
    assert "status" in source
    assert "converted_request_id" in source
    assert "converted_request_no" in source
    assert "legacy_request_no" in source


def test_design_order_draft_migration_creates_table_and_indexes():
    source = (ROOT / "alembic/versions/20260611_01_design_order_draft.py").read_text(encoding="utf-8")

    assert "op.create_table(" in source
    assert "'design_order_draft'" in source
    assert "idx_design_order_draft_status" in source
    assert "idx_design_order_draft_mold" in source
    assert "idx_design_order_draft_session" in source


def test_design_order_draft_dao_exposes_basic_lifecycle_methods():
    source = (ROOT / "module_admin/dao/design_order_draft_dao.py").read_text(encoding="utf-8")

    assert "generate_draft_no" in source
    assert "add_draft" in source
    assert "get_draft_by_id" in source
    assert "list_drafts" in source
    assert "update_draft" in source


def test_design_order_draft_dao_keeps_orm_rows_for_order_list():
    source = (ROOT / "module_admin/dao/design_order_draft_dao.py").read_text(encoding="utf-8")

    assert "PageUtil.paginate" not in source
    assert ".scalars().all()" in source
    assert "PageModel(" in source

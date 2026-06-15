from pathlib import Path


def test_purchase_request_list_hides_design_pending_uploads():
    source = Path("ruoyi-fastapi-backend/module_admin/dao/purchase_request_dao.py").read_text(encoding="utf-8")

    assert "PurchaseRequest.source_system == 'design_upload'" in source
    assert "PurchaseRequest.approval_status == 'design_pending'" in source
    assert "PurchaseRequest.workflow_instance_id.is_(None)" in source
    assert "~and_(" in source

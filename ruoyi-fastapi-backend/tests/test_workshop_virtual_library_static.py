from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent


def test_workshop_virtual_library_controller_exposes_expected_routes():
    content = (
        BACKEND_ROOT
        / 'module_admin'
        / 'controller'
        / 'workshop_virtual_library_controller.py'
    ).read_text(encoding='utf-8')

    assert "prefix='/api/workshop/virtual-library'" in content
    assert "'/inbound'" in content
    assert "'/outbound'" in content
    assert "'/list'" in content
    assert "'/flow/list'" in content


def test_workshop_virtual_library_flow_types_are_allowed_by_sql():
    sql = (
        BACKEND_ROOT
        / 'sql'
        / '2026-06-03_workshop_virtual_library.sql'
    ).read_text(encoding='utf-8')

    assert "'virtual_inbound'" in sql
    assert "'virtual_outbound'" in sql
    assert 'idx_virtual_inventory_workshop_source' in sql


def test_workshop_virtual_library_frontend_page_is_wired():
    api = (
        REPO_ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'api'
        / 'warehouse'
        / 'workshopVirtual.js'
    ).read_text(encoding='utf-8')
    page = (
        REPO_ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'views'
        / 'warehouse'
        / 'workshopVirtual'
        / 'index.vue'
    ).read_text(encoding='utf-8')

    assert '/api/workshop/virtual-library/list' in api
    assert '/api/workshop/virtual-library/flow/list' in api
    assert 'listWorkshopVirtualInventory' in page
    assert '临时库详情' in page

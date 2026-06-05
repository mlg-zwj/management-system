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
    assert '@workshop_virtual_library_controller.delete' in content
    assert 'delete_inventory_services' in content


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
    assert "method: 'delete'" in api
    assert 'delWorkshopVirtualInventory' in api
    assert 'listWorkshopVirtualInventory' in page
    assert 'delWorkshopVirtualInventory' in page
    assert 'type="selection"' in page
    assert '@selection-change="handleSelectionChange"' in page
    assert '批量删除' in page
    assert "ids.join(',')" in page
    assert 'handleDelete(row)' in page
    assert '临时库详情' in page


def test_workshop_virtual_delete_cleans_inventory_and_flow_traces():
    source = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'workshop_virtual_library_service.py'
    ).read_text(encoding='utf-8')

    assert 'async def delete_inventory_services' in source
    assert 'DELETE FROM part_inventory_flow' in source
    assert 'DELETE FROM virtual_inventory' in source
    assert 'inventory_id = ANY(:ids)' in source
    assert 'source_inventory_id = ANY(:ids)' in source
    assert 'target_inventory_id = ANY(:ids)' in source


def test_workshop_virtual_inventory_model_accepts_numeric_operation_ids():
    from module_admin.entity.vo.workshop_virtual_library_vo import (
        WorkshopVirtualFlowModel,
        WorkshopVirtualInboundModel,
        WorkshopVirtualInventoryModel,
        WorkshopVirtualOutboundModel,
    )

    inbound = WorkshopVirtualInboundModel.model_validate(
        {
            'bizEventId': 'evt-in',
            'workOrderNo': 'WO1',
            'partNo': 'P1',
            'operationId': 920661,
            'quantity': 1,
        }
    )
    outbound = WorkshopVirtualOutboundModel.model_validate(
        {
            'bizEventId': 'evt-out',
            'workOrderNo': 'WO1',
            'partNo': 'P1',
            'sourceOperationId': 920661,
            'targetOperationId': 920662,
            'quantity': 1,
        }
    )
    inventory = WorkshopVirtualInventoryModel.model_validate(
        {
            'operationId': 920661,
            'sourceOperationId': 920661,
            'targetOperationId': 920662,
        }
    )
    flow = WorkshopVirtualFlowModel.model_validate(
        {
            'sourceOperationId': 920661,
            'targetOperationId': 920662,
        }
    )

    assert inbound.operation_id == '920661'
    assert outbound.source_operation_id == '920661'
    assert outbound.target_operation_id == '920662'
    assert inventory.operation_id == '920661'
    assert inventory.source_operation_id == '920661'
    assert inventory.target_operation_id == '920662'
    assert flow.source_operation_id == '920661'
    assert flow.target_operation_id == '920662'


def test_workshop_virtual_inbound_keeps_operation_id_as_text_for_asyncpg():
    source = (
        BACKEND_ROOT
        / 'module_admin'
        / 'service'
        / 'workshop_virtual_library_service.py'
    ).read_text(encoding='utf-8')

    assert "'operation_id': operation_id" in source
    assert "'operation_id': cls._numeric_id_or_none(operation_id)" not in source
    assert "'source_operation_id': operation_id" in source
    assert ':source_operation_id, :source_operation_name,' in source
    assert '_numeric_id_or_none(operation_id)' not in source

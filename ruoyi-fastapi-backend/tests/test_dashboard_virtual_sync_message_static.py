from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_dashboard_order_action_shows_virtual_sync_messages():
    source = (
        ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'composables'
        / 'dashboard'
        / 'useDashboardWorkspace.js'
    ).read_text(encoding='utf-8')

    assert 'function showVirtualSyncMessages(data)' in source
    assert 'data?.syncMessages' in source
    assert 'message.success(item)' in source
    assert source.count('showVirtualSyncMessages(data)') >= 2


def test_scan_work_order_procedure_report_shows_virtual_sync_messages():
    source = (
        ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'views'
        / 'scan'
        / 'workOrder'
        / 'index.vue'
    ).read_text(encoding='utf-8')

    assert 'function showVirtualSyncMessages(data)' in source
    assert 'data?.syncMessages' in source
    assert 'ElMessage.success(item)' in source
    assert 'const { data } = await runDashboardOrderAction({' in source
    assert 'showVirtualSyncMessages(data)' in source


def test_production_procedure_report_shows_virtual_sync_messages():
    source = (
        ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'views'
        / 'production'
        / 'procedureWorkReport'
        / 'index.vue'
    ).read_text(encoding='utf-8')

    assert 'function showVirtualSyncMessages(data)' in source
    assert 'data?.syncMessages' in source
    assert 'ElMessage.success(item)' in source
    assert 'const { data } = await runDashboardOrderAction(payload)' in source
    assert 'showVirtualSyncMessages(data)' in source


def test_production_dashboard_action_api_wraps_top_level_response():
    source = (
        ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'api'
        / 'production'
        / 'procedureWorkReport.js'
    ).read_text(encoding='utf-8')

    assert "url: '/scheduling/api/dashboard/order-action/'" in source
    assert '}).then((response) => ({ data: response }))' in source

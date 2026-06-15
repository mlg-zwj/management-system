"""委外工单菜单页与 AI 查询共用的状态展示口径。"""

from __future__ import annotations

from typing import Any

ORDER_STATUS_LABELS = {
    'open': '进行中',
    'closed': '已结案',
    'cancelled': '已取消',
    'rejected': '已拒绝',
    'returning': '退货中',
}

ORDER_STAGE_LABELS = {
    'pending_accept': '待接单',
    'accepted': '已接单',
    'material_receiving': '原料收货',
    'producing': '生产中',
    'shipping': '成品在途',
    'delivered': '已交付',
}

MATERIAL_SUPPLY_STATUS_LABELS = {
    'not_shipped': '未发货',
    'partial': '部分发货',
    'shipped': '已发货',
}


def should_show_material_supply_status(row: dict[str, Any]) -> bool:
    if str(row.get('material_preparation') or '') == 'supplier':
        return False
    supply_status = str(row.get('material_supply_status') or '')
    if not supply_status or supply_status == 'not_required':
        return False
    stage = str(row.get('stage') or '')
    if stage in {'accepted', 'material_receiving'}:
        return True
    if stage == 'producing' and supply_status in {'not_shipped', 'partial'}:
        return True
    return False


def display_order_status_label(row: dict[str, Any]) -> str:
    """与前端 ruoyi-fastapi-frontend/src/utils/entrustOrder.js displayOrderStatus 保持一致。"""

    status = str(row.get('status') or '')
    stage = str(row.get('stage') or '')
    if status == 'rejected':
        return '已拒绝'
    if status == 'cancelled':
        return '已取消'
    if status == 'returning':
        return '退货中'
    if status == 'closed' or stage == 'delivered':
        return '已交付'
    if should_show_material_supply_status(row):
        supply_status = str(row.get('material_supply_status') or '')
        return MATERIAL_SUPPLY_STATUS_LABELS.get(supply_status, supply_status or '-')
    return ORDER_STAGE_LABELS.get(stage, stage or status or '-')


def stage_label(stage: str | None) -> str:
    normalized = str(stage or '').strip()
    return ORDER_STAGE_LABELS.get(normalized, normalized or '-')

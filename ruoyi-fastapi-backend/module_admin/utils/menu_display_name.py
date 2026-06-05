from __future__ import annotations

from typing import Any


def get_display_menu_name(menu: Any) -> str:
    route_name = getattr(menu, 'route_name', None)
    path = getattr(menu, 'path', None)
    component = getattr(menu, 'component', None)
    perms = getattr(menu, 'perms', None)
    if route_name == 'Workflow' or path in ('workflow', '/workflow'):
        return '消息管理'
    if (
        route_name == 'ApprovalMessage'
        or path in ('approvalMessage', '/workflow/approvalMessage')
        or component == 'message/index'
        or perms == 'system:message:list'
    ):
        return '消息中心'
    return getattr(menu, 'menu_name', None) or ''


def normalize_menu_display_names(menus: list[dict[str, Any]] | dict[str, Any]) -> None:
    if isinstance(menus, dict):
        menu_list = [menus]
    else:
        menu_list = menus
    for item in menu_list:
        if not isinstance(item, dict):
            continue
        route_name = item.get('routeName') or item.get('route_name')
        path = item.get('path')
        component = item.get('component')
        perms = item.get('perms')
        if route_name == 'Workflow' or path in ('workflow', '/workflow'):
            _set_menu_name(item, '消息管理')
        if (
            route_name == 'ApprovalMessage'
            or path in ('approvalMessage', '/workflow/approvalMessage')
            or component == 'message/index'
            or perms == 'system:message:list'
        ):
            _set_menu_name(item, '消息中心')
        normalize_menu_display_names(item.get('children') or [])


def _set_menu_name(menu: dict[str, Any], name: str) -> None:
    if 'menuName' in menu or 'menu_name' not in menu:
        menu['menuName'] = name
    if 'menu_name' in menu:
        menu['menu_name'] = name

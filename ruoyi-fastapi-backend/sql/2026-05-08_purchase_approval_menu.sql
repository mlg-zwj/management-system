BEGIN;

INSERT INTO sys_menu (
    menu_id,
    menu_name,
    parent_id,
    order_num,
    path,
    component,
    "query",
    route_name,
    is_frame,
    is_cache,
    menu_type,
    visible,
    status,
    perms,
    icon,
    create_by,
    create_time,
    update_by,
    update_time,
    remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '采购审批',
    purchase_parent.menu_id,
    4,
    'approval',
    'purchase/approval/index',
    '',
    'PurchaseApproval',
    1,
    0,
    'C',
    '0',
    '0',
    'purchase:approval:list',
    'guide',
    'purchase_approval_seed',
    now(),
    'purchase_approval_seed',
    now(),
    '采购审批入口'
FROM (
    SELECT menu_id
    FROM sys_menu
    WHERE path = 'purchase'
      AND parent_id = 0
    LIMIT 1
) AS purchase_parent
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_menu existing
    WHERE existing.parent_id = purchase_parent.menu_id
      AND existing.component = 'purchase/approval/index'
);

WITH approval_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE component = 'purchase/approval/index'
      AND perms = 'purchase:approval:list'
    LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '采购审批查询', menu_id, 1, '#', '', '', '',
       1, 0, 'F', '0', '0', 'purchase:approval:query', '#', 'purchase_approval_seed', now(), 'purchase_approval_seed', now(), ''
FROM approval_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'purchase:approval:query');

WITH approval_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE component = 'purchase/approval/index'
      AND perms = 'purchase:approval:list'
    LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '采购审批处理', menu_id, 2, '#', '', '', '',
       1, 0, 'F', '0', '0', 'purchase:approval:approve', '#', 'purchase_approval_seed', now(), 'purchase_approval_seed', now(), ''
FROM approval_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'purchase:approval:approve');

COMMIT;

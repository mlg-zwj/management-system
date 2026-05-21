BEGIN;

WITH inserted_role AS (
    INSERT INTO sys_role (
        role_name,
        role_key,
        role_sort,
        data_scope,
        menu_check_strictly,
        dept_check_strictly,
        status,
        del_flag,
        create_by,
        create_time,
        update_by,
        update_time,
        remark
    )
    SELECT
        '采购主管',
        'purchase_manager',
        9,
        '2',
        1,
        1,
        '0',
        '0',
        'purchase_approval_seed',
        now(),
        'purchase_approval_seed',
        now(),
        '采购审批流程角色-采购主管'
    WHERE NOT EXISTS (
        SELECT 1
        FROM sys_role
        WHERE role_key = 'purchase_manager'
          AND del_flag = '0'
    )
    RETURNING role_id
),
target_role AS (
    SELECT role_id
    FROM inserted_role
    UNION ALL
    SELECT role_id
    FROM sys_role
    WHERE role_key = 'purchase_manager'
      AND del_flag = '0'
)
INSERT INTO sys_role_menu (role_id, menu_id)
SELECT DISTINCT
    target_role.role_id,
    menu.menu_id
FROM target_role
JOIN sys_menu menu
  ON menu.component = 'purchase/approval/index'
  OR menu.perms IN ('purchase:approval:list', 'purchase:approval:query', 'purchase:approval:approve')
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_role_menu existing
    WHERE existing.role_id = target_role.role_id
      AND existing.menu_id = menu.menu_id
);

COMMIT;

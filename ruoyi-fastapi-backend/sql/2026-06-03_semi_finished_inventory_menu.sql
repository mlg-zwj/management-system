-- Menu entry for semi-finished inventory.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

DO $$
DECLARE
    v_parent_id bigint;
    v_menu_id bigint;
BEGIN
    SELECT parent_id
      INTO v_parent_id
      FROM public.sys_menu
     WHERE perms = 'warehouse:partInventory:list'
     ORDER BY menu_id
     LIMIT 1;

    IF v_parent_id IS NULL THEN
        SELECT menu_id
          INTO v_parent_id
          FROM public.sys_menu
         WHERE menu_name IN ('仓储管理', '仓库管理')
         ORDER BY menu_id
         LIMIT 1;
    END IF;

    IF v_parent_id IS NULL THEN
        RAISE NOTICE 'warehouse parent menu not found, skip semi-finished inventory menu seed';
        RETURN;
    END IF;

    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE (path = 'semiFinishedInventory' AND component = 'warehouse/partInventory/index')
        OR route_name = 'SemiFinishedInventory'
     ORDER BY menu_id
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT nextval('public.sys_menu_menu_id_seq') INTO v_menu_id;
    END IF;

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
         is_frame, is_cache, menu_type, visible, status, perms, icon,
         create_by, create_time, update_by, update_time, remark)
    VALUES
        (v_menu_id, '半成品库存', v_parent_id, 11, 'semiFinishedInventory',
         'warehouse/partInventory/index', '{"fixedInventoryType":"semi_finished"}', 'SemiFinishedInventory',
         1, 0, 'C', '0', '0', 'warehouse:partInventory:list', 'table',
         'admin', now(), 'admin', now(), '半成品库存菜单，复用零件库存页面并固定半成品库存')
    ON CONFLICT (menu_id) DO UPDATE
       SET menu_name = EXCLUDED.menu_name,
           parent_id = EXCLUDED.parent_id,
           order_num = EXCLUDED.order_num,
           path = EXCLUDED.path,
           component = EXCLUDED.component,
           query = EXCLUDED.query,
           route_name = EXCLUDED.route_name,
           visible = EXCLUDED.visible,
           status = EXCLUDED.status,
           perms = EXCLUDED.perms,
           icon = EXCLUDED.icon,
           update_by = EXCLUDED.update_by,
           update_time = EXCLUDED.update_time,
           remark = EXCLUDED.remark;

    UPDATE public.sys_menu
       SET order_num = 12,
           update_by = 'admin',
           update_time = now()
     WHERE path = 'finishedInventory'
       AND component = 'warehouse/partInventory/index'
       AND order_num <> 12;

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT rm.role_id, v_menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu source_menu
        ON source_menu.menu_id = rm.menu_id
     WHERE source_menu.perms = 'warehouse:partInventory:list'
       AND source_menu.menu_id <> v_menu_id
    ON CONFLICT DO NOTHING;
END $$;

COMMIT;

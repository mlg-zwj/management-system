-- Menu entry for semi-finished outbound orders.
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
        RAISE NOTICE 'warehouse parent menu not found, skip part inventory outbound menu seed';
        RETURN;
    END IF;

    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE perms = 'warehouse:partInventoryOutbound:list'
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT nextval('public.sys_menu_menu_id_seq') INTO v_menu_id;
    END IF;

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
         is_frame, is_cache, menu_type, visible, status, perms, icon,
         create_by, create_time, update_by, update_time, remark)
    VALUES
        (v_menu_id, '半成品出库单', v_parent_id, 30, 'partInventoryOutbound',
         'warehouse/partInventoryOutbound/index', '', 'PartInventoryOutbound',
         1, 0, 'C', '0', '0', 'warehouse:partInventoryOutbound:list', 'form',
         'admin', now(), 'admin', now(), '半成品委外真实出库确认与回调重试')
    ON CONFLICT (menu_id) DO UPDATE
       SET menu_name = EXCLUDED.menu_name,
           parent_id = EXCLUDED.parent_id,
           order_num = EXCLUDED.order_num,
           path = EXCLUDED.path,
           component = EXCLUDED.component,
           route_name = EXCLUDED.route_name,
           visible = EXCLUDED.visible,
           status = EXCLUDED.status,
           perms = EXCLUDED.perms,
           icon = EXCLUDED.icon,
           update_by = EXCLUDED.update_by,
           update_time = EXCLUDED.update_time,
           remark = EXCLUDED.remark;

    UPDATE public.sys_menu
       SET parent_id = v_menu_id,
           update_by = 'admin',
           update_time = now()
     WHERE perms IN (
        'warehouse:partInventoryOutbound:query',
        'warehouse:partInventoryOutbound:add',
        'warehouse:partInventoryOutbound:confirm',
        'warehouse:partInventoryOutbound:callbackRetry'
     );

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
         is_frame, is_cache, menu_type, visible, status, perms, icon,
         create_by, create_time, update_by, update_time, remark)
    SELECT nextval('public.sys_menu_menu_id_seq'), item.menu_name, v_menu_id, item.order_num,
           '#', '', '', '', 1, 0, 'F', '0', '0', item.perms, '#',
           'admin', now(), 'admin', now(), ''
      FROM (
          VALUES
              ('出库单查询', 1, 'warehouse:partInventoryOutbound:query'),
              ('出库单新增', 2, 'warehouse:partInventoryOutbound:add'),
              ('确认出库', 3, 'warehouse:partInventoryOutbound:confirm'),
              ('重试回调', 4, 'warehouse:partInventoryOutbound:callbackRetry')
      ) AS item(menu_name, order_num, perms)
     WHERE NOT EXISTS (
         SELECT 1 FROM public.sys_menu existing WHERE existing.perms = item.perms
     );

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT rm.role_id, child.menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu source_menu
        ON source_menu.menu_id = rm.menu_id
      JOIN public.sys_menu child
        ON child.menu_id = v_menu_id OR child.parent_id = v_menu_id
     WHERE source_menu.perms = 'warehouse:partInventory:list'
    ON CONFLICT DO NOTHING;
END $$;

COMMIT;

-- Processor finished inbound support.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

ALTER TABLE public.material_inbound
    ADD COLUMN IF NOT EXISTS processor_inbound_target varchar(30);

COMMENT ON COLUMN public.material_inbound.processor_inbound_target
    IS '加工商入库目标：finished-成品，semi_finished-半成品';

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
        RAISE NOTICE 'warehouse parent menu not found, skip finished inventory menu seed';
        RETURN;
    END IF;

    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE path = 'finishedInventory'
       AND component = 'warehouse/partInventory/index'
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT nextval('public.sys_menu_menu_id_seq') INTO v_menu_id;
    END IF;

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
         is_frame, is_cache, menu_type, visible, status, perms, icon,
         create_by, create_time, update_by, update_time, remark)
    VALUES
        (v_menu_id, '成品库存', v_parent_id, 11, 'finishedInventory',
         'warehouse/partInventory/index', '{"fixedInventoryType":"finished"}', 'FinishedInventory',
         1, 0, 'C', '0', '0', 'warehouse:partInventory:list', 'table',
         'admin', now(), 'admin', now(), '成品库存菜单，复用零件库存页面并固定成品库存')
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

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT rm.role_id, v_menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu source_menu
        ON source_menu.menu_id = rm.menu_id
     WHERE source_menu.perms = 'warehouse:partInventory:list'
    ON CONFLICT DO NOTHING;
END $$;

COMMIT;

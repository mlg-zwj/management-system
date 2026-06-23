-- 供应商阶段一：报价任务菜单与权限

DO $$
DECLARE
    v_supplier_parent_id bigint;
    v_quote_menu_id bigint;
    v_submit_menu_id bigint;
BEGIN
    SELECT menu_id
      INTO v_supplier_parent_id
      FROM public.sys_menu
     WHERE path = 'supplier'
        OR menu_name = '供应商端'
     ORDER BY menu_id
     LIMIT 1;

    IF v_supplier_parent_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_supplier_parent_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
            is_frame, is_cache, menu_type, visible, status, perms, icon,
            create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_supplier_parent_id, '供应商端', 0, 90, 'supplier', NULL, '', 'Supplier',
            1, 0, 'M', '0', '0', '', 'peoples',
            'admin', now(), '', NULL, '供应商端菜单'
        );
    END IF;

    SELECT menu_id
      INTO v_quote_menu_id
      FROM public.sys_menu
     WHERE perms = 'supplier:quote:list'
     ORDER BY menu_id
     LIMIT 1;

    IF v_quote_menu_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_quote_menu_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
            is_frame, is_cache, menu_type, visible, status, perms, icon,
            create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_quote_menu_id, '报价任务', v_supplier_parent_id, 1, 'quote', 'supplier/quote/index', '', 'SupplierQuote',
            1, 0, 'C', '0', '0', 'supplier:quote:list', 'money',
            'admin', now(), '', NULL, '供应商报价任务'
        );
    END IF;

    SELECT menu_id
      INTO v_submit_menu_id
      FROM public.sys_menu
     WHERE perms = 'supplier:quote:submit'
     ORDER BY menu_id
     LIMIT 1;

    IF v_submit_menu_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_submit_menu_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
            is_frame, is_cache, menu_type, visible, status, perms, icon,
            create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_submit_menu_id, '提交报价', v_quote_menu_id, 1, '#', '', '', '',
            1, 0, 'F', '0', '0', 'supplier:quote:submit', '#',
            'admin', now(), '', NULL, '供应商提交报价'
        );
    END IF;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT rm.role_id, quote_menu.menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu page_menu ON page_menu.menu_id = rm.menu_id
      JOIN public.sys_menu quote_menu ON quote_menu.perms = 'supplier:quote:list'
     WHERE page_menu.perms = 'supplier:purchaseOrder:list'
    ON CONFLICT DO NOTHING;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT rm.role_id, submit_menu.menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu quote_menu ON quote_menu.menu_id = rm.menu_id
      JOIN public.sys_menu submit_menu ON submit_menu.perms = 'supplier:quote:submit'
     WHERE quote_menu.perms = 'supplier:quote:list'
    ON CONFLICT DO NOTHING;

    PERFORM setval(
        'public.sys_menu_menu_id_seq',
        GREATEST(
            (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
            (SELECT last_value FROM public.sys_menu_menu_id_seq)
        ),
        true
    );
END $$;

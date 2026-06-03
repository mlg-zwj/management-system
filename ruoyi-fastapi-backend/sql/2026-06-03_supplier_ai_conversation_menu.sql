DO $$
DECLARE
    v_menu_id bigint;
BEGIN
    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE perms = 'supplier:aiConversation:list'
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_menu_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_menu_id, '采购 AI 会话', 4000, 6, 'aiConversation',
            'supplier/aiConversation/index', '', 'SupplierAiConversation',
            1, 0, 'C', '0', '0', 'supplier:aiConversation:list',
            'message', 'admin', now(), '', NULL, '供应商端采购 AI 会话入口'
        );
    ELSE
        UPDATE public.sys_menu
           SET menu_name = '采购 AI 会话',
               parent_id = 4000,
               order_num = 6,
               path = 'aiConversation',
               component = 'supplier/aiConversation/index',
               route_name = 'SupplierAiConversation',
               is_frame = 1,
               is_cache = 0,
               menu_type = 'C',
               visible = '0',
               status = '0',
               icon = 'message',
               update_by = 'admin',
               update_time = now(),
               remark = '供应商端采购 AI 会话入口'
         WHERE menu_id = v_menu_id;
    END IF;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT role_id, v_menu_id
      FROM public.sys_role
     WHERE role_key = 'supplier'
       AND NOT EXISTS (
           SELECT 1
             FROM public.sys_role_menu rm
            WHERE rm.role_id = public.sys_role.role_id
              AND rm.menu_id = v_menu_id
       );

    PERFORM setval(
        'public.sys_menu_menu_id_seq',
        GREATEST(
            (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
            (SELECT last_value FROM public.sys_menu_menu_id_seq)
        ),
        true
    );
END $$;

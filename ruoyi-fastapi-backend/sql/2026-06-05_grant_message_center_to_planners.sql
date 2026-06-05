-- Ensure the unified message center menu exists and grant it to scheduling planners.

DO $$
DECLARE
    v_parent_id bigint;
    v_message_menu_id bigint;
BEGIN
    SELECT menu_id INTO v_parent_id
      FROM public.sys_menu
     WHERE status = '0'
       AND (
            path = 'workflow'
            OR route_name = 'Workflow'
            OR menu_name IN (
                U&'\6d41\7a0b\7ba1\7406',
                U&'\5ba1\6279\7ba1\7406',
                U&'\5de5\4f5c\6d41',
                U&'\6d88\606f\7ba1\7406'
            )
       )
     ORDER BY menu_id
     LIMIT 1;

    IF v_parent_id IS NULL THEN
        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
            is_frame, is_cache, menu_type, visible, status, perms, icon,
            create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            nextval('public.sys_menu_menu_id_seq'), U&'\6d88\606f\7ba1\7406', 0, 99,
            'workflow', NULL, '', 'Workflow',
            1, 0, 'M', '0', '0', '', 'message',
            'admin', now(), 'admin', now(), U&'\6d88\606f\7ba1\7406'
        )
        RETURNING menu_id INTO v_parent_id;
    ELSE
        UPDATE public.sys_menu
           SET menu_name = U&'\6d88\606f\7ba1\7406',
               path = 'workflow',
               route_name = 'Workflow',
               menu_type = 'M',
               visible = '0',
               status = '0',
               icon = COALESCE(NULLIF(icon, ''), 'message'),
               update_by = 'admin',
               update_time = now()
         WHERE menu_id = v_parent_id;
    END IF;

    SELECT menu_id INTO v_message_menu_id
      FROM public.sys_menu
     WHERE perms = 'system:message:list'
        OR route_name = 'ApprovalMessage'
        OR (path = 'approvalMessage' AND component = 'message/index')
     ORDER BY menu_id
     LIMIT 1;

    IF v_message_menu_id IS NULL THEN
        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
            is_frame, is_cache, menu_type, visible, status, perms, icon,
            create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            nextval('public.sys_menu_menu_id_seq'), U&'\6d88\606f\4e2d\5fc3', v_parent_id, 99,
            'approvalMessage', 'message/index', '', 'ApprovalMessage',
            1, 0, 'C', '0', '0', 'system:message:list', 'message',
            'admin', now(), 'admin', now(), U&'\7edf\4e00\6d88\606f\4e2d\5fc3'
        )
        RETURNING menu_id INTO v_message_menu_id;
    ELSE
        UPDATE public.sys_menu
           SET menu_name = U&'\6d88\606f\4e2d\5fc3',
               parent_id = v_parent_id,
               path = 'approvalMessage',
               component = 'message/index',
               route_name = 'ApprovalMessage',
               perms = 'system:message:list',
               icon = COALESCE(NULLIF(icon, ''), 'message'),
               visible = '0',
               status = '0',
               update_by = 'admin',
               update_time = now()
         WHERE menu_id = v_message_menu_id;
    END IF;

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT r.role_id, v_message_menu_id
      FROM public.sys_role r
     WHERE r.status = '0'
       AND r.del_flag = '0'
       AND (
            r.role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
            OR r.role_name LIKE U&'%\6392\4ea7%'
       )
    ON CONFLICT DO NOTHING;

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT r.role_id, v_parent_id
      FROM public.sys_role r
     WHERE r.status = '0'
       AND r.del_flag = '0'
       AND (
            r.role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
            OR r.role_name LIKE U&'%\6392\4ea7%'
       )
    ON CONFLICT DO NOTHING;
END $$;

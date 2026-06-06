DO $$
DECLARE
    v_parent_id bigint;
    v_menu_id bigint;
BEGIN
    SELECT menu_id
      INTO v_parent_id
      FROM public.sys_menu
     WHERE menu_type = 'M'
       AND (path = 'ai' OR menu_name IN ('AI管理', 'AI 管理'))
     ORDER BY menu_id
     LIMIT 1;

    IF v_parent_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_parent_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_parent_id, 'AI 管理', 0, 90, 'ai', 'Layout', '',
            'AiManagement', 1, 0, 'M', '0', '0',
            '', 'message', 'admin', now(), 'admin', now(), '采购 AI 会话主入口'
        );
    END IF;

    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE perms = 'ai:procurementConversation:list'
        OR component = 'ai/procurementConversation/index'
     ORDER BY menu_id
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), v_parent_id) + 1
          INTO v_menu_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_menu_id, '采购 AI 会话', v_parent_id, 1, 'procurement-conversation',
            'ai/procurementConversation/index', '', 'AiProcurementConversation',
            1, 0, 'C', '0', '0', 'ai:procurementConversation:list',
            'message', 'admin', now(), 'admin', now(), '合并 CAI_GOU 后的采购 AI 会话入口'
        );
    ELSE
        UPDATE public.sys_menu
           SET menu_name = '采购 AI 会话',
               parent_id = v_parent_id,
               order_num = 1,
               path = 'procurement-conversation',
               component = 'ai/procurementConversation/index',
               route_name = 'AiProcurementConversation',
               is_frame = 1,
               is_cache = 0,
               menu_type = 'C',
               visible = '0',
               status = '0',
               perms = 'ai:procurementConversation:list',
               icon = 'message',
               update_by = 'admin',
               update_time = now(),
               remark = '合并 CAI_GOU 后的采购 AI 会话入口'
         WHERE menu_id = v_menu_id;
    END IF;

    UPDATE public.sys_menu
       SET visible = '1',
           status = '1',
           update_by = 'admin',
           update_time = now(),
           remark = COALESCE(NULLIF(remark, ''), '已由采购 AI 会话替代')
     WHERE perms IN ('ai:chat:list', 'ai:model:list', 'ai:skill:list')
        OR component IN ('ai/chat/index', 'ai/model/index', 'ai/skill/index');

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT role_id, v_menu_id
      FROM public.sys_role
     WHERE (
           role_key = 'admin'
        OR role_id IN (
            SELECT rm.role_id
              FROM public.sys_role_menu rm
              JOIN public.sys_menu source_menu ON source_menu.menu_id = rm.menu_id
             WHERE source_menu.perms IN (
                   'ai:chat:list',
                   'ai:model:list',
                   'ai:skill:list',
                   'purchase:decision:list',
                   'purchase:order:list'
             )
        ))
       AND NOT EXISTS (
           SELECT 1
             FROM public.sys_role_menu exists_rm
            WHERE exists_rm.role_id = public.sys_role.role_id
              AND exists_rm.menu_id = v_menu_id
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

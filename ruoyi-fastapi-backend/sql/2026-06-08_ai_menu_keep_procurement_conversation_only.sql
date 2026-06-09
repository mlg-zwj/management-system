DO $$
DECLARE
    v_parent_id bigint;
    v_menu_id bigint;
    v_old_menu_ids bigint[];
    v_keep_role_ids bigint[];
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
            '', 'message', 'admin', now(), 'admin', now(), '只保留采购 AI 会话入口'
        );
    ELSE
        UPDATE public.sys_menu
           SET menu_name = 'AI 管理',
               path = 'ai',
               component = 'Layout',
               route_name = 'AiManagement',
               visible = '0',
               status = '0',
               icon = 'message',
               update_by = 'admin',
               update_time = now(),
               remark = '只保留采购 AI 会话入口'
         WHERE menu_id = v_parent_id;
    END IF;

    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE perms = 'ai:procurementConversation:list'
        OR component = 'ai/procurementConversation/index'
        OR route_name = 'AiProcurementConversation'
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
            'message', 'admin', now(), 'admin', now(), '合并 CAI_GOU 后唯一保留的 AI 入口'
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
               remark = '合并 CAI_GOU 后唯一保留的 AI 入口'
         WHERE menu_id = v_menu_id;
    END IF;

    SELECT COALESCE(array_agg(DISTINCT role_id), ARRAY[]::bigint[])
      INTO v_keep_role_ids
      FROM (
            SELECT role_id
              FROM public.sys_role
             WHERE role_key = 'admin'
            UNION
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
                OR source_menu.component IN ('ai/chat/index', 'ai/model/index', 'ai/skill/index')
                OR source_menu.menu_name IN ('模型管理', 'AI 对话', 'AI对话', '技能管理')
      ) role_source;
    WITH RECURSIVE old_ai_menus AS (
        SELECT menu_id
          FROM public.sys_menu
         WHERE menu_id <> v_menu_id
           AND (
                menu_name IN ('模型管理', 'AI 对话', 'AI对话', '技能管理')
             OR perms IN ('ai:model:list', 'ai:chat:list', 'ai:skill:list')
             OR component IN ('ai/model/index', 'ai/chat/index', 'ai/skill/index')
             OR path IN ('model', 'chat', 'skill')
           )
           AND (
                parent_id = v_parent_id
             OR perms LIKE 'ai:%'
             OR component LIKE 'ai/%'
           )
        UNION ALL
        SELECT child.menu_id
          FROM public.sys_menu child
          JOIN old_ai_menus parent ON child.parent_id = parent.menu_id
    )
    SELECT COALESCE(array_agg(menu_id), ARRAY[]::bigint[])
      INTO v_old_menu_ids
      FROM old_ai_menus;

    IF cardinality(v_old_menu_ids) > 0 THEN
        DELETE FROM public.sys_role_menu
         WHERE menu_id = ANY(v_old_menu_ids);

        DELETE FROM public.sys_menu
         WHERE menu_id = ANY(v_old_menu_ids);
    END IF;

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT keep_role.role_id, v_menu_id
      FROM unnest(v_keep_role_ids) AS keep_role(role_id)
     WHERE NOT EXISTS (
           SELECT 1
             FROM public.sys_role_menu exists_rm
            WHERE exists_rm.role_id = keep_role.role_id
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

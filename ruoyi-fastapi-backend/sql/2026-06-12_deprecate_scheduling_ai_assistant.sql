DO $$
BEGIN
    WITH deprecated_scheduling_ai_menu AS (
        SELECT menu.menu_id
          FROM public.sys_menu menu
          LEFT JOIN public.sys_menu parent_menu
            ON parent_menu.menu_id = menu.parent_id
         WHERE menu.component IN ('scheduling/ai/AIAssistant', 'scheduling/ai/KnowledgeBase')
            OR menu.perms IN ('scheduling:ai:assistant', 'scheduling:ai:knowledge')
            OR menu.route_name IN ('SchedulingAi', 'SchedulingAiAssistant', 'SchedulingKnowledgeBase')
            OR (
                menu.menu_type = 'M'
                AND menu.path = 'ai'
                AND menu.route_name = 'SchedulingAi'
                AND parent_menu.path = 'scheduling'
            )
    )
    DELETE FROM public.sys_role_menu role_menu
     USING deprecated_scheduling_ai_menu deprecated
     WHERE role_menu.menu_id = deprecated.menu_id;

    WITH deprecated_scheduling_ai_menu AS (
        SELECT menu.menu_id
          FROM public.sys_menu menu
          LEFT JOIN public.sys_menu parent_menu
            ON parent_menu.menu_id = menu.parent_id
         WHERE menu.component IN ('scheduling/ai/AIAssistant', 'scheduling/ai/KnowledgeBase')
            OR menu.perms IN ('scheduling:ai:assistant', 'scheduling:ai:knowledge')
            OR menu.route_name IN ('SchedulingAi', 'SchedulingAiAssistant', 'SchedulingKnowledgeBase')
            OR (
                menu.menu_type = 'M'
                AND menu.path = 'ai'
                AND menu.route_name = 'SchedulingAi'
                AND parent_menu.path = 'scheduling'
            )
    )
    UPDATE public.sys_menu menu
       SET visible = '1',
           status = '1',
           update_by = 'admin',
           update_time = now(),
           remark = 'Deprecated local scheduling AI assistant entry'
      FROM deprecated_scheduling_ai_menu deprecated
     WHERE menu.menu_id = deprecated.menu_id;
END $$;

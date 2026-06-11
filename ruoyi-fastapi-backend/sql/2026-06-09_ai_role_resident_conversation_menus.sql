DO $$
DECLARE
    v_parent_id bigint;
    v_menu_id bigint;
    v_role_menu record;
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
            '', 'message', 'admin', now(), 'admin', now(), 'AI 角色常驻会话入口'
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
               remark = 'AI 角色常驻会话入口'
         WHERE menu_id = v_parent_id;
    END IF;

    FOR v_role_menu IN
        SELECT *
          FROM (
            VALUES
              ('设计人员AI对话', 'procurement-conversation/design-user', 'AiProcurementConversationDesignUser', 1,
               'ai:procurementConversation:designUser', 'design_user',
               '{"roleResident":"design_user","roleTitle":"设计人员常驻会话","roleLabel":"设计人员"}'),
              ('设计主管AI对话', 'procurement-conversation/design-manager', 'AiProcurementConversationDesignManager', 2,
               'ai:procurementConversation:designManager', 'design_manager',
               '{"roleResident":"design_manager","roleTitle":"设计主管常驻会话","roleLabel":"设计主管"}'),
              ('采购人员AI对话', 'procurement-conversation/purchase-user', 'AiProcurementConversationPurchaseUser', 3,
               'ai:procurementConversation:purchaseUser', 'purchase_user',
               '{"roleResident":"purchase_user","roleTitle":"采购人员常驻会话","roleLabel":"采购人员"}'),
              ('采购主管AI对话', 'procurement-conversation/purchase-manager', 'AiProcurementConversationPurchaseManager', 4,
               'ai:procurementConversation:purchaseManager', 'purchase_manager',
               '{"roleResident":"purchase_manager","roleTitle":"采购主管常驻会话","roleLabel":"采购主管"}'),
              ('委外AI对话', 'procurement-conversation/outsource-manager', 'AiProcurementConversationOutsourceManager', 5,
               'ai:procurementConversation:outsourceManager', 'outsource_manager',
               '{"roleResident":"outsource_manager","roleTitle":"委外主管常驻会话","roleLabel":"委外主管"}'),
              ('仓库人员AI对话', 'procurement-conversation/warehouse-user', 'AiProcurementConversationWarehouseUser', 6,
               'ai:procurementConversation:warehouseUser', 'warehouse_user',
               '{"roleResident":"warehouse_user","roleTitle":"仓库人员常驻会话","roleLabel":"仓库人员"}'),
              ('排产人员AI对话', 'procurement-conversation/production-planner', 'AiProcurementConversationProductionPlanner', 7,
               'ai:procurementConversation:productionPlanner', 'production_planner',
               '{"roleResident":"production_planner","roleTitle":"排产人员常驻会话","roleLabel":"排产人员"}'),
              ('供应商AI对话', 'procurement-conversation/supplier', 'AiProcurementConversationSupplier', 8,
               'ai:procurementConversation:supplier', 'supplier',
               '{"roleResident":"supplier","roleTitle":"供应商常驻会话","roleLabel":"供应商"}'),
              ('加工方AI对话', 'procurement-conversation/processor', 'AiProcurementConversationProcessor', 9,
               'ai:procurementConversation:processor', 'processor',
               '{"roleResident":"processor","roleTitle":"加工方常驻会话","roleLabel":"加工方"}'),
              ('品质人员AI对话', 'procurement-conversation/quality-user', 'AiProcurementConversationQualityUser', 10,
               'ai:procurementConversation:qualityUser', 'quality_user',
               '{"roleResident":"quality_user","roleTitle":"品质人员常驻会话","roleLabel":"品质人员"}')
          ) AS seed(menu_name, path, route_name, order_num, perms, role_key, query)
    LOOP
        SELECT menu_id
          INTO v_menu_id
          FROM public.sys_menu
         WHERE perms = v_role_menu.perms
            OR path = v_role_menu.path
         ORDER BY CASE WHEN perms = v_role_menu.perms THEN 0 ELSE 1 END, menu_id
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
                v_menu_id, v_role_menu.menu_name, v_parent_id, v_role_menu.order_num,
                v_role_menu.path, 'ai/procurementConversation/index', v_role_menu.query,
                v_role_menu.route_name, 1, 0, 'C', '0', '0',
                v_role_menu.perms, 'message', 'admin', now(), 'admin', now(),
                'Agent ERP 角色常驻会话入口'
            );
        ELSE
            UPDATE public.sys_menu
               SET menu_name = v_role_menu.menu_name,
                   parent_id = v_parent_id,
                   order_num = v_role_menu.order_num,
                   path = v_role_menu.path,
                   component = 'ai/procurementConversation/index',
                   query = v_role_menu.query,
                   route_name = v_role_menu.route_name,
                   is_frame = 1,
                   is_cache = 0,
                   menu_type = 'C',
                   visible = '0',
                   status = '0',
                   icon = 'message',
                   update_by = 'admin',
                   update_time = now(),
                   remark = 'Agent ERP 角色常驻会话入口'
             WHERE menu_id = v_menu_id;
        END IF;
    END LOOP;

    WITH role_seed(menu_name, path, perms, role_key) AS (
        VALUES
          ('设计人员AI对话', 'procurement-conversation/design-user',
           'ai:procurementConversation:designUser', 'design_user'),
          ('设计主管AI对话', 'procurement-conversation/design-manager',
           'ai:procurementConversation:designManager', 'design_manager'),
          ('采购人员AI对话', 'procurement-conversation/purchase-user',
           'ai:procurementConversation:purchaseUser', 'purchase_user'),
          ('采购主管AI对话', 'procurement-conversation/purchase-manager',
           'ai:procurementConversation:purchaseManager', 'purchase_manager'),
          ('委外AI对话', 'procurement-conversation/outsource-manager',
           'ai:procurementConversation:outsourceManager', 'outsource_manager'),
          ('仓库人员AI对话', 'procurement-conversation/warehouse-user',
           'ai:procurementConversation:warehouseUser', 'warehouse_user'),
          ('排产人员AI对话', 'procurement-conversation/production-planner',
           'ai:procurementConversation:productionPlanner', 'production_planner'),
          ('供应商AI对话', 'procurement-conversation/supplier',
           'ai:procurementConversation:supplier', 'supplier'),
          ('加工方AI对话', 'procurement-conversation/processor',
           'ai:procurementConversation:processor', 'processor'),
          ('品质人员AI对话', 'procurement-conversation/quality-user',
           'ai:procurementConversation:qualityUser', 'quality_user')
    ),
    ranked_role_menus AS (
        SELECT menu.menu_id,
               ROW_NUMBER() OVER (
                   PARTITION BY seed.role_key
                   ORDER BY
                       CASE
                           WHEN menu.parent_id = v_parent_id
                            AND menu.path = seed.path
                            AND menu.perms = seed.perms
                            AND menu.visible = '0'
                            AND menu.status = '0'
                           THEN 0
                           WHEN menu.path = seed.path AND menu.perms = seed.perms THEN 1
                           WHEN menu.perms = seed.perms THEN 2
                           WHEN menu.path = seed.path THEN 3
                           ELSE 4
                       END,
                       menu.menu_id
               ) AS rank_no
          FROM public.sys_menu menu
          JOIN role_seed seed
            ON menu.perms = seed.perms
            OR menu.path = seed.path
            OR menu.menu_name = seed.menu_name
            OR COALESCE(menu.query, '') LIKE '%"roleResident":"' || seed.role_key || '"%'
         WHERE menu.menu_type = 'C'
           AND (
                menu.component = 'ai/procurementConversation/index'
             OR menu.path LIKE 'procurement-conversation/%'
             OR menu.perms LIKE 'ai:procurementConversation:%'
           )
    ),
    duplicate_role_menus AS (
        SELECT menu_id
          FROM ranked_role_menus
         WHERE rank_no > 1
    )
    UPDATE public.sys_menu menu
       SET visible = '1',
           status = '1',
           update_by = 'admin',
           update_time = now(),
           remark = '重复角色 AI 会话菜单，已停用'
     WHERE menu.menu_id IN (SELECT menu_id FROM duplicate_role_menus);

    UPDATE public.sys_menu
       SET visible = '1',
           status = '1',
           update_by = 'admin',
           update_time = now(),
           remark = '已由 ERP 10 角色常驻 AI 会话入口替代'
     WHERE component = 'ai/procurementConversation/index'
       AND (
              perms = 'ai:procurementConversation:list'
           OR perms IN (
                'ai:procurementConversation:buyer',
                'ai:procurementConversation:designApprover',
                'ai:procurementConversation:productionLeader',
                'ai:procurementConversation:projectUser',
                'ai:procurementConversation:generalManager'
              )
           OR path IN (
                'procurement-conversation',
                'procurement-conversation/buyer',
                'procurement-conversation/design-approver',
                'procurement-conversation/production-leader',
                'procurement-conversation/project-user',
                'procurement-conversation/general-manager'
              )
       );

    DELETE FROM public.sys_role_menu rm
     USING public.sys_menu menu
     WHERE rm.menu_id = menu.menu_id
       AND menu.component = 'ai/procurementConversation/index'
       AND menu.perms LIKE 'ai:procurementConversation:%';

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT role.role_id, menu.menu_id
      FROM public.sys_role role
      JOIN public.sys_menu menu ON menu.perms LIKE 'ai:procurementConversation:%'
     WHERE role.role_key = 'admin'
       AND menu.visible = '0'
       AND menu.status = '0'
       AND menu.perms <> 'ai:procurementConversation:supplier';

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT role.role_id, menu.menu_id
      FROM public.sys_role role
      JOIN public.sys_menu menu ON menu.query LIKE '%"roleResident":"' || role.role_key || '"%'
     WHERE role.role_key <> 'admin'
       AND role.status = '0'
       AND menu.visible = '0'
       AND menu.status = '0';

    INSERT INTO public.sys_role_menu (role_id, menu_id)
    SELECT DISTINCT role.role_id, menu.menu_id
      FROM public.sys_role role
      JOIN public.sys_menu menu
        ON menu.perms = 'ai:procurementConversation:outsourceManager'
     WHERE role.role_key IN ('outsource_manager', 'outsource_supervisor', 'production_outsource_manager', 'entrust_outsource_manager')
       AND role.status = '0'
       AND menu.visible = '0'
       AND menu.status = '0'
       AND NOT EXISTS (
            SELECT 1
              FROM public.sys_role_menu existing
             WHERE existing.role_id = role.role_id
               AND existing.menu_id = menu.menu_id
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

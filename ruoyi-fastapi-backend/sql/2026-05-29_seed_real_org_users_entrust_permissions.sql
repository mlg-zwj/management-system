-- Seed realistic departments, users, roles, and entrust menu permissions.
-- Generated after reading doc/04 ????????/???????????????.docx.
-- Initial password for seeded users: 123456
-- Keeps sys_user.user_id=1 admin and removes old test users/departments/roles.

BEGIN;

DO $$
DECLARE
    v_now timestamp := now();
    v_pwd varchar := '$2b$12$sG2oWYXvklqtbMSj2HLPi.tL4JLNdz4EFAIAhZlc53qkjePMAyLmm';
    v_entrust_all bigint[];
BEGIN
    DELETE FROM public.sys_user_role WHERE user_id <> 1;
    DELETE FROM public.sys_user_post WHERE user_id <> 1;
    DELETE FROM public.sys_user WHERE user_id <> 1;

    DELETE FROM public.sys_role_menu WHERE role_id <> 1;
    DELETE FROM public.sys_role_dept WHERE role_id <> 1;
    DELETE FROM public.sys_role WHERE role_id <> 1 AND (role_id >= 3 OR role_key LIKE 'entrust_%');

    DELETE FROM public.sys_dept WHERE dept_id <> 100;

    INSERT INTO public.sys_dept(dept_id,parent_id,ancestors,dept_name,order_num,leader,status,del_flag,create_by,create_time,update_by,update_time) VALUES
    (100,0,'0',U&'\9752\5c9b\5206\516c\53f8',0,U&'\603b\7ecf\7406\529e\516c\5ba4','0','0','admin',v_now,'admin',v_now),
    (101,100,'0,100',U&'\8bbe\8ba1\90e8',1,U&'\8bbe\8ba1\4e3b\7ba1','0','0','admin',v_now,'admin',v_now),
    (102,100,'0,100',U&'\751f\4ea7\90e8',2,U&'\751f\4ea7\7ecf\7406','0','0','admin',v_now,'admin',v_now),
    (105,100,'0,100',U&'\54c1\8d28\90e8',3,U&'\54c1\8d28\4e3b\7ba1','0','0','admin',v_now,'admin',v_now),
    (112,100,'0,100',U&'\91c7\8d2d\90e8',4,U&'\91c7\8d2d\4e3b\7ba1','0','0','admin',v_now,'admin',v_now),
    (113,100,'0,100',U&'\4ed3\50a8\90e8',5,U&'\4ed3\50a8\4e3b\7ba1','0','0','admin',v_now,'admin',v_now),
    (114,100,'0,100',U&'\9879\76ee\90e8',6,U&'\9879\76ee\7ecf\7406','0','0','admin',v_now,'admin',v_now),
    (115,100,'0,100',U&'\8d22\52a1\90e8',7,U&'\8d22\52a1\4e3b\7ba1','0','0','admin',v_now,'admin',v_now),
    (116,100,'0,100',U&'\4fe1\606f\90e8',8,U&'\7cfb\7edf\7ba1\7406\5458','0','0','admin',v_now,'admin',v_now),
    (117,100,'0,100',U&'\4f9b\5e94\5546\534f\540c\90e8',9,U&'\5916\534f\4e13\5458','0','0','admin',v_now,'admin',v_now),
    (118,100,'0,100',U&'\5916\534f\52a0\5de5\5546',10,U&'\4f9b\5e94\5546\8054\7cfb\4eba','0','0','admin',v_now,'admin',v_now)
    ON CONFLICT (dept_id) DO UPDATE SET parent_id=EXCLUDED.parent_id, ancestors=EXCLUDED.ancestors, dept_name=EXCLUDED.dept_name,
        order_num=EXCLUDED.order_num, leader=EXCLUDED.leader, status='0', del_flag='0', update_by='admin', update_time=v_now;

    UPDATE public.sys_user SET dept_id=100, nick_name=U&'\8d85\7ea7\7ba1\7406\5458', status='0', del_flag='0', update_by='admin', update_time=v_now WHERE user_id=1;

    INSERT INTO public.sys_role(role_id,role_name,role_key,role_sort,data_scope,menu_check_strictly,dept_check_strictly,status,del_flag,create_by,create_time,update_by,update_time,remark) VALUES
    (31,U&'\59d4\5916\8bbe\8ba1\4eba\5458','entrust_designer',31,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\8bbe\8ba1\4eba\5458'),
    (32,U&'\59d4\5916\8bbe\8ba1\4e3b\7ba1','entrust_design_manager',32,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\8bbe\8ba1\4e3b\7ba1'),
    (33,U&'\59d4\5916\91c7\8d2d\5458','entrust_purchaser',33,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\91c7\8d2d\4eba\5458'),
    (34,U&'\59d4\5916\91c7\8d2d\4e3b\7ba1','entrust_purchase_manager',34,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\91c7\8d2d\4e3b\7ba1'),
    (35,U&'\603b\7ecf\7406','entrust_general_manager',35,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\603b\7ecf\7406'),
    (36,U&'\9879\76ee\4eba\5458','entrust_project_user',36,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\9879\76ee\4eba\5458'),
    (37,U&'\4ed3\5e93\4eba\5458','entrust_warehouse_user',37,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\4ed3\5e93\4eba\5458'),
    (38,U&'\54c1\8d28\4eba\5458','entrust_quality_user',38,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\54c1\8d28\4eba\5458'),
    (39,U&'\751f\4ea7\6392\4ea7\4eba\5458','entrust_production_user',39,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\751f\4ea7\6392\4ea7'),
    (40,U&'\52a0\5de5\65b9\4f9b\5e94\5546','entrust_supplier_user',40,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\4f9b\5e94\5546\7aef'),
    (41,U&'\59d4\5916\7ba1\7406\5458','entrust_admin',41,'1',1,1,'0','0','admin',v_now,'admin',v_now,U&'\59d4\5916\7ba1\7406\5458')
    ON CONFLICT (role_id) DO UPDATE SET role_name=EXCLUDED.role_name, role_key=EXCLUDED.role_key, role_sort=EXCLUDED.role_sort,
        status='0', del_flag='0', update_by='admin', update_time=v_now, remark=EXCLUDED.remark;

    INSERT INTO public.sys_user(user_id,dept_id,user_name,nick_name,user_type,email,phonenumber,sex,avatar,password,status,del_flag,pwd_update_date,create_by,create_time,update_by,update_time,remark,partner_name) VALUES
    (10001,101,'design_li',U&'\674e\660e\8fdc','00','limingyuan@qingdao.example','15810001001','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10002,101,'design_mgr_chen',U&'\9648\601d\8fdc','00','chensiyuan@qingdao.example','15810001002','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10003,112,'purchase_wang',U&'\738b\5609\8bda','00','wangjiacheng@qingdao.example','15810001003','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10004,112,'purchase_mgr_zhao',U&'\8d75\5b50\6db5','00','zhaozihan@qingdao.example','15810001004','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10005,100,'gm_liu',U&'\5218\5efa\56fd','00','liujianguo@qingdao.example','15810001005','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10006,114,'project_zhou',U&'\5468\542f\822a','00','zhouqihang@qingdao.example','15810001006','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10007,113,'warehouse_sun',U&'\5b59\6d77\5b81','00','sunhaining@qingdao.example','15810001007','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10008,105,'quality_he',U&'\4f55\96c5\5a77','00','heyating@qingdao.example','15810001008','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10009,102,'planner_lin',U&'\6797\5fd7\8fdc','00','linzhiyuan@qingdao.example','15810001009','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10010,117,'entrust_admin',U&'\9a6c\6587\535a','00','mawenbo@qingdao.example','15810001010','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\6743\9650\521d\59cb\5316\7528\6237\uff0c\521d\59cb\5bc6\7801123456',NULL),
    (10011,118,'supplier_hongxing',U&'\9752\5c9b\5b8f\5174\6cf0\8054\7cfb\4eba','00','hongxing@supplier.example','15810002001','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\4f9b\5e94\5546\8d26\53f7\uff0c\521d\59cb\5bc6\7801123456',U&'\9752\5c9b\5b8f\5174\6cf0\8054\7cfb\4eba'),
    (10012,118,'supplier_kebao',U&'\9752\5c9b\79d1\5b9d\8054\7cfb\4eba','00','kebao@supplier.example','15810002002','0','',v_pwd,'0','0',v_now,'admin',v_now,'admin',v_now,U&'\59d4\5916\4f9b\5e94\5546\8d26\53f7\uff0c\521d\59cb\5bc6\7801123456',U&'\9752\5c9b\79d1\5b9d\8054\7cfb\4eba')
    ON CONFLICT (user_id) DO UPDATE SET dept_id=EXCLUDED.dept_id, user_name=EXCLUDED.user_name, nick_name=EXCLUDED.nick_name,
        email=EXCLUDED.email, phonenumber=EXCLUDED.phonenumber, password=EXCLUDED.password, status='0', del_flag='0',
        pwd_update_date=EXCLUDED.pwd_update_date, update_by='admin', update_time=v_now, remark=EXCLUDED.remark, partner_name=EXCLUDED.partner_name;

    INSERT INTO public.sys_user_role(user_id,role_id) VALUES
    (1,1),(1,41),(10001,31),(10002,32),(10003,33),(10004,34),(10005,35),(10006,36),(10007,37),(10008,38),(10009,39),(10010,41),(10011,40),(10012,40)
    ON CONFLICT DO NOTHING;

    UPDATE public.sys_menu SET visible='0', status='0', update_by='admin', update_time=v_now
     WHERE menu_id=6212 OR parent_id=6212 OR parent_id IN (SELECT menu_id FROM public.sys_menu WHERE parent_id=6212);
    UPDATE public.sys_menu SET status='1', visible='0', update_by='admin', update_time=v_now WHERE menu_id=6213;

    WITH RECURSIVE t AS (
        SELECT menu_id FROM public.sys_menu WHERE menu_id = 6212
        UNION ALL SELECT m.menu_id FROM public.sys_menu m JOIN t ON m.parent_id = t.menu_id
    ) SELECT array_agg(menu_id) INTO v_entrust_all FROM t WHERE menu_id <> 6213;

    DELETE FROM public.sys_role_menu WHERE role_id BETWEEN 31 AND 41;

    -- Helper pattern: root menu plus selected menu descendants.
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 31, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9401,9402,9403,9404,9405,9483,9484,9460,9522]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 32, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9401,9402,9403,9404,9405,9420,9421,9422,9423,9424,9425,9426,9483,9484,9460,9522]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 33, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,2050,2051,2052,2053,2054,2055,2040,2041,2042,2043,2044,9401,9402,9403,9404,9405,9410,9411,9412,9413,9414,9500,9501,9502,9503,9504,9505,9420,9421,9422,9423,9424,9425,9426,9435,9436,9437,9438,9439,9470,9471,9472,9511,9512,9523,9522,9483,9484,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 34, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,2050,2051,2052,2053,2054,2055,2040,2041,2042,2043,2044,9401,9402,9403,9404,9405,9410,9411,9412,9413,9414,9500,9501,9502,9503,9504,9505,9420,9421,9422,9423,9424,9425,9426,9435,9436,9437,9438,9439,9470,9471,9472,9510,9511,9512,9523,9522,9483,9484,9460,9524,9493]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 35, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9401,9402,9420,9421,9426,9470,9471,9510,9523,9522]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 36, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9401,9402,9470,9471,9510,9523,9522,9483,9484,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 37, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9470,9471,9511,9512,9522,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 38, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9401,9402,9470,9471,9512,9521,9522,9523,9483,9484,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 39, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,2050,2051,2040,2041,9470,9471,9510,9523,9522,9483,9484,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 40, menu_id FROM public.sys_menu WHERE menu_id = ANY(ARRAY[6212,9440,9445,9446,9447,9448,9449,9490,9491,9492,9480,9481,9482,9494,9520,9495,9521,9483,9484,9460]);
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT 41, unnest(v_entrust_all);

    WITH RECURSIVE
    warehouse_roles AS (
        SELECT role_id
          FROM public.sys_role
         WHERE status = '0'
           AND del_flag = '0'
           AND (
               role_key IN ('entrust_warehouse_user', 'warehouse_user', 'warehouse_staff', 'warehouse_manager')
               OR role_name LIKE U&'%\4ed3\5e93\4eba\5458%'
           )
    ),
    target_menus AS (
        SELECT menu_id, parent_id
          FROM public.sys_menu
         WHERE status = '0'
           AND (
               perms IN (
                   'system:material:list',
                   'system:material:query',
                   'system:material:add',
                   'system:material:edit',
                   'system:material:remove',
                   'system:bom:list',
                   'system:mold:list',
                   'system:mold:query',
                   'system:part:list',
                   'system:part:query',
                   'master:supplier:list',
                   'purchase:order:list',
                   'purchase:supplierDelivery:list',
                   'purchase:supplierDelivery:query',
                   'system:outsourceBatch:list',
                   'system:outsourceBatch:query',
                   'material:inbound:list',
                   'material:inbound:query',
                   'material:inbound:add',
                   'material:inbound:edit',
                   'material:inbound:modifyDelivery',
                   'material:inbound:remove',
                   'warehouse:partInventory:list',
                   'warehouse:partInventory:query',
                   'warehouse:partInventory:add',
                   'warehouse:partInventory:edit',
                   'warehouse:partInventory:remove'
               )
               OR (
                   path IN ('semiFinishedInventory', 'finishedInventory')
                   AND component = 'warehouse/partInventory/index'
               )
           )
    ),
    menu_tree AS (
        SELECT menu_id, parent_id
          FROM target_menus
        UNION
        SELECT parent.menu_id, parent.parent_id
          FROM public.sys_menu parent
          JOIN menu_tree child
            ON child.parent_id = parent.menu_id
         WHERE parent.status = '0'
    )
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT warehouse_roles.role_id, menu_tree.menu_id
      FROM warehouse_roles
     CROSS JOIN menu_tree
     WHERE NOT EXISTS (
           SELECT 1
             FROM public.sys_role_menu existing
            WHERE existing.role_id = warehouse_roles.role_id
              AND existing.menu_id = menu_tree.menu_id
       );

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT page_role.role_id, confirm_menu.menu_id
      FROM public.sys_role_menu page_role
      JOIN public.sys_menu page_menu ON page_menu.menu_id = page_role.menu_id
      JOIN public.sys_menu confirm_menu ON confirm_menu.perms = 'entrust:arrivalConfirm:confirm'
     WHERE page_menu.perms = 'entrust:arrivalConfirm:list'
    ON CONFLICT DO NOTHING;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT inbound_role.role_id, inbound_menu.menu_id
      FROM public.sys_role_menu inbound_role
      JOIN public.sys_menu material_inbound_menu ON material_inbound_menu.menu_id = inbound_role.menu_id
      JOIN public.sys_menu inbound_menu ON inbound_menu.perms = 'entrust:arrivalConfirm:inbound'
     WHERE material_inbound_menu.perms = 'material:inbound:add'
    ON CONFLICT DO NOTHING;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT planner_role.role_id, message_menu.menu_id
      FROM public.sys_role planner_role
      JOIN public.sys_menu message_menu ON message_menu.perms = 'system:message:list'
     WHERE planner_role.status = '0'
       AND planner_role.del_flag = '0'
       AND (
            planner_role.role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
            OR planner_role.role_name LIKE U&'%\6392\4ea7%'
       )
    ON CONFLICT DO NOTHING;

    WITH RECURSIVE
    planner_roles AS (
        SELECT role_id
          FROM public.sys_role
         WHERE status = '0'
           AND del_flag = '0'
           AND (
               role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
               OR role_name LIKE U&'%\6392\4ea7%'
           )
    ),
    target_menus AS (
        SELECT menu_id, parent_id
         FROM public.sys_menu
         WHERE status = '0'
           AND perms IN (
               'system:mold:list',
               'system:mold:add',
               'system:mold:query',
               'production:workOrder:list',
               'production:workOrder:query',
               'production:workOrder:add'
           )
    ),
    menu_tree AS (
        SELECT menu_id, parent_id
          FROM target_menus
        UNION
        SELECT parent.menu_id, parent.parent_id
          FROM public.sys_menu parent
          JOIN menu_tree child
            ON child.parent_id = parent.menu_id
         WHERE parent.status = '0'
    )
    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT planner_roles.role_id, menu_tree.menu_id
      FROM planner_roles
     CROSS JOIN menu_tree
     WHERE NOT EXISTS (
           SELECT 1
             FROM public.sys_role_menu existing
            WHERE existing.role_id = planner_roles.role_id
              AND existing.menu_id = menu_tree.menu_id
       );

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT DISTINCT design_manager.role_id, approve_menu.menu_id
      FROM public.sys_role design_manager
      JOIN public.sys_menu approve_menu ON approve_menu.perms = 'design:order:approve'
     WHERE (
           design_manager.role_key IN ('design_manager', 'design_supervisor', 'design_director', 'entrust_design_manager')
           OR design_manager.role_name LIKE '%设计主管%'
       )
       AND design_manager.status = '0'
       AND design_manager.del_flag = '0'
    ON CONFLICT DO NOTHING;

    SELECT setval('public.sys_dept_dept_id_seq', GREATEST((SELECT COALESCE(MAX(dept_id), 1) FROM public.sys_dept), (SELECT last_value FROM public.sys_dept_dept_id_seq)), true);
    SELECT setval('public.sys_user_user_id_seq', GREATEST((SELECT COALESCE(MAX(user_id), 1) FROM public.sys_user), (SELECT last_value FROM public.sys_user_user_id_seq)), true);
    SELECT setval('public.sys_role_role_id_seq', GREATEST((SELECT COALESCE(MAX(role_id), 1) FROM public.sys_role), (SELECT last_value FROM public.sys_role_role_id_seq)), true);
END $$;

COMMIT;

-- Fix design supervisor permission for confirming design orders into purchase approval.
-- Repeatable: creates the action permission when missing and grants it without fixed menu IDs.

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '转采购审批', page.parent_id, 20, '#', '', '', '', 1, 0, 'F', '0', '0',
       'design:order:approve', '#', 'admin', now(), '', NULL, '设计主管确认设计订单并转采购审批'
FROM (
    SELECT COALESCE(
        (SELECT menu_id FROM public.sys_menu WHERE perms = 'design:order:list' ORDER BY menu_id LIMIT 1),
        0
    ) AS parent_id
) page
WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'design:order:approve');

UPDATE public.sys_menu approve_menu
   SET menu_name = '转采购审批',
       parent_id = CASE WHEN page.parent_id > 0 THEN page.parent_id ELSE approve_menu.parent_id END,
       order_num = 20,
       path = '#',
       component = '',
       query = '',
       route_name = '',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'F',
       visible = '0',
       status = '0',
       icon = '#',
       update_by = 'admin',
       update_time = now(),
       remark = '设计主管确认设计订单并转采购审批'
  FROM (
      SELECT COALESCE(
          (SELECT menu_id FROM public.sys_menu WHERE perms = 'design:order:list' ORDER BY menu_id LIMIT 1),
          0
      ) AS parent_id
  ) page
 WHERE approve_menu.perms = 'design:order:approve';

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT edit_role.role_id, approve_menu.menu_id
  FROM public.sys_role_menu edit_role
  JOIN public.sys_menu edit_menu
    ON edit_menu.menu_id = edit_role.menu_id
  JOIN public.sys_menu approve_menu
    ON approve_menu.perms = 'design:order:approve'
 WHERE edit_menu.perms = 'design:order:edit'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = edit_role.role_id
          AND existing.menu_id = approve_menu.menu_id
   );

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT design_manager.role_id, approve_menu.menu_id
  FROM public.sys_role design_manager
  JOIN public.sys_menu approve_menu
    ON approve_menu.perms = 'design:order:approve'
 WHERE (
       design_manager.role_key IN ('design_manager', 'design_supervisor', 'design_director', 'entrust_design_manager')
       OR design_manager.role_name LIKE '%设计主管%'
   )
   AND design_manager.status = '0'
   AND design_manager.del_flag = '0'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = design_manager.role_id
          AND existing.menu_id = approve_menu.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

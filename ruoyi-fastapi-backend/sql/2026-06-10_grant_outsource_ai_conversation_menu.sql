-- 为已有委外业务权限的角色补授「委外AI对话」菜单
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT r.role_id, m.menu_id
  FROM public.sys_role r
  JOIN public.sys_menu m ON m.perms = 'ai:procurementConversation:outsourceManager'
 WHERE m.visible = '0'
   AND m.status = '0'
   AND r.status = '0'
   AND r.role_key IN (
        'admin',
        'purchase_manager',
        'entrust_purchase_manager',
        'purchase_user',
        'entrust_purchaser',
        'production_leader',
        'warehouse_user'
   )
   AND NOT EXISTS (
        SELECT 1
          FROM public.sys_role_menu existing
         WHERE existing.role_id = r.role_id
           AND existing.menu_id = m.menu_id
   );

-- 兼容：若存在 outsource_manager 角色，也自动授权
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT r.role_id, m.menu_id
  FROM public.sys_role r
  JOIN public.sys_menu m ON m.perms = 'ai:procurementConversation:outsourceManager'
 WHERE m.visible = '0'
   AND m.status = '0'
   AND r.status = '0'
   AND r.role_key IN ('outsource_manager', 'outsource_supervisor', 'production_outsource_manager')
   AND NOT EXISTS (
        SELECT 1
          FROM public.sys_role_menu existing
         WHERE existing.role_id = r.role_id
           AND existing.menu_id = m.menu_id
   );

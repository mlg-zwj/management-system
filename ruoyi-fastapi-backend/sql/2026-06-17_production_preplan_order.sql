-- Production preplan orders, menu, and permissions.
-- Safe to run repeatedly on PostgreSQL.

BEGIN;

CREATE TABLE IF NOT EXISTS public.production_preplan_order (
    id bigserial PRIMARY KEY,
    preplan_no varchar(50) NOT NULL UNIQUE,
    project_id bigint,
    project_no varchar(50),
    mold_id bigint,
    mold_no varchar(50),
    mold_name varchar(200),
    part_id bigint,
    part_no varchar(50),
    part_name varchar(200),
    quantity numeric(10, 3) NOT NULL DEFAULT 0,
    process_id bigint,
    process_name varchar(200),
    plan_hours numeric(10, 2),
    reserve_hours numeric(10, 2),
    planned_due_time timestamp,
    material_status varchar(32) NOT NULL DEFAULT 'pending_material',
    material_eta timestamp,
    material_arrival_at timestamp,
    status varchar(32) NOT NULL DEFAULT 'pending_material',
    converted_work_order_id bigint,
    converted_work_order_no varchar(50),
    remote_demand_name varchar(100),
    remote_sync_status varchar(32),
    remote_sync_message text,
    last_synced_at timestamp,
    discard_reason text,
    remark text,
    created_by bigint,
    updated_by bigint,
    created_at timestamp DEFAULT now(),
    updated_at timestamp DEFAULT now(),
    is_deleted smallint DEFAULT 0
);

COMMENT ON TABLE public.production_preplan_order IS '预排产工单';
COMMENT ON COLUMN public.production_preplan_order.material_status IS '物料状态：pending_material-待到料 partial-部分到料 arrived-已到料 delayed-延期';
COMMENT ON COLUMN public.production_preplan_order.status IS '预排产工单状态：pending_material-待到料 preplanned-已同步预排产 converted-已转正式 discarded-已废弃';
COMMENT ON COLUMN public.production_preplan_order.remote_sync_status IS '排产系统同步状态：pending-待同步 synced-已同步 failed-失败 discarded-废弃';

ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS material_arrival_at timestamp;
ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS status varchar(32) NOT NULL DEFAULT 'pending_material';
ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS last_synced_at timestamp;
ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS discard_reason text;

CREATE INDEX IF NOT EXISTS idx_production_preplan_order_status
    ON public.production_preplan_order (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_production_preplan_order_part
    ON public.production_preplan_order (part_id, status);
CREATE INDEX IF NOT EXISTS idx_production_preplan_order_mold
    ON public.production_preplan_order (mold_id);

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

UPDATE public.sys_menu
   SET menu_name = '生产工单',
       update_by = 'admin',
       update_time = now()
 WHERE perms = 'production:workOrder:list'
   AND menu_name IN ('工单管理', '工单列表');

WITH parent_menu AS (
    SELECT COALESCE(
        (SELECT parent_id
           FROM public.sys_menu
          WHERE perms = 'production:workOrder:list'
          ORDER BY menu_id
          LIMIT 1),
        (SELECT menu_id
           FROM public.sys_menu
          WHERE menu_name = '生产管理'
            AND menu_type = 'M'
          ORDER BY menu_id
          LIMIT 1),
        0
    ) AS parent_id
)
INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '预排产工单', parent_id, 2,
       'preplanOrder', 'production/preplanOrder/index', '', 'PreplanOrder',
       1, 0, 'C', '0', '0', 'production:preplanOrder:list', 'list',
       'admin', now(), '', NULL, '物料未齐套时基于工艺路线下达预排产任务'
  FROM parent_menu
 WHERE NOT EXISTS (
       SELECT 1 FROM public.sys_menu WHERE perms = 'production:preplanOrder:list'
   );

WITH parent_menu AS (
    SELECT COALESCE(
        (SELECT parent_id
           FROM public.sys_menu
          WHERE perms = 'production:workOrder:list'
          ORDER BY menu_id
          LIMIT 1),
        (SELECT menu_id
           FROM public.sys_menu
          WHERE menu_name = '生产管理'
            AND menu_type = 'M'
          ORDER BY menu_id
          LIMIT 1),
        0
    ) AS parent_id
)
UPDATE public.sys_menu page
   SET menu_name = '预排产工单',
       parent_id = parent_menu.parent_id,
       order_num = 2,
       path = 'preplanOrder',
       component = 'production/preplanOrder/index',
       query = '',
       route_name = 'PreplanOrder',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'C',
       visible = '0',
       status = '0',
       icon = 'list',
       update_by = 'admin',
       update_time = now(),
       remark = '物料未齐套时基于工艺路线下达预排产任务'
  FROM parent_menu
 WHERE page.perms = 'production:preplanOrder:list';

WITH page AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'production:preplanOrder:list'
     ORDER BY menu_id
     LIMIT 1
),
buttons(menu_name, order_num, perms, remark) AS (
    VALUES
        ('查询预排产工单', 1, 'production:preplanOrder:query', '查询预排产工单与候选零件'),
        ('新建预排产工单', 2, 'production:preplanOrder:add', '下达预排产工单'),
        ('同步排产系统', 3, 'production:preplanOrder:sync', '同步预排产工单到排产系统'),
        ('废弃预排产工单', 4, 'production:preplanOrder:discard', '废弃预排产工单'),
        ('转正式工单', 5, 'production:preplanOrder:convert', '预留预排产转正式工单权限')
)
INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), buttons.menu_name, page.menu_id, buttons.order_num,
       '#', '', '', '', 1, 0, 'F', '0', '0', buttons.perms, '#',
       'admin', now(), '', NULL, buttons.remark
  FROM page
 CROSS JOIN buttons
 WHERE NOT EXISTS (
       SELECT 1 FROM public.sys_menu existing WHERE existing.perms = buttons.perms
   );

WITH page AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'production:preplanOrder:list'
     ORDER BY menu_id
     LIMIT 1
),
buttons(menu_name, order_num, perms, remark) AS (
    VALUES
        ('查询预排产工单', 1, 'production:preplanOrder:query', '查询预排产工单与候选零件'),
        ('新建预排产工单', 2, 'production:preplanOrder:add', '下达预排产工单'),
        ('同步排产系统', 3, 'production:preplanOrder:sync', '同步预排产工单到排产系统'),
        ('废弃预排产工单', 4, 'production:preplanOrder:discard', '废弃预排产工单'),
        ('转正式工单', 5, 'production:preplanOrder:convert', '预留预排产转正式工单权限')
)
UPDATE public.sys_menu menu
   SET menu_name = buttons.menu_name,
       parent_id = page.menu_id,
       order_num = buttons.order_num,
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
       remark = buttons.remark
  FROM page, buttons
 WHERE menu.perms = buttons.perms;

WITH source_roles AS (
    SELECT DISTINCT rm.role_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu menu
        ON menu.menu_id = rm.menu_id
     WHERE menu.perms = 'production:workOrder:list'
),
target_menus AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms IN (
           'production:preplanOrder:list',
           'production:preplanOrder:query',
           'production:preplanOrder:add',
           'production:preplanOrder:sync',
           'production:preplanOrder:discard',
           'production:preplanOrder:convert'
       )
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT source_roles.role_id, target_menus.menu_id
  FROM source_roles
 CROSS JOIN target_menus
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = source_roles.role_id
          AND existing.menu_id = target_menus.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

COMMIT;

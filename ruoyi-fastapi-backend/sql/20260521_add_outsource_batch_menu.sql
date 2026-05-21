-- 委外批次第二阶段：生产管理菜单与权限

INSERT INTO "public"."sys_menu" VALUES
(2050, '委外批次', 6000, 10, 'outsourceBatch', 'production/outsourceBatch/index', '', '', 1, 0, 'C', '0', '0', 'system:outsourceBatch:list', 'guide', 'admin', '2026-05-21 00:00:00', '', NULL, '委外批次菜单')
ON CONFLICT (menu_id) DO NOTHING;

INSERT INTO "public"."sys_menu" VALUES
(2051, '委外批次查询', 2050, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:query', '#', 'admin', '2026-05-21 00:00:00', '', NULL, ''),
(2052, '委外批次新增', 2050, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:add', '#', 'admin', '2026-05-21 00:00:00', '', NULL, ''),
(2053, '委外批次修改', 2050, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:edit', '#', 'admin', '2026-05-21 00:00:00', '', NULL, ''),
(2054, '委外批次删除', 2050, 4, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:remove', '#', 'admin', '2026-05-21 00:00:00', '', NULL, ''),
(2055, '委外批次导出', 2050, 5, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:export', '#', 'admin', '2026-05-21 00:00:00', '', NULL, '')
ON CONFLICT (menu_id) DO NOTHING;

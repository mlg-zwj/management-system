BEGIN;

INSERT INTO "public"."sys_menu"
SELECT 6080, '物料出库', 5000, 9, 'outbound', 'warehouse/outbound/index', '', '', 1, 0, 'C', '0', '0', 'material:outbound:list', 'shopping', 'admin', now(), '', NULL, '物料出库菜单'
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6080);

INSERT INTO "public"."sys_menu"
SELECT 6081, '物料出库查询', 6080, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'material:outbound:query', '#', 'admin', now(), '', NULL, ''
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6081);

INSERT INTO "public"."sys_menu"
SELECT 6082, '物料出库新增', 6080, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'material:outbound:add', '#', 'admin', now(), '', NULL, ''
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6082);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6080
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6080);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6081
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6081);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6082
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6082);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6080
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6080);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6081
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6081);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6082
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6082);

COMMIT;

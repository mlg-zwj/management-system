-- 下线零件程序单需求表（直接删除）
-- 说明：
-- 1) 代码层已移除 part_nc_requirement 对外接口与统计字段依赖。
-- 2) 执行后将无法从数据库恢复该表数据，请先确认已完成备份。

DROP TABLE IF EXISTS public.part_nc_requirement CASCADE;
DROP TABLE IF EXISTS public.part_nc_requirement_legacy_20260414 CASCADE;

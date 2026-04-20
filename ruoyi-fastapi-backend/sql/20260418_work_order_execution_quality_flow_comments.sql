-- 工单执行口径调整说明
-- 1. 本脚本不变更表结构，只更新字段注释
-- 2. 新口径为：开工 / 完工 / 质检 / 暂停
-- 3. work_order 新增执行状态 5-待质检
-- 4. work_report 新增执行类型 5-质检，保留 2-报工 仅兼容历史数据

COMMENT ON COLUMN public.work_order.status IS '执行状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已取消，5-待质检';
COMMENT ON COLUMN public.work_order.completed_quantity IS '累计完工数量';
COMMENT ON COLUMN public.work_order.qualified_quantity IS '累计合格数量';
COMMENT ON COLUMN public.work_order.unqualified_quantity IS '累计不合格数量';
COMMENT ON COLUMN public.work_order.actual_start_time IS '实际开工时间';
COMMENT ON COLUMN public.work_order.actual_end_time IS '实际完工时间';

COMMENT ON COLUMN public.work_report.report_type IS '执行类型：1-开工，2-报工(历史保留)，3-完工，4-暂停，5-质检';
COMMENT ON COLUMN public.work_report.report_quantity IS '本次数量（完工数量或质检数量）';
COMMENT ON COLUMN public.work_report.qualified_quantity IS '本次质检合格数量';
COMMENT ON COLUMN public.work_report.unqualified_quantity IS '本次质检不合格数量';
COMMENT ON COLUMN public.work_report.start_time IS '动作开始时间';
COMMENT ON COLUMN public.work_report.end_time IS '动作结束时间';
COMMENT ON COLUMN public.material.stock_quantity IS '可用库存数量；下达工单时直接扣减，不采用先占用后扣减口径';

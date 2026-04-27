-- 工单报工快照字段补充
-- 目的：
-- 1. 在 work_report 表落库模具号 / 零件号 / 零件名称
-- 2. 回填历史报工记录，避免列表完全依赖工单关联
-- 3. 同步执行类型注释：4 = 已关闭

ALTER TABLE work_report ADD COLUMN IF NOT EXISTS mold_no VARCHAR(100);
ALTER TABLE work_report ADD COLUMN IF NOT EXISTS part_no VARCHAR(100);
ALTER TABLE work_report ADD COLUMN IF NOT EXISTS part_name VARCHAR(200);

COMMENT ON COLUMN work_report.mold_no IS '模具号';
COMMENT ON COLUMN work_report.part_no IS '零件号';
COMMENT ON COLUMN work_report.part_name IS '零件名称';
COMMENT ON COLUMN work_report.report_type IS '执行类型：1-开工，2-报工(历史保留)，3-完工，4-关闭，5-质检';

UPDATE work_report wr
SET
    mold_no = COALESCE(NULLIF(wr.mold_no, ''), wo.mold_no),
    part_no = COALESCE(NULLIF(wr.part_no, ''), wo.part_no),
    part_name = COALESCE(NULLIF(wr.part_name, ''), wo.part_name)
FROM work_order wo
WHERE wo.id = wr.order_id
  AND (
      wr.mold_no IS NULL OR wr.mold_no = ''
      OR wr.part_no IS NULL OR wr.part_no = ''
      OR wr.part_name IS NULL OR wr.part_name = ''
  );

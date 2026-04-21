-- 采购申请按“模具 -> 零件 -> 物料”查询时使用
-- 现有表字段已具备 part_id / part_name，无需新增列
-- 这里补充查询索引，减少按模具、零件筛 BOM 和零件列表时的扫描成本

CREATE INDEX IF NOT EXISTS idx_bom_mold_part_active
ON public.bom USING btree (mold_id, part_id)
WHERE is_deleted = 0;

CREATE INDEX IF NOT EXISTS idx_part_mold_active
ON public.part USING btree (mold_id)
WHERE is_deleted = 0;

-- 委外加工商：分类→工序 初始映射（可重复执行）
-- 执行后请运行 scripts/seed_category_process_mapping.py 或在前端点击「同步所有供应商能力」

INSERT INTO entrust_category_process_mapping (category_name, process_code_ids, is_active, remark)
SELECT '全加工零件', COALESCE(jsonb_agg(id ORDER BY id), '[]'::jsonb), 1, '系统初始化：全部工序'
FROM entrust_process_codes WHERE is_active = 1
ON CONFLICT (category_name) DO UPDATE SET
  process_code_ids = EXCLUDED.process_code_ids,
  is_active = 1,
  remark = EXCLUDED.remark,
  updated_at = NOW();

INSERT INTO entrust_category_process_mapping (category_name, process_code_ids, is_active, remark)
SELECT v.category_name, jsonb_build_array(p.id), 1, '系统初始化'
FROM (VALUES
  ('快丝', '快丝'),
  ('中丝', '中丝'),
  ('慢丝', '慢丝'),
  ('快走丝', '快丝'),
  ('中走丝', '中丝'),
  ('慢走丝', '慢丝'),
  ('沙迪克慢丝', '慢丝'),
  ('沙迪克慢丝（较贵）', '慢丝'),
  ('沙迪克慢丝(较贵)', '慢丝'),
  ('沙迪克慢丝（收费）', '慢丝'),
  ('沙迪克慢丝(收费)', '慢丝'),
  ('小磨床', '小磨床')
) AS v(category_name, process_name)
JOIN entrust_process_codes p ON p.name = v.process_name AND p.is_active = 1
ON CONFLICT (category_name) DO UPDATE SET
  process_code_ids = EXCLUDED.process_code_ids,
  is_active = 1,
  remark = EXCLUDED.remark,
  updated_at = NOW();

CREATE OR REPLACE VIEW public.v_subgraphs_by_part_name AS
SELECT *
FROM public.subgraphs
ORDER BY
    COALESCE(part_name, ''),
    COALESCE(part_code, ''),
    subgraph_id;

-- 用法：
-- SELECT * FROM public.v_subgraphs_by_part_name;
-- 这样查看时，相同零件名称会排在一起。

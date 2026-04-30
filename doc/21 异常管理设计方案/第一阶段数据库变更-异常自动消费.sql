-- 第一阶段：异常自动消费索引
-- 说明：
-- 1. 仅用于提升共享异常库中“工单重排 + open”记录的扫描效率
-- 2. 适用于 PostgreSQL

CREATE INDEX IF NOT EXISTS idx_pe_open_reschedule
ON public.production_exception (id, created_at)
WHERE handle_type = 'work_order_reschedule'
  AND status = 'open'
  AND work_id IS NOT NULL
  AND work_id <> '';

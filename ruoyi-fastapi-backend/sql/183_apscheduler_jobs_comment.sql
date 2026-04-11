BEGIN;

COMMENT ON TABLE "public"."apscheduler_jobs" IS 'APScheduler 任务持久化表，用于保存定时任务定义、下次执行时间和序列化任务状态';
COMMENT ON COLUMN "public"."apscheduler_jobs"."id" IS '任务唯一标识';
COMMENT ON COLUMN "public"."apscheduler_jobs"."next_run_time" IS '下次执行时间时间戳，用于调度器扫描待执行任务';
COMMENT ON COLUMN "public"."apscheduler_jobs"."job_state" IS '任务序列化状态数据，包含触发器、执行器、参数等信息';

COMMIT;

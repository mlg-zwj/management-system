BEGIN;

COMMENT ON TABLE "public"."repair_order_plan" IS '返修单维修方案表';
COMMENT ON TABLE "public"."repair_order_review" IS '返修单审核记录表';
COMMENT ON TABLE "public"."repair_order_progress" IS '返修单进度反馈表';
COMMENT ON TABLE "public"."repair_order_acceptance" IS '返修单验收记录表';
COMMENT ON TABLE "public"."repair_order_action_log" IS '返修单操作日志表';

COMMIT;

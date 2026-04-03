-- 第三阶段：统一消息中心已读记录表
-- 执行日期：2026-04-03

CREATE TABLE IF NOT EXISTS "public"."sys_notice_read" (
  "id" bigserial PRIMARY KEY,
  "notice_id" int8 NOT NULL,
  "user_id" int8 NOT NULL,
  "read_time" timestamp(6) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE "public"."sys_notice_read" IS '用户消息已读记录表';
COMMENT ON COLUMN "public"."sys_notice_read"."id" IS '主键';
COMMENT ON COLUMN "public"."sys_notice_read"."notice_id" IS '消息ID';
COMMENT ON COLUMN "public"."sys_notice_read"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_notice_read"."read_time" IS '已读时间';

CREATE UNIQUE INDEX IF NOT EXISTS "uk_sys_notice_read_notice_user"
ON "public"."sys_notice_read" ("notice_id", "user_id");

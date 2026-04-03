-- 第三阶段：业务消息通用已读记录表
-- 执行日期：2026-04-03

CREATE TABLE IF NOT EXISTS "public"."sys_message_read" (
  "id" bigserial PRIMARY KEY,
  "message_source" varchar(50) NOT NULL,
  "message_id" int8 NOT NULL,
  "user_id" int8 NOT NULL,
  "read_time" timestamp(6) NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE "public"."sys_message_read" IS '业务消息已读记录表';
COMMENT ON COLUMN "public"."sys_message_read"."id" IS '主键';
COMMENT ON COLUMN "public"."sys_message_read"."message_source" IS '消息来源';
COMMENT ON COLUMN "public"."sys_message_read"."message_id" IS '消息ID';
COMMENT ON COLUMN "public"."sys_message_read"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_message_read"."read_time" IS '已读时间';

CREATE UNIQUE INDEX IF NOT EXISTS "uk_sys_message_read_source_message_user"
ON "public"."sys_message_read" ("message_source", "message_id", "user_id");

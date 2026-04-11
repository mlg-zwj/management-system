BEGIN;

COMMENT ON TABLE "public"."resourceskill" IS '资源技能关联表，用于维护资源可执行技能/工序的绑定关系';
COMMENT ON COLUMN "public"."resourceskill"."id" IS '主键';
COMMENT ON COLUMN "public"."resourceskill"."resource_id" IS '资源编码，对应 resource.name';
COMMENT ON COLUMN "public"."resourceskill"."skill_id" IS '技能/工序编码，对应 skill.name';
COMMENT ON COLUMN "public"."resourceskill"."priority" IS '优先级，值越小越优先';
COMMENT ON COLUMN "public"."resourceskill"."effective_start" IS '生效开始时间';
COMMENT ON COLUMN "public"."resourceskill"."effective_end" IS '生效结束时间';
COMMENT ON COLUMN "public"."resourceskill"."source" IS '来源';
COMMENT ON COLUMN "public"."resourceskill"."lastmodified" IS '最后修改时间';

COMMIT;

/*
 Navicat Premium Dump SQL

 Source Server         : 178
 Source Server Type    : PostgreSQL
 Source Server Version : 180003 (180003)
 Source Host           : 192.168.1.178:5432
 Source Catalog        : postgres
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 180003 (180003)
 File Encoding         : 65001

 Date: 07/04/2026 17:55:39
*/


-- ----------------------------
-- Table structure for operationplan
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationplan";
CREATE TABLE "public"."operationplan" (
  "reference" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "status" varchar COLLATE "pg_catalog"."default",
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8) NOT NULL,
  "color" numeric(20,8),
  "startdate" timestamptz(6),
  "enddate" timestamptz(6),
  "criticality" numeric(20,8),
  "delay" interval(6),
  "due" timestamptz(6),
  "name" varchar COLLATE "pg_catalog"."default",
  "project_id" varchar COLLATE "pg_catalog"."default",
  "mold_id" varchar COLLATE "pg_catalog"."default",
  "destination_id" varchar COLLATE "pg_catalog"."default",
  "gongdan_id" varchar COLLATE "pg_catalog"."default",
  "location_id" varchar COLLATE "pg_catalog"."default",
  "operation_id" varchar COLLATE "pg_catalog"."default",
  "origin_id" varchar COLLATE "pg_catalog"."default",
  "plan" jsonb,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "batch" varchar COLLATE "pg_catalog"."default",
  "quantity_completed" numeric(20,8),
  "remark" varchar COLLATE "pg_catalog"."default",
  "forecast" varchar COLLATE "pg_catalog"."default",
  "actual_start" timestamptz(6),
  "actual_end" timestamptz(6),
  "schedule_type" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'auto'::character varying,
  "is_locked" bool DEFAULT false,
  "locked_by" varchar(100) COLLATE "pg_catalog"."default",
  "locked_reason" varchar(255) COLLATE "pg_catalog"."default",
  "operator" varchar(100) COLLATE "pg_catalog"."default",
  "quantity_qualified" numeric,
  "quantity_unqualified" numeric,
  "check_status" int2 DEFAULT 0,
  "result_status" int2 DEFAULT 0,
  "is_outsourced" bool DEFAULT false,
  "outsource_id" varchar(32) COLLATE "pg_catalog"."default",
  "manual_notes" text COLLATE "pg_catalog"."default",
  "repair_count" int4 DEFAULT 0
)
;

-- ----------------------------
-- Records of operationplan
-- ----------------------------
INSERT INTO "public"."operationplan" VALUES ('MO-75622', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-04-07 11:41:00+08', '2026-04-07 12:41:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, 'W260040', NULL, 'M260040.P3-型腔-005 CNC开粗', NULL, NULL, 'gen', '2026-04-07 17:41:12.965074+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75623', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-25 02:34:27+08', '2027-03-25 07:10:27+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040M260040.P3', NULL, NULL, NULL, 'M260040.P3-型腔-005 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75626', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-01 18:43:00+08', '2026-10-01 19:55:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040M260040.P3', NULL, NULL, NULL, 'M260040.P3-型腔-005 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75628', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-18 04:03:00+08', '2027-03-18 06:27:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-型腔-005 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75696', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-01-16 07:46:43+08', '2027-01-16 12:22:43+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-嵌件-016 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75700', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-02-14 20:01:00+08', '2027-02-14 22:19:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-嵌件-016 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75701', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2028-02-09 04:56:56+08', '2028-02-09 11:38:56+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-嵌件-016 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75703', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2026-10-02 03:31:00+08', '2026-10-02 04:25:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-嵌件-016 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75769', NULL, 'proposed', 'MO', 1.00000000, NULL, '2028-02-11 16:41:01+08', '2028-02-11 19:11:01+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-027 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75770', NULL, 'proposed', 'MO', 1.00000000, NULL, '2028-02-09 17:01:56+08', '2028-02-10 01:37:56+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-027 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75774', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-02-14 23:02:00+08', '2027-02-15 01:38:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-027 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75775', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2026-10-03 00:05:00+08', '2026-10-03 02:53:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-027 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75795', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2027-01-11 06:27:33+08', '2027-01-11 11:21:33+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-冲头-031 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75796', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-19 15:39:00+08', '2027-03-19 18:51:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-冲头-031 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75798', NULL, 'proposed', 'MO', 1.00000000, NULL, '2028-02-11 20:41:01+08', '2028-02-12 08:23:01+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-冲头-031 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75799', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-02 22:03:00+08', '2026-10-02 23:51:00+08', NULL, NULL, NULL, NULL, 'M260040', 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-冲头-031 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75844', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-01-12 01:48:41+08', '2027-01-12 06:54:41+08', NULL, NULL, NULL, NULL, NULL, 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-038 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75845', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2028-02-10 15:17:56+08', '2028-02-10 21:11:56+08', NULL, NULL, NULL, NULL, NULL, 'M260040.P3', NULL, NULL, NULL, 'M260040.P3-斜楔-038 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75846', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-19 08:43:00+08', '2027-03-19 11:25:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜楔-038 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75847', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-02 09:29:00+08', '2026-10-02 12:17:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜楔-038 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75872', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2027-02-15 11:39:00+08', '2027-02-15 13:09:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-成型块-042 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75873', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2027-03-26 02:14:27+08', '2027-03-26 13:20:27+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-成型块-042 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75876', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-03 07:28:00+08', '2026-10-03 09:28:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-成型块-042 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75871', NULL, 'proposed', 'MO', 1.00000000, NULL, '2037-05-16 13:44:07.621+08', '2037-05-16 18:20:07.621+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-成型块-042 CNC开粗', NULL, NULL, 'gen', '2026-04-01 09:50:35.788203+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75940', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-04-07 11:19:00+08', '2026-04-07 12:19:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凹模-053 CNC开粗', NULL, NULL, 'gen', '2026-04-07 17:19:03.52084+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75941', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-04-07 12:19:00+08', '2026-04-07 13:19:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凹模-053 CNC精铣', NULL, NULL, 'gen', '2026-04-07 17:19:03.52084+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75943', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-04-07 13:19:00+08', '2026-04-07 14:19:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凹模-053 大水磨', NULL, NULL, 'gen', '2026-04-07 17:19:03.52084+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75946', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-04-07 14:19:00+08', '2026-04-07 15:19:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凹模-053 小磨床', NULL, NULL, 'gen', '2026-04-07 17:19:03.52084+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75956', NULL, 'proposed', 'MO', 1.00000000, NULL, '2028-02-13 19:00:01+08', '2028-02-13 21:24:01+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凸模-055 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75957', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-28 18:04:28+08', '2027-03-28 23:10:28+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凸模-055 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75959', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-02-15 20:07:00+08', '2027-02-15 23:25:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凸模-055 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75961', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-03 10:23:00+08', '2026-10-03 12:53:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-凸模-055 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75964', NULL, 'proposed', 'MO', 1.00000000, NULL, '2028-02-11 13:30:56+08', '2028-02-11 20:42:56+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜导柱-056 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75966', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-23 20:11:26+08', '2027-03-24 07:23:26+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜导柱-056 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75968', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2027-02-15 20:54:00+08', '2027-02-16 00:06:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜导柱-056 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-75969', NULL, 'proposed', 'MO', 1.00000000, NULL, '2026-10-03 12:43:00+08', '2026-10-03 14:55:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-斜导柱-056 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.117141+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-76048', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-01-17 20:21:44+08', '2027-01-18 01:27:44+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-脱料板-068 CNC开粗', NULL, NULL, 'gen', '2026-03-24 11:07:45.354303+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-76050', NULL, 'proposed', 'MO', 1.00000000, NULL, '2027-03-24 08:23:26+08', '2027-03-24 15:47:26+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-脱料板-068 CNC精铣', NULL, NULL, 'gen', '2026-03-24 11:07:45.354303+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-76052', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2027-03-20 18:56:00+08', '2027-03-20 22:08:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-脱料板-068 大水磨', NULL, NULL, 'gen', '2026-03-24 11:07:45.354303+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);
INSERT INTO "public"."operationplan" VALUES ('MO-76053', NULL, 'confirmed', 'MO', 1.00000000, NULL, '2026-10-02 22:13:00+08', '2026-10-02 23:01:00+08', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'M260040.P3-脱料板-068 小磨床', NULL, NULL, 'gen', '2026-03-24 11:07:45.354303+08', NULL, NULL, NULL, NULL, NULL, NULL, 'auto', 'f', NULL, NULL, NULL, NULL, NULL, 0, 0, 'f', NULL, NULL, 0);

-- ----------------------------
-- Indexes structure for table operationplan
-- ----------------------------
CREATE INDEX "operationplan_batch_7b1fb8c0" ON "public"."operationplan" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_batch_7b1fb8c0_like" ON "public"."operationplan" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_demand_id_a7eb4f8e" ON "public"."operationplan" USING btree (
  "project_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_destination_id_0d6c8967" ON "public"."operationplan" USING btree (
  "destination_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_enddate_0e3b28fa" ON "public"."operationplan" USING btree (
  "enddate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_forecast_e834ee69" ON "public"."operationplan" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_forecast_e834ee69_like" ON "public"."operationplan" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_item_id_72b4e129" ON "public"."operationplan" USING btree (
  "gongdan_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_lastmodified_d029ce29" ON "public"."operationplan" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_location_id_4d4d4500" ON "public"."operationplan" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_name_c3328bd1" ON "public"."operationplan" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_name_c3328bd1_like" ON "public"."operationplan" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_operation_id_69023c92" ON "public"."operationplan" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_origin_id_51456690" ON "public"."operationplan" USING btree (
  "origin_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_owner_id_ebfd6581" ON "public"."operationplan" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_reference_cf6ec407_like" ON "public"."operationplan" USING btree (
  "reference" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_source_dd93f249" ON "public"."operationplan" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_source_dd93f249_like" ON "public"."operationplan" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_startdate_f17558d8" ON "public"."operationplan" USING btree (
  "startdate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_supplier_id_baa403a2" ON "public"."operationplan" USING btree (
  "mold_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_type_7f5a4a83" ON "public"."operationplan" USING btree (
  "type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_type_7f5a4a83_like" ON "public"."operationplan" USING btree (
  "type" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table operationplan
-- ----------------------------
ALTER TABLE "public"."operationplan" ADD CONSTRAINT "operationplan_pkey" PRIMARY KEY ("reference");

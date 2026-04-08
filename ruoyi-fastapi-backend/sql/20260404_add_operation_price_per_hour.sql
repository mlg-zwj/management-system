ALTER TABLE "public"."operation"
  ADD COLUMN IF NOT EXISTS "price_per_hour" numeric(10,2);

COMMENT ON COLUMN "public"."operation"."price_per_hour" IS '单价/小时';

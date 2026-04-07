-- Pre-import fix for importing resource rows from `171 - 副本.sql`
-- `resource.available_id` references `calendar.name`.
-- The old resource seed contains values like `default` and `委外`,
-- so make sure those calendars exist before importing.

INSERT INTO public.calendar (name, defaultvalue, description, category, subcategory, source)
SELECT 'default', 1.00000000, '默认资源日历', NULL, NULL, '171_import_fix'
WHERE NOT EXISTS (
  SELECT 1 FROM public.calendar WHERE name = 'default'
);

INSERT INTO public.calendar (name, defaultvalue, description, category, subcategory, source)
SELECT '委外', 1.00000000, '委外资源日历', NULL, NULL, '171_import_fix'
WHERE NOT EXISTS (
  SELECT 1 FROM public.calendar WHERE name = '委外'
);

-- Optional verification
SELECT name, defaultvalue, description
FROM public.calendar
WHERE name IN ('default', '委外')
ORDER BY name;

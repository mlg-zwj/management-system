ALTER TABLE public.operation
    ADD COLUMN IF NOT EXISTS supports_face_detail SMALLINT DEFAULT 0;

ALTER TABLE public.operation
    ADD COLUMN IF NOT EXISTS requires_face_detail SMALLINT DEFAULT 0;

COMMENT ON COLUMN public.operation.supports_face_detail IS '是否支持按面配置（0否 1是）';
COMMENT ON COLUMN public.operation.requires_face_detail IS '是否必须按面配置（0否 1是）';

UPDATE public.operation
SET supports_face_detail = COALESCE(supports_face_detail, 0),
    requires_face_detail = COALESCE(requires_face_detail, 0);

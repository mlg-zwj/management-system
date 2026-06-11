from datetime import datetime
from typing import Any

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.design_order_draft_do import DesignOrderDraft
from module_admin.entity.vo.design_order_draft_vo import DesignOrderDraftPageQueryModel


class DesignOrderDraftDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS public.design_order_draft (
                id bigserial PRIMARY KEY,
                draft_no varchar(50) NOT NULL UNIQUE,
                session_id bigint,
                legacy_request_id bigint,
                legacy_request_no varchar(50),
                mold_code varchar(100),
                sheet_type varchar(50) NOT NULL,
                file_name varchar(255),
                parsed_payload_json text NOT NULL,
                tech_requirements_json text,
                design_order_type varchar(50),
                design_order_sub_type varchar(50),
                urgency_level varchar(20),
                expected_date timestamp,
                status varchar(32) NOT NULL DEFAULT 'pending',
                approval_user_id bigint,
                approval_user_name varchar(50),
                approval_time timestamp,
                reject_reason text,
                converted_request_id bigint,
                converted_request_no varchar(50),
                remark text,
                created_by bigint,
                updated_by bigint,
                created_at timestamp DEFAULT now(),
                updated_at timestamp DEFAULT now(),
                is_deleted smallint DEFAULT 0
            )
        """))
        await db.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_design_order_draft_status ON public.design_order_draft (status, created_at)"
        ))
        await db.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_design_order_draft_mold ON public.design_order_draft (mold_code)"
        ))
        await db.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_design_order_draft_session ON public.design_order_draft (session_id)"
        ))
        await db.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_design_order_draft_converted_request "
            "ON public.design_order_draft (converted_request_id)"
        ))
        cls._schema_ready = True

    @classmethod
    async def generate_draft_no(cls, db: AsyncSession) -> str:
        await cls.ensure_schema(db)
        prefix = datetime.now().strftime("DOD%Y%m%d%H%M%S")
        last_no = (
            await db.execute(
                select(DesignOrderDraft.draft_no)
                .where(DesignOrderDraft.draft_no.like(f"{prefix}%"))
                .order_by(DesignOrderDraft.draft_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if not last_no:
            return prefix
        suffix = str(last_no).replace(prefix, "", 1)
        if suffix.isdigit():
            return f"{prefix}{int(suffix) + 1:02d}"
        return f"{prefix}01"

    @classmethod
    async def add_draft(cls, db: AsyncSession, payload: dict[str, Any]) -> DesignOrderDraft:
        await cls.ensure_schema(db)
        db_obj = DesignOrderDraft(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def get_draft_by_id(cls, db: AsyncSession, draft_id: int) -> DesignOrderDraft | None:
        await cls.ensure_schema(db)
        row = await db.execute(
            select(DesignOrderDraft).where(
                DesignOrderDraft.id == int(draft_id),
                DesignOrderDraft.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def get_draft_by_no(cls, db: AsyncSession, draft_no: str) -> DesignOrderDraft | None:
        await cls.ensure_schema(db)
        row = await db.execute(
            select(DesignOrderDraft).where(
                DesignOrderDraft.draft_no == str(draft_no),
                DesignOrderDraft.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_drafts(
        cls,
        db: AsyncSession,
        query_object: DesignOrderDraftPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[DesignOrderDraft]:
        await cls.ensure_schema(db)
        keyword = str(getattr(query_object, "keyword", "") or "").strip()
        query = (
            select(DesignOrderDraft)
            .where(
                DesignOrderDraft.draft_no.like(f"%{getattr(query_object, 'draft_no', '')}%")
                if getattr(query_object, "draft_no", None)
                else True,
                DesignOrderDraft.mold_code.like(f"%{getattr(query_object, 'mold_code', '')}%")
                if getattr(query_object, "mold_code", None)
                else True,
                DesignOrderDraft.sheet_type == getattr(query_object, "sheet_type", None)
                if getattr(query_object, "sheet_type", None)
                else True,
                DesignOrderDraft.status == getattr(query_object, "status", None)
                if getattr(query_object, "status", None) in {"pending", "approved", "rejected", "converted", "cancelled"}
                else True,
                (
                    (DesignOrderDraft.draft_no.ilike(f"%{keyword}%"))
                    | (DesignOrderDraft.mold_code.ilike(f"%{keyword}%"))
                    | (DesignOrderDraft.converted_request_no.ilike(f"%{keyword}%"))
                )
                if keyword
                else True,
                DesignOrderDraft.is_deleted == 0,
            )
            .order_by(DesignOrderDraft.id.desc())
        )
        if not is_page:
            rows = (await db.execute(query)).scalars().all()
            return list(rows)

        total = int((await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0)
        page_num = int(getattr(query_object, "page_num", 1) or 1)
        page_size = int(getattr(query_object, "page_size", 10) or 10)
        offset = (page_num - 1) * page_size
        rows = (await db.execute(query.offset(offset).limit(page_size))).scalars().all()
        return PageModel(
            rows=list(rows),
            page_num=page_num,
            page_size=page_size,
            total=total,
            has_next=page_num * page_size < total,
        )

    @classmethod
    async def update_draft(cls, db: AsyncSession, draft_id: int, payload: dict[str, Any]) -> None:
        await cls.ensure_schema(db)
        update_payload = {key: value for key, value in payload.items() if key != "id"}
        if not update_payload:
            return
        await db.execute(update(DesignOrderDraft).where(DesignOrderDraft.id == int(draft_id)).values(**update_payload))
